import Foundation
import UIKit
import AVFoundation
import QuartzCore
import AsyncDisplayKit
import TelegramCore
import AvatarNode
import ChatListUI
import PeerInfoScreen
import ProfileScreen
import PeerInfoAvatarListNode

/// Offline demo driver for `animated_userpics` (iOS 13.2): decodes a contact's square MP4 avatar video once into
/// memory (`[CGImage]`) and displays it in lockstep at 60 fps across all three product surfaces (chat list 60 pt row
/// avatar, chat header 37 pt avatar, and expanded full-width profile header with 5-segment progress bars),
/// without touching `TelegramCore` or hitting `AvatarVideoNode`'s 2-loop cap.
final class OfflineDemoAvatarVideo {
    static let shared = OfflineDemoAvatarVideo()

    private var frames: [CGImage] = []
    private var videoFps: Double = 60.0
    private var videoPath: String?
    private var peerName: String = ""
    private var segmentCount: Int = 5
    private var logFn: ((String) -> Void)?

    private var displayLink: CADisplayLink?
    private var originMediaTime: Double = 0.0
    private var profileOriginMediaTime: Double?
    private var active: Bool = false
    var isActive: Bool {
        return self.active
    }

    private weak var listLayer: CALayer?
    private weak var headerLayer: CALayer?
    private weak var profileCollapsedLayer: CALayer?
    private weak var profileExpandedLayer: CALayer?
    private weak var profileSegments: SegmentsView?
    private weak var targets: OfflineDemoTargets?

    private struct PopAnimation {
        let shadowView: UIView
        let videoLayer: CALayer
        weak var hiddenAvatarView: UIView?
        let baseCenter: CGPoint
        let shiftedCenter: CGPoint
        let baseSize: CGSize
        let peakScale: CGFloat
        let startTime: Double
        let up: Double
        let hold: Double
        let down: Double
    }
    private var activePop: PopAnimation?

    private struct FlightAnimation {
        let shadowView: UIView
        let videoLayer: CALayer
        weak var hiddenListAvatarView: UIView?
        weak var hiddenHeaderAvatarView: UIView?
        let startRect: CGRect
        let fallbackEndRect: CGRect
        let startTime: Double
        let duration: Double
    }
    private var activeFlight: FlightAnimation?

    // The profile push begins several frames after the touch. Start this handoff
    // when its real avatar is attached, keeping the current video and shadow.
    private struct ProfileFlight {
        let pop: PopAnimation
        let start: CGRect
        let end: CGRect
        let time: Double
        weak var imageLayer: CALayer?
    }
    private var profileFlight: ProfileFlight?
    private var headerChrome: UIView?
    private weak var compactProfileAvatar: UIView?
    private var compactAvatarWasHidden = false

    private func concealHeaderChrome(around avatar: UIView) {
        var current = avatar
        while let parent = current.superview, parent.bounds.width >= 30.0,
              parent.bounds.width <= 74.0, parent.bounds.height <= 74.0 {
            current = parent
        }
        self.headerChrome = current
        // Keep the navigation control hittable while its video is lifted.
        current.alpha = 0.015
    }

    private func restoreHeaderChrome() {
        self.headerChrome?.alpha = 1.0
        self.headerChrome = nil
    }

    private static func makeVideoLayer(bounds: CGRect, circular: Bool) -> CALayer {
        let layer = CALayer()
        layer.frame = bounds
        layer.contentsGravity = .resizeAspectFill
        layer.masksToBounds = true
        if circular {
            layer.cornerRadius = min(bounds.width, bounds.height) * 0.5
        }
        return layer
    }

    private static func updateVideoLayer(_ layer: CALayer, hostBounds: CGRect, circular: Bool, image: CGImage) {
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        if layer.frame != hostBounds {
            layer.frame = hostBounds
        }
        let targetRadius: CGFloat = circular ? min(hostBounds.width, hostBounds.height) * 0.5 : 0.0
        if layer.cornerRadius != targetRadius {
            layer.cornerRadius = targetRadius
        }
        layer.contents = image
        CATransaction.commit()
    }

    private final class SegmentsView: UIView {
        private let topScrim = CAGradientLayer()
        private var tracks: [CALayer] = []
        private var fillLayer = CALayer()
        private let count: Int

        init(count: Int) {
            self.count = max(1, count)
            super.init(frame: .zero)
            self.isUserInteractionEnabled = false
            self.topScrim.colors = [
                UIColor(white: 0.0, alpha: 0.30).cgColor,
                UIColor(white: 0.0, alpha: 0.14).cgColor,
                UIColor(white: 0.0, alpha: 0.0).cgColor
            ]
            self.topScrim.locations = [0.0, 0.58, 1.0]
            self.layer.addSublayer(self.topScrim)
            for _ in 0 ..< self.count {
                let track = CALayer()
                track.backgroundColor = UIColor(white: 1.0, alpha: 0.42).cgColor
                track.cornerRadius = 1.3
                track.shadowColor = UIColor.black.cgColor
                track.shadowOpacity = 0.38
                track.shadowRadius = 2.5
                track.shadowOffset = CGSize(width: 0.0, height: 1.0)
                self.layer.addSublayer(track)
                self.tracks.append(track)
            }
            self.fillLayer.backgroundColor = UIColor(white: 1.0, alpha: 0.98).cgColor
            self.fillLayer.cornerRadius = 1.3
            self.fillLayer.shadowColor = UIColor.black.cgColor
            self.fillLayer.shadowOpacity = 0.32
            self.fillLayer.shadowRadius = 2.0
            self.fillLayer.shadowOffset = CGSize(width: 0.0, height: 1.0)
            self.layer.addSublayer(self.fillLayer)
        }

        required init?(coder: NSCoder) {
            fatalError("init(coder:) has not been implemented")
        }

        func update(width: CGFloat, segY: CGFloat, progress: CGFloat) {
            let side: CGFloat = 10.0
            let gap: CGFloat = 4.0
            let barH: CGFloat = 2.6
            let totalGap = gap * CGFloat(self.count - 1)
            let segW = max(8.0, (width - side * 2.0 - totalGap) / CGFloat(self.count))
            CATransaction.begin()
            CATransaction.setDisableActions(true)
            self.topScrim.frame = CGRect(x: 0.0, y: 0.0, width: width, height: segY + 26.0)
            for i in 0 ..< self.tracks.count {
                let x = side + CGFloat(i) * (segW + gap)
                self.tracks[i].frame = CGRect(x: x, y: segY, width: segW, height: barH)
            }
            let clamped = max(0.0, min(1.0, progress))
            self.fillLayer.frame = CGRect(x: side, y: segY, width: segW * clamped, height: barH)
            CATransaction.commit()
        }
    }

    func configure(videoPath: String, peerName: String, segments: Int, targets: OfflineDemoTargets, log: @escaping (String) -> Void) {
        self.peerName = peerName
        self.segmentCount = segments
        self.targets = targets
        self.logFn = log
        if self.videoPath != videoPath || self.frames.isEmpty {
            self.videoPath = videoPath
            let decoded = Self.decodeFrames(at: videoPath, maxSide: 720)
            self.frames = decoded.frames
            self.videoFps = decoded.fps
            log("avatarVideo: decoded \(self.frames.count) frames at \(String(format: "%.1f", self.videoFps)) fps from \(URL(fileURLWithPath: videoPath).lastPathComponent)")
        }
        self.active = !self.frames.isEmpty
        self.originMediaTime = CACurrentMediaTime()
        self.profileOriginMediaTime = nil
        self.ensureDisplayLink()
        self.tick()
    }

    func restart(log: (String) -> Void) {
        self.originMediaTime = CACurrentMediaTime()
        self.profileOriginMediaTime = nil
        if self.active {
            self.ensureDisplayLink()
            self.tick()
        }
        log("avatarVideo: restarted at frame 0 (frames=\(self.frames.count))")
    }

    func stop() {
        self.active = false
        self.displayLink?.invalidate()
        self.displayLink = nil
        self.clearPop()
        self.clearFlight()
        self.profileFlight?.imageLayer?.opacity = 1.0
        self.profileFlight?.pop.shadowView.removeFromSuperview()
        self.profileFlight = nil
        self.compactProfileAvatar?.isHidden = self.compactAvatarWasHidden
        self.compactProfileAvatar = nil
        self.restoreHeaderChrome()
        self.listLayer?.removeFromSuperlayer()
        self.headerLayer?.removeFromSuperlayer()
        self.profileCollapsedLayer?.removeFromSuperlayer()
        self.profileExpandedLayer?.removeFromSuperlayer()
        self.profileSegments?.removeFromSuperview()
    }

    private func clearPop() {
        if let pop = self.activePop {
            pop.shadowView.removeFromSuperview()
            pop.hiddenAvatarView?.alpha = 1.0
            self.activePop = nil
            self.restoreHeaderChrome()
        }
    }

    private func clearFlight() {
        if let flight = self.activeFlight {
            flight.shadowView.removeFromSuperview()
            flight.hiddenListAvatarView?.alpha = 1.0
            flight.hiddenHeaderAvatarView?.alpha = 1.0
            self.listLayer?.isHidden = false
            self.headerLayer?.isHidden = false
            self.restoreHeaderChrome()
            self.activeFlight = nil
        }
    }

    /// Native morphing avatar pop right out of Skye's chat-list row (hides real avatar underneath, unclipped shadow).
    func playListAvatarPop(scale: CGFloat = 2.05, up: Double = 0.26, hold: Double = 1.05, down: Double = 0.26) {
        guard self.active, !self.frames.isEmpty, let targets = self.targets,
              let window = targets.mainUIWindow,
              let rowView = targets.chatListRowView(titled: self.peerName),
              let itemNode = rowView.asyncdisplaykit_node as? ChatListItemNode else {
            self.logFn?("avatarPop: list row not found for \(self.peerName)")
            return
        }
        self.clearPop()
        let avatarView = itemNode.avatarNode.view
        let sourceFrame = avatarView.convert(avatarView.bounds, to: window)
        guard sourceFrame.width >= 30.0 else {
            return
        }
        avatarView.alpha = 0.0

        let shadowView = UIView(frame: sourceFrame)
        shadowView.isUserInteractionEnabled = false
        shadowView.backgroundColor = .clear
        shadowView.clipsToBounds = false
        shadowView.layer.shadowColor = UIColor.black.cgColor
        shadowView.layer.shadowOffset = CGSize(width: 0.0, height: 10.0)
        shadowView.layer.shadowRadius = 20.0
        shadowView.layer.shadowOpacity = 0.0
        shadowView.layer.shadowPath = UIBezierPath(ovalIn: shadowView.bounds).cgPath
        shadowView.layer.zPosition = 400.0

        let videoLayer = Self.makeVideoLayer(bounds: shadowView.bounds, circular: true)
        shadowView.layer.addSublayer(videoLayer)
        window.addSubview(shadowView)
        self.keepPortraitMoving(videoLayer, seconds: up + hold + down + 0.45)

        let baseCenter = CGPoint(x: sourceFrame.midX, y: sourceFrame.midY)
        let peakRadius = sourceFrame.width * scale * 0.5
        // Preserve the measured title origin. Spend the free margin on the
        // left of the row before approaching the first letter of the title.
        let minSafeX = peakRadius + 5.5
        let shiftedCenter = CGPoint(x: max(minSafeX, min(baseCenter.x, sourceFrame.maxX + 6.0 - peakRadius)), y: baseCenter.y)
        self.activePop = PopAnimation(
            shadowView: shadowView,
            videoLayer: videoLayer,
            hiddenAvatarView: avatarView,
            baseCenter: baseCenter,
            shiftedCenter: shiftedCenter,
            baseSize: sourceFrame.size,
            peakScale: scale,
            startTime: CACurrentMediaTime(),
            up: max(0.05, up),
            hold: max(0.0, hold),
            down: max(0.05, down)
        )
        self.tick()
        self.logFn?("avatarPop: started list pop scale=\(scale) from \(sourceFrame)")
    }

    /// Native morphing avatar pop right out of the chat header (top-right circular avatar, hides real avatar underneath).
    func playHeaderAvatarPop(scale: CGFloat = 1.95, up: Double = 0.26, hold: Double = 0.88, down: Double = 0.24) {
        guard self.active, !self.frames.isEmpty, let targets = self.targets,
              let window = targets.mainUIWindow,
              let chat = targets.currentChat,
              let avatarNode = chat.avatarNode else {
            self.logFn?("avatarHeaderPop: chat header avatar not found")
            return
        }
        self.clearPop()
        let avatarView = avatarNode.view
        let sourceFrame = self.headerLayer.map { $0.convert($0.bounds, to: window.layer) } ?? avatarView.convert(avatarView.bounds, to: window)
        guard sourceFrame.width >= 20.0 else {
            return
        }
        self.concealHeaderChrome(around: avatarView)

        let shadowView = UIView(frame: sourceFrame)
        shadowView.isUserInteractionEnabled = false
        shadowView.backgroundColor = .clear
        shadowView.clipsToBounds = false
        shadowView.layer.shadowColor = UIColor.black.cgColor
        shadowView.layer.shadowOffset = CGSize(width: 0.0, height: 8.0)
        shadowView.layer.shadowRadius = 16.0
        shadowView.layer.shadowOpacity = 0.0
        shadowView.layer.shadowPath = UIBezierPath(ovalIn: shadowView.bounds).cgPath
        shadowView.layer.zPosition = 400.0

        let videoLayer = Self.makeVideoLayer(bounds: shadowView.bounds, circular: true)
        shadowView.layer.addSublayer(videoLayer)
        window.addSubview(shadowView)
        self.keepPortraitMoving(videoLayer, seconds: up + hold + down + 0.45)

        let baseCenter = CGPoint(x: sourceFrame.midX, y: sourceFrame.midY)
        let peakRadius = sourceFrame.width * scale * 0.5
        let maxSafeX = window.bounds.width - peakRadius - 12.0
        let shiftedCenter = CGPoint(x: min(baseCenter.x, maxSafeX), y: baseCenter.y + 2.0)
        self.activePop = PopAnimation(
            shadowView: shadowView,
            videoLayer: videoLayer,
            hiddenAvatarView: avatarView,
            baseCenter: baseCenter,
            shiftedCenter: shiftedCenter,
            baseSize: sourceFrame.size,
            peakScale: scale,
            startTime: CACurrentMediaTime(),
            up: max(0.05, up),
            hold: max(0.0, hold),
            down: max(0.05, down)
        )
        self.tick()
        self.logFn?("avatarHeaderPop: started header pop scale=\(scale) from \(sourceFrame)")
    }

    /// Hero shared-element flight: lifts Skye's circular video avatar from the chat-list row into the chat header.
    func flyListAvatarToHeader(duration: Double = 0.38) {
        guard self.active, !self.frames.isEmpty, let targets = self.targets,
              let window = targets.mainUIWindow,
              let rowView = targets.chatListRowView(titled: self.peerName),
              let itemNode = rowView.asyncdisplaykit_node as? ChatListItemNode else {
            self.logFn?("avatarFlyToChat: list row not found for \(self.peerName)")
            return
        }
        self.clearFlight()
        let avatarView = itemNode.avatarNode.view
        // Keep the same live layer when a row is tapped during its expanded state.
        // Restarting the flight at the small row rect creates a one-frame snap.
        let lifted = self.activePop
        let startRect = lifted?.shadowView.frame ?? avatarView.convert(avatarView.bounds, to: window)
        guard startRect.width >= 30.0 else { return }
        self.activePop = nil
        avatarView.alpha = 0.0

        let shadowView = lifted?.shadowView ?? UIView(frame: startRect)
        shadowView.isUserInteractionEnabled = false
        shadowView.backgroundColor = .clear
        shadowView.clipsToBounds = false
        shadowView.layer.shadowColor = UIColor.black.cgColor
        shadowView.layer.shadowOffset = CGSize(width: 0.0, height: 10.0)
        shadowView.layer.shadowRadius = 18.0
        shadowView.layer.shadowOpacity = 0.24
        shadowView.layer.shadowPath = UIBezierPath(ovalIn: shadowView.bounds).cgPath
        shadowView.layer.zPosition = 450.0

        let videoLayer = lifted?.videoLayer ?? Self.makeVideoLayer(bounds: shadowView.bounds, circular: true)
        if lifted == nil {
            shadowView.layer.addSublayer(videoLayer)
            window.addSubview(shadowView)
        }

        let fallbackEnd = CGRect(x: window.bounds.width - 57.0, y: 67.0, width: 38.0, height: 38.0)
        self.activeFlight = FlightAnimation(
            shadowView: shadowView,
            videoLayer: videoLayer,
            hiddenListAvatarView: avatarView,
            hiddenHeaderAvatarView: nil,
            startRect: startRect,
            fallbackEndRect: fallbackEnd,
            startTime: CACurrentMediaTime(),
            duration: max(0.12, duration)
        )
        self.tick()
        self.logFn?("avatarFlyToChat: started flight over \(duration)s from \(startRect)")
    }

    private static func springEaseOut(_ t: Double) -> Double {
        let clamped = max(0.0, min(1.0, t))
        // Damped expansion, with zero velocity at contact and at rest.
        let t = clamped * 6.5
        let wave = exp(-t) * (cos(t) + sin(t))
        let envelope = (1.0 - clamped * clamped) * (1.0 - clamped * clamped)
        return 1.0 - wave * envelope
    }

    private static func easeInOutCubic(_ t: Double) -> Double {
        let clamped = max(0.0, min(1.0, t))
        if clamped < 0.5 {
            return 4.0 * clamped * clamped * clamped
        } else {
            let f = -2.0 * clamped + 2.0
            return 1.0 - (f * f * f) * 0.5
        }
    }

    /// Creating a chat and mounting ProfileScreen can each take several refresh
    /// periods on the main thread. The animated portrait already being shown
    /// must keep playing while those views are being prepared. Give the render
    /// server just the frames needed by this flight, with the same time base as
    /// the inline player. This leaves the independent navigation spring intact.
    private func keepPortraitMoving(_ layer: CALayer, seconds: Double) {
        guard self.videoFps > 0, !self.frames.isEmpty else { return }
        let first = Int(floor(max(0, CACurrentMediaTime() - self.originMediaTime) * self.videoFps))
        let count = Int(ceil(seconds * self.videoFps))
        let motion = CAKeyframeAnimation(keyPath: "contents")
        motion.calculationMode = .discrete
        motion.duration = Double(count) / self.videoFps
        motion.beginTime = layer.convertTime(self.originMediaTime + (Double(first) - 0.5) / self.videoFps, from: nil)
        motion.values = (0 ..< count).map { self.frames[(first + $0) % self.frames.count] }
        motion.keyTimes = (0 ... count).map { NSNumber(value: Double($0) / Double(count)) }
        layer.add(motion, forKey: "demo.videoPlayback")
    }

    private func ensureDisplayLink() {
        guard self.displayLink == nil else {
            return
        }
        let link = CADisplayLink(target: self, selector: #selector(self.onDisplayLink))
        link.preferredFramesPerSecond = 60
        link.add(to: .main, forMode: .common)
        self.displayLink = link
    }

    @objc private func onDisplayLink() {
        self.tick(targetTime: self.displayLink?.targetTimestamp)
    }

    private func tick(targetTime: Double? = nil) {
        guard self.active, !self.frames.isEmpty, let targets = self.targets else {
            return
        }
        let now = targetTime ?? CACurrentMediaTime()
        let elapsed = max(0.0, now - self.originMediaTime)
        let idx = Int((elapsed * self.videoFps).rounded()) % self.frames.count
        let frameImg = self.frames[idx]

        // 1. Chat list row avatar (60 pt circle)
        self.attachListAvatar(targets: targets, image: frameImg)

        // 2. Chat header avatar (37 pt circle)
        self.attachHeaderAvatar(targets: targets, image: frameImg)

        // 3. Expanded Profile header (full-width square + 5-segment progress strip)
        self.attachProfileAvatar(targets: targets, now: now, continuousImage: frameImg)

        // 4. Native pop animation (list or header)
        if let pop = self.activePop {
            pop.hiddenAvatarView?.alpha = self.headerChrome == nil ? 0.0 : 0.015
            self.headerChrome?.alpha = 0.015
            let dt = max(0.0, now - pop.startTime)
            let total = pop.up + pop.hold + pop.down
            if dt >= total {
                self.clearPop()
            } else {
                let p: Double
                if dt < pop.up {
                    p = Self.springEaseOut(dt / pop.up)
                } else if dt < pop.up + pop.hold {
                    p = 1.0
                } else {
                    p = 1.0 - Self.easeInOutCubic((dt - pop.up - pop.hold) / pop.down)
                }
                let s = 1.0 + (pop.peakScale - 1.0) * CGFloat(p)
                let cx = pop.baseCenter.x + (pop.shiftedCenter.x - pop.baseCenter.x) * CGFloat(p)
                let cy = pop.baseCenter.y + (pop.shiftedCenter.y - pop.baseCenter.y) * CGFloat(p)
                let w = pop.baseSize.width * s
                let h = pop.baseSize.height * s
                let frame = CGRect(x: cx - w * 0.5, y: cy - h * 0.5, width: w, height: h)
                CATransaction.begin()
                CATransaction.setDisableActions(true)
                pop.shadowView.frame = frame
                pop.shadowView.layer.shadowOpacity = Float(0.22 * p)
                pop.shadowView.layer.shadowRadius = 5.0 + 8.0 * CGFloat(p)
                pop.shadowView.layer.shadowPath = UIBezierPath(ovalIn: CGRect(origin: .zero, size: frame.size)).cgPath
                Self.updateVideoLayer(pop.videoLayer, hostBounds: CGRect(origin: .zero, size: frame.size), circular: true, image: frameImg)
                CATransaction.commit()
            }
        }

        // 5. Native hero flight from list row -> chat header
        if var flight = self.activeFlight {
            // Keep underlying list avatar & listLayer hidden every tick (ChatListItemNode tap highlight resets alpha!)
            flight.hiddenListAvatarView?.alpha = 0.0
            self.listLayer?.isHidden = true
            let dt = max(0.0, now - flight.startTime)
            var endRect = flight.fallbackEndRect
            if let window = targets.mainUIWindow,
               let chat = targets.currentChat,
               let avatarNode = chat.avatarNode,
               avatarNode.view.window != nil,
               avatarNode.view.bounds.width >= 20.0 {
                let avView = avatarNode.view
                self.concealHeaderChrome(around: avView)
                self.headerLayer?.isHidden = true
                if flight.hiddenHeaderAvatarView == nil {
                    flight.hiddenHeaderAvatarView = avView
                    self.activeFlight = flight
                }
                // The navigation container enters from the side. Follow only the final
                // video crop, not the temporary offscreen position of its 44pt button.
                if let host = self.headerLayer {
                    let liveRect = host.convert(host.bounds, to: window.layer)
                    if abs(liveRect.midX - endRect.midX) < 3.0, abs(liveRect.midY - endRect.midY) < 3.0 {
                        endRect = liveRect
                    }
                }
            }
            if dt >= flight.duration {
                self.clearFlight()
            } else {
                let raw = max(0.0, min(1.0, dt / flight.duration))
                let p = raw * raw * (3.0 - 2.0 * raw)
                // Follow the reference's horizontal takeoff and tight upward
                // arc as the chat slides underneath the moving picture.
                let arcLift = sin(p * .pi)
                let startC = CGPoint(x: flight.startRect.midX, y: flight.startRect.midY)
                let endC = CGPoint(x: endRect.midX, y: endRect.midY)
                let cx = startC.x + (endC.x - startC.x) * CGFloat(p * (1.50 - 0.50 * p))
                let cy = startC.y + (endC.y - startC.y) * CGFloat(p * (0.52 + 0.48 * p))
                let baseW = flight.startRect.width + (endRect.width - flight.startRect.width) * CGFloat(p)
                let w = baseW * (1.0 + CGFloat(arcLift * 0.085))
                let frame = CGRect(x: cx - w * 0.5, y: cy - w * 0.5, width: w, height: w)
                CATransaction.begin()
                CATransaction.setDisableActions(true)
                flight.shadowView.frame = frame
                flight.shadowView.layer.shadowOpacity = Float(0.22 * (1.0 - p))
                flight.shadowView.layer.shadowRadius = 13.0 - 8.0 * CGFloat(p)
                flight.shadowView.layer.shadowPath = UIBezierPath(ovalIn: CGRect(origin: .zero, size: frame.size)).cgPath
                Self.updateVideoLayer(flight.videoLayer, hostBounds: CGRect(origin: .zero, size: frame.size), circular: true, image: frameImg)
                CATransaction.commit()
            }
        }

        // 6. Carry the same pixels from the enlarged navigation avatar to the
        // expanded profile. Only the native photo is hidden, so the sheet,
        // title and action buttons retain their own navigation transitions.
        if let flight = self.profileFlight {
            // Grow into the profile and keep the synchronized foreground
            // photo alive while the glass buttons appear. The two layers
            // share a video frame and meet before the opacity handoff.
            let elapsed = max(0.0, now - flight.time)
            let raw = min(1.0, elapsed / 0.435)
            let p = CGFloat(1.0 - pow(1.0 - raw, 4.0) * (1.0 + 4.0 * raw))
            let t = min(1.0, max(0.0, (elapsed - 0.374) / 0.235))
            let handoff = t * t * (3.0 - 2.0 * t)
            let start = flight.start
            let end = flight.end
            let side = start.width + p * (end.width - start.width)
            let x = start.midX + p * (end.midX - start.midX)
            let y = start.midY + p * (end.midY - start.midY)
            let frame = CGRect(x: x - side * 0.5, y: y - side * 0.5, width: side, height: side)
            let radius = min(side * 0.5, (start.width * 0.5 + 92.0 * p) * (1.0 - p))
            let shadow = flight.pop.shadowView
            CATransaction.begin()
            CATransaction.setDisableActions(true)
            shadow.frame = frame
            shadow.layer.shadowOpacity = Float(0.20 * (1.0 - p))
            shadow.layer.shadowPath = UIBezierPath(roundedRect: shadow.bounds, cornerRadius: radius).cgPath
            Self.updateVideoLayer(flight.pop.videoLayer, hostBounds: shadow.bounds, circular: false, image: frameImg)
            flight.pop.videoLayer.cornerRadius = radius
            // At half time the face is fully covered by the floating photo.
            // The margins can now reveal the gallery behind the glass controls
            // gradually, instead of flashing the bottom scrim at handoff.
            let edge = min(1.0, max(0.0, (raw - 0.48) / 0.27))
            flight.imageLayer?.opacity = Float(edge * edge * (3.0 - 2.0 * edge))
            // Never cross-fade two sizes of the same face. Only retire the
            // floating layer once it has landed at pixel-aligned full size.
            shadow.alpha = 1.0 - handoff
            CATransaction.commit()
            if handoff >= 1.0 {
                shadow.removeFromSuperview()
                flight.pop.hiddenAvatarView?.alpha = 1.0
                self.profileFlight = nil
                self.restoreHeaderChrome()
            }
        }
    }

    private func attachListAvatar(targets: OfflineDemoTargets, image: CGImage) {
        if let existing = self.listLayer, let host = existing.superlayer {
            Self.updateVideoLayer(existing, hostBounds: host.bounds, circular: true, image: image)
            return
        }
        guard let rowView = targets.chatListRowView(titled: self.peerName) else {
            return
        }
        let hostLayer: CALayer?
        if let itemNode = rowView.asyncdisplaykit_node as? ChatListItemNode {
            let imgLayer = itemNode.avatarNode.imageNode.layer
            hostLayer = imgLayer.bounds.width >= 30.0 ? imgLayer : itemNode.avatarNode.layer
        } else {
            hostLayer = nil
        }
        guard let host = hostLayer, host.bounds.width >= 30.0 else {
            return
        }
        let layer = Self.makeVideoLayer(bounds: host.bounds, circular: true)
        host.addSublayer(layer)
        Self.updateVideoLayer(layer, hostBounds: host.bounds, circular: true, image: image)
        self.listLayer = layer
        self.logFn?("avatarVideo: attached listLayer \(Int(host.bounds.width))x\(Int(host.bounds.height))")
    }

    private func attachHeaderAvatar(targets: OfflineDemoTargets, image: CGImage) {
        if let existing = self.headerLayer, let host = existing.superlayer {
            Self.updateVideoLayer(existing, hostBounds: host.bounds, circular: true, image: image)
            return
        }
        guard let chat = targets.currentChat, let avatarNode = chat.avatarNode else {
            return
        }
        let avView = avatarNode.view
        guard avView.window != nil, avView.bounds.width >= 20.0 else {
            return
        }
        let host = Self.findInnermostSquareLayer(in: avView.layer, minSide: 28.0, maxSide: 46.0) ?? avView.layer
        let layer = Self.makeVideoLayer(bounds: host.bounds, circular: true)
        host.addSublayer(layer)
        Self.updateVideoLayer(layer, hostBounds: host.bounds, circular: true, image: image)
        self.headerLayer = layer
        self.logFn?("avatarVideo: attached headerLayer \(Int(host.bounds.width))x\(Int(host.bounds.height))")
    }

    private func attachProfileAvatar(targets: OfflineDemoTargets, now: Double, continuousImage: CGImage) {
        let legacy = targets.topController as? PeerInfoScreenImpl
        let current = targets.topController as? ProfileScreen
        guard legacy != nil || current != nil,
              let screenView = targets.topController?.view,
              screenView.window != nil else {
            self.profileOriginMediaTime = nil
            return
        }
        let demoAvatarView = current?.offlineDemoTarget("profile.avatar") ?? legacy?.demoAvatarView
        if self.profileOriginMediaTime == nil {
            self.profileOriginMediaTime = now
            if self.activePop != nil {
                current?.demoRevealProfileLabels()
                legacy?.demoRevealProfileLabels(after: 0.22, duration: 0.16)
            }
        }
        let pElapsed = max(0.0, now - (self.profileOriginMediaTime ?? now))
        let pImg = continuousImage

        // Expanded full-width profile avatar (PeerInfoAvatarListContainerNode -> currentItemNode.imageNode)
        var attachedExpanded = false
        if let container = Self.findAvatarListContainer(in: screenView),
           let itemNode = container.currentItemNode {
            let host = itemNode.imageNode.layer
            if host.bounds.width >= 200.0 && host.bounds.height >= 200.0 {
                attachedExpanded = true
                // The compact avatar is a sibling of the expanded gallery,
                // visible through it as soon as the gallery photo is lifted.
                // It must stay behind the flight, including the first draw.
                if let small = demoAvatarView, small.layer !== host, small.bounds.width < 195.0 {
                    if self.compactProfileAvatar !== small {
                        self.compactProfileAvatar?.isHidden = self.compactAvatarWasHidden
                        self.compactProfileAvatar = small
                        self.compactAvatarWasHidden = small.isHidden
                    }
                    if !small.isHidden {
                        small.isHidden = true
                    }
                }
                self.profileCollapsedLayer?.removeFromSuperlayer()
                self.profileCollapsedLayer = nil
                if let existing = self.profileExpandedLayer, existing.superlayer === host {
                    Self.updateVideoLayer(existing, hostBounds: host.bounds, circular: false, image: pImg)
                } else {
                    self.profileExpandedLayer?.removeFromSuperlayer()
                    let layer = Self.makeVideoLayer(bounds: host.bounds, circular: false)
                    host.addSublayer(layer)
                    Self.updateVideoLayer(layer, hostBounds: host.bounds, circular: false, image: pImg)
                    self.profileExpandedLayer = layer
                    if let pop = self.activePop, let window = screenView.window {
                        self.activePop = nil
                        let imageFrame = host.convert(host.bounds, to: screenView.layer)
                        let width = window.bounds.width
                        let target = CGRect(x: 0.0, y: abs(imageFrame.minY) < 24.0 ? imageFrame.minY : 0.0, width: width, height: width)
                        CATransaction.begin()
                        CATransaction.setDisableActions(true)
                        host.opacity = 0.0
                        CATransaction.commit()
                        self.profileFlight = ProfileFlight(pop: pop, start: pop.shadowView.frame, end: target, time: now, imageLayer: host)
                        self.logFn?("avatarVideo: profile flight from \(pop.shadowView.frame) to \(target)")
                    }
                    self.logFn?("avatarVideo: attached profileExpandedLayer \(Int(host.bounds.width))x\(Int(host.bounds.height))")
                }

                // 5-segment progress indicator strip + subtle top scrim right below Dynamic Island
                let seg: SegmentsView
                if let existing = self.profileSegments, existing.superview === screenView {
                    seg = existing
                } else {
                    self.profileSegments?.removeFromSuperview()
                    seg = SegmentsView(count: self.segmentCount)
                    seg.alpha = 0.0
                    screenView.addSubview(seg)
                    UIView.animate(withDuration: 0.24, delay: 0.33, options: [.curveEaseOut], animations: {
                        seg.alpha = 1.0
                    }, completion: nil)
                    self.profileSegments = seg
                }
                let segY: CGFloat = 62.0
                seg.frame = CGRect(x: 0.0, y: 0.0, width: screenView.bounds.width, height: segY + 26.0)
                let clipSec = 3.15
                let progress = CGFloat(min(1.0, pElapsed / clipSec))
                seg.update(width: screenView.bounds.width, segY: segY, progress: progress)
            }
        }

        // Only attach collapsed avatar if expanded avatar isn't active
        if !attachedExpanded, let avatarView = demoAvatarView, avatarView.bounds.width >= 30.0 {
            let host = avatarView.layer
            if let existing = self.profileCollapsedLayer, existing.superlayer === host {
                Self.updateVideoLayer(existing, hostBounds: host.bounds, circular: host.bounds.width < 200.0, image: pImg)
            } else {
                self.profileCollapsedLayer?.removeFromSuperlayer()
                let layer = Self.makeVideoLayer(bounds: host.bounds, circular: host.bounds.width < 200.0)
                host.addSublayer(layer)
                Self.updateVideoLayer(layer, hostBounds: host.bounds, circular: host.bounds.width < 200.0, image: pImg)
                self.profileCollapsedLayer = layer
            }
        }
    }

    private static func findInnermostSquareLayer(in root: CALayer, minSide: CGFloat, maxSide: CGFloat) -> CALayer? {
        var best: CALayer?
        func walk(_ layer: CALayer) {
            let w = layer.bounds.width
            let h = layer.bounds.height
            if w >= minSide && w <= maxSide && abs(w - h) < 3.0 {
                best = layer
            }
            if let subs = layer.sublayers {
                for sub in subs {
                    walk(sub)
                }
            }
        }
        walk(root)
        return best
    }

    private static func findAvatarListContainer(in root: UIView) -> PeerInfoAvatarListContainerNode? {
        if let container = root.asyncdisplaykit_node as? PeerInfoAvatarListContainerNode {
            return container
        }
        for sub in root.subviews {
            if let found = findAvatarListContainer(in: sub) {
                return found
            }
        }
        return nil
    }

    private final class SendableBox<T>: @unchecked Sendable {
        var value: T
        init(_ value: T) { self.value = value }
    }

    private static func decodeFrames(at path: String, maxSide: Int) -> (frames: [CGImage], fps: Double) {
        let url = URL(fileURLWithPath: path)
        let asset = AVURLAsset(url: url)
        let box = SendableBox<(AVAssetTrack?, Double)>((nil, 60.0))
        let sema = DispatchSemaphore(value: 0)
        Task.detached {
            if let tracks = try? await asset.loadTracks(withMediaType: .video), let t = tracks.first {
                let nominal = (try? await t.load(.nominalFrameRate)).map { Double($0) } ?? 60.0
                box.value = (t, nominal > 1.0 ? nominal : 60.0)
            }
            sema.signal()
        }
        sema.wait()
        guard let track = box.value.0 else {
            return ([], 60.0)
        }
        let fps = box.value.1
        guard let reader = try? AVAssetReader(asset: asset) else {
            return ([], fps)
        }
        let settings: [String: Any] = [
            kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA
        ]
        let output = AVAssetReaderTrackOutput(track: track, outputSettings: settings)
        output.alwaysCopiesSampleData = false
        guard reader.canAdd(output) else {
            return ([], fps)
        }
        reader.add(output)
        guard reader.startReading() else {
            return ([], fps)
        }
        let colorSpace = CGColorSpaceCreateDeviceRGB()
        let bitmapInfo = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
        var result: [CGImage] = []
        while let sample = output.copyNextSampleBuffer() {
            guard let pixelBuffer = CMSampleBufferGetImageBuffer(sample) else {
                continue
            }
            CVPixelBufferLockBaseAddress(pixelBuffer, .readOnly)
            let w = CVPixelBufferGetWidth(pixelBuffer)
            let h = CVPixelBufferGetHeight(pixelBuffer)
            let bpr = CVPixelBufferGetBytesPerRow(pixelBuffer)
            if let base = CVPixelBufferGetBaseAddress(pixelBuffer),
               let srcCtx = CGContext(data: base, width: w, height: h, bitsPerComponent: 8, bytesPerRow: bpr, space: colorSpace, bitmapInfo: bitmapInfo),
               let srcImg = srcCtx.makeImage() {
                // Until the profile opens, the largest visible image is 118 pt.
                let limit = fps >= 55.0 && result.count < 276 && maxSide > 540 ? 372 : maxSide
                let targetW = min(w, limit)
                let targetH = min(h, limit)
                if targetW == w && targetH == h {
                    result.append(srcImg)
                } else if let dstCtx = CGContext(data: nil, width: targetW, height: targetH, bitsPerComponent: 8, bytesPerRow: targetW * 4, space: colorSpace, bitmapInfo: bitmapInfo) {
                    dstCtx.interpolationQuality = .high
                    dstCtx.draw(srcImg, in: CGRect(x: 0, y: 0, width: targetW, height: targetH))
                    if let scaled = dstCtx.makeImage() {
                        result.append(scaled)
                    }
                }
            }
            CVPixelBufferUnlockBaseAddress(pixelBuffer, .readOnly)
        }
        return (result, fps)
    }
}
