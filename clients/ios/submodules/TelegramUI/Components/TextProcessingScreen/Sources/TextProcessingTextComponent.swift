import Foundation
import UIKit
import Display
import ComponentFlow
import TelegramCore
import TelegramPresentationData
import AccountContext
import TextFormat
import InteractiveTextComponent
import InstantPageUI

/// Renders the text of a `TextProcessingTextAreaComponent`.
///
/// Hosts two backends: `.plain`/`.empty`/`nil` render through `InteractiveTextComponent`;
/// `.rich` renders its `InstantPage` natively via `TextProcessingRichContentView`. Parents
/// therefore only talk to it through `ComposedRichMessage` and the semantic accessors on `View`
/// (`textLayoutInfo`, `textNodeForSelection`, `hitTestTextInteraction`).
final class TextProcessingTextComponent: Component {
    static let fontSize: CGFloat = 17.0

    struct TextLayoutInfo {
        private enum Backing {
            case interactiveText(InteractiveTextNodeLayout)
            case instantPage(InstantPageV2TextLineMetrics)
        }

        private let backing: Backing

        init(interactiveTextLayout: InteractiveTextNodeLayout) {
            self.backing = .interactiveText(interactiveTextLayout)
        }

        init(instantPageMetrics: InstantPageV2TextLineMetrics) {
            self.backing = .instantPage(instantPageMetrics)
        }

        var numberOfLines: Int {
            switch self.backing {
            case let .interactiveText(layout):
                return layout.numberOfLines
            case let .instantPage(metrics):
                return metrics.numberOfLines
            }
        }

        var trailingLineWidth: CGFloat {
            switch self.backing {
            case let .interactiveText(layout):
                return layout.trailingLineWidth
            case let .instantPage(metrics):
                return metrics.trailingLineWidth
            }
        }

        var trailingLineIsRTL: Bool {
            switch self.backing {
            case let .interactiveText(layout):
                return layout.trailingLineIsRTL
            case let .instantPage(metrics):
                return metrics.trailingLineIsRTL
            }
        }

        var trailingLineIsBlock: Bool {
            switch self.backing {
            case let .interactiveText(layout):
                return layout.trailingLineIsBlock
            case let .instantPage(metrics):
                return metrics.trailingIsBlock
            }
        }

        func linesRects() -> [CGRect] {
            switch self.backing {
            case let .interactiveText(layout):
                return layout.linesRects()
            case let .instantPage(metrics):
                return metrics.lineRects
            }
        }
    }

    let context: AccountContext
    let theme: PresentationTheme
    let strings: PresentationStrings
    let text: ComposedRichMessage?
    let textCorrectionRanges: [Range<Int>]

    init(
        context: AccountContext,
        theme: PresentationTheme,
        strings: PresentationStrings,
        text: ComposedRichMessage?,
        textCorrectionRanges: [Range<Int>]
    ) {
        self.context = context
        self.theme = theme
        self.strings = strings
        self.text = text
        self.textCorrectionRanges = textCorrectionRanges
    }

    static func ==(lhs: TextProcessingTextComponent, rhs: TextProcessingTextComponent) -> Bool {
        if lhs.context !== rhs.context {
            return false
        }
        if lhs.theme !== rhs.theme {
            return false
        }
        if lhs.strings !== rhs.strings {
            return false
        }
        if lhs.text != rhs.text {
            return false
        }
        if lhs.textCorrectionRanges != rhs.textCorrectionRanges {
            return false
        }
        return true
    }

    final class View: UIView {
        private var component: TextProcessingTextComponent?
        private weak var state: EmptyComponentState?
        private var isUpdating: Bool = false

        private let interactiveTextState = InteractiveTextComponent.External()
        private let interactiveText = ComponentView<Empty>()

        private var richContentView: TextProcessingRichContentView?
        private var richContentInstantPage: InstantPage?

        private var expandedBlockIds: Set<Int> = Set()
        private var displayContentsUnderSpoilers: (value: Bool, location: CGPoint?) = (false, nil)

        /// Offline demo (ai_compose stage 2, DECISIONS 43): a scripted result streamed word by word with the text node's
        /// own reveal animation (TextProcessingOfflineDemo.reveals).
        private final class OfflineDemoReveal {
            let text: ComposedRichMessage
            let reveal: TextProcessingOfflineDemo.Reveal
            let start: Double
            let words: [(start: Int, end: Int)]
            let total: Int
            let floorHeight: CGFloat
            var count: Int = 0

            init(text: ComposedRichMessage, reveal: TextProcessingOfflineDemo.Reveal, start: Double, words: [(start: Int, end: Int)], total: Int, floorHeight: CGFloat) {
                self.text = text
                self.reveal = reveal
                self.start = start
                self.words = words
                self.total = total
                self.floorHeight = floorHeight
            }
        }
        private var offlineDemoReveal: OfflineDemoReveal?
        private var offlineDemoRevealLink: SharedDisplayLinkDriver.Link?
        private var offlineDemoLastSize: CGSize?
        private var correctionSource: (layout: InteractiveTextNodeLayout, text: String, duration: Double)?
        private var emojifyPending = false

        var textLayoutInfo: TextLayoutInfo? {
            if let richContentView = self.richContentView {
                return richContentView.currentTextLineMetrics.flatMap { TextLayoutInfo(instantPageMetrics: $0) }
            }
            return self.interactiveTextState.layout.flatMap { TextLayoutInfo(interactiveTextLayout: $0) }
        }

        var textNodeForSelection: TextNodeProtocol? {
            if self.richContentView != nil {
                return nil
            }
            return (self.interactiveText.view as? InteractiveTextComponent.View)?.textNode
        }

        override init(frame: CGRect) {
            super.init(frame: frame)
        }

        required init?(coder: NSCoder) {
            preconditionFailure()
        }

        /// If the tap at `point` (in this view's coordinates) lands on interactive text content
        /// that must win over surrounding gesture handling (an unrevealed spoiler, or a
        /// collapsible blockquote), returns the view that should receive the touch.
        func hitTestTextInteraction(_ point: CGPoint, with event: UIEvent?) -> UIView? {
            if self.richContentView != nil {
                return nil
            }
            guard let textView = self.interactiveText.view as? InteractiveTextComponent.View else {
                return nil
            }
            let textPoint = self.convert(point, to: textView.textNode.view)
            if let attributes = textView.textNode.attributesAtPoint(textPoint, orNearest: false)?.1 {
                if attributes[NSAttributedString.Key(rawValue: "TelegramSpoiler")] != nil || attributes[NSAttributedString.Key(rawValue: "Attribute__Spoiler")] != nil {
                    if !self.displayContentsUnderSpoilers.value {
                        if let value = textView.textNode.view.hitTest(textPoint, with: event) {
                            return value
                        }
                    }
                }
                if attributes[NSAttributedString.Key(rawValue: "TelegramBlockQuote")] != nil || attributes[NSAttributedString.Key(rawValue: "Attribute__Blockquote")] != nil {
                    if let value = textView.textNode.view.hitTest(textPoint, with: event) {
                        return value
                    }
                }
            }
            return nil
        }

        func update(component: TextProcessingTextComponent, availableSize: CGSize, state: EmptyComponentState, environment: Environment<Empty>, transition: ComponentTransition) -> CGSize {
            self.isUpdating = true
            defer {
                self.isUpdating = false
            }

            let previousComponent = self.component
            self.component = component
            self.state = state

            switch component.text {
            case let .rich(instantPage):
                if let interactiveTextView = self.interactiveText.view, interactiveTextView.superview != nil {
                    interactiveTextView.removeFromSuperview()
                }

                let richContentView: TextProcessingRichContentView
                if let current = self.richContentView, self.richContentInstantPage == instantPage {
                    richContentView = current
                } else {
                    self.richContentView?.removeFromSuperview()
                    richContentView = TextProcessingRichContentView(context: component.context, instantPage: instantPage)
                    richContentView.requestUpdate = { [weak self] in
                        guard let self else {
                            return
                        }
                        if !self.isUpdating {
                            self.state?.updated(transition: .spring(duration: 0.4))
                        }
                    }
                    self.richContentView = richContentView
                    self.richContentInstantPage = instantPage
                    self.addSubview(richContentView)
                }

                let richSize = richContentView.update(boundingWidth: availableSize.width, theme: component.theme, strings: component.strings, transition: transition)
                richContentView.frame = CGRect(origin: CGPoint(), size: richSize)
                return richSize
            case .plain, .empty, nil:
                if let richContentView = self.richContentView {
                    self.richContentView = nil
                    self.richContentInstantPage = nil
                    richContentView.removeFromSuperview()
                }
            }

            let text: String
            let entities: [MessageTextEntity]
            switch component.text {
            case .rich:
                // Handled above; unreachable here.
                text = ""
                entities = []
            case let .plain(plainText, plainEntities):
                text = plainText
                entities = plainEntities
            case .empty, nil:
                text = ""
                entities = []
            }

            let fontSize = TextProcessingTextComponent.fontSize
            let textValue = NSMutableAttributedString(attributedString: stringWithAppliedEntities(
                text,
                entities: entities,
                baseColor: component.theme.list.itemPrimaryTextColor,
                linkColor: component.theme.list.itemAccentColor,
                baseQuoteTintColor: component.theme.list.itemAccentColor,
                baseFont: Font.regular(fontSize),
                linkFont: Font.regular(fontSize),
                boldFont: Font.semibold(fontSize),
                italicFont: Font.italic(fontSize),
                boldItalicFont: Font.semiboldItalic(fontSize),
                fixedFont: Font.monospace(fontSize),
                blockQuoteFont: Font.monospace(fontSize),
                message: nil
            ))
            for range in component.textCorrectionRanges {
                if range.lowerBound >= 0 && range.upperBound < textValue.length {
                    textValue.addAttributes([
                        .underlineColor: component.theme.list.itemAccentColor,
                        .underlineStyle: NSUnderlineStyle.patternDot.rawValue
                    ], range: NSRange(location: range.lowerBound, length: range.upperBound - range.lowerBound))
                }
            }

            var spoilerExpandPoint: CGPoint?
            if let location = self.displayContentsUnderSpoilers.location {
                self.displayContentsUnderSpoilers.location = nil
                spoilerExpandPoint = location
            }

            if TelegramOfflineDemo.isEnabled {
                InteractiveTextNode.offlineDemoWavyUnderlineOnLine = true
                self.offlineDemoPrepareTextChange(previousText: previousComponent?.text, text: component.text)
            }

            let textSize = self.interactiveText.update(
                transition: transition,
                component: AnyComponent(InteractiveTextComponent(
                    external: self.interactiveTextState,
                    attributedString: textValue,
                    backgroundColor: nil,
                    minimumNumberOfLines: 1,
                    maximumNumberOfLines: 0,
                    truncationType: .end,
                    alignment: .left,
                    verticalAlignment: .top,
                    lineSpacing: 0.12,
                    cutout: nil,
                    insets: UIEdgeInsets(),
                    lineColor: nil,
                    textShadowColor: nil,
                    textShadowBlur: nil,
                    textStroke: nil,
                    displayContentsUnderSpoilers: self.displayContentsUnderSpoilers.value,
                    customTruncationToken: nil,
                    expandedBlocks: self.expandedBlockIds,
                    context: component.context,
                    cache: component.context.animationCache,
                    renderer: component.context.animationRenderer,
                    placeholderColor: component.theme.list.mediaPlaceholderColor,
                    attemptSynchronous: true,
                    textColor: component.theme.list.itemPrimaryTextColor,
                    spoilerEffectColor: component.theme.list.itemPrimaryTextColor,
                    spoilerTextColor: component.theme.list.itemPrimaryTextColor,
                    areContentAnimationsEnabled: true,
                    spoilerExpandPoint: spoilerExpandPoint,
                    canHandleTapAtPoint: { _ in
                        return true
                    },
                    requestToggleBlockCollapsed: { [weak self] blockId in
                        guard let self else {
                            return
                        }
                        if self.expandedBlockIds.contains(blockId) {
                            self.expandedBlockIds.remove(blockId)
                        } else {
                            self.expandedBlockIds.insert(blockId)
                        }
                        if !self.isUpdating {
                            self.state?.updated(transition: .spring(duration: 0.4))
                        }
                    },
                    requestDisplayContentsUnderSpoilers: { [weak self] location in
                        guard let self else {
                            return
                        }

                        cancelParentGestures(view: self)

                        var mappedLocation: CGPoint?
                        if let location, let textView = self.interactiveText.view as? InteractiveTextComponent.View {
                            mappedLocation = textView.textNode.layer.convert(location, to: self.layer)
                        }
                        self.displayContentsUnderSpoilers = (true, mappedLocation)
                        if !self.isUpdating {
                            self.state?.updated(transition: .spring(duration: 0.4))
                        }
                    },
                    computeCharacterRects: TelegramOfflineDemo.isEnabled
                )),
                environment: {},
                containerSize: availableSize
            )

            if let textView = self.interactiveText.view {
                if textView.superview == nil {
                    self.addSubview(textView)
                }
                textView.frame = CGRect(origin: CGPoint(), size: textSize)
            }

            if TelegramOfflineDemo.isEnabled {
                self.offlineDemoFinishWordAnimation(component: component)
                return self.offlineDemoRevealSize(text: component.text, textSize: textSize)
            }
            return textSize
        }

        private func offlineDemoRevealNode() -> InteractiveTextNode? {
            return (self.interactiveText.view as? InteractiveTextComponent.View)?.textNode as? InteractiveTextNode
        }

        private func offlineDemoPlainText(_ text: ComposedRichMessage?) -> String? {
            guard let text else { return nil }
            switch text {
            case let .plain(s, _):
                return s
            case .rich, .empty:
                return nil
            }
        }

        // Capture geometry before changing the model. The edited result is drawn
        // once. A previous whole paragraph never sits on top of the replacement.
        private func offlineDemoPrepareTextChange(previousText: ComposedRichMessage?, text: ComposedRichMessage?) {
            guard previousText != text else { return }
            if self.offlineDemoReveal != nil {
                self.offlineDemoReveal = nil
                self.offlineDemoRevealLink = nil
                self.offlineDemoRevealNode()?.updateRevealCharacterCount(count: nil, animated: false)
            }
            self.correctionSource = nil
            self.emojifyPending = false
            let duration = TextProcessingOfflineDemo.pendingCrossfade
            TextProcessingOfflineDemo.pendingCrossfade = nil
            guard TextProcessingOfflineDemo.pendingReveal == nil,
                  let previous = self.offlineDemoPlainText(previousText),
                  let next = self.offlineDemoPlainText(text),
                  let layout = self.interactiveTextState.layout else { return }
            if let duration {
                self.correctionSource = (layout, previous, min(0.19, duration))
            } else if next.count > previous.count && next.contains(where: { $0.unicodeScalars.contains(where: { $0.properties.isEmojiPresentation }) }) {
                self.emojifyPending = true
            }
        }

        private func offlineDemoFinishWordAnimation(component: TextProcessingTextComponent) {
            defer {
                self.correctionSource = nil
                self.emojifyPending = false
            }
            guard let view = self.interactiveText.view,
                  let layout = self.interactiveTextState.layout,
                  let next = self.offlineDemoPlainText(component.text) else { return }
            if self.emojifyPending {
                func popEmoji(_ layer: CALayer) {
                    if String(describing: type(of: layer)).contains("InlineSticker") {
                        let pop = CAKeyframeAnimation(keyPath: "transform.scale")
                        pop.values = [0.1, 1.22, 0.96, 1.0]
                        pop.keyTimes = [0, 0.52, 0.81, 1]
                        pop.duration = 0.31
                        layer.add(pop, forKey: "demoEmojify")
                    } else {
                        for child in layer.sublayers ?? [] { popEmoji(child) }
                    }
                }
                popEmoji(view.layer)
                return
            }
            guard let old = self.correctionSource, !component.textCorrectionRanges.isEmpty,
                  !view.bounds.isEmpty, view.layer.mask == nil else { return }
            // Project the changed words into the layout that was just composed.
            // Only move neighbors on the same baseline. Words changing rows
            // enter at the new baseline rather than flying across the sentence.
            func words(_ string: String, _ layout: InteractiveTextNodeLayout) -> [(String, CGRect)] {
                let source = string as NSString
                var result: [(String, CGRect)] = []
                var index = 0
                for part in string.components(separatedBy: .whitespacesAndNewlines) {
                    let length = (part as NSString).length
                    let range = NSRange(location: index, length: length)
                    if length > 0, let rect = layout.rangeRects(in: range)?.rects.first, rect.width > 0 {
                        result.append((source.substring(with: range), rect))
                    }
                    index += length + 1
                }
                return result
            }
            let previous = words(old.text, old.layout)
            let current = words(next, layout)
            guard previous.count == current.count else { return }
            self.offlineDemoRevealNode()?.displayContentsImmediately()
            let format = UIGraphicsImageRendererFormat()
            format.scale = view.traitCollection.displayScale
            format.opaque = false
            let size = view.bounds.size
            let image = UIGraphicsImageRenderer(size: size, format: format).image { context in
                view.layer.render(in: context.cgContext)
            }
            guard let cgImage = image.cgImage else { return }
            let mask = CAShapeLayer()
            mask.frame = view.bounds
            mask.fillRule = .evenOdd
            let visible = UIBezierPath(rect: view.bounds)
            let moving = CALayer()
            moving.frame = view.frame
            self.layer.addSublayer(moving)
            for (prior, word) in zip(previous, current) {
                let move = prior.1.minX - word.1.minX
                let entering = prior.0 != word.0 || abs(prior.1.midY - word.1.midY) > 6.0
                if !entering && abs(move) < 0.5 { continue }
                let rect = word.1.insetBy(dx: -0.5, dy: -1.0).intersection(view.bounds)
                if rect.isEmpty { continue }
                visible.append(UIBezierPath(rect: rect))
                let piece = CALayer()
                piece.anchorPoint = CGPoint(x: 0.0, y: 0.5)
                piece.frame = rect
                piece.contents = cgImage
                piece.contentsScale = image.scale
                piece.contentsRect = CGRect(x: rect.minX / size.width, y: rect.minY / size.height, width: rect.width / size.width, height: rect.height / size.height)
                moving.addSublayer(piece)
                if entering {
                    // The suffix advances at the same rate as the corrected
                    // word expands. On a line break the first word needs to
                    // start with zero advance to leave the old line clear.
                    let sameLine = abs(prior.1.midY - word.1.midY) <= 6.0
                    let oldWidth = sameLine ? min(prior.1.width, word.1.width) : 0.0
                    let scale = max(0.01, (oldWidth + 0.5) / rect.width)
                    piece.animateScaleX(from: scale, to: 1.0, duration: old.duration)
                    piece.animateAlpha(from: 0.0, to: 1.0, duration: old.duration * 0.92)
                    piece.animatePosition(from: CGPoint(x: sameLine ? move : 0.0, y: 3.0), to: .zero, duration: old.duration, additive: true)
                } else {
                    piece.animatePosition(from: CGPoint(x: move, y: 0.0), to: .zero, duration: old.duration, additive: true)
                }
            }
            mask.path = visible.cgPath
            view.layer.mask = mask
            DispatchQueue.main.asyncAfter(deadline: .now() + old.duration) { [weak view] in
                CATransaction.begin()
                CATransaction.setDisableActions(true)
                if view?.layer.mask === mask { view?.layer.mask = nil }
                moving.removeFromSuperlayer()
                CATransaction.commit()
            }
        }

        /// Offline demo: after the text node took `text` — a result scripted to stream arms its reveal; while it runs the
        /// size is the revealed lines' (never under the height before the result, unless the result is shorter).
        private func offlineDemoRevealSize(text: ComposedRichMessage?, textSize: CGSize) -> CGSize {
            if let pending = TextProcessingOfflineDemo.pendingReveal, pending.text == text, let layout = self.interactiveTextState.layout, let textNode = self.offlineDemoRevealNode() {
                TextProcessingOfflineDemo.pendingReveal = nil
                let string = (layout.attributedString?.string ?? "") as NSString
                var words: [(start: Int, end: Int)] = []
                var index = 0
                while index < string.length {
                    let word = string.rangeOfCharacter(from: CharacterSet.whitespacesAndNewlines.inverted, options: [], range: NSRange(location: index, length: string.length - index))
                    if word.location == NSNotFound {
                        break
                    }
                    let gap = string.rangeOfCharacter(from: CharacterSet.whitespacesAndNewlines, options: [], range: NSRange(location: word.location, length: string.length - word.location))
                    let end = gap.location == NSNotFound ? string.length : gap.location
                    words.append((start: word.location, end: end))
                    index = end
                }
                textNode.displayContentsImmediately()
                textNode.updateRevealCharacterCount(count: 0, animated: false)
                let defaultFloor = min(textSize.height, 64.0)
                self.offlineDemoReveal = OfflineDemoReveal(text: pending.text, reveal: pending.reveal, start: CACurrentMediaTime(), words: words, total: string.length, floorHeight: min(self.offlineDemoLastSize?.height ?? defaultFloor, textSize.height))
                self.offlineDemoRevealLink = SharedDisplayLinkDriver.shared.add { [weak self] _ in
                    self?.offlineDemoRevealTick()
                }
            }
            var size = textSize
            if let reveal = self.offlineDemoReveal, let layout = self.interactiveTextState.layout {
                size.height = min(textSize.height, max(reveal.floorHeight, layout.sizeForCharacterCount(characterCount: reveal.count).height))
            }
            self.offlineDemoLastSize = size
            return size
        }

        private func offlineDemoRevealTick() {
            guard let reveal = self.offlineDemoReveal, let layout = self.interactiveTextState.layout, let textNode = self.offlineDemoRevealNode() else {
                self.offlineDemoReveal = nil
                self.offlineDemoRevealLink = nil
                return
            }
            let u = max(0.0, min(1.0, (CACurrentMediaTime() - reveal.start - reveal.reveal.delay) / max(0.001, reveal.reveal.duration)))
            let streamed = Double(reveal.total) * (1.0 - pow(1.0 - u, reveal.reveal.exponent))
            var count = reveal.count
            for word in reveal.words where Double(word.start) + 0.6 * Double(word.end - word.start) <= streamed {
                count = max(count, word.end)
            }
            if u >= 1.0 {
                count = reveal.total
            }
            if count == reveal.count && count < reveal.total {
                return
            }
            let previousHeight = max(reveal.floorHeight, layout.sizeForCharacterCount(characterCount: reveal.count).height)
            reveal.count = count
            if count >= reveal.total {
                self.offlineDemoReveal = nil
                self.offlineDemoRevealLink = nil
                textNode.updateRevealCharacterCount(count: nil, animated: true)
                self.state?.updated(transition: .spring(duration: 0.4))
            } else {
                textNode.updateRevealCharacterCount(count: count, animated: true)
                if max(reveal.floorHeight, layout.sizeForCharacterCount(characterCount: count).height) != previousHeight {
                    self.state?.updated(transition: .spring(duration: 0.4))
                }
            }
        }
    }

    func makeView() -> View {
        return View(frame: CGRect())
    }

    func update(view: View, availableSize: CGSize, state: EmptyComponentState, environment: Environment<Empty>, transition: ComponentTransition) -> CGSize {
        return view.update(component: self, availableSize: availableSize, state: state, environment: environment, transition: transition)
    }
}
