import Foundation
import UIKit
import AsyncDisplayKit
import Display
import SwiftSignalKit
import TelegramCore
import AccountContext
import ComponentFlow
import ChatInterfaceState
import ChatMessageBubbleItemNode
import ChatMessageRichDataBubbleContentNode
import ChatTextInputPanelNode

/// The quote-replies promo clip (`"quoteReplies"` in the demo profile, launch argument `--demo-quote-script`,
/// `tools/promo-demo/quote-replies/`). The app opens the chat with `chat` and plays the whole choreography by
/// itself, so a take needs no simulator taps and its timing is the same every time:
///
/// a finger holds the incoming article on the first word of `quote` (the context menu opens), holds that word in the
/// preview (it is selected), drags the end knob to the end of `quote`, taps Quote, the reply rolls into the
/// composer, Send, and a tap on the sent message's reply header scrolls back to the quote, which is highlighted.
///
/// Before the first beat the chat is put exactly where that last navigation lands (the same scroll to the same
/// quote), so the clip loops: its last frame is its first. Every time is in seconds; the beats count from the
/// clip's first frame (`t0`), which comes `lead` seconds after the chat has been positioned.
struct OfflineDemoQuoteScript: Decodable {
    struct Timeline: Decodable {
        /// Stillness between positioning the chat and the clip's first frame.
        var lead: Double = 2.0
        /// Finger down on the article (the context gesture adds its 0.12 s delay and 0.2 s press).
        var press: Double = 0.3
        /// The finger leaves the glass this long after the menu opened.
        var lift: Double = 0.3
        /// Finger down on the first word in the preview; it is selected 0.3 s later.
        var hold: Double = 1.15
        /// The end knob's drag to the end of the quote.
        var drag: Double = 1.75
        var dragDuration: Double = 0.5
        /// Tap on Quote in the selection menu.
        var quote: Double = 2.6
        /// The reply starts rolling in; one character every `stagger` seconds.
        var type: Double = 3.55
        var stagger: Double = 0.042
        /// Tap on Send; the sent message is confirmed (clock to check) `confirm` seconds later.
        var send: Double = 4.95
        var confirm: Double = 0.3
        /// Tap on the sent message's reply header.
        var tapReply: Double = 5.9
        /// How long the navigation's quote highlight stays before it fades (the app's own is 1.5 s).
        var highlight: Double = 1.2
        /// Open and close the article's menu once before the take (see `demoWarmUp`).
        var warmUp: Bool = true

        init() {
        }

        init(from decoder: Decoder) throws {
            let container = try decoder.container(keyedBy: CodingKeys.self)
            func value(_ key: CodingKeys, _ fallback: Double) throws -> Double {
                return try container.decodeIfPresent(Double.self, forKey: key) ?? fallback
            }
            let defaults = Timeline()
            self.lead = try value(.lead, defaults.lead)
            self.press = try value(.press, defaults.press)
            self.lift = try value(.lift, defaults.lift)
            self.hold = try value(.hold, defaults.hold)
            self.drag = try value(.drag, defaults.drag)
            self.dragDuration = try value(.dragDuration, defaults.dragDuration)
            self.quote = try value(.quote, defaults.quote)
            self.type = try value(.type, defaults.type)
            self.stagger = try value(.stagger, defaults.stagger)
            self.send = try value(.send, defaults.send)
            self.confirm = try value(.confirm, defaults.confirm)
            self.tapReply = try value(.tapReply, defaults.tapReply)
            self.highlight = try value(.highlight, defaults.highlight)
            self.warmUp = try container.decodeIfPresent(Bool.self, forKey: .warmUp) ?? defaults.warmUp
        }

        private enum CodingKeys: String, CodingKey {
            case lead, press, lift, hold, drag, dragDuration, quote, type, stagger, send, confirm, tapReply, highlight, warmUp
        }
    }

    /// The contact whose chat the clip plays in (first name, as in `contacts`).
    var chat: String
    /// The phrase quoted: it must occur once in the chat's rich message (a table cell's text works too). The finger
    /// holds its first word and the end knob is dragged just past its last character.
    var quote: String
    /// What is typed and sent as the reply.
    var reply: String
    var timeline: Timeline
    /// The clip is cropped to the top `usefulHeight` points of the screen (the rest is cut in the edit): the chat lays
    /// out as if a keyboard filled the screen below, so the composer sits on the crop line and everything plays above
    /// it. Nil keeps the full screen.
    var usefulHeight: Double?

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        self.chat = try container.decode(String.self, forKey: .chat)
        self.quote = try container.decode(String.self, forKey: .quote)
        self.reply = try container.decode(String.self, forKey: .reply)
        self.timeline = try container.decodeIfPresent(Timeline.self, forKey: .timeline) ?? Timeline()
        self.usefulHeight = try container.decodeIfPresent(Double.self, forKey: .usefulHeight)
    }

    private enum CodingKeys: String, CodingKey {
        case chat, quote, reply, timeline, usefulHeight
    }

    /// Set by the profile loader.
    static var current: OfflineDemoQuoteScript?
    /// The chat opened at launch (`offlineDemoOpenQuoteScriptChat`).
    fileprivate static var chatPeerId: EnginePeer.Id?
    fileprivate static var didStart = false

    static var isEnabled: Bool {
        return TelegramOfflineDemo.isEnabled && CommandLine.arguments.contains("--demo-quote-script") && OfflineDemoQuoteScript.current != nil
    }

    /// The navigation's quote highlight duration while the script runs (nil otherwise).
    static var quoteHighlightDuration: Double? {
        return OfflineDemoQuoteScript.isEnabled ? OfflineDemoQuoteScript.current?.timeline.highlight : nil
    }

    /// The chat's layout for a cropped clip: a keyboard's worth of space below the useful area (see `usefulHeight`).
    /// Nil when there is nothing to change, so applying it twice is harmless.
    static func layoutWithKeyboardSpace(_ layout: ContainerViewLayout) -> ContainerViewLayout? {
        guard OfflineDemoQuoteScript.isEnabled, let usefulHeight = OfflineDemoQuoteScript.current?.usefulHeight, layout.size.height > CGFloat(usefulHeight) else {
            return nil
        }
        let keyboardHeight = layout.size.height - CGFloat(usefulHeight)
        if let inputHeight = layout.inputHeight, inputHeight >= keyboardHeight {
            return nil
        }
        return layout.withUpdatedInputHeight(keyboardHeight)
    }
}

private func demoLog(_ text: String) {
    NSLog("QuoteDemo: %@", text)
    Logger.shared.log("OfflineDemo", "quote script: \(text)")
}

/// Opens the script's chat right after launch, without animation (the take starts inside it).
func offlineDemoOpenQuoteScriptChat(context: AccountContext, navigationController: NavigationController) {
    guard OfflineDemoQuoteScript.isEnabled, let script = OfflineDemoQuoteScript.current else {
        return
    }
    let _ = (context.engine.data.get(TelegramEngine.EngineData.Item.Contacts.List(includePresences: false))
    |> deliverOnMainQueue).startStandalone(next: { [weak navigationController] contacts in
        guard let navigationController else {
            return
        }
        guard let peer = contacts.peers.first(where: { peer in
            if case let .user(user) = peer {
                return user.firstName == script.chat
            }
            return false
        }) else {
            demoLog("no contact named \(script.chat)")
            return
        }
        OfflineDemoQuoteScript.chatPeerId = peer.id
        context.sharedContext.navigateToChatController(NavigateToChatControllerParams(navigationController: navigationController, context: context, chatLocation: .peer(peer), animated: false))
    })
}

extension ChatControllerImpl {
    /// Called from `viewDidAppear`; runs once per launch, in the script's chat.
    func startOfflineDemoQuoteScriptIfNeeded() {
        guard OfflineDemoQuoteScript.isEnabled, let script = OfflineDemoQuoteScript.current, !OfflineDemoQuoteScript.didStart else {
            return
        }
        guard let peerId = self.chatLocation.peerId, peerId == OfflineDemoQuoteScript.chatPeerId else {
            return
        }
        OfflineDemoQuoteScript.didStart = true
        // The article is taller than the screen: its menu keeps the held phrase in view.
        TelegramOfflineDemo.contextMenuKeepsTallMessageInPlace = true
        self.demoWaitForArticle(script: script, attempt: 0)
    }

    /// The incoming rich message on screen: its bubble and its rich content.
    private func demoArticleNodes() -> (item: ChatMessageBubbleItemNode, content: ChatMessageRichDataBubbleContentNode)? {
        var result: (item: ChatMessageBubbleItemNode, content: ChatMessageRichDataBubbleContentNode)?
        self.chatDisplayNode.historyNode.forEachItemNode { itemNode in
            guard result == nil, let itemNode = itemNode as? ChatMessageBubbleItemNode, let item = itemNode.item, item.message.richText != nil else {
                return
            }
            if let content = itemNode.contentNodes.first(where: { $0 is ChatMessageRichDataBubbleContentNode }) as? ChatMessageRichDataBubbleContentNode {
                result = (itemNode, content)
            }
        }
        return result
    }

    private func demoWaitForArticle(script: OfflineDemoQuoteScript, attempt: Int) {
        guard let (itemNode, content) = self.demoArticleNodes(), let index = itemNode.item?.message.index, content.demoPhraseGeometry(script.quote) != nil else {
            if attempt < 100 {
                Queue.mainQueue().after(0.1) { [weak self] in
                    self?.demoWaitForArticle(script: script, attempt: attempt + 1)
                }
            } else {
                demoLog("the chat has no rich message containing the quote \"\(script.quote)\"")
            }
            return
        }
        self.demoWarmUp(script: script, completion: { [weak self] in
            guard let self else {
                return
            }
            // Exactly where the closing navigation lands: the same scroll, to the same quote, without the highlight.
            self.chatDisplayNode.historyNode.scrollToMessage(from: index, to: index, animated: false, highlight: false, quote: (script.quote, nil), scrollPosition: .center(.bottom))
            demoLog("positioned; t0 in \(script.timeline.lead) s")
            Queue.mainQueue().after(script.timeline.lead) { [weak self] in
                self?.demoRunScript(script)
            }
        })
    }

    /// Before the take (nothing is recorded yet): the article's menu is opened once, a word selected and the menu
    /// closed again, so the take's own menu, selection and selection menu are not the first in the process (the first
    /// of each pays for loading and setup and drops frames).
    private func demoWarmUp(script: OfflineDemoQuoteScript, completion: @escaping () -> Void) {
        guard script.timeline.warmUp, let (itemNode, _) = self.demoArticleNodes() else {
            completion()
            return
        }
        itemNode.openMessageContextMenu()
        Queue.mainQueue().after(0.7) { [weak self] in
            if let self, let (_, content) = self.demoArticleNodes(), let selection = content.demoTextSelectionNode, let geometry = content.demoPhraseGeometry(script.quote) {
                selection.demoBeginSelection(at: content.demoConvertToTextSelection(CGPoint(x: geometry.firstWord.midX, y: geometry.firstWord.midY)))
            }
            Queue.mainQueue().after(0.5) { [weak self] in
                // The selection's menu is an overlay of its own: closing the context menu alone would leave it up.
                if let self, let (_, content) = self.demoArticleNodes() {
                    content.demoTextSelectionNode?.cancelSelection()
                }
                self?.currentContextController?.dismiss(completion: nil)
                Queue.mainQueue().after(0.8) {
                    completion()
                }
            }
        }
    }

    private func demoRunScript(_ script: OfflineDemoQuoteScript) {
        let timeline = script.timeline
        demoLog("t0")
        var beats: [(time: Double, action: () -> Void)] = []
        func at(_ time: Double, _ action: @escaping (ChatControllerImpl) -> Void) {
            beats.append((time, { [weak self] in
                if let self {
                    action(self)
                }
            }))
        }
        at(timeline.press) { $0.demoPressArticle(script) }
        // The selection's long tap selects the word 0.3 s after the finger lands.
        at(timeline.hold + 0.3) { $0.demoHoldWord(script) }
        at(timeline.drag) { $0.demoDragKnob(script) }
        at(timeline.quote) { $0.demoTapQuote() }
        at(timeline.type) { $0.demoTypeReply(script) }
        at(timeline.send) { $0.demoSend(script) }
        at(timeline.tapReply) { $0.demoTapReplyHeader() }
        at(timeline.tapReply + 1.0 + timeline.highlight + 0.5) {
            $0.demoLogGeometry("end")
            demoLog("done")
        }
        self.demoLogGeometry("t0")
        OfflineDemoBeatClock.shared.run(beats.sorted(by: { $0.time < $1.time }))
    }

    /// Where the article is on screen and every transform between it and the window: the clip's first and last
    /// frames must agree, so the two lines must agree.
    private func demoLogGeometry(_ label: String) {
        guard let (itemNode, content) = self.demoArticleNodes() else {
            return
        }
        var transforms: [String] = []
        var view: UIView? = content.view
        while let current = view {
            let layer = current.layer
            if !CATransform3DIsIdentity(layer.transform) {
                transforms.append("\(type(of: current)).transform=\(layer.transform.m11),\(layer.transform.m22),\(layer.transform.m41),\(layer.transform.m42)")
            }
            if !CATransform3DIsIdentity(layer.sublayerTransform) {
                transforms.append("\(type(of: current)).sublayerTransform=\(layer.sublayerTransform.m11),\(layer.sublayerTransform.m22),\(layer.sublayerTransform.m41),\(layer.sublayerTransform.m42)")
            }
            view = current.superview
        }
        let frame = content.view.convert(content.view.bounds, to: nil)
        demoLog("geometry \(label): item \(itemNode.frame), content in window \(frame), transforms \(transforms)")
    }

    /// A finger held on the first word of the quote: the bubble shrinks and the context menu opens.
    private func demoPressArticle(_ script: OfflineDemoQuoteScript) {
        guard let (itemNode, content) = self.demoArticleNodes(), let geometry = content.demoPhraseGeometry(script.quote) else {
            demoLog("press: no article")
            return
        }
        let wordCenter = CGPoint(x: geometry.firstWord.midX, y: geometry.firstWord.midY)
        itemNode.demoLongPress(at: content.view.convert(wordCenter, to: itemNode.view), liftAfter: script.timeline.lift)
        demoLog("press")
    }

    /// The same word held in the menu's preview, selected as the selection's long tap does.
    private func demoHoldWord(_ script: OfflineDemoQuoteScript) {
        guard let (_, content) = self.demoArticleNodes(), let geometry = content.demoPhraseGeometry(script.quote), let selection = content.demoTextSelectionNode else {
            demoLog("hold: no selection in the preview")
            return
        }
        selection.demoBeginSelection(at: content.demoConvertToTextSelection(CGPoint(x: geometry.firstWord.midX, y: geometry.firstWord.midY)))
        demoLog("selected \(String(describing: content.demoSelectedRange))")
    }

    /// The end knob dragged just past the quote's last character: the selection then covers exactly the quote.
    private func demoDragKnob(_ script: OfflineDemoQuoteScript) {
        guard let (_, content) = self.demoArticleNodes(), let geometry = content.demoPhraseGeometry(script.quote), let selection = content.demoTextSelectionNode else {
            demoLog("drag: no selection")
            return
        }
        let target = content.demoConvertToTextSelection(geometry.end)
        selection.demoDragEndKnob(to: target, duration: script.timeline.dragDuration, completion: { [weak content] in
            let selected = content?.demoSelectedRange
            demoLog("dragged: selection \(String(describing: selected)), quote \(geometry.range)")
        })
    }

    private func demoTapQuote() {
        guard let (_, content) = self.demoArticleNodes(), let selection = content.demoTextSelectionNode else {
            demoLog("quote: no selection")
            return
        }
        // The menu reads Copy, Quote, …
        selection.demoTapMenuItem(at: 1)
        demoLog("quote")
    }

    /// The reply rolls into the composer: the text is set at once and its characters roll in one after another.
    private func demoTypeReply(_ script: OfflineDemoQuoteScript) {
        let reply = script.reply
        self.updateChatPresentationInterfaceState(animated: true, interactive: true, { state in
            return state.updatedInterfaceState { $0.withUpdatedComposeInputState(ChatTextInputState(inputText: NSAttributedString(string: reply))) }
        })
        guard let panel = self.chatDisplayNode.textInputPanelNode, let inputView = panel.richTextInputNode?.inputView, let textView = demoFindTextView(in: inputView) else {
            demoLog("type: no composer text view")
            return
        }
        let roll = {
            textView.layoutIfNeeded()
            let overlay = OfflineDemoRollInTextView(frame: panel.view.bounds)
            overlay.isUserInteractionEnabled = false
            panel.view.addSubview(overlay)
            // The bitmap is rendered before the field is hidden, within this pass: the full text never reaches the screen.
            overlay.run(textView: textView, textFrame: textView.convert(textView.bounds, to: panel.view), stagger: script.timeline.stagger, completion: { [weak overlay] in
                textView.alpha = 1.0
                overlay?.removeFromSuperview()
            })
            textView.alpha = 0.0
        }
        if textView.text == reply {
            roll()
        } else {
            demoLog("type: the composer took the text a pass later")
            textView.alpha = 0.0
            DispatchQueue.main.async {
                textView.alpha = 1.0
                roll()
            }
        }
        demoLog("type")
    }

    private func demoSend(_ script: OfflineDemoQuoteScript) {
        guard let panel = self.chatDisplayNode.textInputPanelNode else {
            return
        }
        let sendButton = panel.sendActionButtons.sendButton
        sendButton.highligthedChanged(true)
        Queue.mainQueue().after(0.12) { [weak self] in
            sendButton.highligthedChanged(false)
            sendButton.sendActions(forControlEvents: .touchUpInside, with: nil)
            demoLog("send")
            Queue.mainQueue().after(script.timeline.confirm) {
                self?.demoConfirmSentMessage()
            }
        }
    }

    /// Offline the send is never answered; the pending message becomes a sent one (clock to check), in place.
    private func demoConfirmSentMessage() {
        var ids: [EngineMessage.Id] = []
        self.chatDisplayNode.historyNode.forEachItemNode { itemNode in
            if let itemNode = itemNode as? ChatMessageBubbleItemNode, let item = itemNode.item {
                for (message, _) in item.content where message.id.namespace == Namespaces.Message.Local && !message.effectivelyIncoming(self.context.account.peerId) {
                    ids.append(message.id)
                }
            }
        }
        let _ = offlineDemoConfirmSentMessages(account: self.context.account, ids: ids, timestamp: nil).startStandalone()
        demoLog("confirmed \(ids)")
    }

    private func demoTapReplyHeader() {
        var target: ChatMessageBubbleItemNode?
        self.chatDisplayNode.historyNode.forEachItemNode { itemNode in
            if let itemNode = itemNode as? ChatMessageBubbleItemNode, let item = itemNode.item, !item.message.effectivelyIncoming(self.context.account.peerId), item.message.attributes.contains(where: { $0 is ReplyMessageAttribute }) {
                target = itemNode
            }
        }
        guard let target else {
            demoLog("tap reply: no sent reply on screen")
            return
        }
        target.demoTapReplyHeader()
        demoLog("tap reply")
    }
}

/// Runs the clip's beats on the display's clock: each one fires on the first frame at or after its time from t0.
/// `DispatchQueue.asyncAfter` may fire up to a tenth of its delay late (the system coalesces timers), which moved the
/// later beats by more than 0.1 s and made every take a little different.
private final class OfflineDemoBeatClock: NSObject {
    static let shared = OfflineDemoBeatClock()

    private var beats: [(time: Double, action: () -> Void)] = []
    private var start: CFTimeInterval = 0.0
    private var displayLink: CADisplayLink?

    func run(_ beats: [(time: Double, action: () -> Void)]) {
        self.beats = beats
        self.start = CACurrentMediaTime()
        let displayLink = CADisplayLink(target: self, selector: #selector(self.tick))
        if #available(iOS 15.0, *) {
            // The clock must not ask the display for more than the app's animations do.
            displayLink.preferredFrameRateRange = CAFrameRateRange(minimum: 60.0, maximum: 60.0, preferred: 60.0)
        }
        displayLink.add(to: .main, forMode: .common)
        self.displayLink = displayLink
    }

    @objc private func tick() {
        let elapsed = CACurrentMediaTime() - self.start
        while let beat = self.beats.first, beat.time <= elapsed {
            self.beats.removeFirst()
            beat.action()
        }
        if self.beats.isEmpty {
            self.displayLink?.invalidate()
            self.displayLink = nil
        }
    }
}

private func demoFindTextView(in view: UIView) -> UITextView? {
    if let textView = view as? UITextView {
        return textView
    }
    for subview in view.subviews {
        if let found = demoFindTextView(in: subview) {
            return found
        }
    }
    return nil
}

/// The layout manager supplies the same wrap points and advances for the
/// animation and the real editor. Each pixel belongs to one glyph strip.
/// Adjacent overlapping strips used to double-darken strokes until handoff.
final class OfflineDemoRollInTextView: UIView {
    private(set) var animatedStrips = 0

    func run(textView: UITextView, textFrame: CGRect, stagger: Double, glyph: Double = 0.42, blur: Bool = true, prefixUTF16: Int = 0, revealLines: (([Double]) -> Void)? = nil, completion: @escaping () -> Void) {
        let layout = textView.layoutManager
        let container = textView.textContainer
        layout.ensureLayout(for: container)
        let inset = textView.textContainerInset
        let offset = textView.contentOffset
        let start = textView.beginningOfDocument
        let rtl = textView.baseWritingDirection(for: start, in: .forward) == .rightToLeft
        self.run(view: textView, text: textView.text ?? "", textFrame: textFrame, lineHeight: textView.font?.lineHeight ?? 21.0, stagger: stagger, glyph: glyph, blur: blur, prefixUTF16: prefixUTF16, revealLines: revealLines, bounds: { group in
            // TextKit's ink bounds overlap for connected Arabic letters.
            // Measure the selection instead, keeping the already shaped text.
            if rtl, let from = textView.position(from: start, offset: group.location),
               let to = textView.position(from: start, offset: NSMaxRange(group)),
               let selection = textView.textRange(from: from, to: to) {
                let rect = textView.firstRect(for: selection)
                if !rect.isEmpty {
                    return rect.offsetBy(dx: -offset.x, dy: -offset.y)
                }
            }
            let range = layout.glyphRange(forCharacterRange: group, actualCharacterRange: nil)
            guard range.length > 0 else { return .null }
            return layout.boundingRect(forGlyphRange: range, in: container).offsetBy(dx: inset.left - offset.x, dy: inset.top - offset.y)
        }, completion: completion)
    }

    // Sample the real field, including its text insets. No second editor at handoff.
    func run(field: UITextField, stagger: Double, glyph: Double, blur: Bool, completion: @escaping () -> Void) {
        let start = field.beginningOfDocument
        self.run(view: field, text: field.text ?? "", textFrame: self.bounds, lineHeight: field.font?.lineHeight ?? 21.0, stagger: stagger, glyph: glyph, blur: blur, prefixUTF16: 0, revealLines: nil, bounds: { group in
            guard let from = field.position(from: start, offset: group.location),
                  let to = field.position(from: start, offset: NSMaxRange(group)),
                  let range = field.textRange(from: from, to: to) else { return .null }
            return field.firstRect(for: range).offsetBy(dx: -field.bounds.minX, dy: -field.bounds.minY)
        }, completion: completion)
    }

    private func run(view: UIView, text content: String, textFrame: CGRect, lineHeight: CGFloat, stagger: Double, glyph: Double, blur: Bool, prefixUTF16: Int, revealLines: (([Double]) -> Void)?, bounds: (NSRange) -> CGRect, completion: @escaping () -> Void) {
        guard !view.bounds.isEmpty else {
            completion()
            return
        }
        let format = UIGraphicsImageRendererFormat()
        format.scale = UIScreenScale
        format.opaque = false
        let image = UIGraphicsImageRenderer(size: view.bounds.size, format: format).image { context in
            view.layer.render(in: context.cgContext)
        }
        guard let cgImage = image.cgImage else {
            completion()
            return
        }
        let text = content as NSString
        let layerSize = image.size
        let scale = image.scale
        var delays: [Double] = []
        var lastLanding: Double = 0.0
        var cursor = 0
        var delay = 0.0
        var priorY: CGFloat?
        var strips: [(rect: CGRect, delay: Double, fixed: Bool)] = []
        while cursor < text.length {
            let group = text.rangeOfComposedCharacterSequence(at: cursor)
            cursor = NSMaxRange(group)
            let fixed = group.location < prefixUTF16
            let starts = delay
            if !fixed { delay += stagger }
            if text.substring(with: group).trimmingCharacters(in: .whitespacesAndNewlines).isEmpty { continue }
            let pos = bounds(group)
            if pos.isEmpty || pos.width < 0.25 { continue }
            let left = (pos.minX * scale).rounded() / scale
            let top = (pos.minY * scale).rounded() / scale
            let right = (pos.maxX * scale).rounded() / scale
            let bottom = (pos.maxY * scale).rounded() / scale
            var rect = CGRect(x: left, y: top, width: right - left, height: bottom - top)
            let sameLine = priorY.map { abs($0 - pos.midY) < lineHeight * 0.48 } ?? false
            if !sameLine {
                priorY = pos.midY
                delays.append(starts)
            }
            if sameLine, let previous = strips.last, previous.fixed == fixed {
                // Coalesce the part of a rapid draft that lands on the same
                // half-display tick. Ligatures must also be drawn only once.
                // In RTL scripts the next glyph is left of the previous one.
                // Use actual overlap, or the whole line becomes one strip.
                let overlap = min(previous.rect.maxX, rect.maxX) - max(previous.rect.minX, rect.minX)
                if (starts - previous.delay < 0.008 && overlap >= -lineHeight * 0.5) || overlap > 0.75 {
                    strips[strips.count - 1].rect = previous.rect.union(rect)
                    continue
                }
                if overlap > 0 {
                    if rect.minX > previous.rect.minX { rect.origin.x += overlap }
                    rect.size.width = max(0, rect.width - overlap)
                }
            }
            strips.append((rect, starts, fixed))
        }
        revealLines?(delays)
        for strip in strips {
            let rect = strip.rect.intersection(CGRect(origin: .zero, size: layerSize))
            if rect.isEmpty { continue }
            let snippet = CALayer()
            snippet.contents = cgImage
            snippet.contentsRect = CGRect(x: rect.minX / layerSize.width, y: rect.minY / layerSize.height, width: rect.width / layerSize.width, height: rect.height / layerSize.height)
            snippet.contentsScale = scale
            snippet.contentsGravity = .resize
            snippet.frame = rect.offsetBy(dx: textFrame.minX, dy: textFrame.minY)
            self.layer.addSublayer(snippet)
            if strip.fixed { continue }
            self.animateGlyph(snippet, lineHeight: lineHeight, stagger: stagger, glyph: glyph, blur: blur, delay: strip.delay)
            lastLanding = max(lastLanding, strip.delay + glyph)
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + lastLanding + 0.025, execute: completion)
    }

    func animateGlyph(_ layer: CALayer, lineHeight: CGFloat, stagger: Double, glyph: Double, blur: Bool, delay: Double) {
        self.animatedStrips += 1
        let rise = max(4.0, floor(lineHeight * (stagger < 0.01 ? 0.28 : 0.40)))
        layer.opacity = 0.0
        layer.animateAlpha(from: 0.0, to: 1.0, duration: glyph * 0.65, delay: delay, removeOnCompletion: false)
        layer.animatePosition(from: CGPoint(x: 0.0, y: rise), to: .zero, duration: glyph, delay: delay, timingFunction: CAMediaTimingFunctionName.easeOut.rawValue, additive: true)
        if blur {
            ComponentTransition(animation: .curve(duration: glyph * 0.72, curve: .easeInOut)).animateBlur(layer: layer, fromRadius: 2.75, toRadius: 0.0, delay: delay)
        }
    }
}
