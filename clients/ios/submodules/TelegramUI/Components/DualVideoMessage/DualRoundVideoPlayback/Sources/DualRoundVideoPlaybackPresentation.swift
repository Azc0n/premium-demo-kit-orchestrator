import Foundation
import UIKit
import QuartzCore
import CoreMedia
import SwiftSignalKit
import Display
import UIKitRuntimeUtils
import UniversalMediaPlayer
import TelegramUniversalVideoContent
import DualRoundVideoModel
import DualRoundVideoFile

/// A dual round video message where the chat and the floating player show it. The player decodes the side-by-side file
/// into `frameOutput`; a display link draws, at the player's clock (the timebase's own time, not the status's
/// extrapolation), the replayed layout with the latest frame's pictures (`DualRoundVideoPlaybackDriver`).
///
/// - Until the file is local and its side track read, the view shows `previewImage` (the message drawn at its start),
///   cut to the layout.
/// - A file whose side track cannot be read plays plain: its main side in the circle, as a round video plays, from its
///   first frame on (the preview stays until then), and `onFailed` is called once. The presentation falls back itself:
///   the bubble and the floating player share one content node per content id, so neither can swap the content. Until
///   the first frame the preview is cut to the layout the message starts with (`plainPreviewLayout`: its inputs up to
///   its start, replayed once at init).
/// - The server's playback killswitch (`playsPlain`) plays every dual message plain from the start and runs none of the
///   dual renderer: no driver, no replay of the message's inputs (its preview is cut to the state the recording opened
///   in), a view without the warp's private filters.
/// - The link runs while the clock runs, and for one frame when a frame arrives while it stands (the first frame, a
///   seek); otherwise nothing draws.
/// - Once the side track is read, and after a size change, the message's flips are computed off the main thread
///   (`DualRoundVideoPlaybackDriver.prepareFlips`).
/// - `onLayoutTime` tells the overlay over the message (its dim, seek ring and handle) which time's shape the video is
///   drawn in: after a seek, the shape of the frame shown until the seek's frame is decoded.
public final class DualRoundVideoPlaybackPresentation: NativeVideoContentCustomPresentation {
    private final class Source: DualRoundVideoFrameSource {
        let output: MediaPlayerFrameOutput

        init(output: MediaPlayerFrameOutput) {
            self.output = output
        }

        /// While the clock stands, the first frame after it when there is none at or before it: a seek while paused (a
        /// scrub on the ring) stands the clock between frames, and the player displays none from before the seek.
        func frame(atOrBefore time: Double) -> DualRoundVideoPlaybackFrame? {
            if CMTimebaseGetRate(self.output.timebase) == 0.0 {
                return self.output.frame(forStandingClockAt: time).flatMap(DualRoundVideoPlaybackFrame.init)
            }
            return self.output.frame(atOrBefore: time).flatMap(DualRoundVideoPlaybackFrame.init)
        }
    }

    public let frameOutput = MediaPlayerFrameOutput()
    public let view: UIView
    let playbackView: DualRoundVideoPlaybackView
    /// The plain fallback: the frame's main side in the circle.
    let plainLayer = CALayer()
    private let metadata: DualRoundVideoMetadata
    private let source: Source
    /// Nil under the killswitch.
    let driver: DualRoundVideoPlaybackDriver?
    /// What the preview is cut to while the message plays plain and has no frame yet: its start.
    let plainPreviewLayout: DualRoundVideoLayout

    private var link: SharedDisplayLinkDriver.Link?
    private var hasPendingFrame = false
    private var previewDisposable: Disposable?
    private var filePathDisposable: Disposable?
    private var isReadingSides = false
    private var didReadSides = false
    /// The frame the plain layer shows, kept so its pool cannot reuse the surface while it is on screen.
    private var plainFrame: DualRoundVideoPlaybackFrame?
    /// The host time last drawn. The link draws for its coming refresh, ahead of now: a draw outside it (a layout, the
    /// sides read) at now would step the clock back, which the held frame takes for a seek and drops mid-flip.
    private var lastHostTime: Double = 0.0

    /// The message plays plain: the side track could not be read, or the killswitch (`playsPlain`).
    private(set) var isPlain = false
    /// Main queue: the side track could not be read.
    public var onFailed: (() -> Void)?

    /// The time whose layout the message was last drawn in (`DualRoundVideoPlaybackDriver.layoutTime`); nil while it
    /// plays plain, in its circle.
    public var layoutTime: Double? {
        return self.isPlain ? nil : self.driver?.layoutTime
    }
    /// Main queue: `layoutTime` changed; nil once the presentation is gone.
    public var onLayoutTime: ((Double?) -> Void)?
    private var reportedLayoutTime: Double?

    /// `filePath`: the complete file's plaintext path, valid while subscribed; nil when the complete file has no
    /// readable plaintext (the message then plays plain). `captureProtected`: the chat's copy protection (with no
    /// sample buffer layer there is no `preventsCapture` to carry it). `playsPlain`: the server's playback killswitch;
    /// the message plays plain from the start, its side track never read (no failure is reported).
    public init(metadata: DualRoundVideoMetadata, previewImage: Signal<UIImage?, NoError>, filePath: Signal<String?, NoError>, captureProtected: Bool, playsPlain: Bool = false) {
        self.metadata = metadata
        self.view = UIView()
        self.view.isUserInteractionEnabled = false
        self.playbackView = DualRoundVideoPlaybackView(geometry: metadata.frame, warp: playsPlain ? false : DualRoundVideoPlaybackView.warpAvailable())
        self.view.addSubview(self.playbackView)
        self.plainLayer.isHidden = true
        self.plainLayer.masksToBounds = true
        self.plainLayer.contentsGravity = .resize
        self.plainLayer.contentsRect = metadata.frame.contentsRect(of: .main)
        self.view.layer.addSublayer(self.plainLayer)
        self.source = Source(output: self.frameOutput)
        self.driver = playsPlain ? nil : DualRoundVideoPlaybackDriver(metadata: metadata, view: self.playbackView)
        // The layout of its first frame: the inputs from before it (dual turned on, a shape picked before the recording
        // began) applied once, on a replay that is not kept. Not under the killswitch, which replays nothing (that may be
        // what it was pulled for): there, the state the recording opened in.
        self.plainPreviewLayout = playsPlain ? DualRoundVideoLayout.target(for: metadata.initialState) : metadata.makeReplay().layout(at: 0.0)
        if captureProtected {
            setLayerDisableScreenshots(self.view.layer, true)
        }

        self.frameOutput.onFrame = { [weak self] in
            guard let self else {
                return
            }
            self.hasPendingFrame = true
            self.updateLink()
        }
        self.frameOutput.onClockChanged = { [weak self] in
            self?.updateLink()
        }
        self.previewDisposable = (previewImage
        |> deliverOnMainQueue).start(next: { [weak self] image in
            guard let self, let image else {
                return
            }
            self.playbackView.previewImage = image
        })
        if playsPlain {
            // The preview stays until the first frame, as when the side track cannot be read.
            self.isPlain = true
            self.isReadingSides = true
            self.didReadSides = true
        } else {
            // Held until the side track is read (no `take(1)`: completing would end the subscription at once), since the
            // path may be a decrypted copy that goes with it.
            self.filePathDisposable = (filePath
            |> deliverOnMainQueue).start(next: { [weak self] path in
                self?.readSides(path: path)
            })
        }
        self.render(hostTime: CACurrentMediaTime())
    }

    deinit {
        self.link?.invalidate()
        self.previewDisposable?.dispose()
        self.filePathDisposable?.dispose()
        self.onLayoutTime?(nil)
    }

    public func updateLayout(size: CGSize) {
        let bounds = CGRect(origin: CGPoint(), size: size)
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        self.playbackView.frame = bounds
        let square = DualRoundVideoLayout.square(in: bounds)
        self.plainLayer.frame = square
        self.plainLayer.cornerRadius = square.width / 2.0
        CATransaction.commit()
        if let driver = self.driver, driver.sides != nil {
            driver.prepareFlips()
        }
        self.render(hostTime: CACurrentMediaTime())
    }

    private func readSides(path: String?) {
        guard !self.isReadingSides else {
            return
        }
        self.isReadingSides = true
        guard let path else {
            // Asynchronous, as the read is: a path signal that delivers during init (SwiftSignalKit's main queue runs
            // inline on main) would otherwise fail before the owner has set `onFailed`.
            DispatchQueue.main.async { [weak self] in
                self?.sidesRead(nil)
            }
            return
        }
        let url = URL(fileURLWithPath: path)
        let task = Task.detached(priority: .userInitiated) { () -> DualRoundVideoSideTimeline? in
            return await DualRoundVideoFileReader.sides(of: url)
        }
        Task { @MainActor [weak self] in
            let sides = await task.value
            self?.sidesRead(sides)
        }
    }

    func sidesRead(_ sides: DualRoundVideoSideTimeline?) {
        guard !self.didReadSides else {
            return
        }
        self.didReadSides = true
        self.filePathDisposable?.dispose()
        self.filePathDisposable = nil
        if let sides, let driver = self.driver {
            driver.sides = sides
            driver.prepareFlips()
        } else {
            // The playback view keeps the preview until the plain layer has a frame.
            self.isPlain = true
            self.onFailed?()
        }
        self.render(hostTime: CACurrentMediaTime())
    }

    private func updateLink() {
        let isRunning = CMTimebaseGetRate(self.frameOutput.timebase) != 0.0
        if isRunning || self.hasPendingFrame {
            if self.link == nil {
                self.link = SharedDisplayLinkDriver.shared.add(framesPerSecond: .max, { [weak self] _ in
                    guard let self else {
                        return
                    }
                    self.hasPendingFrame = false
                    self.render(hostTime: SharedDisplayLinkDriver.shared.lastTargetTimestamp ?? CACurrentMediaTime())
                    self.updateLink()
                })
            }
        } else if let link = self.link {
            self.link = nil
            link.invalidate()
        }
    }

    func render(hostTime: Double) {
        defer {
            let layoutTime = self.layoutTime
            if layoutTime != self.reportedLayoutTime {
                self.reportedLayoutTime = layoutTime
                self.onLayoutTime?(layoutTime)
            }
        }
        let hostTime = max(hostTime, self.lastHostTime)
        self.lastHostTime = hostTime
        let time = self.frameOutput.time(atHostTime: hostTime)
        if self.isPlain {
            guard let frame = self.source.frame(atOrBefore: time) else {
                if self.plainFrame == nil {
                    // Until the first frame the preview stays, laid out at the view's size (the killswitch plays plain
                    // before the view has one) and cut to the message's start (read once, at init).
                    self.playbackView.update(layout: self.plainPreviewLayout, frame: nil, frameLeft: nil, heldFrame: nil, heldFrameLeft: nil)
                }
                return
            }
            self.plainFrame = frame
            CATransaction.begin()
            CATransaction.setDisableActions(true)
            self.plainLayer.contents = DualRoundVideoPlaybackView.contents(of: frame.pixelBuffer)
            self.plainLayer.isHidden = false
            self.playbackView.isHidden = true
            CATransaction.commit()
        } else {
            self.driver?.render(at: time, source: self.source)
        }
    }
}
