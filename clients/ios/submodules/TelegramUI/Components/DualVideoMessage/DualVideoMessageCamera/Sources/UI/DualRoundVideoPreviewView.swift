import UIKit
import DualRoundVideoModel
import DualRoundVideoRendering
import Metal
import CoreImage

/// Live preview of a dual round video. Every frame is rendered by the same `DualRoundVideoCompositor` that
/// writes the file (camera frames + `DualRoundVideoLayoutAnimator` at display-link time), so the screen and
/// the recorded message match pixel for pixel — glass lenses, jelly, the swap orbit and the sticker flip.
/// The recording progress (UI only) is an arc under the circle, drawn by the camera screen.
///
/// Telegram counterpart: `previewContainerView` + `mainPreviewView` / `additionalPreviewView`
/// + `RecordingProgressView` inside `VideoMessageCameraScreen`.
@available(iOS 17.0, *)
final class DualRoundVideoPreviewView: UIView, DualRoundVideoPreviewSink {
    override class var layerClass: AnyClass {
        return CAMetalLayer.self
    }

    private var metalLayer: CAMetalLayer {
        return self.layer as! CAMetalLayer
    }

    private let device = MTLCreateSystemDefaultDevice()
    private lazy var commandQueue = self.device?.makeCommandQueue()

    private weak var animator: DualRoundVideoLayoutAnimator?
    private var compositor: DualRoundVideoCompositor?
    private var images: (() -> [DualCameraPosition: CIImage])?
    private var displayLink: CADisplayLink?
    private let frameLock = NSLock()
    private var hasNewFrame = false
    /// Last layout handed to the render queue (main thread).
    private var scheduledLayout: DualRoundVideoLayout?
    private(set) var currentLayout: DualRoundVideoLayout?

    /// Frames are encoded off the main thread (building the Core Image graph and waiting for a drawable must
    /// never stall gestures); at most one frame is in flight — when the GPU is behind, frames are dropped
    /// instead of queued, so the picture never lags behind the finger.
    private let renderQueue = DispatchQueue(label: "dual-round-video.preview", qos: .userInteractive)
    private let renderLock = NSLock()
    private var renderInFlight = false

    /// Frozen: no rendering (and no display-link ticks) — from the moment recording stops, the last frame
    /// stays on screen until the recorded message takes its place.
    var isRenderingPaused = false {
        didSet {
            self.displayLink?.isPaused = self.isRenderingPaused
            if !self.isRenderingPaused {
                self.scheduledLayout = nil
            }
        }
    }

    private static let placeholderImages: [DualCameraPosition: CIImage] = {
        let image = CIImage(color: CIColor(red: 0.16, green: 0.17, blue: 0.19)).cropped(to: CGRect(x: 0.0, y: 0.0, width: 64.0, height: 64.0))
        return [.front: image, .back: image]
    }()

    /// Tap on a circle (PiP: swap). Dragging the PiP must make it fail (see the camera screen).
    private(set) lazy var tapRecognizer = UITapGestureRecognizer(target: self, action: #selector(self.handleTap(_:)))

    var onPipTap: (() -> Void)?
    var onMainTap: (() -> Void)?

    override init(frame: CGRect) {
        super.init(frame: frame)
        self.backgroundColor = .clear
        self.metalLayer.device = self.device
        self.metalLayer.pixelFormat = .bgra8Unorm
        self.metalLayer.framebufferOnly = false
        self.metalLayer.isOpaque = false
        self.metalLayer.colorspace = CGColorSpace(name: CGColorSpace.sRGB)
        self.metalLayer.contentsScale = self.traitCollection.displayScale
        self.registerForTraitChanges([UITraitDisplayScale.self]) { (self: DualRoundVideoPreviewView, _) in
            self.metalLayer.contentsScale = self.traitCollection.displayScale
        }

        self.addGestureRecognizer(self.tapRecognizer)
    }

    required init?(coder: NSCoder) {
        fatalError()
    }

    deinit {
        self.displayLink?.invalidate()
    }

    /// `frame`: the cameras' latest frames.
    func attach(animator: DualRoundVideoLayoutAnimator, compositor: DualRoundVideoCompositor, frame: @escaping () -> [DualCameraPosition: CIImage]) {
        self.animator = animator
        self.compositor = compositor
        self.images = frame
        self.startDisplayLink()
    }

    /// A state change just means "render the animator from now on".
    func drive(_ animator: DualRoundVideoLayoutAnimator) {
        self.animator = animator
        self.startDisplayLink()
    }

    // MARK: DualRoundVideoPreviewSink (capture queue)

    func cameraFrameDidArrive() {
        self.frameLock.lock()
        self.hasNewFrame = true
        self.frameLock.unlock()
    }

    // MARK: Rendering

    override func didMoveToWindow() {
        super.didMoveToWindow()
        if self.window == nil {
            self.displayLink?.invalidate()
            self.displayLink = nil
        } else if self.animator != nil {
            self.startDisplayLink()
        }
    }

    private func startDisplayLink() {
        guard self.displayLink == nil, self.window != nil || self.superview != nil else {
            return
        }
        let link = CADisplayLink(target: DisplayLinkTarget(self), selector: #selector(DisplayLinkTarget.tick(_:)))
        link.preferredFrameRateRange = CAFrameRateRange(minimum: 60.0, maximum: 120.0, preferred: 120.0)
        link.isPaused = self.isRenderingPaused
        link.add(to: .main, forMode: .common)
        self.displayLink = link
    }

    override func layoutSubviews() {
        super.layoutSubviews()
        let scale = self.traitCollection.displayScale
        let size = CGSize(width: (self.bounds.width * scale).rounded(), height: (self.bounds.height * scale).rounded())
        if self.metalLayer.drawableSize != size, size.width > 0.0 {
            self.metalLayer.contentsScale = scale
            self.metalLayer.drawableSize = size
            self.scheduledLayout = nil
        }
    }

    fileprivate func tick(_ link: CADisplayLink) {
        guard let animator = self.animator else {
            return
        }
        let layout = animator.layout(at: link.targetTimestamp)
        self.currentLayout = layout
        guard !self.isRenderingPaused else {
            return
        }
        self.frameLock.lock()
        let newFrame = self.hasNewFrame
        self.frameLock.unlock()
        guard newFrame || layout != self.scheduledLayout else {
            return
        }
        guard let compositor = self.compositor, let queue = self.commandQueue, self.metalLayer.drawableSize.width > 0.0 else {
            return
        }
        self.renderLock.lock()
        let busy = self.renderInFlight
        if !busy {
            self.renderInFlight = true
        }
        self.renderLock.unlock()
        guard !busy else {
            // Still encoding the previous frame: try again on the next tick.
            return
        }
        self.frameLock.lock()
        self.hasNewFrame = false
        self.frameLock.unlock()
        let images = self.currentImages()
        self.scheduledLayout = layout
        let layer = self.metalLayer
        // Shown exactly at the refresh the layout was computed for: even frame pacing, so motion never judders.
        let presentationTime = link.targetTimestamp
        self.renderQueue.async { [weak self] in
            var rendered = false
            if let commandBuffer = queue.makeCommandBuffer(), let drawable = layer.nextDrawable() {
                compositor.render(images: images, layout: layout, to: drawable.texture, commandBuffer: commandBuffer)
                #if DEBUG
                if PreviewStats.shared.markFirstFrame() {
                    DebugLog.print("first preview frame (\(images.count) images, \(drawable.texture.width)px) at \(String(format: "%.3f", CACurrentMediaTime()))")
                }
                #endif
                commandBuffer.present(drawable, atTime: presentationTime)
                #if DEBUG
                if DebugLog.isEnabled {
                    commandBuffer.addCompletedHandler { buffer in
                        PreviewStats.shared.add(gpu: buffer.gpuEndTime - buffer.gpuStartTime)
                    }
                }
                #endif
                commandBuffer.commit()
                rendered = true
            }
            self?.finishRender()
            if !rendered {
                DispatchQueue.main.async {
                    self?.scheduledLayout = nil
                }
            }
        }
    }

    /// When each camera's first picture came (main thread): from then on it dissolves in over what stood in for it.
    private var liveSince: [DualCameraPosition: CFTimeInterval] = [:]
    /// Going on after a stop: the pictures it stopped on, which stand in until each camera gives a new one.
    private var stoppedOn: [DualCameraPosition: CIImage] = [:]

    /// The recording goes on: each camera's new pictures dissolve in over the one it stopped on, when they come (the
    /// cameras start up again), instead of replacing it in a frame.
    func warmUp(from pictures: [DualCameraPosition: CIImage]) {
        self.stoppedOn = pictures
        self.liveSince = [:]
    }
    private static let warmUpDissolve = 0.35

    /// A camera that hasn't delivered yet never leaves its circle empty. Starting up, it shows its last picture
    /// from the time before, small and blurred, as Telegram does (so the circle comes out of the button with a
    /// picture, not a dark disc); a single-camera device switching over shows the other camera's picture; failing
    /// both, a dark glass disc. Its first pictures then dissolve in over that instead of replacing it in one frame.
    private func currentImages(at now: CFTimeInterval = CACurrentMediaTime()) -> [DualCameraPosition: CIImage] {
        let live = self.images?() ?? [:]
        var images = live
        for camera in DualCameraPosition.allCases {
            let stoppedOn = self.stoppedOn[camera]
            let standIn = (self.liveSince[camera] == nil ? stoppedOn ?? CameraLastFrames.image(of: camera) : nil) ?? live[camera.other] ?? Self.placeholderImages[camera]
            // (Still the picture it stopped on: no new one yet.)
            guard let picture = live[camera], picture !== stoppedOn else {
                images[camera] = standIn
                continue
            }
            let since = self.liveSince[camera] ?? now
            self.liveSince[camera] = since
            let progress = (now - since) / Self.warmUpDissolve
            if progress < 1.0, let from = stoppedOn ?? CameraLastFrames.image(of: camera) ?? Self.placeholderImages[camera] {
                images[camera] = Self.dissolve(from: from, to: picture, progress: progress)
            } else if stoppedOn != nil {
                self.stoppedOn[camera] = nil
            }
        }
        return images
    }

    /// `before` (stretched over the picture) fading off `after`, `progress` of the way, easing out.
    private static func dissolve(from before: CIImage, to after: CIImage, progress: Double) -> CIImage {
        let extent = after.extent
        let fit = CGAffineTransform(translationX: extent.minX, y: extent.minY).scaledBy(x: extent.width / before.extent.width, y: extent.height / before.extent.height).translatedBy(x: -before.extent.minX, y: -before.extent.minY)
        let left = 1.0 - progress
        let faded = before.transformed(by: fit).applyingFilter("CIColorMatrix", parameters: ["inputAVector": CIVector(x: 0.0, y: 0.0, z: 0.0, w: CGFloat(left * left))])
        return faded.composited(over: after).cropped(to: extent)
    }

    /// What it shows at `time`, into `texture` (as big as its drawable): the genie draws it while this view
    /// waits unseen.
    func renderFrame(to texture: MTLTexture, commandBuffer: MTLCommandBuffer, at time: CFTimeInterval) {
        guard let animator = self.animator, let compositor = self.compositor else {
            return
        }
        compositor.render(images: self.currentImages(), layout: animator.layout(at: time), to: texture, commandBuffer: commandBuffer)
    }

    private func finishRender() {
        self.renderLock.lock()
        self.renderInFlight = false
        self.renderLock.unlock()
    }

    // MARK: Gestures

    @objc private func handleTap(_ recognizer: UITapGestureRecognizer) {
        guard let layout = self.currentLayout else {
            return
        }
        let point = recognizer.location(in: self)
        // The view is the canvas; the layout is in the circle's square in its middle.
        let square = self.bounds.width / DualRoundVideoLayout.canvasScale
        let margin = square * DualRoundVideoLayout.canvasInset
        let normalized = CGPoint(x: (point.x - margin) / square, y: (point.y - margin) / square)
        for camera in layout.orderedCameras.reversed() {
            let item = layout[camera]
            guard item.alpha > 0.5 else {
                continue
            }
            if hypot(normalized.x - item.center.x, normalized.y - item.center.y) <= item.radius {
                if item.scale < 0.9 {
                    self.onPipTap?()
                } else {
                    self.onMainTap?()
                }
                return
            }
        }
    }
}

#if DEBUG
/// Preview GPU cost, printed once a second while frames are rendered.
@available(iOS 17.0, *)
final class PreviewStats {
    static let shared = PreviewStats()
    private let lock = NSLock()
    private var times: [Double] = []
    private var windowStart = CACurrentMediaTime()
    private var didRenderFirstFrame = false

    func markFirstFrame() -> Bool {
        self.lock.lock()
        defer { self.lock.unlock() }
        let first = !self.didRenderFirstFrame
        self.didRenderFirstFrame = true
        return first
    }

    func add(gpu: Double) {
        self.lock.lock()
        defer { self.lock.unlock() }
        self.times.append(gpu)
        let now = CACurrentMediaTime()
        guard now - self.windowStart >= 1.0 else {
            return
        }
        let count = self.times.count
        let average = self.times.reduce(0.0, +) / Double(max(count, 1))
        let worst = self.times.max() ?? 0.0
        DebugLog.print(String(format: "preview %d fps, GPU avg %.2f ms, max %.2f ms", count, average * 1000.0, worst * 1000.0))
        self.times.removeAll()
        self.windowStart = now
    }
}
#endif

/// Breaks the CADisplayLink → target retain cycle.
@available(iOS 17.0, *)
private final class DisplayLinkTarget {
    weak var view: DualRoundVideoPreviewView?

    init(_ view: DualRoundVideoPreviewView) {
        self.view = view
    }

    @objc func tick(_ link: CADisplayLink) {
        if let view = self.view {
            view.tick(link)
        } else {
            link.invalidate()
        }
    }
}

/// Each camera's last picture, small and blurred: its circle shows it while the camera starts up the next time
/// (Telegram keeps the same). In memory, and in the caches folder so that it outlives a relaunch.
@available(iOS 17.0, *)
enum CameraLastFrames {
    private static let lock = NSLock()
    private static var images: [DualCameraPosition: CIImage] = [:]
    private static let queue = DispatchQueue(label: "dual-round-video.last-frames", qos: .utility)

    static func image(of camera: DualCameraPosition) -> CIImage? {
        self.lock.lock()
        defer { self.lock.unlock() }
        return self.images[camera]
    }

    /// Back from the caches folder (the host calls it as the chat opens).
    static func load() {
        self.queue.async {
            for camera in DualCameraPosition.allCases {
                guard let image = CIImage(contentsOf: self.url(of: camera)) else {
                    continue
                }
                self.lock.lock()
                if self.images[camera] == nil {
                    self.images[camera] = image
                }
                self.lock.unlock()
            }
        }
    }

    /// The cameras' pictures as the camera closes: shrunk, blurred and kept (off the main thread).
    static func store(_ pictures: [DualCameraPosition: CIImage], context: CIContext) {
        self.queue.async {
            for (camera, picture) in pictures {
                let extent = picture.extent
                guard extent.width > 1.0, extent.height > 1.0, extent.width.isFinite, extent.height.isFinite else {
                    continue
                }
                let scale = 72.0 / min(extent.width, extent.height)
                let small = picture.transformed(by: CGAffineTransform(scaleX: scale, y: scale))
                let blurred = small.clampedToExtent().applyingGaussianBlur(sigma: 3.5).cropped(to: small.extent)
                guard let cgImage = context.createCGImage(blurred, from: blurred.extent) else {
                    continue
                }
                self.lock.lock()
                self.images[camera] = CIImage(cgImage: cgImage)
                self.lock.unlock()
                try? UIImage(cgImage: cgImage).jpegData(compressionQuality: 0.85)?.write(to: self.url(of: camera), options: .atomic)
            }
        }
    }

    private static func url(of camera: DualCameraPosition) -> URL {
        return FileManager.default.urls(for: .cachesDirectory, in: .userDomainMask)[0].appendingPathComponent("dual-round-last-\(camera).jpg")
    }
}
