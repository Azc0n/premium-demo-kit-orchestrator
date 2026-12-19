import Foundation
import UIKit
import SwiftSignalKit
import TelegramCore
import RichTextAttachmentScreen
import RichTextEditorMediaView

/// rich_formatting, stage 2 (DECISIONS 55, iOS): what the first take lacked, all on Core Animation (the render server),
/// so the editor's main-thread stalls at each insertion (40-66 ms in the stage-1 autopilot.log) freeze none of it:
///
/// - `richEditorAnimate {italicBlock, photoImage, photoDuration, fade}` (once per pass, before the Heading step): the
///   lead paragraph turns italic in the frame the Heading step restyles the title (the product's own Format ▸ Italic
///   over that paragraph: `RichTextAttachmentScreen.demoItalicBlockOnHeading`); the attach tap's photo flies out of the
///   paperclip into its block and the table tap's table fades in (`RichTextAttachmentScreen.demoWrapInsert`).
/// - `richEditorReveal {blocks | from [to], atEnd, stagger, fade}`: `richEditorInsert` whose blocks fade in (a cover in
///   the screen's background colour over everything below the document's old end, faded out).
/// - `richEditorScroll {from, until, curve, endOffset, finalAt, margin, renderServer}`: one eased scroll of the document
///   from the photo to Send (the old clip's profile: a cubic-bezier fit of its per-frame shifts), played by the render
///   server; the document's final end is measured by the warm-up's scroll and reused by the take.
enum OfflineDemoRichFormattingReveal {
    static let scrollKey = "offlineDemoRichScroll"
    /// The photo's picture for the flight, decoded once off the main thread (`richEditorAnimate photoImage`).
    static var flightImage: CGImage?
    private static var flightImagePath: String?
    static var flightDuration: Double = 0.6
    static var fadeDuration: Double = 0.3
    /// The document's end offset as the last scroll saw it after `finalAt` (the warm-up's; the take scrolls to it).
    static var measuredScrollEnd: CGFloat?
    fileprivate static weak var finishedScroll: UIScrollView?
    private static var finishedOffset: CGFloat = 0
    static var atDocumentEnd: Bool {
        guard let scroll = self.finishedScroll, scroll.window != nil else { return false }
        return abs(scroll.contentOffset.y - self.finishedOffset) < 1.0
    }
    /// The flight's layer space while it is up (the scroll animation is copied onto it).
    static weak var mirror: OfflineDemoRichContentMirror?
    fileprivate static var scrollPlan: OfflineDemoRichScrollPlan?
    fileprivate static var scrollLink: CADisplayLink?

    /// The article editor's views: the editor (`RichTextEditorView`), its document scroll view and the canvas in it.
    static func editorViews() -> (editor: UIView, scroll: UIScrollView, canvas: UIView)? {
        guard let screen = RichTextAttachmentScreen.demoCurrent, let editor = screen.demoView("document") else {
            return nil
        }
        guard let scroll = editor.subviews.compactMap({ $0 as? UIScrollView }).first else {
            return nil
        }
        let named = scroll.subviews.first(where: { String(describing: type(of: $0)).hasSuffix("DocumentCanvasView") })
        guard let canvas = named ?? scroll.subviews.max(by: { $0.bounds.height < $1.bounds.height }) else {
            return nil
        }
        return (editor, scroll, canvas)
    }

    /// The bottom of the document's last realized block (canvas coordinates): every block draws in a
    /// `BlockBackingView` (or its table / button-row subclass), a direct subview of the canvas framed at the block.
    static func contentBottom(_ canvas: UIView) -> CGFloat? {
        var bottom: CGFloat?
        for view in canvas.subviews where !view.isHidden && String(describing: type(of: view)).hasSuffix("BackingView") {
            bottom = max(bottom ?? view.frame.maxY, view.frame.maxY)
        }
        return bottom
    }

    /// The scroll offset that shows the document's end above the bottom inset (as `scroll params.toEnd`).
    static func liveEnd(_ scrollView: UIScrollView, margin: CGFloat) -> CGFloat {
        return scrollView.contentSize.height + scrollView.adjustedContentInset.bottom - scrollView.bounds.height - margin
    }

    /// Block indices from params: `blocks` [n, …] or `from` n (to the page's end; `to` m inclusive).
    static func blockIndices(_ params: [String: OfflineDemoScript.JSONValue], count: Int) -> [Int] {
        if let list = params["blocks"]?.arrayValue {
            return list.compactMap { $0.doubleValue.map { Int($0) } }.filter { $0 >= 0 && $0 < count }
        }
        if let from = params["from"]?.doubleValue {
            let first = max(0, Int(from))
            let last = min(count - 1, params["to"]?.doubleValue.map { Int($0) } ?? (count - 1))
            guard first <= last else {
                return []
            }
            return Array(first ... last)
        }
        return []
    }

    /// The cubic-bezier timing curve `curve` = [x1, y1, x2, y2] at the time fraction `u` (CAMediaTimingFunction's).
    static func progress(_ u: Double, _ curve: [Double]) -> Double {
        let x = max(0.0, min(1.0, u))
        guard curve.count == 4 else {
            return x
        }
        func coordinate(_ t: Double, _ a: Double, _ b: Double) -> Double {
            let mt = 1.0 - t
            return 3.0 * mt * mt * t * a + 3.0 * mt * t * t * b + t * t * t
        }
        var low = 0.0
        var high = 1.0
        var t = x
        for _ in 0 ..< 48 {
            let value = coordinate(t, curve[0], curve[2])
            if abs(value - x) < 1e-7 {
                break
            }
            if value < x {
                low = t
            } else {
                high = t
            }
            t = (low + high) * 0.5
        }
        return coordinate(t, curve[1], curve[3])
    }

    /// Fades a layer out (its model opacity becomes 0); call inside a CATransaction that disables actions.
    static func fadeOut(_ layer: CALayer, duration: Double) {
        let animation = CABasicAnimation(keyPath: "opacity")
        animation.fromValue = NSNumber(value: 1.0)
        animation.toValue = NSNumber(value: 0.0)
        animation.duration = duration
        animation.timingFunction = CAMediaTimingFunction(controlPoints: 0.25, 0.1, 0.25, 1.0)
        layer.opacity = 0.0
        layer.add(animation, forKey: "offlineDemoRichFade")
    }

    /// A cover in the screen's background colour over everything below `top` (content coordinates of the document's
    /// scroll view, above the canvas, under the toolbar); faded out over `fade` s and removed, or kept (nil).
    @discardableResult
    static func addCover(in scrollView: UIScrollView, top: CGFloat, color: UIColor, fade: Double?) -> UIView {
        let cover = UIView(frame: CGRect(x: 0.0, y: top, width: scrollView.bounds.width, height: 4000.0))
        cover.backgroundColor = color
        cover.isUserInteractionEnabled = false
        scrollView.addSubview(cover)
        if let fade {
            CATransaction.begin()
            CATransaction.setDisableActions(true)
            CATransaction.setCompletionBlock { [weak cover] in
                cover?.removeFromSuperview()
            }
            fadeOut(cover.layer, duration: fade)
            CATransaction.commit()
        }
        return cover
    }

    /// The flight's picture: the clip's JPEG (relative to the script's directory) decoded once off the main thread.
    static func loadFlightImage(_ relativePath: String, log: @escaping (String) -> Void) {
        guard let base = OfflineDemoScript.scriptDirectory else {
            log("richEditorAnimate: no script directory for \(relativePath)")
            return
        }
        let path = base.appendingPathComponent(relativePath).standardizedFileURL.path
        if self.flightImagePath == path {
            return
        }
        self.flightImagePath = path
        self.flightImage = nil
        DispatchQueue.global(qos: .userInitiated).async {
            guard let image = UIImage(contentsOfFile: path), image.size.width > 0.0, image.size.height > 0.0 else {
                DispatchQueue.main.async {
                    log("richEditorAnimate: cannot read \(path)")
                }
                return
            }
            let format = UIGraphicsImageRendererFormat()
            format.scale = 1.0
            format.opaque = true
            let renderer = UIGraphicsImageRenderer(size: image.size, format: format)
            let decoded = renderer.image { _ in
                image.draw(in: CGRect(origin: CGPoint(), size: image.size))
            }.cgImage
            DispatchQueue.main.async {
                guard let decoded else {
                    log("richEditorAnimate: cannot decode \(path)")
                    return
                }
                if OfflineDemoRichFormattingReveal.flightImagePath == path {
                    OfflineDemoRichFormattingReveal.flightImage = decoded
                }
                log("richEditorAnimate: photo \(decoded.width)×\(decoded.height) decoded")
            }
        }
    }

    fileprivate static func stopScroll() {
        self.scrollLink?.invalidate()
        self.scrollLink = nil
        self.scrollPlan = nil
    }

    /// The scroll's model offset each display frame (the render server draws the animation; the model follows it for
    /// the editor's block realization and every reader of `contentOffset`), the final end measured after `finalAt`.
    fileprivate static func scrollTick(_ link: CADisplayLink) {
        guard let plan = self.scrollPlan, let runner = plan.runner, let scrollView = plan.scrollView, scrollView.window != nil else {
            self.stopScroll()
            return
        }
        let passStart = CACurrentMediaTime() - runner.now
        let clip = link.targetTimestamp - passStart
        // measured from `finalAt` (the last insertion) until 0.1 s before the scroll's end: the Send beat (a frame or two
        // before `until`) starts the editor's dismissal, whose layout must not become the end the take scrolls to
        if clip >= plan.finalAt && clip <= plan.from + plan.duration - 0.1 {
            self.measuredScrollEnd = self.liveEnd(scrollView, margin: plan.margin)
        }
        let u = (clip - plan.from) / plan.duration
        if u >= 1.0 {
            scrollView.setContentOffset(CGPoint(x: scrollView.contentOffset.x, y: plan.endOffset), animated: false)
            scrollView.layer.removeAnimation(forKey: self.scrollKey)
            self.mirror?.layer.removeAnimation(forKey: self.scrollKey)
            self.finishedScroll = scrollView
            self.finishedOffset = plan.endOffset
            runner.log("richEditorScroll: done at \(String(format: "%.3f", clip)), offset \(Int(plan.endOffset.rounded())), document end \(Int(self.liveEnd(scrollView, margin: plan.margin).rounded()))")
            self.stopScroll()
            return
        }
        let y = plan.startOffset + (plan.endOffset - plan.startOffset) * CGFloat(self.progress(u, plan.curve))
        scrollView.setContentOffset(CGPoint(x: scrollView.contentOffset.x, y: y), animated: false)
    }

    /// The photo has landed: its block shows under the picture, which fades out with the cover (now over the caption
    /// line only), and the flight's views go.
    fileprivate static func land(mediaView: UIView, flyLayer: CALayer, cover: UIView, captionTop: CGFloat, mirror: OfflineDemoRichContentMirror, fade: Double) {
        mediaView.alpha = 1.0
        cover.frame = CGRect(x: cover.frame.minX, y: captionTop, width: cover.frame.width, height: cover.frame.height)
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        CATransaction.setCompletionBlock {
            flyLayer.removeFromSuperlayer()
            mirror.stop()
            mirror.removeFromSuperview()
            cover.removeFromSuperview()
        }
        self.fadeOut(flyLayer, duration: fade)
        self.fadeOut(cover.layer, duration: fade)
        CATransaction.commit()
    }
}

/// A layer space above the editor screen's toolbar that moves with the document: its bounds follow the document scroll
/// view's content offset (KVO on the model; the render-server scroll animation, when there is one, copied onto it).
final class OfflineDemoRichContentMirror: UIView {
    private var observation: NSKeyValueObservation?

    init(scrollView: UIScrollView, host: UIView) {
        let frame = host.convert(scrollView.bounds, from: scrollView)
        super.init(frame: frame)
        self.isUserInteractionEnabled = false
        self.backgroundColor = nil
        self.bounds = CGRect(origin: scrollView.contentOffset, size: frame.size)
        if let animation = scrollView.layer.animation(forKey: OfflineDemoRichFormattingReveal.scrollKey) {
            self.layer.add(animation, forKey: OfflineDemoRichFormattingReveal.scrollKey)
        }
        self.observation = scrollView.observe(\.contentOffset, options: [.new]) { [weak self] scrollView, _ in
            self?.bounds.origin = scrollView.contentOffset
        }
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    func stop() {
        self.observation?.invalidate()
        self.observation = nil
    }
}

private final class OfflineDemoRichScrollPlan {
    weak var runner: OfflineDemoScriptRunner?
    weak var scrollView: UIScrollView?
    let from: Double
    let duration: Double
    let curve: [Double]
    let startOffset: CGFloat
    let endOffset: CGFloat
    let finalAt: Double
    let margin: CGFloat

    init(runner: OfflineDemoScriptRunner, scrollView: UIScrollView, from: Double, duration: Double, curve: [Double], startOffset: CGFloat, endOffset: CGFloat, finalAt: Double, margin: CGFloat) {
        self.runner = runner
        self.scrollView = scrollView
        self.from = from
        self.duration = duration
        self.curve = curve
        self.startOffset = startOffset
        self.endOffset = endOffset
        self.finalAt = finalAt
        self.margin = margin
    }
}

private final class OfflineDemoRichScrollTicker: NSObject {
    @objc func tick(_ link: CADisplayLink) {
        OfflineDemoRichFormattingReveal.scrollTick(link)
    }
}

extension OfflineDemoScriptRunner {
    /// `richEditorAnimate`: arms the Heading step's italic paragraph (`italicBlock`, consumed by the step), loads the
    /// photo flight's picture (`photoImage`, relative to the script; `photoDuration` s) and sets the fade of the table
    /// and of `richEditorReveal`'s blocks (`fade` s); installs the editor's insertion wrapper for the photo and the table.
    func richEditorAnimate(_ params: [String: OfflineDemoScript.JSONValue]) {
        if let block = params["italicBlock"]?.doubleValue {
            RichTextAttachmentScreen.demoItalicBlockOnHeading = Int(block)
        }
        if let duration = params["photoDuration"]?.doubleValue, duration > 0.0 {
            OfflineDemoRichFormattingReveal.flightDuration = duration
        }
        if let fade = params["fade"]?.doubleValue, fade > 0.0 {
            OfflineDemoRichFormattingReveal.fadeDuration = fade
        }
        if let path = params["photoImage"]?.stringValue {
            OfflineDemoRichFormattingReveal.loadFlightImage(path, log: { [weak self] text in
                self?.log(text)
            })
        }
        RichTextAttachmentScreen.demoWrapHeading = nil
        if let duration = params["headingDuration"]?.doubleValue, duration >= 1.0 / 60.0,
           let leadIndex = RichTextAttachmentScreen.demoItalicBlockOnHeading, leadIndex > 0 {
            let curve = params["headingCurve"]?.arrayValue?.compactMap { $0.doubleValue } ?? [0.30, 0, 0.24, 1]
            let blend = params["headingBlend"]?.doubleValue ?? 0.05
            RichTextAttachmentScreen.demoWrapHeading = { [weak self] measure, apply in
                guard let self else { apply(); return }
                self.richHeading(duration: duration, curve: curve, blend: blend, leadIndex: leadIndex,
                                 measure: measure, apply: apply)
            }
        }
        RichTextAttachmentScreen.demoWrapInsert = { [weak self] kind, insert in
            guard let self else {
                insert()
                return
            }
            switch kind {
            case "photo":
                self.richPhotoFlight(insert)
            case "table":
                self.richTablePop(insert, reveal: params["tableDuration"]?.doubleValue)
            default:
                insert()
            }
        }
        self.log("command richEditorAnimate italic \(RichTextAttachmentScreen.demoItalicBlockOnHeading.map { "\($0)" } ?? "-") photo \(params["photoImage"]?.stringValue ?? "-") \(OfflineDemoRichFormattingReveal.flightDuration) s fade \(OfflineDemoRichFormattingReveal.fadeDuration) s")
    }

    /// Match each run that stays on the same pair of lines across the edit.
    /// Both sets of glyphs come from the editor's own paragraph renderer.
    /// The new line drops clear before it travels back to the leading edge.
    private func richHeading(duration: Double, curve: [Double], blend: Double, leadIndex: Int,
                             measure: () -> [CGRect], apply: () -> Void) {
        guard let views = OfflineDemoRichFormattingReveal.editorViews() else { apply(); return }
        let canvas = views.canvas
        func paragraphs() -> [UIView] {
            canvas.layoutIfNeeded()
            return canvas.subviews.filter {
                !$0.isHidden && !$0.bounds.isEmpty && String(describing: type(of: $0)) == "BlockBackingView"
            }.sorted { $0.frame.minY < $1.frame.minY }
        }
        func glyphs(_ view: UIView) -> CGImage? {
            let format = UIGraphicsImageRendererFormat()
            format.scale = view.contentScaleFactor
            return UIGraphicsImageRenderer(bounds: view.bounds, format: format).image { _ in
                view.draw(view.bounds)
            }.cgImage
        }
        func words() -> [CGRect] {
            measure().map { canvas.convert($0, from: views.editor) }
        }
        let initial = paragraphs()
        guard initial.indices.contains(leadIndex), let oldTitle = glyphs(initial[0]), let oldLead = glyphs(initial[leadIndex]) else {
            apply()
            return
        }
        let start = words()
        let oldFrame = initial[0].frame
        let leadFrame = initial[leadIndex].frame
        apply()
        let updated = paragraphs()
        let end = words()
        guard updated.indices.contains(leadIndex), start.count == end.count, !end.isEmpty,
              let newTitle = glyphs(updated[0]) else { return }
        let title = updated[0].layer
        let lead = updated[leadIndex].layer
        var lines: [(from: CGRect, to: CGRect)] = []
        for (a, b) in zip(start, end) where !a.isEmpty && !b.isEmpty {
            if let last = lines.last, abs(last.from.midY - a.midY) < 2, abs(last.to.midY - b.midY) < 2 {
                lines[lines.count - 1] = (last.from.union(a), last.to.union(b))
            } else {
                lines.append((a, b))
            }
        }
        guard !lines.isEmpty else { return }
        let frames = Int((duration * 60).rounded())
        let times = (0 ... frames).map { Double($0) / Double(frames) }
        func ease(_ t: Double, _ a: Double, _ b: Double, path: [Double]? = nil) -> CGFloat {
            CGFloat(OfflineDemoRichFormattingReveal.progress((t - a) / (b - a), path ?? curve))
        }
        func animate(_ layer: CALayer, _ key: String, _ values: [Any]) {
            let track = CAKeyframeAnimation(keyPath: key)
            track.values = values
            track.duration = duration
            layer.add(track, forKey: "demo.heading." + key)
        }
        let group = CALayer()
        group.frame = canvas.bounds
        func piece(_ image: CGImage, _ frame: CGRect, _ rect: CGRect) -> CALayer {
            let layer = CALayer()
            layer.contents = image
            layer.contentsRect = CGRect(x: (rect.minX - frame.minX) / frame.width,
                                        y: (rect.minY - frame.minY) / frame.height,
                                        width: rect.width / frame.width, height: rect.height / frame.height)
            layer.minificationFilter = .trilinear
            layer.frame = rect
            layer.opacity = 0
            group.addSublayer(layer)
            return layer
        }
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        canvas.layer.addSublayer(group)
        // Install cleanup before adding tracks. A completion registered
        // after add(_:forKey:) can run on the first frame of the reflow.
        CATransaction.setCompletionBlock { group.removeFromSuperlayer() }
        // Presentation only. The real title and caret are already in their
        // final layout, and become visible as the tracks expire together.
        animate(title, "opacity", [0, 0])
        for child in canvas.subviews where String(describing: type(of: child)) == "CaretView" {
            animate(child.layer, "opacity", times.map { ease($0, 0.80, 1.0) })
        }
        // Change faces early, independently of the longer reflow. Use
        // complementary smoothstep weights to avoid a dip in contrast.
        func changeFace(_ before: CALayer, _ after: CALayer, at start: Double, length: Double) {
            let weights = times.map { t -> Double in
                let u = min(1.0, max(0.0, (t - start) * duration / length))
                return u * u * (3.0 - 2.0 * u)
            }
            animate(before, "opacity", weights.map { 1.0 - $0 })
            animate(after, "opacity", weights)
        }
        for line in lines {
            let a = line.from.insetBy(dx: -1, dy: 0)
            let b = line.to.insetBy(dx: -1, dy: 0)
            let wrapping = b.midY - a.midY > a.height * 0.65
            let before = piece(oldTitle, oldFrame, a)
            let after = piece(newTitle, title.frame, b)
            // The first line grows while the next line drops clear.
            // Share the horizontal track with size to pin the leading edge.
            let horizontal = times.map { ease($0, wrapping ? 0.18 : 0.07, wrapping ? 1 : 0.86) }
            let positions = zip(times, horizontal).map { t, x -> NSValue in
                let y = wrapping ? ease(t, 0, 0.46, path: [0.26, 0, 0.24, 1]) : ease(t, 0, 0.76)
                return NSValue(cgPoint: CGPoint(x: a.midX + (b.midX - a.midX) * x,
                                                y: a.midY + (b.midY - a.midY) * y))
            }
            let sizes = horizontal.map { u -> NSValue in
                return NSValue(cgSize: CGSize(width: a.width + (b.width - a.width) * u,
                                             height: a.height + (b.height - a.height) * u))
            }
            for layer in [before, after] {
                animate(layer, "position", positions)
                animate(layer, "bounds.size", sizes)
            }
            changeFace(before, after, at: wrapping ? 0.215 : 0.14, length: blend)
        }
        let body = piece(oldLead, leadFrame, leadFrame)
        let shift = lead.frame.minY - leadFrame.minY
        let travel = times.map { shift * ease($0, 0, 0.94) }
        animate(body, "position.y", travel.map { leadFrame.midY + $0 })
        animate(lead, "position.y", travel.map { lead.position.y - shift + $0 })
        changeFace(body, lead, at: 0.215, length: blend + 2.0 / 60.0)
        CATransaction.commit()
        self.log("richEditor heading: \(frames) frames, \(lines.count) runs at \(String(format: "%.3f", self.now))")
    }

    /// One insertion whose new blocks fade in: the cover goes over everything below the document's old end in the same
    /// run-loop turn as the insertion (no frame shows them uncovered), then fades out. No caret reveal (the script
    /// scrolls).
    func richRevealInsertion(fade: Double, label: String, _ insert: () -> Void) {
        RichTextAttachmentScreen.demoSuppressCaretReveal = true
        guard let views = OfflineDemoRichFormattingReveal.editorViews(), let bottom = OfflineDemoRichFormattingReveal.contentBottom(views.canvas) else {
            insert()
            self.log("richEditor reveal \(label): no editor views, inserted without the fade")
            return
        }
        let top = views.canvas.convert(CGPoint(x: 0.0, y: bottom), to: views.scroll).y
        insert()
        let color = views.editor.superview?.backgroundColor ?? .white
        OfflineDemoRichFormattingReveal.addCover(in: views.scroll, top: top, color: color, fade: fade)
        self.log("richEditor reveal \(label): cover from \(Int(top.rounded())) fading \(fade) s")
    }

    // Reveal the real, localized cells. Keep the table in its document so
    // its crop and the text above it share the same render-server scroll.
    private func revealLiveTable(_ table: UIView, origin: CGPoint, duration: Double) {
        let layer = table.layer
        let bounds = layer.bounds
        let mask = CALayer()
        mask.backgroundColor = UIColor.black.cgColor
        mask.frame = bounds
        let steps = max(2, Int((duration * 60.0).rounded()))
        var sizes: [NSValue] = []
        var positions: [NSValue] = []
        var radii: [NSNumber] = []
        var scales: [NSNumber] = []
        let plan = OfflineDemoRichFormattingReveal.scrollPlan
        let start = self.now
        func offset(_ time: Double) -> CGFloat {
            guard let plan else { return 0 }
            let u = (time - plan.from) / plan.duration
            let p = OfflineDemoRichFormattingReveal.progress(u, plan.curve)
            return plan.startOffset + (plan.endOffset - plan.startOffset) * CGFloat(p)
        }
        let base = offset(start)
        for i in 0 ... steps {
            let t = Double(i) / Double(steps)
            let width = 1.0 - pow(1.0 - t, 2.7) * (1.0 + 1.52 * t)
            let height = 1.0 - pow(1.0 - t, 3.15) * (1.0 + 1.31 * t)
            let fade = min(1.0, max(0.0, (t - 0.30) / 0.70))
            let lens = 1.0 - fade * fade * (3.0 - 2.0 * fade)
            let scale = 1.0 + 0.18 * lens
            let w = (17.0 + (bounds.width - 17.0) * CGFloat(width)) / CGFloat(scale)
            let h = (17.0 + (bounds.height - 17.0) * CGFloat(height)) / CGFloat(scale)
            sizes.append(NSValue(cgSize: CGSize(width: w, height: h)))
            radii.append(NSNumber(value: min(Double(min(w, h)) / 2.0, 55.0 * lens)))
            scales.append(NSNumber(value: scale))
            let growth = CGFloat(1.0 - pow(1.0 - t, 3.8))
            let lift = min(106.0, bounds.height * 0.55)
            let y = origin.y + offset(start + t * duration) - base - lift * growth
            let point = CGPoint(x: origin.x + (layer.position.x - origin.x) * growth,
                                y: y + (layer.position.y - y) * CGFloat(pow(t, 3.2)))
            positions.append(NSValue(cgPoint: point))
        }
        func animate(_ target: CALayer, _ key: String, _ values: [Any]) {
            let track = CAKeyframeAnimation(keyPath: key)
            track.values = values
            track.duration = duration
            target.add(track, forKey: "demo.table." + key)
        }
        // The editor paints cell text on a transparent table. Give the
        // expanding mask its own paper until it reaches its block, otherwise
        // two paragraphs show through the cells while the table is moving.
        let depth = layer.zPosition
        let paper = CALayer()
        paper.backgroundColor = UIColor.systemBackground.resolvedColor(with: table.traitCollection).cgColor
        paper.shadowColor = UIColor.black.cgColor
        paper.shadowRadius = 9
        paper.shadowOffset = CGSize(width: 0, height: 2)
        paper.bounds = CGRect(origin: .zero, size: bounds.size)
        paper.position = layer.position
        paper.zPosition = depth + 1
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        layer.zPosition = depth + 2
        layer.superlayer?.insertSublayer(paper, below: layer)
        layer.mask = mask
        CATransaction.setCompletionBlock { [weak layer, weak mask] in
            CATransaction.begin()
            CATransaction.setDisableActions(true)
            paper.removeFromSuperlayer()
            if let layer, let mask, layer.mask === mask {
                layer.mask = nil
                layer.zPosition = depth
            }
            CATransaction.commit()
        }
        for surface in [paper, mask] {
            animate(surface, "bounds.size", sizes)
            animate(surface, "cornerRadius", radii)
        }
        for surface in [paper, layer] {
            animate(surface, "position", positions)
            animate(surface, "transform.scale", scales)
        }
        animate(paper, "shadowOpacity", [0.0, 0.16, 0.16, 0.13, 0.0])
        CATransaction.commit()
        self.log("richEditor table reveal: \(steps) frames at \(String(format: "%.3f", start))")
    }

    /// Scripted reveal on the native table, with the original spring for older scripts.
    func richTablePop(_ insert: () -> Void, reveal: Double? = nil) {
        RichTextAttachmentScreen.demoSuppressCaretReveal = true
        guard let screen = RichTextAttachmentScreen.demoCurrent,
              let views = OfflineDemoRichFormattingReveal.editorViews(),
              let beforeBottom = OfflineDemoRichFormattingReveal.contentBottom(views.canvas) else {
            insert()
            return
        }
        let beforeSet = Set(views.canvas.subviews.map { ObjectIdentifier($0) })
        insert()
        views.canvas.layoutIfNeeded()
        let added = views.canvas.subviews.filter { !beforeSet.contains(ObjectIdentifier($0)) && !$0.isHidden }
        if let reveal, reveal > 0.0, let table = added.first(where: { String(describing: type(of: $0)).hasSuffix("TableBackingView") }),
           let button = screen.demoView("table"), table.layer.mask == nil, !table.bounds.isEmpty {
            let origin = button.convert(CGPoint(x: button.bounds.midX, y: button.bounds.midY), to: views.canvas)
            self.revealLiveTable(table, origin: origin, duration: reveal)
            return
        }
        guard !added.isEmpty else {
            self.richRevealInsertion(fade: 0.24, label: "table-fallback") {}
            return
        }
        let tableBtnCenter = screen.demoView("table").map { $0.convert(CGPoint(x: $0.bounds.midX, y: $0.bounds.midY), to: views.canvas) }
        let dur: Double = 0.38
        for sub in added {
            let endPos = sub.layer.position
            let startPos = tableBtnCenter ?? CGPoint(x: endPos.x, y: beforeBottom + 40.0)
            let dx = startPos.x - endPos.x
            let dy = min(140.0, max(-60.0, startPos.y - endPos.y))
            sub.alpha = 0.0
            sub.transform = CGAffineTransform(translationX: dx * 0.45, y: dy * 0.45).scaledBy(x: 0.35, y: 0.35)
            UIView.animate(withDuration: dur, delay: 0.0, usingSpringWithDamping: 0.78, initialSpringVelocity: 0.3, options: [.allowUserInteraction], animations: {
                sub.alpha = 1.0
                sub.transform = .identity
            })
        }
        self.log("richEditor table pop: animated \(added.count) views over \(dur) s")
    }

    /// `richEditorReveal`: the article's blocks (params.blocks or from/to) inserted at the caret (`atEnd`, default true:
    /// at the document's end), one by one `stagger` s apart, each fading in over `fade` s.
    func richEditorReveal(_ params: [String: OfflineDemoScript.JSONValue]) {
        guard RichTextAttachmentScreen.demoCurrent != nil else {
            self.log("command richEditorReveal: no editor")
            return
        }
        guard let page = self.richArticlePage() else {
            self.log("command richEditorReveal: no article in the chat")
            return
        }
        let indices = OfflineDemoRichFormattingReveal.blockIndices(params, count: page.blocks.count)
        let atEnd = params["atEnd"]?.boolValue ?? true
        let stagger = params["stagger"]?.doubleValue ?? 0.0
        let fade = params["fade"]?.doubleValue ?? OfflineDemoRichFormattingReveal.fadeDuration
        if stagger > 0.0 {
            for (step, index) in indices.enumerated() {
                Queue.mainQueue().after(Double(step) * stagger) { [weak self] in
                    guard let self, let screen = RichTextAttachmentScreen.demoCurrent, let content = self.richArticleContent([index]) else {
                        return
                    }
                    self.richRevealInsertion(fade: fade, label: "block \(index)") {
                        screen.demoInsert(content, atEnd: atEnd || step > 0)
                    }
                }
            }
        } else if let screen = RichTextAttachmentScreen.demoCurrent, let content = self.richArticleContent(indices) {
            self.richRevealInsertion(fade: fade, label: "blocks \(indices.first ?? 0)-\(indices.last ?? 0)") {
                screen.demoInsert(content, atEnd: atEnd)
            }
        }
        self.log("command richEditorReveal \(indices) atEnd \(atEnd) stagger \(stagger) fade \(fade)")
    }

    /// The attach tap's photo: inserted as before (`insert`), then its block is hidden and its picture flies out of the
    /// paperclip — a 32-pt circle above the button growing to ~170 pt, a rounded rectangle opening into the block (the
    /// old clip's f304-f341) — in a layer above the toolbar that moves with the document; at the landing the block
    /// shows under the picture, which fades out with the cover over the caption line.
    func richPhotoFlight(_ insert: () -> Void) {
        RichTextAttachmentScreen.demoSuppressCaretReveal = true
        guard let screen = RichTextAttachmentScreen.demoCurrent, let host = screen.view, let views = OfflineDemoRichFormattingReveal.editorViews() else {
            insert()
            self.log("richEditor photo: no editor views, inserted without the flight")
            return
        }
        let attachCenter: CGPoint? = screen.demoView("attach").map { $0.convert(CGPoint(x: $0.bounds.midX, y: $0.bounds.midY), to: nil) }
        let before = Set(OfflineDemoTargets.views(in: views.canvas, where: { $0 is MediaItemNodeView }).map { ObjectIdentifier($0) })
        insert()
        let added = OfflineDemoTargets.views(in: views.canvas, where: { $0 is MediaItemNodeView && !before.contains(ObjectIdentifier($0)) })
        guard let mediaView = added.max(by: { $0.frame.minY < $1.frame.minY }) else {
            self.log("richEditor photo: no new media view after the insert (no flight)")
            return
        }
        guard let image = OfflineDemoRichFormattingReveal.flightImage else {
            self.log("richEditor photo: the flight's picture is not decoded (no flight)")
            return
        }
        // content coordinates of the document's scroll view (the mirror shares them)
        let target = mediaView.convert(mediaView.bounds, to: views.scroll)
        let start: CGPoint
        if let attachCenter {
            start = views.scroll.convert(attachCenter, from: nil)
        } else {
            start = CGPoint(x: target.midX, y: target.maxY)
        }
        let duration = OfflineDemoRichFormattingReveal.flightDuration
        let fade = 0.15
        let color = views.editor.superview?.backgroundColor ?? .white

        mediaView.alpha = 0.0
        // the block's own drawing (the empty image area, "Add caption", the caret) stays covered until the landing
        let cover = OfflineDemoRichFormattingReveal.addCover(in: views.scroll, top: target.minY, color: color, fade: nil)
        let mirror = OfflineDemoRichContentMirror(scrollView: views.scroll, host: host)
        host.addSubview(mirror)
        OfflineDemoRichFormattingReveal.mirror = mirror

        // the shape at the old clip's key frames: a circle at the paperclip (f305), a ~170-pt circle above it (f315),
        // a rounded rectangle most of the block's size (f327), the block (f341)
        let d0: CGFloat = 32.0
        let d1: CGFloat = min(170.0, target.height * 0.64)
        let c0 = CGPoint(x: start.x, y: start.y - 4.0)
        let c1 = CGPoint(x: start.x + (target.midX - start.x) * 0.15, y: c0.y - (d1 - d0) * 0.5)
        let s2 = CGSize(width: target.width * 0.88, height: target.height * 0.86)
        let c2 = CGPoint(x: c1.x + (target.midX - c1.x) * 0.75, y: c1.y + (target.midY - c1.y) * 0.75)
        let c3 = CGPoint(x: target.midX, y: target.midY)
        // keyframe k is reached at clip-time fraction 0, 0.278, 0.611, 1 through the overall timing curve
        let keyTimes: [NSNumber] = [0.0, 0.32, 0.84, 1.0]
        let timing = CAMediaTimingFunction(controlPoints: 0.3, 0.0, 0.35, 1.0)
        func keyframes(_ keyPath: String, _ values: [Any]) -> CAKeyframeAnimation {
            let animation = CAKeyframeAnimation(keyPath: keyPath)
            animation.values = values
            animation.keyTimes = keyTimes
            animation.timingFunction = timing
            animation.duration = duration
            return animation
        }

        let flyLayer = CALayer()
        flyLayer.contents = image
        flyLayer.contentsGravity = .resizeAspectFill
        flyLayer.minificationFilter = .trilinear
        flyLayer.masksToBounds = true

        CATransaction.begin()
        CATransaction.setDisableActions(true)
        flyLayer.bounds = CGRect(origin: CGPoint(), size: target.size)
        flyLayer.position = c3
        flyLayer.cornerRadius = 0.0
        mirror.layer.addSublayer(flyLayer)
        CATransaction.setCompletionBlock { [weak self] in
            OfflineDemoRichFormattingReveal.land(mediaView: mediaView, flyLayer: flyLayer, cover: cover, captionTop: target.maxY, mirror: mirror, fade: fade)
            self?.log("richEditor photo landed")
        }
        flyLayer.add(keyframes("position", [c0, c1, c2, c3].map { NSValue(cgPoint: $0) }), forKey: "position")
        flyLayer.add(keyframes("bounds.size", [CGSize(width: d0, height: d0), CGSize(width: d1, height: d1), s2, target.size].map { NSValue(cgSize: $0) }), forKey: "size")
        flyLayer.add(keyframes("cornerRadius", [d0 * 0.5, d1 * 0.5, 36.0, 0.0].map { NSNumber(value: Double($0)) }), forKey: "cornerRadius")
        let appear = CABasicAnimation(keyPath: "opacity")
        appear.fromValue = NSNumber(value: 0.0)
        appear.toValue = NSNumber(value: 1.0)
        appear.duration = 0.07
        flyLayer.add(appear, forKey: "appear")
        CATransaction.commit()
        self.log("richEditor photo flight: from \(Int(start.x)),\(Int(start.y)) to \(Int(target.minX)),\(Int(target.minY)) \(Int(target.width))×\(Int(target.height)) (content pt), \(duration) s")
    }

    /// `richEditorScroll`: the document scrolls from its offset at `from` (clip s) to its end at `until` along the
    /// cubic-bezier `curve`, as a render-server animation of the scroll view's bounds (a main-thread stall does not
    /// freeze it) with the model offset following each frame. The end: the warm-up's measured end, else `endOffset`,
    /// else the end at the start; measured again every frame after `finalAt` (the last insertion). `renderServer: false`
    /// moves only the model, as the runner's `scroll`.
    func richEditorScroll(_ params: [String: OfflineDemoScript.JSONValue]) {
        guard let views = OfflineDemoRichFormattingReveal.editorViews() else {
            self.log("command richEditorScroll: no editor")
            return
        }
        let scrollView = views.scroll
        let now = self.now
        let from = params["from"]?.doubleValue ?? now
        let until = params["until"]?.doubleValue ?? (from + 7.0)
        let parsed = (params["curve"]?.arrayValue ?? []).compactMap { $0.doubleValue }
        let curve = parsed.count == 4 ? parsed : [0.221, 0.0, 0.374, 0.755]
        let margin = CGFloat(params["margin"]?.doubleValue ?? 0.0)
        let finalAt = params["finalAt"]?.doubleValue ?? until
        let renderServer = params["renderServer"]?.boolValue ?? true
        let startOffset = scrollView.contentOffset.y
        let live = OfflineDemoRichFormattingReveal.liveEnd(scrollView, margin: margin)
        let endOffset: CGFloat
        let source: String
        if let measured = OfflineDemoRichFormattingReveal.measuredScrollEnd {
            endOffset = measured
            source = "measured"
        } else if let value = params["endOffset"]?.doubleValue {
            endOffset = CGFloat(value)
            source = "endOffset"
        } else {
            endOffset = live
            source = "live"
        }
        let duration = max(1.0 / 60.0, until - from)
        OfflineDemoRichFormattingReveal.stopScroll()
        OfflineDemoRichFormattingReveal.finishedScroll = nil
        if renderServer {
            let animation = CABasicAnimation(keyPath: "bounds.origin.y")
            animation.fromValue = NSNumber(value: Double(startOffset))
            animation.toValue = NSNumber(value: Double(endOffset))
            animation.duration = duration
            animation.timingFunction = CAMediaTimingFunction(controlPoints: Float(curve[0]), Float(curve[1]), Float(curve[2]), Float(curve[3]))
            animation.fillMode = .forwards
            animation.isRemovedOnCompletion = false
            // on the clip's clock: begins at `from` even when the command runs a frame late
            animation.beginTime = scrollView.layer.convertTime(CACurrentMediaTime(), from: nil) + (from - now)
            scrollView.layer.add(animation, forKey: OfflineDemoRichFormattingReveal.scrollKey)
            if let mirror = OfflineDemoRichFormattingReveal.mirror {
                animation.beginTime = mirror.layer.convertTime(CACurrentMediaTime(), from: nil) + (from - now)
                mirror.layer.add(animation, forKey: OfflineDemoRichFormattingReveal.scrollKey)
            }
        }
        OfflineDemoRichFormattingReveal.scrollPlan = OfflineDemoRichScrollPlan(runner: self, scrollView: scrollView, from: from, duration: duration, curve: curve, startOffset: startOffset, endOffset: endOffset, finalAt: finalAt, margin: margin)
        let link = CADisplayLink(target: OfflineDemoRichScrollTicker(), selector: #selector(OfflineDemoRichScrollTicker.tick(_:)))
        if #available(iOS 15.0, *) {
            link.preferredFrameRateRange = CAFrameRateRange(minimum: 60.0, maximum: 60.0, preferred: 60.0)
        }
        link.add(to: .main, forMode: .common)
        OfflineDemoRichFormattingReveal.scrollLink = link
        self.log("command richEditorScroll \(from)-\(until): offset \(Int(startOffset.rounded())) -> \(Int(endOffset.rounded())) (\(source); document end now \(Int(live.rounded()))), curve \(curve), render server \(renderServer)")
    }
}
