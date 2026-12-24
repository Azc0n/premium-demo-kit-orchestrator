import Foundation
import UIKit
import Display

/// profile_badge (stage 2, DECISIONS 33): the old clip's 3D star flight between the chat list row's Premium badge and the
/// chat header's, drawn over the app's own push / pop. The frames are the app's Premium star model
/// (PremiumUI/Resources/star2) rendered on the host for every flight frame, spin and colour included
/// (pipeline/clips/profile_badge/tools/star_flight.py); this places them along the old clip's track, mapped onto the two
/// badges of the screen: the track's offset from its start badge scaled per axis by the two badges' distance, its height
/// scaled from the source badge's size at the start to the target badge's at the end. Both badges are hidden while the
/// star flies. The directed studio track uses live anchors from rehearsal and a timed Core Animation handoff.
final class OfflineDemoStarFlight {
    struct Track: Decodable {
        struct Point: Decodable {
            let x: Double
            let y: Double
            let h: Double
        }
        struct Frame: Decodable {
            let n: Int
            let x: Double
            let y: Double
            let h: Double
            let file: String
            // Studio tracks use x/y as fractions of the distance between
            // live badges. The bend and extra height use 780 px art units.
            let dx: Double?
            let dy: Double?
            let flat: Double?
            let tone: Double?
        }
        struct Flight: Decodable {
            let start: Point
            let end: Point
            let frames: [Frame]
        }
        let starFill: Double
        let artWidth: Double?
        let starCenter: [Double]
        let push: Flight
        let pop: Flight
    }

    private static var running: [OfflineDemoStarFlight] = []
    private static var prepared: [URL: [UIImage]] = [:]
    private struct Glyph {
        let icon: UIImage
        let tint: UIColor
        let fraction: CGFloat
    }
    private static var glyphs: [String: Glyph] = [:]
    private static var restingBadges: [String: CGRect] = [:]
    /// The badges' frames last seen ("header", "row"): a target not laid out yet is flown to where it was.
    private static var knownFrames: [String: CGRect] = [:]

    private let flight: Track.Flight
    private let artScale: CGFloat?
    private let starFill: CGFloat
    private let starCenter: CGPoint
    private let images: [UIImage]
    private weak var source: UIView?
    private let target: () -> UIView?
    private let sourceFrame: CGRect
    private let window: UIWindow
    private let delay: Double
    private let log: (String) -> Void
    private let spriteLayer = CALayer()
    private var fixedTarget: CGRect?
    /// The star's height inside a badge view (calibrated 1:1 to the 2D Premium star icon for seamless 3D-to-2D handoff).
    static let badgeStarFraction: CGFloat = 0.78
    private var displayLink: CADisplayLink?
    private var startTime: Double?
    private var armTime = CACurrentMediaTime()
    private var hiddenSources: [UIView] = []
    private var hiddenTargets: [UIView] = []
    private var lastFrame = -1
    private var loggedMissingTarget = false
    private let kind: String

    // Use the very same template and theme colour that EmojiStatusComponent
    // put on the layer. The glass behind it never enters the texture.
    private static func glyph(_ source: UIView, fraction: CGFloat) -> Glyph? {
        for layer in source.layer.sublayers ?? [] {
            guard let contents = layer.contents, CFGetTypeID(contents as CFTypeRef) == CGImage.typeID,
                  let color = layer.layerTintColor else { continue }
            let tint = UIColor(cgColor: color)
            let icon = UIImage(cgImage: contents as! CGImage).withTintColor(tint, renderingMode: .alwaysOriginal)
            return Glyph(icon: icon, tint: tint, fraction: fraction)
        }
        return nil
    }

    // Match the studio Join's separate outline and lighting envelopes.
    // Mix premultiplied samples once during rehearsal, in one coordinate
    // system. No independent opacity animations or UI snapshots.
    private static func join(_ image: UIImage, glyph: Glyph, frame: Track.Frame, track: Track) -> UIImage {
        let flat = CGFloat(frame.flat ?? 0)
        let tone = CGFloat(frame.tone ?? 0)
        if tone == 0 && flat == 0 { return image }
        let side = CGFloat(max(96, image.cgImage?.width ?? 0))
        let rect = CGRect(x: 0, y: 0, width: side, height: side)
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        format.opaque = false
        return UIGraphicsImageRenderer(size: rect.size, format: format).image { renderer in
            image.draw(in: rect, blendMode: .copy, alpha: 1 - flat)
            if tone > 0 {
                renderer.cgContext.setBlendMode(.sourceAtop)
                renderer.cgContext.setFillColor(glyph.tint.withAlphaComponent(tone).cgColor)
                renderer.cgContext.fill(rect)
            }
            if flat > 0 {
                let width = side * CGFloat(track.starFill) / glyph.fraction
                let x = side * CGFloat(track.starCenter[0]) - width * 0.5
                let y = side * CGFloat(track.starCenter[1]) - width * 0.5
                glyph.icon.draw(in: CGRect(x: x, y: y, width: width, height: width), blendMode: .plusLighter, alpha: flat)
            }
        }
    }

    /// The badge drawn by an EmojiStatusComponent inside `root` (the Premium star of a chat list row or of the chat
    /// title): the visible one with a size, nearest the root's top-right as a tie-break.
    static func badge(in root: UIView) -> UIView? {
        var found: [UIView] = []
        func walk(_ view: UIView) {
            if NSStringFromClass(type(of: view)).contains("EmojiStatusComponent"), view.bounds.width > 4.0, view.bounds.height > 4.0, !view.isHidden, view.window != nil {
                found.append(view)
                return
            }
            for subview in view.subviews {
                walk(subview)
            }
        }
        walk(root)
        return found.first
    }

    /// The chat title's content on screen in any window, the frontmost: during a push or a pop the navigation bar's
    /// platter transition hosts the title's content (name + badges) in a ChatTitleGlassPillContentWrapperView of its
    /// own, outside the ChatNavigationBarTitleView (measured 2026-11-14 with the push frozen); settled, it is inside the
    /// title view.
    static func chatTitleViewInWindows() -> UIView? {
        var found: UIView?
        var wrapper: UIView?
        func walk(_ view: UIView) {
            if view.isHidden {
                return
            }
            let name = NSStringFromClass(type(of: view))
            if name.contains("ChatTitleGlassPillContentWrapperView"), OfflineDemoStarFlight.badge(in: view) != nil {
                wrapper = view
            } else if name.contains("ChatNavigationBarTitleView"), OfflineDemoStarFlight.badge(in: view) != nil {
                found = view
            }
            for subview in view.subviews {
                walk(subview)
            }
        }
        for scene in UIApplication.shared.connectedScenes {
            if let windowScene = scene as? UIWindowScene {
                for window in windowScene.windows where !window.isHidden {
                    walk(window)
                }
            }
        }
        return wrapper ?? found
    }

    /// All EmojiStatusComponent views inside chat title views & transition wrappers in any window.
    static func allChatTitleBadgesInWindows() -> [UIView] {
        var found: [UIView] = []
        func walk(_ view: UIView) {
            if view.isHidden {
                return
            }
            let name = NSStringFromClass(type(of: view))
            if name.contains("ChatTitleGlassPillContentWrapperView") || name.contains("ChatNavigationBarTitleView") {
                if let b = OfflineDemoStarFlight.badge(in: view) {
                    found.append(b)
                }
            }
            for subview in view.subviews {
                walk(subview)
            }
        }
        for scene in UIApplication.shared.connectedScenes {
            if let windowScene = scene as? UIWindowScene {
                for window in windowScene.windows where !window.isHidden {
                    walk(window)
                }
            }
        }
        return found
    }
    static func describeBadges(in root: UIView?) -> String {
        guard let root else {
            return "no root"
        }
        var items: [String] = []
        func walk(_ view: UIView) {
            if NSStringFromClass(type(of: view)).contains("EmojiStatusComponent") {
                items.append("\(view.bounds.size) window \(view.window != nil) hidden \(view.isHidden) alpha \(view.alpha)")
            }
            for subview in view.subviews {
                walk(subview)
            }
        }
        walk(root)
        return items.isEmpty ? "no EmojiStatusComponent views (root window \(root.window != nil))" : items.joined(separator: "; ")
    }

    /// The star's height inside a badge view: the premium icon draws the star at ~0.8 of the view.
    static func starHeight(of view: UIView) -> CGFloat {
        return view.bounds.height * 0.8
    }

    static func start(kind: String, track: Track, folder: URL, source: UIView, target: @escaping () -> UIView?, delay: Double, log: @escaping (String) -> Void) -> Bool {
        guard let window = source.window else {
            log("starFlight: the source badge is not in a window")
            return false
        }
        let flight = kind == "pop" ? track.pop : track.push
        let key = folder.appendingPathComponent(kind)
        let cached = track.artWidth == nil ? nil : self.prepared[key]
        var images: [UIImage] = cached ?? []
        if cached == nil {
            for frame in flight.frames {
                guard let image = UIImage(contentsOfFile: folder.appendingPathComponent(frame.file).path) else {
                    log("starFlight: no frame \(frame.file) in \(folder.path)")
                    return false
                }
                if let width = track.artWidth {
                    // Bound decoded memory by each pose's projected size.
                    let side = ceil((CGFloat(frame.h) * window.bounds.width / CGFloat(width) + 22)
                                    * window.screen.scale / CGFloat(track.starFill))
                    let pose = image.preparingThumbnail(of: CGSize(width: side, height: side)) ?? image
                    images.append(pose.preparingForDisplay() ?? pose)
                } else {
                    images.append(image.preparingForDisplay() ?? image)
                }
            }
            if track.artWidth != nil {
                self.prepared[key] = images
                guard let glyph = self.glyph(source, fraction: (kind == "pop" ? 26.0 : 28.0) / 39.0) else {
                    log("starFlight: missing \(kind) native glyph")
                    return false
                }
                self.glyphs[kind] = glyph
                if kind == "push", let header = self.glyphs["pop"] {
                    for (name, route, start, end) in [("pop", track.pop, header, glyph), ("push", track.push, glyph, header)] {
                        let routeKey = folder.appendingPathComponent(name)
                        guard let raw = self.prepared[routeKey] else { return false }
                        self.prepared[routeKey] = zip(raw, route.frames).map { image, frame in
                            self.join(image, glyph: frame.n < 12 ? start : end, frame: frame, track: track)
                        }
                    }
                    images = self.prepared[key] ?? images
                    log("starFlight: joined native header and row")
                }
            }
        }
        // the source is a badge seen now: remembered for the flight back
        OfflineDemoStarFlight.knownFrames[kind == "pop" ? "header" : "row"] = source.convert(source.bounds, to: window)
        if track.artWidth != nil {
            self.restingBadges[kind == "pop" ? "header" : "row"] = source.convert(source.bounds, to: window)
            log("starFlight: \(kind) \(cached == nil ? "prepared" : "cached") \(images.count) poses")
        }
        let flightObject = OfflineDemoStarFlight(kind: kind, flight: flight, track: track, images: images, source: source, target: target, window: window, delay: delay, log: log)
        OfflineDemoStarFlight.running.append(flightObject)
        flightObject.arm(cached: cached != nil)
        return true
    }

    private init(kind: String, flight: Track.Flight, track: Track, images: [UIImage], source: UIView, target: @escaping () -> UIView?, window: UIWindow, delay: Double, log: @escaping (String) -> Void) {
        self.kind = kind
        self.artScale = track.artWidth.map { window.bounds.width / CGFloat($0) }
        self.flight = flight
        self.starFill = CGFloat(track.starFill)
        self.starCenter = CGPoint(x: track.starCenter.first ?? 0.5, y: track.starCenter.last ?? 0.5)
        self.images = images
        self.source = source
        self.target = target
        // the source's place is taken now, before the transition moves it (Display animates the presentation layers,
        // the model frames jump to the end at once)
        self.sourceFrame = source.convert(source.bounds, to: window)
        self.window = window
        self.delay = delay
        self.log = log
    }

    private func arm(cached: Bool) {
        self.armTime = CACurrentMediaTime()
        if cached, let anchor = Self.restingBadges[self.kind == "pop" ? "row" : "header"] {
            // Commit the entire flight BEFORE the tap. Opening a chat can
            // occupy the main thread for longer than the launch delay.
            self.begin(at: self.armTime + self.delay, target: anchor, scheduled: true)
        }
        let link = CADisplayLink(target: DisplayLinkTarget(self), selector: #selector(DisplayLinkTarget.tick))
        if #available(iOS 15.0, *) {
            link.preferredFrameRateRange = CAFrameRateRange(minimum: 60.0, maximum: 60.0, preferred: 60.0)
        }
        link.add(to: .main, forMode: .common)
        self.displayLink = link
    }

    private func begin(at time: Double, target: CGRect, scheduled: Bool) {
        self.startTime = time
        self.startAnimations(targetFrame: target, at: time)
        let start = scheduled ? "scheduled" : "frame 0"
        self.log("starFlight: \(start) at +\(Int(((time - self.armTime) * 1000.0).rounded())) ms, \(self.images.count) frames, source \(self.sourceFrame), target \(target)")
    }

    private final class DisplayLinkTarget {
        weak var flight: OfflineDemoStarFlight?
        init(_ flight: OfflineDemoStarFlight) {
            self.flight = flight
        }
        @objc func tick() {
            self.flight?.tick()
        }
    }

    private func tick() {
        let now = CACurrentMediaTime()
        if self.startTime == nil {
            // the flight starts on the first tick at or after the delay, once its end is known
            guard now - self.armTime >= self.delay - 0.004 else {
                return
            }
            guard let targetFrame = self.targetFrame(frame: 0) else {
                return
            }
            self.begin(at: now, target: targetFrame, scheduled: false)
        }
        guard let startTime = self.startTime else {
            return
        }
        if self.artScale != nil {
            // The navigation wrapper can already be visible during the lead.
            // Keep the destination hidden until the sprite is removed.
            if now - startTime >= Double(self.flight.frames.count) / 60.0 {
                self.finish()
                return
            }
            _ = self.targetFrame(frame: 0)
            for view in self.hiddenTargets where view.alpha != 0 {
                view.alpha = 0
            }
            return
        }
        let n = Int(((now - startTime) * 60.0).rounded())
        let count = self.flight.frames.count
        if n >= count {
            self.finish()
            return
        }
        let uOut = max(0.0, min(1.0, CGFloat(count - n) / 6.0))
        let fadeOut = uOut * uOut * (3.0 - 2.0 * uOut)
        let _ = self.targetFrame(frame: n)
        for v in self.hiddenTargets {
            v.alpha = 1.0 - fadeOut
        }
    }

    /// The target badge's frame in the window where it comes to rest; hides ALL matching target badge views so the
    /// glass transition wrapper and title view can never show a duplicate 2D star during flight.
    private func targetFrame(frame n: Int) -> CGRect? {
        let targetKey = self.kind == "pop" ? "row" : "header"
        var allViews: [UIView] = []
        if self.kind == "push" {
            allViews = OfflineDemoStarFlight.allChatTitleBadgesInWindows()
        }
        if let primary = self.target().flatMap({ $0.window != nil ? $0 : nil }) {
            if !allViews.contains(where: { $0 === primary }) {
                allViews.insert(primary, at: 0)
            }
        }
        if let targetView = allViews.first {
            for v in allViews where !self.hiddenTargets.contains(where: { $0 === v }) {
                self.hiddenTargets.append(v)
                v.alpha = 0.0
            }
            let frame = targetView.convert(targetView.bounds, to: self.window)
            OfflineDemoStarFlight.knownFrames[targetKey] = frame
            return self.fixedTarget ?? frame
        }
        if let fixed = self.fixedTarget {
            return fixed
        }
        if let known = OfflineDemoStarFlight.knownFrames[targetKey] {
            if !self.loggedMissingTarget {
                self.loggedMissingTarget = true
                self.log("starFlight: frame \(n): no \(targetKey) badge on screen yet, flying to its last frame \(known)")
            }
            return known
        }
        if !self.loggedMissingTarget {
            self.loggedMissingTarget = true
            self.log("starFlight: frame \(n): no \(targetKey) badge on screen and none known: waiting")
        }
        return nil
    }

    /// The whole flight as discrete keyframe animations of one layer (contents, position, bounds, opacity: one value per
    /// 60 fps frame), so the render server plays it through the main thread's stalls at the transition's start.
    private func startAnimations(targetFrame: CGRect, at now: Double) {
        self.fixedTarget = targetFrame
        let count = self.flight.frames.count
        let start = self.flight.start
        let end = self.flight.end
        let src = CGPoint(x: self.sourceFrame.midX, y: self.sourceFrame.midY)
        let dst = CGPoint(x: targetFrame.midX, y: targetFrame.midY)
        // The studio badges cover 26 and 28 pixels of their 39-pixel views.
        let sourceHeight = self.sourceFrame.height * (self.artScale == nil ? Self.badgeStarFraction : (self.kind == "pop" ? 26.0 : 28.0) / 39.0)
        let targetHeight = targetFrame.height * (self.artScale == nil ? Self.badgeStarFraction : (self.kind == "pop" ? 28.0 : 26.0) / 39.0)
        let kx = abs(end.x - start.x) > 1.0 ? (dst.x - src.x) / CGFloat(end.x - start.x) : 1.0
        let ky = abs(end.y - start.y) > 1.0 ? (dst.y - src.y) / CGFloat(end.y - start.y) : 1.0
        let sourceScale = self.sourceFrame.height * OfflineDemoStarFlight.badgeStarFraction / CGFloat(start.h)
        let targetScale = targetFrame.height * OfflineDemoStarFlight.badgeStarFraction / CGFloat(end.h)
        // V5.1: scale mid-flight 3D star cleanly down to REF jewel size (prevents 1.6-2x giant star bloat).
        let cappedMidScale = min(0.62, (sourceScale + targetScale) * 0.34)
        var positions: [NSValue] = []
        var bounds: [NSValue] = []
        var opacities: [NSNumber] = []
        var contents: [Any] = []
        var keyTimes: [NSNumber] = []
        var sourceOpacity: [NSNumber] = []
        var rawCenters: [CGPoint] = []
        var rawHeights: [CGFloat] = []
        for n in 0 ..< count {
            let frame = self.flight.frames[n]
            if let unit = self.artScale, let dx = frame.dx, let dy = frame.dy {
                let progress = CGFloat(frame.y)
                rawCenters.append(CGPoint(x: src.x + (dst.x - src.x) * CGFloat(frame.x) + CGFloat(dx) * unit,
                                          y: src.y + (dst.y - src.y) * progress + CGFloat(dy) * unit))
                let badge = sourceHeight * (1 - progress) + targetHeight * progress
                rawHeights.append(badge + CGFloat(frame.h) * unit)
                continue
            }
            let tNorm = Double(n) / Double(max(1, count - 1))
            let midWeight = CGFloat(sin(tNorm * .pi))
            let w = CGFloat(max(0.0, min(1.0, (frame.y - start.y) / (end.y - start.y))))
            var center = CGPoint(x: src.x + CGFloat(frame.x - start.x) * kx, y: src.y + CGFloat(frame.y - start.y) * ky)
            if abs(end.x - start.x) <= 1.0 {
                center.x = src.x + (dst.x - src.x) * w
            }
            let endpointScale = sourceScale + (targetScale - sourceScale) * w
            let scaleFactor = endpointScale * (1.0 - midWeight) + cappedMidScale * midWeight
            let height = CGFloat(frame.h) * scaleFactor
            rawCenters.append(center)
            rawHeights.append(height)
        }
        // Smooth C2 trajectory (preserve exact start/end badge centers & sizes so 2D->3D->2D handoff is silky graceful)
        for n in 0 ..< count {
            let center: CGPoint
            let height: CGFloat
            if self.artScale != nil {
                center = rawCenters[n]
                height = rawHeights[n]
            } else if n == 0 {
                center = src
                height = sourceHeight
            } else if n == count - 1 {
                center = dst
                height = targetHeight
            } else {
                let p0 = rawCenters[n - 1], p1 = rawCenters[n], p2 = rawCenters[n + 1]
                center = CGPoint(x: (p0.x + 2.0 * p1.x + p2.x) * 0.25, y: (p0.y + 2.0 * p1.y + p2.y) * 0.25)
                height = (rawHeights[n - 1] + 2.0 * rawHeights[n] + rawHeights[n + 1]) * 0.25
            }
            // Bring the velocity to zero at both ends, including the last
            // small changes of perspective in the tracked 3D rotation.
            let entry = n < count / 2
            let edge = min(1.0, CGFloat(min(n, count - 1 - n)) / 7.0)
            let mix = self.artScale == nil ? edge * edge * (3.0 - 2.0 * edge) : 1
            let anchor = entry ? src : dst
            let anchorSize = (entry ? self.sourceFrame.height : targetFrame.height) * OfflineDemoStarFlight.badgeStarFraction
            let adjusted = CGPoint(x: anchor.x + (center.x - anchor.x) * mix, y: anchor.y + (center.y - anchor.y) * mix)
            let side = (anchorSize + (height - anchorSize) * mix) / self.starFill
            let position = CGPoint(x: adjusted.x + (0.5 - self.starCenter.x) * side, y: adjusted.y + (0.5 - self.starCenter.y) * side)
            positions.append(NSValue(cgPoint: position))
            bounds.append(NSValue(cgRect: CGRect(x: 0.0, y: 0.0, width: side, height: side)))
            if self.artScale == nil {
                let uIn = min(1.0, Double(n + 1) / 4.0)
                let uOut = min(1.0, Double(count - n) / 6.0)
                let fadeIn = uIn * uIn * (3.0 - 2.0 * uIn)
                let fadeOut = uOut * uOut * (3.0 - 2.0 * uOut)
                opacities.append(NSNumber(value: min(fadeIn, fadeOut)))
                sourceOpacity.append(NSNumber(value: 1.0 - fadeIn))
            }
            contents.append(self.images[n].cgImage as Any)
            keyTimes.append(NSNumber(value: Double(n) / Double(max(1, count - 1))))
        }
        let layer = self.spriteLayer
        layer.contentsGravity = .resize
        layer.contentsScale = UIScreen.main.scale
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        layer.opacity = self.artScale == nil ? 0.0 : 1.0
        layer.position = positions.last?.cgPointValue ?? dst
        layer.bounds = bounds.last?.cgRectValue ?? .zero
        layer.contents = contents.last
        self.window.layer.addSublayer(layer)
        let duration = Double(self.artScale == nil ? count : count - 1) / 60.0
        let beginTime = layer.convertTime(now, from: nil)
        if self.artScale != nil {
            // One transaction replaces the resting icon with pose zero before
            // UIKit moves the glass title or the list. Backwards fill keeps it
            // at the measured anchor until the scheduled start.
            if self.kind == "pop" {
                self.hiddenSources = Self.allChatTitleBadgesInWindows()
            }
            if let source = self.source, !self.hiddenSources.contains(where: { $0 === source }) {
                self.hiddenSources.append(source)
            }
            for view in self.hiddenSources {
                view.isHidden = true
            }
            _ = self.targetFrame(frame: 0)
        } else if let source = self.source {
            source.alpha = 0.0
            let dissolve = CAKeyframeAnimation(keyPath: "opacity")
            dissolve.values = sourceOpacity
            dissolve.keyTimes = keyTimes
            dissolve.duration = duration
            dissolve.beginTime = source.layer.convertTime(now, from: nil)
            dissolve.fillMode = .both
            dissolve.isRemovedOnCompletion = false
            source.layer.add(dissolve, forKey: "starFlight.outgoing")
        }
        for (key, values) in [("position", positions as [Any]), ("bounds", bounds as [Any]), ("opacity", opacities as [Any]), ("contents", contents)] {
            if values.isEmpty { continue }
            let animation = CAKeyframeAnimation(keyPath: key)
            animation.values = values
            animation.keyTimes = keyTimes
            if self.artScale != nil && key == "contents" && count > 1 {
                // Select the pose nearest the continuously sampled bounds.
                // A discrete track has one more boundary than values.
                var boundaries: [NSNumber] = [0]
                for i in 1 ..< count {
                    boundaries.append(NSNumber(value: (Double(i) - 0.5) / Double(count - 1)))
                }
                boundaries.append(1)
                animation.keyTimes = boundaries
            }
            animation.calculationMode = key == "contents" ? .discrete : .linear
            animation.duration = duration
            animation.beginTime = beginTime
            animation.fillMode = .both
            animation.isRemovedOnCompletion = false
            layer.add(animation, forKey: "starFlight." + key)
        }
        CATransaction.commit()
    }

    private func finish() {
        self.displayLink?.invalidate()
        self.displayLink = nil
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        self.spriteLayer.removeAllAnimations()
        self.spriteLayer.removeFromSuperlayer()
        if self.artScale != nil {
            for view in self.hiddenSources {
                view.isHidden = false
            }
            self.hiddenSources.removeAll()
        } else {
            self.source?.layer.removeAnimation(forKey: "starFlight.outgoing")
            self.source?.alpha = 1.0
        }
        for target in self.hiddenTargets {
            target.alpha = 1.0
            if self.artScale != nil { continue }
            let settle = CAKeyframeAnimation(keyPath: "transform.scale")
            settle.values = [1.0, 1.035, 1.0]
            settle.keyTimes = [0.0, 0.38, 1.0]
            settle.duration = 0.20
            settle.timingFunctions = [CAMediaTimingFunction(name: .easeOut), CAMediaTimingFunction(name: .easeInEaseOut)]
            target.layer.add(settle, forKey: "starFlight.settle")
        }
        self.hiddenTargets.removeAll()
        CATransaction.commit()
        self.log("starFlight: done (\(self.flight.frames.count) frames)")
        OfflineDemoStarFlight.running.removeAll(where: { $0 === self })
    }
}
