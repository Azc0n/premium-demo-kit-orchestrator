import Foundation
import TranslateHeaderPanelComponent
import UIKit
import WebKit
import AsyncDisplayKit
import Display
import SwiftSignalKit
import TelegramCore
import RichTextAttachmentScreen
import ChatMessageBubbleItemNode
import TelegramPresentationData
import AccountContext
import ChatListUI
import ChatListHeaderComponent
import NavigationBarNode
import NavigationBarComponent
import ContextControllerImpl
import ReactionSelectionNode
import ReactionButtonListComponent
import ChatMessageItem
import ChatMessageItemView
import LocalizedPeerData
import ComponentFlow
import ChatTextInputPanelNode
import PeerInfoScreen
import ProfileScreen
import ComposeTodoScreen
import EntityKeyboard
import ChatPresentationInterfaceState
import ChatSendMessageActionUI
import LegacyComponents

/// A resolved script target: a view in the window the touch goes to, and its frame in that window's coordinates.
struct OfflineDemoResolvedTarget {
    let name: String
    let view: UIView
    let frame: CGRect
    /// What resolved it, for the log (the node class, the accessibility label…).
    let kind: String

    var center: CGPoint {
        return CGPoint(x: self.frame.midX, y: self.frame.midY)
    }

    var window: UIWindow? {
        return self.view.window
    }

    func withFrame(_ frame: CGRect, kind: String? = nil) -> OfflineDemoResolvedTarget {
        return OfflineDemoResolvedTarget(name: self.name, view: self.view, frame: frame, kind: kind ?? self.kind)
    }
}

struct OfflineDemoTargetError: Error, CustomStringConvertible {
    let description: String
}

/// Resolves the dotted target names of a clip script (`pipeline/docs/script-schema.md`, "Targets") on the live
/// screens, in any window: `chatList.row:<title>`, `chat.message[n]`, `composer.send`, `contextMenu.item:<title>`,
/// `nav.back`, `profile.row:<title>.chevron`, `sheet.button:<label>`, … Each family goes to the app's own node and view
/// classes first; everything else falls back to a walk of the accessibility labels the screens set (which is also how
/// VoiceOver finds them), topmost window and view first. A name that resolves to nothing is an error the runner logs
/// and stops on.
final class OfflineDemoTargets {
    private struct Name {
        var family: String
        var element: String
        var index: Int?
        var label: String?
        var part: String?
        var subLabel: String?
    }

    private struct Candidate {
        var view: UIView
        var frame: CGRect
        var kind: String
        var score: Int
        var order: Int
    }

    private let context: AccountContext
    private weak var navigationController: NavigationController?

    init(context: AccountContext, navigationController: NavigationController) {
        self.context = context
        self.navigationController = navigationController
    }

    // MARK: - Screens

    private var rootController: TelegramRootController? {
        return self.navigationController as? TelegramRootController
    }

    private var chatListController: ChatListControllerImpl? {
        return self.rootController?.chatListController as? ChatListControllerImpl
    }

    /// The screen on top of the navigation stack (the selected tab's screen at the root).
    var topController: ViewController? {
        // business_location stage 2: the Location screen shown by the zoom transition is not on the navigation stack
        if let location = OfflineDemoLocationZoom.presentedController {
            return location
        }
        guard let navigationController = self.navigationController else {
            return nil
        }
        var top = navigationController.topViewController as? ViewController
        if let tabs = top as? TabBarController {
            top = tabs.currentController
        }
        return top
    }

    var currentChat: ChatControllerImpl? {
        guard let navigationController = self.navigationController else {
            return nil
        }
        for controller in navigationController.viewControllers.reversed() {
            if let chat = controller as? ChatControllerImpl {
                return chat
            }
        }
        return nil
    }

    private var currentProfile: PeerInfoScreenImpl? {
        if self.topController is ProfileScreen {
            return nil
        }
        if let top = self.topController as? PeerInfoScreenImpl {
            return top
        }
        guard let navigationController = self.navigationController else {
            return nil
        }
        for controller in navigationController.viewControllers.reversed() {
            if let profile = controller as? PeerInfoScreenImpl {
                return profile
            }
        }
        return nil
    }

    /// The app's windows, topmost first: the keyboard window (where global overlays live while the keyboard is up),
    /// then the scene's windows by level.
    func windows() -> [UIWindow] {
        var result: [UIWindow] = []
        if let keyboardWindow = self.context.sharedContext.mainWindow?.statusBarHost?.keyboardWindow, !keyboardWindow.isHidden {
            result.append(keyboardWindow)
        }
        var sceneWindows: [UIWindow] = []
        for scene in UIApplication.shared.connectedScenes {
            if let scene = scene as? UIWindowScene {
                sceneWindows.append(contentsOf: scene.windows)
            }
        }
        if let main = self.context.sharedContext.mainWindow?.hostView.eventView as? UIWindow, !sceneWindows.contains(where: { $0 === main }) {
            sceneWindows.append(main)
        }
        sceneWindows = sceneWindows.filter { !$0.isHidden && $0.alpha > 0.01 }
        sceneWindows.sort(by: { $0.windowLevel.rawValue > $1.windowLevel.rawValue })
        for window in sceneWindows where !result.contains(where: { $0 === window }) {
            result.append(window)
        }
        return result
    }

    var mainUIWindow: UIWindow? {
        if let main = self.context.sharedContext.mainWindow?.hostView.eventView as? UIWindow {
            return main
        }
        return self.windows().last
    }

    // MARK: - Names

    private func parse(_ name: String) -> Name {
        let trimmed = name.trimmingCharacters(in: .whitespacesAndNewlines)
        guard let dot = trimmed.firstIndex(of: ".") else {
            return Name(family: trimmed, element: "")
        }
        let family = String(trimmed[trimmed.startIndex..<dot])
        var rest = Substring(trimmed[trimmed.index(after: dot)...])
        var element = ""
        while let first = rest.first, first != ":" && first != "[" && first != "." {
            element.append(first)
            rest = rest.dropFirst()
        }
        var result = Name(family: family, element: element)
        if rest.first == "[" {
            rest = rest.dropFirst()
            var digits = ""
            while let first = rest.first, first != "]" {
                digits.append(first)
                rest = rest.dropFirst()
            }
            if rest.first == "]" {
                rest = rest.dropFirst()
            }
            result.index = Int(digits.trimmingCharacters(in: .whitespaces))
        }
        if rest.first == ":" {
            var label = String(rest.dropFirst())
            // `chat.message:<prefix>.reactionButton:<emoji>` and `profile.row:<title>.chevron`.
            if let range = label.range(of: ".reactionButton:") {
                result.subLabel = String(label[range.upperBound...])
                result.part = "reactionButton"
                label = String(label[..<range.lowerBound])
            } else {
                for part in ["chevron", "value", "switch", "title", "icon", "status", "thumbnail", "image", "map"] where label.hasSuffix("." + part) {
                    result.part = part
                    label = String(label.dropLast(part.count + 1))
                    break
                }
            }
            result.label = label.trimmingCharacters(in: .whitespaces)
        } else if rest.first == "." {
            var part = String(rest.dropFirst())
            if let range = part.range(of: "reactionButton:") {
                result.subLabel = String(part[range.upperBound...])
                part = "reactionButton"
            }
            result.part = part
        }
        return result
    }

    private static func normalize(_ text: String) -> String {
        let components = text.lowercased().components(separatedBy: .whitespacesAndNewlines).filter { !$0.isEmpty }
        return components.joined(separator: " ")
    }

    /// 2 for the same text, 1 for a prefix, nil otherwise.
    private static func match(_ label: String?, _ query: String) -> Int? {
        guard let label else {
            return nil
        }
        let normalizedLabel = normalize(label)
        let normalizedQuery = normalize(query)
        if normalizedLabel.isEmpty || normalizedQuery.isEmpty {
            return nil
        }
        if normalizedLabel == normalizedQuery {
            return 2
        }
        if normalizedLabel.hasPrefix(normalizedQuery) {
            return 1
        }
        return nil
    }

    // MARK: - Views

    private func isVisible(_ view: UIView) -> Bool {
        return !view.isHidden && view.alpha > 0.01
    }

    /// Visits `view` and its visible subviews, topmost first; `f` returns false to stop.
    @discardableResult
    private func walk(_ view: UIView, _ f: (UIView) -> Bool) -> Bool {
        guard self.isVisible(view) else {
            return true
        }
        if !f(view) {
            return false
        }
        for subview in view.subviews.reversed() {
            if !self.walk(subview, f) {
                return false
            }
        }
        return true
    }

    private func windowFrame(_ view: UIView) -> CGRect? {
        guard let window = view.window else {
            return nil
        }
        let frame = view.convert(view.bounds, to: nil)
        guard frame.width > 0.5, frame.height > 0.5, frame.intersects(window.bounds) else {
            return nil
        }
        return frame
    }

    /// Everything under `roots` whose accessibility label matches `query`: labelled views (node-backed ones report
    /// their node's label) and the `UIAccessibilityElement`s of component views (tabs, bar buttons).
    private func labelMatches(_ query: String, in roots: [UIView], onlyElements: Bool = false) -> [Candidate] {
        var candidates: [Candidate] = []
        var order = 0
        for root in roots {
            self.walk(root) { view in
                order += 1
                if let score = Self.match(view.accessibilityLabel, query), let frame = self.windowFrame(view) {
                    if view.isAccessibilityElement || !onlyElements {
                        candidates.append(Candidate(view: view, frame: frame, kind: "\(type(of: view)) \"\(view.accessibilityLabel ?? "")\"", score: score * 2 + (view.isAccessibilityElement ? 1 : 0), order: order))
                    }
                }
                if let elements = view.accessibilityElements {
                    for element in elements {
                        guard let element = element as? UIAccessibilityElement else {
                            continue
                        }
                        order += 1
                        guard let score = Self.match(element.accessibilityLabel, query), let window = view.window else {
                            continue
                        }
                        var frame: CGRect
                        if !element.accessibilityFrameInContainerSpace.isNull && !element.accessibilityFrameInContainerSpace.isEmpty {
                            frame = view.convert(element.accessibilityFrameInContainerSpace, to: nil)
                        } else {
                            frame = element.accessibilityFrame
                        }
                        guard frame.width > 0.5, frame.height > 0.5, frame.intersects(window.bounds) else {
                            continue
                        }
                        candidates.append(Candidate(view: view, frame: frame, kind: "\(type(of: view)) element \"\(element.accessibilityLabel ?? "")\"", score: score * 2 + 1, order: order))
                    }
                }
                return true
            }
        }
        return candidates.sorted(by: { lhs, rhs in
            if lhs.score != rhs.score {
                return lhs.score > rhs.score
            }
            return lhs.order < rhs.order
        })
    }

    private func nodeMatches<T: ASDisplayNode>(_ type: T.Type, in roots: [UIView], where predicate: (T) -> Int?) -> [Candidate] {
        var candidates: [Candidate] = []
        var order = 0
        for root in roots {
            self.walk(root) { view in
                order += 1
                if let node = view.asyncdisplaykit_node as? T, let score = predicate(node), let frame = self.windowFrame(view) {
                    candidates.append(Candidate(view: view, frame: frame, kind: "\(T.self)", score: score, order: order))
                }
                return true
            }
        }
        return candidates.sorted(by: { lhs, rhs in
            if lhs.score != rhs.score {
                return lhs.score > rhs.score
            }
            return lhs.order < rhs.order
        })
    }

    private func viewMatches<T: UIView>(_ type: T.Type, in roots: [UIView], where predicate: (T) -> Int?) -> [Candidate] {
        var candidates: [Candidate] = []
        var order = 0
        for root in roots {
            self.walk(root) { view in
                order += 1
                if let typed = view as? T, let score = predicate(typed), let frame = self.windowFrame(view) {
                    candidates.append(Candidate(view: view, frame: frame, kind: "\(T.self)", score: score, order: order))
                }
                return true
            }
        }
        return candidates.sorted(by: { lhs, rhs in
            if lhs.score != rhs.score {
                return lhs.score > rhs.score
            }
            return lhs.order < rhs.order
        })
    }

    private func allRoots() -> [UIView] {
        return self.windows()
    }

    private func target(_ name: String, from candidate: Candidate) -> OfflineDemoResolvedTarget {
        return OfflineDemoResolvedTarget(name: name, view: candidate.view, frame: candidate.frame, kind: candidate.kind)
    }

    private func target(_ name: String, view: UIView, kind: String) throws -> OfflineDemoResolvedTarget {
        guard let frame = self.windowFrame(view) else {
            throw OfflineDemoTargetError(description: "\(name): \(kind) is not on screen")
        }
        return OfflineDemoResolvedTarget(name: name, view: view, frame: frame, kind: kind)
    }

    private func navigationBarView(of controller: ViewController?) -> UIView? {
        if let chatList = controller as? ChatListControllerImpl {
            return (chatList.navigationBarTransitionSource as? ChatListNavigationBar.View)
        }
        return controller?.navigationBar?.view
    }

    private func navigationBarComponentView(of controller: ViewController?) -> NavigationBarComponent.View? {
        if let chatList = controller as? ChatListControllerImpl {
            return ((chatList.navigationBarTransitionSource as? ChatListNavigationBar.View)?.headerContent.view as? ChatListHeaderComponent.View)?.navigationBarComponentView
        }
        guard let barView = controller?.navigationBar?.view else {
            return nil
        }
        var result: NavigationBarComponent.View?
        self.walk(barView) { view in
            if let view = view as? NavigationBarComponent.View {
                result = view
                return false
            }
            return true
        }
        return result
    }

    // MARK: - Resolution

    /// business_links: window rects of the in-app browser page's elements by CSS selector (`webEval` measures them).
    static var webRects: [String: CGRect] = [:]

    /// The in-app browser's page on screen (the topmost visible WKWebView of any window), or nil.
    static func currentWebView() -> WKWebView? {
        func find(_ view: UIView) -> WKWebView? {
            if let web = view as? WKWebView, web.window != nil, !web.isHidden {
                return web // (the browser keeps its page transparent until it has loaded, then fades it in)
            }
            if view.isHidden || view.alpha < 0.01 {
                return nil
            }
            for subview in view.subviews.reversed() {
                if let found = find(subview) {
                    return found
                }
            }
            return nil
        }
        let windows = UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.flatMap { $0.windows }
        for window in windows.reversed() where !window.isHidden {
            if let found = find(window) {
                return found
            }
        }
        return nil
    }

    /// saved_tags: the chat's tag chip strip, when it is on screen.
    /// profile_badge: the chat list row titled `title` (no hit test: the row is looked for while a transition covers it).
    func chatListRowView(titled title: String) -> UIView? {
        guard let listNode = self.chatListController?.demoChatListNode else {
            return nil
        }
        var best: (view: UIView, score: Int)?
        listNode.forEachItemNode { node in
            guard let itemNode = node as? ChatListItemNode, let text = itemNode.titleNode.currentText?.string else {
                return
            }
            if let score = Self.match(text, title), score > (best?.score ?? 0) {
                best = (itemNode.view, score)
            }
        }
        return best?.view
    }

    func searchTagsPanel() -> ChatSearchTitleAccessoryPanelNode? {
        var found: ChatSearchTitleAccessoryPanelNode?
        for root in self.allRoots() {
            self.walk(root) { view in
                if found == nil, let node = view.asyncdisplaykit_node as? ChatSearchTitleAccessoryPanelNode {
                    found = node
                }
                return found == nil
            }
        }
        return found
    }

    /// saved_tags: a tag by its customEmoji name in the profile.
    static func demoTagReaction(_ name: String) -> MessageReaction.Reaction? {
        // infinite_reactions: also an installed pack's item by its manifest name
        return (TelegramOfflineDemo.customEmojiFileIds[name] ?? TelegramOfflineDemo.emojiPackItemNames[name]).map { .custom($0) }
    }

    func resolve(_ name: String) throws -> OfflineDemoResolvedTarget {
        let parsed = self.parse(name)
        switch parsed.family {
        case "chatList":
            return try self.resolveChatList(name, parsed)
        case "chat":
            return try self.resolveChat(name, parsed)
        case "composer":
            return try self.resolveComposer(name, parsed)
        case "contextMenu":
            return try self.resolveContextMenu(name, parsed)
        case "reactions":
            return try self.resolveReactions(name, parsed)
        case "searchTags":
            // saved_tags: the chat's tag chip strip, searchTags.item:<customEmoji name>
            guard parsed.element == "item", let label = parsed.label else {
                throw OfflineDemoTargetError(description: "\(name): unknown searchTags element (item:<name>)")
            }
            guard let panel = self.searchTagsPanel() else {
                throw OfflineDemoTargetError(description: "\(name): no tag strip on screen")
            }
            guard let reaction = OfflineDemoTargets.demoTagReaction(label), let chip = panel.demoItemView(reaction: reaction) else {
                throw OfflineDemoTargetError(description: "\(name): no chip \(label) (\(panel.demoItemCount) chips)")
            }
            return try self.target(name, view: chip, kind: "tag chip")
        case "sendMenu":
            // effects: the send-options screen's own Send button
            guard parsed.element == "send" else {
                throw OfflineDemoTargetError(description: "\(name): unknown sendMenu element (send)")
            }
            guard let button = ChatSendMessageContextScreenDemo.sendButton, button.window != nil, !button.isHidden else {
                throw OfflineDemoTargetError(description: "\(name): no send-options screen on screen")
            }
            return try self.target(name, view: button, kind: "send-options Send")
        case "effectPicker":
            return try self.resolveEffectPicker(name, parsed)
        case "nav":
            return try self.resolveNavigation(name, parsed)
        case "videoChat":
            // emoji_status (DECISIONS 60): a row of the video chat sheet on top, videoChat.participant:<name> (the
            // PeerListItemComponent row's accessibility label is the participant's name)
            guard let top = self.topController, top.isViewLoaded else {
                throw OfflineDemoTargetError(description: "\(name): no screen on top")
            }
            return try self.resolveByLabel(name, parsed, roots: [top.view], onlyElements: false)
        case "profile", "settings":
            return try self.resolveProfile(name, parsed)
        case "sheet", "alert", "tabBar":
            if parsed.family == "sheet", parsed.element == "send" {
                let sheetRoots = Array(self.allRoots().reversed())
                if let best = self.labelMatches("AI Editor Send", in: sheetRoots, onlyElements: true).first {
                    return self.target(name, from: best)
                }
            }
            return try self.resolveByLabel(name, parsed, roots: Array(self.allRoots().reversed()), onlyElements: false)
        case "web":
            // business_links: an element of the in-app browser's page, measured ahead by the runner's webEval
            let selector = parsed.label ?? "#cta"
            guard let webView = OfflineDemoTargets.currentWebView(), let frame = OfflineDemoTargets.webRects[selector] else {
                throw OfflineDemoTargetError(description: "\(name): '\(selector)' not measured on a page on screen (run webEval first)")
            }
            return OfflineDemoResolvedTarget(name: name, view: webView, frame: frame, kind: "web element \(selector)")
        case "chatbots":
            return try self.resolveChatbots(name, parsed)
        case "todo":
            // todo: the checklist composer's glass ✓ (Send) at its top-right (no "Send" word in the glass header)
            guard parsed.element == "done" else {
                throw OfflineDemoTargetError(description: "\(name): unknown todo element (done)")
            }
            for root in self.allRoots().reversed() {
                if let done = offlineDemoComposeTodoDoneButton(in: root), done.window != nil {
                    return try self.target(name, view: done, kind: "checklist done")
                }
            }
            throw OfflineDemoTargetError(description: "\(name): no checklist composer on screen")
        case "quickReplies":
            return try self.resolveQuickReplies(name, parsed)
        case "emoji":
            return try self.resolveEmoji(name, parsed)
        case "keyboard":
            throw OfflineDemoTargetError(description: "\(name): the software keyboard is never shown in a take (keyboard.key is not supported)")
        case "status":
            // emoji_status: status.item:<customEmoji or pack item name>, an item of an emoji grid on screen (the status
            // picker) wholly inside its visible area (a file listed twice resolves to the copy in view)
            guard parsed.element == "item", let label = parsed.label, let fileId = TelegramOfflineDemo.customEmojiFileIds[label] ?? TelegramOfflineDemo.emojiPackItemNames[label] else {
                throw OfflineDemoTargetError(description: "\(name): status.item:<customEmoji name>")
            }
            for root in self.allRoots().reversed() {
                for pager in OfflineDemoTargets.views(in: root, where: { $0 is EmojiPagerContentComponent.View }) {
                    if let pagerView = pager as? EmojiPagerContentComponent.View, pagerView.window != nil, let frame = pagerView.demoVisibleItemFrame(fileId: fileId) {
                        return OfflineDemoResolvedTarget(name: name, view: pagerView, frame: pagerView.convert(frame, to: nil), kind: "emoji grid item \(label)")
                    }
                }
            }
            throw OfflineDemoTargetError(description: "\(name): the item is not in view in an emoji grid")
        case "studio":
            // peer_colors: the colour studio's swatches (studio.name:rXcY, studio.profile:rXcY) and the zoomed avatar
            guard let studio = OfflineDemoPeerColorStudio.current, let view = studio.target(element: parsed.element, label: parsed.label), view.window != nil else {
                throw OfflineDemoTargetError(description: "\(name): no such studio control on screen")
            }
            return try self.target(name, view: view, kind: "studio \(parsed.element) \(parsed.label ?? "")")
        case "editor":
            // rich_formatting: the article editor: editor.toolbar:<add|list|table|attach|emoji>, editor.send, editor.ai,
            // editor.document
            guard let editor = RichTextAttachmentScreen.demoCurrent, editor.isNodeLoaded, editor.view.window != nil else {
                throw OfflineDemoTargetError(description: "\(name): no article editor on screen")
            }
            let key: String
            switch parsed.element {
            case "toolbar":
                key = parsed.label ?? ""
            case "", "document":
                key = "document"
            default:
                key = parsed.element
            }
            guard let view = editor.demoView(key), view.window != nil else {
                throw OfflineDemoTargetError(description: "\(name): the editor has no \(key) (a selection swaps the toolbar)")
            }
            return try self.target(name, view: view, kind: "editor \(key)")
        default:
            return try self.resolveByLabel(name, parsed, roots: self.allRoots(), onlyElements: false)
        }
    }

    private func resolveByLabel(_ name: String, _ parsed: Name, roots: [UIView], onlyElements: Bool) throws -> OfflineDemoResolvedTarget {
        guard let label = parsed.label ?? (parsed.element.isEmpty ? nil : parsed.element) else {
            throw OfflineDemoTargetError(description: "\(name): no label to look for")
        }
        let candidates = self.labelMatches(label, in: roots, onlyElements: onlyElements)
        guard let best = candidates.first else {
            throw OfflineDemoTargetError(description: "\(name): nothing on screen is labelled \"\(label)\"")
        }
        return self.target(name, from: best)
    }

    private func resolveChatList(_ name: String, _ parsed: Name) throws -> OfflineDemoResolvedTarget {
        guard let chatList = self.chatListController else {
            throw OfflineDemoTargetError(description: "\(name): no chat list")
        }
        switch parsed.element {
        case "row":
            guard let label = parsed.label, let listNode = chatList.demoChatListNode else {
                throw OfflineDemoTargetError(description: "\(name): the chat list is not loaded")
            }
            var best: (node: ChatListItemNode, frame: CGRect, title: String, score: Int)?
            listNode.forEachItemNode { node in
                guard let itemNode = node as? ChatListItemNode else {
                    return
                }
                var titles: [String] = []
                if let title = itemNode.titleNode.currentText?.string {
                    titles.append(title)
                }
                if let item = itemNode.item, case let .peer(data) = item.content, let peer = data.peer.chatMainPeer {
                    titles.append(peer.compactDisplayTitle)
                    if case let .user(user) = peer {
                        titles.append([user.firstName, user.lastName].compactMap { $0 }.joined(separator: " "))
                    }
                }
                let score = titles.compactMap { Self.match($0, label) }.max()
                guard let score, score > (best?.score ?? 0), let frame = self.windowFrame(itemNode.view), let window = itemNode.view.window else {
                    return
                }
                // A row under the header is not tappable: the hit test must land in the row.
                let center = CGPoint(x: frame.midX, y: frame.midY)
                guard let hit = window.hitTest(center, with: nil), hit.isDescendant(of: itemNode.view) else {
                    return
                }
                best = (itemNode, frame, titles.first ?? label, score)
            }
            guard let best else {
                throw OfflineDemoTargetError(description: "\(name): no visible chat list row titled \"\(label)\"")
            }
            return OfflineDemoResolvedTarget(name: name, view: best.node.view, frame: best.frame, kind: "ChatListItemNode \"\(best.title)\"")
        case "folder":
            guard let label = parsed.label else {
                throw OfflineDemoTargetError(description: "\(name): which folder?")
            }
            guard let tabsView = chatList.demoFolderTabsView else {
                throw OfflineDemoTargetError(description: "\(name): the folder tabs are not on screen")
            }
            var candidates = self.labelMatches(label, in: [tabsView])
            if candidates.isEmpty && Self.normalize(label) == "all" {
                candidates = self.labelMatches("All Chats", in: [tabsView])
            }
            guard let best = candidates.first else {
                throw OfflineDemoTargetError(description: "\(name): no folder tab titled \"\(label)\"")
            }
            return self.target(name, from: best)
        case "newMessage", "compose":
            if let headerView = (chatList.navigationBarTransitionSource as? ChatListNavigationBar.View)?.headerContent.view as? ChatListHeaderComponent.View, let button = headerView.rightButtonViews[AnyHashable("compose")] {
                return try self.target(name, view: button, kind: "compose button")
            }
            return try self.resolveByLabel(name, Name(family: "nav", element: "button", label: "New Message"), roots: [self.navigationBarView(of: chatList)].compactMap { $0 }, onlyElements: false)
        case "search":
            guard let placeholder = (chatList.navigationBarTransitionSource as? ChatListNavigationBar.View)?.searchContentNode?.placeholderNode else {
                throw OfflineDemoTargetError(description: "\(name): the search field is not on screen")
            }
            return try self.target(name, view: placeholder.view, kind: "SearchBarPlaceholderNode")
        default:
            return try self.resolveByLabel(name, parsed, roots: [chatList.view], onlyElements: false)
        }
    }

    /// The visible messages of the current chat, newest first (`chat.message[0]`).
    func visibleMessages() -> [(node: ChatMessageItemView, index: EngineMessage.Index, text: String, id: EngineMessage.Id)] {
        guard let chat = self.currentChat else {
            return []
        }
        var result: [(node: ChatMessageItemView, index: EngineMessage.Index, text: String, id: EngineMessage.Id)] = []
        chat.chatDisplayNode.historyNode.forEachVisibleMessageItemNode { itemNode in
            guard let item = itemNode.item else {
                return
            }
            result.append((itemNode, item.message.index, item.message.text, item.message.id))
        }
        return result.sorted(by: { $0.index > $1.index })
    }

    /// The band of the chat between the navigation bar and the input panel, in window coordinates.
    private func chatVisibleBand(_ chat: ChatControllerImpl, window: UIWindow) -> CGRect {
        var band = window.bounds
        if let bar = chat.navigationBar?.view, let frame = self.windowFrame(bar) {
            band = CGRect(x: band.minX, y: frame.maxY, width: band.width, height: max(0.0, band.maxY - frame.maxY))
        }
        if let panel = chat.chatDisplayNode.textInputPanelNode?.view, let frame = self.windowFrame(panel) {
            band = CGRect(x: band.minX, y: band.minY, width: band.width, height: max(0.0, frame.minY - band.minY))
        }
        return band
    }

    private func resolveChat(_ name: String, _ parsed: Name) throws -> OfflineDemoResolvedTarget {
        guard let chat = self.currentChat, let window = chat.view.window else {
            throw OfflineDemoTargetError(description: "\(name): no chat on screen")
        }
        switch parsed.element {
        case "translateBar", "translateMenu":
            // translations: the translate panel's button / its ⋯
            guard let panelView = OfflineDemoTargets.views(in: chat.view, where: { $0.asyncdisplaykit_node is ChatTranslationPanelDemoControls && $0.window != nil }).first, let panel = panelView.asyncdisplaykit_node as? ChatTranslationPanelDemoControls else {
                throw OfflineDemoTargetError(description: "\(name): no translate panel in the chat")
            }
            let node = parsed.element == "translateBar" ? panel.demoButtonNode : panel.demoMoreButtonNode
            guard let frame = self.windowFrame(node.view), frame.width > 1.0 else {
                throw OfflineDemoTargetError(description: "\(name): the panel's control is not laid out")
            }
            return OfflineDemoResolvedTarget(name: name, view: node.view, frame: frame, kind: "translate panel \(parsed.element)")
        case "adClose":
            // no_ads: the sponsored message's ✕
            var button: UIView?
            var seen: [String] = []
            for message in self.visibleMessages() {
                let node = message.node
                let isAd = node.item?.message.adAttribute != nil
                seen.append("\(type(of: node))\(isAd ? "(ad)" : "")")
                if button == nil, isAd, let bubble = node as? ChatMessageBubbleItemNode, let view = bubble.demoAdCloseButtonView, view.window != nil {
                    button = view
                }
            }
            guard let button else {
                throw OfflineDemoTargetError(description: "\(name): no sponsored message with a ✕ on screen (\(seen.joined(separator: ", ")))")
            }
            // 13.2: the ✕ is the top of the side capsule (✕ over ⋯) right of the ad
            let resolved = try self.target(name, view: button, kind: "ad close button")
            let frame = resolved.frame
            return resolved.withFrame(CGRect(x: frame.minX, y: frame.minY, width: frame.width, height: min(frame.height, frame.width)))
        case "message":
            let messages = self.visibleMessages()
            var found: (node: ChatMessageItemView, index: EngineMessage.Index, text: String, id: EngineMessage.Id)?
            if let index = parsed.index {
                guard index >= 0 && index < messages.count else {
                    throw OfflineDemoTargetError(description: "\(name): only \(messages.count) messages are visible")
                }
                found = messages[index]
            } else if let label = parsed.label {
                found = messages.first(where: { Self.match($0.text, label) != nil })
                if found == nil {
                    found = messages.first(where: { Self.normalize($0.text).contains(Self.normalize(label)) })
                }
                guard found != nil else {
                    throw OfflineDemoTargetError(description: "\(name): no visible message starting with \"\(label)\" (visible: \(messages.map { "\"\($0.text.prefix(24))\"" }.joined(separator: ", ")))")
                }
            } else {
                found = messages.first
            }
            guard let message = found else {
                throw OfflineDemoTargetError(description: "\(name): no messages are visible")
            }
            if parsed.part == "reactionButton" {
                guard let emoji = parsed.subLabel, !emoji.isEmpty else {
                    throw OfflineDemoTargetError(description: "\(name): which reaction?")
                }
                // infinite_reactions: a custom-emoji reaction by its customEmoji name
                guard let iconView = message.node.targetReactionView(value: OfflineDemoTargets.demoTagReaction(emoji) ?? .builtin(emoji)) else {
                    throw OfflineDemoTargetError(description: "\(name): the message has no \(emoji) reaction button")
                }
                var button: UIView = iconView
                while let superview = button.superview, !(button is ReactionButtonAsyncNode) {
                    button = superview
                }
                return try self.target(name, view: button, kind: "ReactionButtonAsyncNode \(emoji)")
            }
            if parsed.part == "transcribe" {
                // voice_to_text: the voice / round video's →A button
                guard let button = OfflineDemoTargets.views(in: message.node.view, where: { String(reflecting: type(of: $0)).contains("AudioTranscriptionButtonComponent.View") && !$0.isHidden && $0.alpha > 0.01 }).first else {
                    throw OfflineDemoTargetError(description: "\(name): the message \"\(message.text.prefix(24))\" id=\(message.id.id) has no transcribe button")
                }
                return try self.target(name, view: button, kind: "transcribe button id=\(message.id.id)")
            }
            let frame = message.node.view.convert(message.node.contentFrame(), to: nil)
            let visible = frame.intersection(self.chatVisibleBand(chat, window: window))
            guard !visible.isNull, visible.height >= 8.0, visible.width >= 8.0 else {
                throw OfflineDemoTargetError(description: "\(name): the message \"\(message.text.prefix(24))\" is not in the visible band (\(frame))")
            }
            return OfflineDemoResolvedTarget(name: name, view: message.node.view, frame: visible, kind: "\(type(of: message.node)) \"\(message.text.prefix(24))\" id=\(message.id.id)")
        case "historyMessage":
            // faster_download: the n-th message from the newest of the loaded history (not of the visible ones), its
            // file's round download button (fileButton) or its video chip (mediaButton: the chip's download icon)
            guard let view = chat.chatDisplayNode.historyNode.originalHistoryView else {
                throw OfflineDemoTargetError(description: "\(name): the chat has no history view")
            }
            let ids = view.entries.reversed().filter { !$0.message.media.contains(where: { $0 is TelegramMediaAction }) }.map { $0.message.id }
            let n = parsed.index ?? 0
            guard n >= 0 && n < ids.count else {
                throw OfflineDemoTargetError(description: "\(name): the chat has \(ids.count) messages")
            }
            var itemNode: ChatMessageItemView?
            chat.chatDisplayNode.historyNode.forEachVisibleMessageItemNode { node in
                if node.item?.message.id == ids[n] {
                    itemNode = node
                }
            }
            guard let node = itemNode else {
                throw OfflineDemoTargetError(description: "\(name): message id=\(ids[n].id) is not laid out")
            }
            switch parsed.part {
            case "fileButton":
                guard let button = OfflineDemoTargets.views(in: node.view, where: { ($0.asyncdisplaykit_node.map { String(reflecting: type(of: $0)).contains("SemanticStatusNode") } ?? false) && $0.window != nil && !$0.isHidden && $0.alpha > 0.01 }).first else {
                    throw OfflineDemoTargetError(description: "\(name): the message has no file button")
                }
                return try self.target(name, view: button, kind: "file button id=\(ids[n].id)")
            case "mediaButton":
                guard let badge = OfflineDemoTargets.views(in: node.view, where: { ($0.asyncdisplaykit_node.map { String(reflecting: type(of: $0)).contains("ChatMessageInteractiveMediaBadge") } ?? false) && $0.window != nil && !$0.isHidden && $0.alpha > 0.01 }).first, let frame = self.windowFrame(badge) else {
                    throw OfflineDemoTargetError(description: "\(name): the message has no media chip")
                }
                // the chip's download icon is its leading square
                let icon = CGRect(x: frame.minX, y: frame.minY, width: min(frame.width, frame.height), height: frame.height)
                return OfflineDemoResolvedTarget(name: name, view: badge, frame: icon, kind: "media chip id=\(ids[n].id)")
            default:
                let frame = node.view.convert(node.contentFrame(), to: nil)
                return OfflineDemoResolvedTarget(name: name, view: node.view, frame: frame, kind: "\(type(of: node)) id=\(ids[n].id)")
            }
        case "history", "list":
            return try self.target(name, view: chat.chatDisplayNode.historyNode.view, kind: "history")
        case "callPanel":
            // emoji_status (DECISIONS 60): the chat's "Video Chat · N participants · JOIN" bar — chat.callPanel (or
            // chat.callPanel.join) = its JOIN pill, the panel's only HighlightableButtonNode; chat.callPanel:bar = the whole bar
            guard let panel = OfflineDemoTargets.views(in: chat.view, where: { String(reflecting: type(of: $0)).contains("GroupCallHeaderPanelComponent.View") && $0.window != nil && !$0.isHidden && $0.alpha > 0.01 }).first else {
                throw OfflineDemoTargetError(description: "\(name): no video chat bar in the chat")
            }
            if parsed.label == "bar" {
                return try self.target(name, view: panel, kind: "video chat bar")
            }
            guard let join = OfflineDemoTargets.views(in: panel, where: { $0.asyncdisplaykit_node is HighlightableButtonNode && !$0.isHidden && $0.alpha > 0.01 && $0.bounds.width > 1.0 }).first else {
                throw OfflineDemoTargetError(description: "\(name): the video chat bar has no JOIN button")
            }
            return try self.target(name, view: join, kind: "video chat JOIN")
        case "botPause":
            // business_bots: the STOP / START pill of the "bot manages this chat" panel (the panel's widest small button)
            guard let panel = OfflineDemoTargets.views(in: chat.view, where: { String(reflecting: type(of: $0)).contains("ChatManagingBotTitlePanelComponent.View") }).first else {
                throw OfflineDemoTargetError(description: "\(name): no bot panel in the chat")
            }
            let buttons = OfflineDemoTargets.views(in: panel, where: { String(reflecting: type(of: $0)).contains("PlainButtonComponent.View") && $0.alpha > 0.01 && $0.bounds.width < panel.bounds.width * 0.5 })
            guard let pill = buttons.max(by: { $0.bounds.width < $1.bounds.width }) else {
                throw OfflineDemoTargetError(description: "\(name): the bot panel has no STOP button")
            }
            return try self.target(name, view: pill, kind: "bot STOP/START")
        default:
            return try self.resolveByLabel(name, parsed, roots: [chat.view], onlyElements: false)
        }
    }

    /// business_bots: the Chatbots screen — field (the bot search field), add (the found bot's ADD pill).
    private func resolveChatbots(_ name: String, _ parsed: Name) throws -> OfflineDemoResolvedTarget {
        guard let top = self.topController, top.isViewLoaded, String(describing: type(of: top)).contains("ChatbotSetupScreen") else {
            throw OfflineDemoTargetError(description: "\(name): the Chatbots screen is not on top")
        }
        switch parsed.element {
        case "field":
            guard let field = OfflineDemoTargets.views(in: top.view, where: { String(reflecting: type(of: $0)).contains("ListTextFieldItemComponent.View") }).first else {
                throw OfflineDemoTargetError(description: "\(name): no bot field")
            }
            return try self.target(name, view: field, kind: "bot field")
        case "add":
            guard let row = OfflineDemoTargets.views(in: top.view, where: { String(reflecting: type(of: $0)).contains("ChatbotSearchResultItemComponent.View") }).first else {
                throw OfflineDemoTargetError(description: "\(name): no found bot")
            }
            let buttons = OfflineDemoTargets.views(in: row, where: { String(reflecting: type(of: $0)).contains("PlainButtonComponent.View") && $0.alpha > 0.01 && $0.bounds.width < row.bounds.width * 0.5 })
            guard let add = buttons.max(by: { $0.frame.maxX < $1.frame.maxX }) else {
                throw OfflineDemoTargetError(description: "\(name): the found bot has no ADD button")
            }
            return try self.target(name, view: add, kind: "bot ADD")
        default:
            throw OfflineDemoTargetError(description: "\(name): unknown chatbots element (field, add)")
        }
    }

    /// animated_emoji: the composer's emoji keyboard — `emoji.tile:<shortName>:<n | alt>` (a visible item of an installed
    /// pack, n 1-based) and `emoji.tab:<shortName>` (the pack's icon in the strip).
    private func resolveEmoji(_ name: String, _ parsed: Name) throws -> OfflineDemoResolvedTarget {
        guard let chat = self.currentChat else {
            throw OfflineDemoTargetError(description: "\(name): no chat on screen")
        }
        let label = parsed.label ?? ""
        if parsed.element == "tab" {
            guard let collectionId = TelegramOfflineDemo.emojiPackCollectionIds[label.lowercased()] else {
                throw OfflineDemoTargetError(description: "\(name): no installed pack '\(label)'")
            }
            for panel in OfflineDemoTargets.views(in: chat.view, where: { $0 is EntityKeyboardTopPanelComponent.View }) {
                if let item = (panel as? EntityKeyboardTopPanelComponent.View)?.demoItemView(id: AnyHashable(collectionId)), item.window != nil, !item.isHidden {
                    return try self.target(name, view: item, kind: "emoji tab \(label)")
                }
            }
            throw OfflineDemoTargetError(description: "\(name): the pack's tab is not on screen")
        }
        guard parsed.element == "tile", let colon = label.firstIndex(of: ":") else {
            throw OfflineDemoTargetError(description: "\(name): unknown emoji element (tile:<pack>:<n|alt>, tab:<pack>)")
        }
        let pack = String(label[..<colon]).lowercased()
        let key = String(label[label.index(after: colon)...])
        guard let items = TelegramOfflineDemo.emojiPackItems[pack] else {
            throw OfflineDemoTargetError(description: "\(name): no installed pack '\(pack)'")
        }
        let item: (fileId: Int64, alt: String)?
        if let n = Int(key), n >= 1, n <= items.count {
            item = items[n - 1]
        } else {
            item = items.first(where: { $0.alt == key })
        }
        guard let fileId = item?.fileId else {
            throw OfflineDemoTargetError(description: "\(name): pack '\(pack)' has no item '\(key)'")
        }
        for pager in OfflineDemoTargets.views(in: chat.view, where: { $0 is EmojiPagerContentComponent.View }) {
            if let pagerView = pager as? EmojiPagerContentComponent.View, pagerView.window != nil, let frame = pagerView.demoItemFrame(fileId: fileId) {
                return OfflineDemoResolvedTarget(name: name, view: pagerView, frame: pagerView.convert(frame, to: nil), kind: "emoji tile \(pack):\(key)")
            }
        }
        throw OfflineDemoTargetError(description: "\(name): the item is not on screen in the emoji keyboard")
    }

    /// quick_replies: the composer's "/" panel — row:/name (the shortcut's row), list (the middle of the visible rows).
    private func resolveQuickReplies(_ name: String, _ parsed: Name) throws -> OfflineDemoResolvedTarget {
        guard let chat = self.currentChat, let window = chat.view.window else {
            throw OfflineDemoTargetError(description: "\(name): no chat on screen")
        }
        // rows behind the composer are not touchable: the visible panel ends at the composer's top
        var bottom = window.bounds.height
        if let panel = chat.chatDisplayNode.textInputPanelNode, panel.view.window != nil {
            bottom = panel.view.convert(panel.view.bounds, to: window).minY
        }
        var rows: [(view: UIView, prefix: String, frame: CGRect)] = []
        for view in OfflineDemoTargets.views(in: chat.view, where: { $0.asyncdisplaykit_node is ChatListItemNode }) {
            guard let node = view.asyncdisplaykit_node as? ChatListItemNode, let item = node.item, case let .peer(peerData) = item.content, let prefix = peerData.customMessageListData?.commandPrefix else {
                continue
            }
            let full = view.convert(view.bounds, to: window)
            let frame = full.intersection(CGRect(x: 0.0, y: 0.0, width: window.bounds.width, height: bottom))
            guard !frame.isNull, frame.height > full.height * 0.5 else {
                continue
            }
            rows.append((view, prefix, frame))
        }
        switch parsed.element {
        case "row":
            guard let label = parsed.label else {
                throw OfflineDemoTargetError(description: "\(name): row needs a label (row:/name)")
            }
            let wanted = label.hasPrefix("/") ? label : "/" + label
            guard let row = rows.first(where: { $0.prefix.lowercased() == wanted.lowercased() }) else {
                throw OfflineDemoTargetError(description: "\(name): no visible row \(wanted) (visible: \(rows.map { $0.prefix }))")
            }
            return OfflineDemoResolvedTarget(name: name, view: row.view, frame: row.frame, kind: "quick reply \(row.prefix)")
        case "list":
            guard !rows.isEmpty else {
                throw OfflineDemoTargetError(description: "\(name): the panel shows no rows")
            }
            let union = rows.dropFirst().reduce(rows[0].frame) { $0.union($1.frame) }
            let visible = union.intersection(window.bounds)
            return OfflineDemoResolvedTarget(name: name, view: rows[0].view, frame: visible, kind: "quick replies list")
        default:
            throw OfflineDemoTargetError(description: "\(name): unknown quickReplies element (row:/name, list)")
        }
    }

    /// Every view under `root` (depth first, `root` included) that `predicate` accepts.
    static func views(in root: UIView, where predicate: (UIView) -> Bool) -> [UIView] {
        var result: [UIView] = []
        func walk(_ view: UIView) {
            if predicate(view) {
                result.append(view)
            }
            for subview in view.subviews {
                walk(subview)
            }
        }
        walk(root)
        return result
    }

    private func resolveComposer(_ name: String, _ parsed: Name) throws -> OfflineDemoResolvedTarget {
        guard let chat = self.currentChat, let panel = chat.chatDisplayNode.textInputPanelNode else {
            throw OfflineDemoTargetError(description: "\(name): no composer on screen")
        }
        switch parsed.element {
        case "input", "field", "text":
            return try self.target(name, view: panel.textInputNodeClippingContainer, kind: "text input")
        case "send":
            guard panel.sendActionButtons.sendContainerNode.alpha > 0.01 else {
                throw OfflineDemoTargetError(description: "\(name): the send button is not shown (the composer is empty?)")
            }
            return try self.target(name, view: panel.sendActionButtons.sendButton.view, kind: "send button")
        case "attach", "attachment":
            return try self.target(name, view: panel.attachmentButton, kind: "attachment button")
        case "sticker", "stickers":
            guard let frame = panel.frameForStickersButton() else {
                throw OfflineDemoTargetError(description: "\(name): no stickers button in the composer")
            }
            return OfflineDemoResolvedTarget(name: name, view: panel.view, frame: panel.view.convert(frame, to: nil), kind: "stickers button")
        case "emoji":
            guard let frame = panel.frameForEmojiButton() ?? panel.frameForStickersButton() else {
                throw OfflineDemoTargetError(description: "\(name): no emoji button in the composer")
            }
            return OfflineDemoResolvedTarget(name: name, view: panel.view, frame: panel.view.convert(frame, to: nil), kind: "emoji button")
        case "keyboard", "keyboardToggle":
            // animated_emoji: the in-field toggle back to the keyboard while the emoji keyboard is up
            guard let frame = panel.frameForAccessoryButton(.input(isEnabled: true, inputMode: .keyboard)) ?? panel.frameForAccessoryButton(.input(isEnabled: false, inputMode: .keyboard)) else {
                throw OfflineDemoTargetError(description: "\(name): no keyboard toggle in the composer (is the emoji keyboard up?)")
            }
            return OfflineDemoResolvedTarget(name: name, view: panel.view, frame: panel.view.convert(frame, to: nil), kind: "keyboard toggle")
        case "ai":
            // ai_compose: the ✨ button in the attachment pill (shown from the field's third line)
            guard let aiButton = panel.demoAIButton, aiButton.window != nil, aiButton.alpha > 0.01, !aiButton.isHidden else {
                throw OfflineDemoTargetError(description: "\(name): no AI button in the composer (the field is under three lines?)")
            }
            return try self.target(name, view: aiButton, kind: "AI button")
        case "expand":
            // rich_formatting: the expand button opening the article editor
            guard let button = panel.demoExpandButton, button.window != nil, button.alpha > 0.01, !button.isHidden else {
                throw OfflineDemoTargetError(description: "\(name): no expand button in the composer (the field is under three lines?)")
            }
            return try self.target(name, view: button, kind: "expand button")
        case "mic", "microphone", "camera":
            guard let micButton = panel.micButton, micButton.alpha > 0.01 else {
                throw OfflineDemoTargetError(description: "\(name): the microphone button is not shown")
            }
            return try self.target(name, view: micButton, kind: "mic button")
        default:
            return try self.resolveByLabel(name, parsed, roots: [panel.view], onlyElements: false)
        }
    }

    private func resolveContextMenu(_ name: String, _ parsed: Name) throws -> OfflineDemoResolvedTarget {
        guard let label = parsed.label else {
            throw OfflineDemoTargetError(description: "\(name): which item?")
        }
        let roots = self.allRoots()
        let candidates = self.nodeMatches(ContextControllerActionsListActionItemNode.self, in: roots, where: { node in
            return Self.match(node.accessibilityLabel, label)
        })
        if let best = candidates.first {
            return self.target(name, from: best).withFrame(best.frame, kind: "ContextControllerActionsListActionItemNode \"\(label)\"")
        }
        let fallback = self.labelMatches(label, in: roots, onlyElements: true)
        guard let best = fallback.first else {
            throw OfflineDemoTargetError(description: "\(name): no menu item \"\(label)\" on screen")
        }
        return self.target(name, from: best)
    }

    private func resolveReactions(_ name: String, _ parsed: Name) throws -> OfflineDemoResolvedTarget {
        let roots = self.allRoots()
        switch parsed.element {
        case "item":
            guard let emoji = parsed.label else {
                throw OfflineDemoTargetError(description: "\(name): which reaction?")
            }
            var candidates = self.nodeMatches(ReactionNode.self, in: roots, where: { node in
                return (node.accessibilityLabel ?? "") == emoji ? 2 : nil
            })
            if candidates.isEmpty, let effectId = offlineDemoMessageEffectId(emoji) {
                // effects: the send-options screen's effect bar offers each effect as .custom(effect id)
                candidates = self.nodeMatches(ReactionNode.self, in: roots, where: { node in
                    if case let .custom(id) = node.demoReactionValue, id == effectId {
                        return 2
                    }
                    return nil
                })
            }
            if candidates.isEmpty, let tag = OfflineDemoTargets.demoTagReaction(emoji) {
                // saved_tags: a tag is a custom emoji of the profile (by its customEmoji name)
                candidates = self.nodeMatches(ReactionNode.self, in: roots, where: { node in
                    return node.demoReactionValue == tag ? 2 : nil
                })
            }
            guard let best = candidates.first else {
                throw OfflineDemoTargetError(description: "\(name): no \(emoji) in a reaction bar on screen")
            }
            return self.target(name, from: best).withFrame(best.frame, kind: "ReactionNode \(emoji)")
        case "tile":
            // infinite_reactions: an item of the expanded reaction panel, tile:<pack>:<n|alt> (an installed pack's
            // item, 1-based or by its name), wholly inside the panel's visible area
            let label = parsed.label ?? ""
            guard let colon = label.firstIndex(of: ":") else {
                throw OfflineDemoTargetError(description: "\(name): tile:<pack>:<n|name>")
            }
            let pack = String(label[..<colon]).lowercased()
            let key = String(label[label.index(after: colon)...])
            guard let items = TelegramOfflineDemo.emojiPackItems[pack] else {
                throw OfflineDemoTargetError(description: "\(name): no installed pack '\(pack)'")
            }
            let item: (fileId: Int64, alt: String)?
            if let n = Int(key), n >= 1, n <= items.count {
                item = items[n - 1]
            } else {
                item = items.first(where: { $0.alt == key }) ?? (TelegramOfflineDemo.emojiPackItemNames[key].flatMap { fileId in items.first(where: { $0.fileId == fileId }) })
            }
            guard let fileId = item?.fileId else {
                throw OfflineDemoTargetError(description: "\(name): pack '\(pack)' has no item '\(key)'")
            }
            for root in roots.reversed() {
                for pager in OfflineDemoTargets.views(in: root, where: { $0 is EmojiPagerContentComponent.View }) {
                    if let pagerView = pager as? EmojiPagerContentComponent.View, pagerView.window != nil, let frame = pagerView.demoItemFrame(fileId: fileId) {
                        return OfflineDemoResolvedTarget(name: name, view: pagerView, frame: pagerView.convert(frame, to: nil), kind: "reaction panel tile \(pack):\(key)")
                    }
                }
            }
            throw OfflineDemoTargetError(description: "\(name): the item is not on screen in the reaction panel")
        case "expand", "more", "showAll":
            let strings = self.context.sharedContext.currentPresentationData.with { $0 }.strings
            var bars: [UIView] = []
            for root in roots {
                self.walk(root) { view in
                    if view.asyncdisplaykit_node is ReactionContextNode {
                        bars.append(view)
                    }
                    return true
                }
            }
            guard !bars.isEmpty else {
                throw OfflineDemoTargetError(description: "\(name): no reaction bar on screen")
            }
            let candidates = self.labelMatches(strings.VoiceOver_Reactions_ShowAll, in: bars)
            guard let best = candidates.first else {
                throw OfflineDemoTargetError(description: "\(name): the reaction bar has no expand control")
            }
            return self.target(name, from: best)
        default:
            return try self.resolveByLabel(name, parsed, roots: roots, onlyElements: false)
        }
    }

    /// effects: the expanded effect picker — item:<emoji> an emoji effect's cell, sticker[n] the n-th sticker effect
    /// (0-based) under "Message Effects"; only a cell wholly inside the picker's visible area.
    private func resolveEffectPicker(_ name: String, _ parsed: Name) throws -> OfflineDemoResolvedTarget {
        let spec: String
        switch parsed.element {
        case "item":
            spec = parsed.label ?? ""
        case "sticker":
            spec = "sticker:\(parsed.index ?? 0)"
        default:
            throw OfflineDemoTargetError(description: "\(name): unknown effectPicker element (item:<emoji>, sticker[n])")
        }
        guard let effectId = offlineDemoMessageEffectId(spec), let fileId = TelegramOfflineDemo.messageEffectFileIds[effectId] else {
            throw OfflineDemoTargetError(description: "\(name): no seeded effect '\(spec)'")
        }
        for root in self.allRoots().reversed() {
            for pager in OfflineDemoTargets.views(in: root, where: { $0 is EmojiPagerContentComponent.View }) {
                guard let pagerView = pager as? EmojiPagerContentComponent.View, pagerView.window != nil, let frame = pagerView.demoItemFrame(fileId: fileId) else {
                    continue
                }
                let visible = pagerView.bounds
                guard visible.contains(CGRect(x: frame.midX, y: frame.minY + 1.0, width: 1.0, height: max(1.0, frame.height - 2.0))) else {
                    throw OfflineDemoTargetError(description: "\(name): the cell is not wholly in view (\(frame) in \(visible))")
                }
                return OfflineDemoResolvedTarget(name: name, view: pagerView, frame: pagerView.convert(frame, to: nil), kind: "effect picker \(spec)")
            }
        }
        throw OfflineDemoTargetError(description: "\(name): no effect picker with that cell on screen")
    }

    /// effects: an effectPicker tap done by the picker's own item action (its gesture skips an item still marked as a
    /// placeholder, which the seeded effect cells stay); true = performed.
    func tapEffectPickerItem(_ name: String) -> Bool {
        let parsed = self.parse(name)
        let spec = parsed.element == "sticker" ? "sticker:\(parsed.index ?? 0)" : (parsed.label ?? "")
        guard let effectId = offlineDemoMessageEffectId(spec), let fileId = TelegramOfflineDemo.messageEffectFileIds[effectId] else {
            return false
        }
        for root in self.allRoots().reversed() {
            for pager in OfflineDemoTargets.views(in: root, where: { $0 is EmojiPagerContentComponent.View }) {
                if let pagerView = pager as? EmojiPagerContentComponent.View, pagerView.window != nil, pagerView.demoTapItem(fileId: fileId) {
                    return true
                }
            }
        }
        return false
    }

    private func resolveNavigation(_ name: String, _ parsed: Name) throws -> OfflineDemoResolvedTarget {
        let top = self.topController
        let barView = self.navigationBarView(of: top)
        let componentView = self.navigationBarComponentView(of: top)
        switch parsed.element {
        case "back", "close":
            if let bar = top?.navigationBar as? NavigationBarNode, let window = bar.view.window, let frame = bar.backButtonFrame(in: window), frame.width > 0.5 {
                return OfflineDemoResolvedTarget(name: name, view: bar.view, frame: frame, kind: "NavigationBarNode back button")
            }
            if let backButton = componentView?.backButtonView, let frame = self.windowFrame(backButton) {
                return OfflineDemoResolvedTarget(name: name, view: backButton, frame: frame, kind: "\(type(of: backButton))")
            }
            if let barView {
                for label in ["Back", "Close"] {
                    if let best = self.labelMatches(label, in: [barView]).first {
                        return self.target(name, from: best)
                    }
                }
            }
            // A screen without a navigation bar (the Location card): its glass close (X) or back control is a labelled
            // button ("Close" / "Back", the standard navigation glyphs' VoiceOver names).
            if let top, top.isNodeLoaded {
                for label in ["Close", "Back"] {
                    if let best = self.labelMatches(label, in: [top.view]).first {
                        return self.target(name, from: best)
                    }
                }
            }
            throw OfflineDemoTargetError(description: "\(name): the screen on top (\(top.map { "\(type(of: $0))" } ?? "none")) has no back button")
        case "title":
            if let chat = top as? ChatControllerImpl, let titleView = chat.chatTitleView, let frame = self.windowFrame(titleView) {
                return OfflineDemoResolvedTarget(name: name, view: titleView, frame: frame, kind: "ChatNavigationBarTitleView")
            }
            if let bar = top?.navigationBar as? NavigationBarNode, let titleView = bar.titleView, let frame = self.windowFrame(titleView) {
                return OfflineDemoResolvedTarget(name: name, view: titleView, frame: frame, kind: "\(type(of: titleView))")
            }
            if let titleElement = componentView?.titleAccessibilityElement, let frame = self.windowFrame(titleElement) {
                return OfflineDemoResolvedTarget(name: name, view: titleElement, frame: frame, kind: "\(type(of: titleElement))")
            }
            throw OfflineDemoTargetError(description: "\(name): no title on the navigation bar")
        case "avatar":
            if let chat = top as? ChatControllerImpl {
                if let bar = chat.navigationBar as? NavigationBarNode, let item = chat.chatInfoNavigationButton?.buttonItem, let view = bar.rightButtonView(for: item), let frame = self.windowFrame(view) {
                    return OfflineDemoResolvedTarget(name: name, view: view, frame: frame, kind: "chat info button")
                }
                if let avatarNode = chat.avatarNode, let frame = self.windowFrame(avatarNode.view) {
                    return OfflineDemoResolvedTarget(name: name, view: avatarNode.view, frame: frame, kind: "ChatAvatarNavigationNode")
                }
            }
            if let barView {
                let strings = self.context.sharedContext.currentPresentationData.with { $0 }.strings
                if let best = self.labelMatches(strings.Conversation_ContextMenuOpenProfile, in: [barView]).first {
                    return self.target(name, from: best)
                }
            }
            throw OfflineDemoTargetError(description: "\(name): no avatar on the navigation bar")
        case "button":
            guard let label = parsed.label else {
                throw OfflineDemoTargetError(description: "\(name): which button?")
            }
            var roots: [UIView] = []
            if let barView {
                roots.append(barView)
            }
            if let componentView, !roots.contains(where: { componentView.isDescendant(of: $0) }) {
                roots.append(componentView)
            }
            guard !roots.isEmpty else {
                throw OfflineDemoTargetError(description: "\(name): the screen on top has no navigation bar")
            }
            if let best = self.labelMatches(label, in: roots).first {
                return self.target(name, from: best)
            }
            // A bar button item whose title is set but not mirrored as a label.
            if let top, let bar = top.navigationBar as? NavigationBarNode {
                let items = top.navigationItem.rightBarButtonItems ?? [top.navigationItem.rightBarButtonItem].compactMap { $0 }
                for item in items where Self.match(item.title ?? item.accessibilityLabel, label) != nil {
                    if let view = bar.rightButtonView(for: item) {
                        return try self.target(name, view: view, kind: "bar button \"\(item.title ?? "")\"")
                    }
                }
            }
            throw OfflineDemoTargetError(description: "\(name): no navigation bar button \"\(label)\"")
        default:
            return try self.resolveByLabel(name, parsed, roots: [barView].compactMap { $0 }, onlyElements: false)
        }
    }

    /// The profile rows on screen that adopt `PeerInfoScreenDemoRow` (for the geometry log): title, the row's window
    /// frame and the window frames of its chevron and map thumbnail (nil where the row has none: a row answers an
    /// unknown part with its whole bounds), top to bottom.
    func profileRows() -> [(title: String, frame: CGRect, chevron: CGRect?, thumbnail: CGRect?)] {
        guard let screen = self.currentProfile ?? self.topController, screen.isNodeLoaded else {
            return []
        }
        if let profile = screen as? ProfileScreen, let card = profile.offlineDemoTarget("profile.infoCard"), let frame = self.windowFrame(card) {
            let chevron = profile.offlineDemoTarget("profile.row:BusinessHours.chevron").flatMap { self.windowFrame($0) }
            let thumbnail = profile.offlineDemoTarget("profile.row:Location.thumbnail").flatMap { self.windowFrame($0) }
            return [("Profile v2", frame, chevron, thumbnail)]
        }
        var rows: [(title: String, frame: CGRect, chevron: CGRect?, thumbnail: CGRect?)] = []
        self.walk(screen.displayNode.view) { view in
            if let node = view.asyncdisplaykit_node, let row = node as? PeerInfoScreenDemoRow, let frame = self.windowFrame(view) {
                func part(_ name: String) -> CGRect? {
                    guard let partFrame = row.demoFrame(part: name), partFrame != node.bounds else {
                        return nil
                    }
                    return view.convert(partFrame, to: nil)
                }
                rows.append((row.demoTitle ?? "", frame, part("chevron"), part("thumbnail")))
            }
            return true
        }
        return rows.sorted { $0.frame.minY < $1.frame.minY }
    }

    private func resolveProfile(_ name: String, _ parsed: Name) throws -> OfflineDemoResolvedTarget {
        let screen: ViewController?
        if parsed.family == "settings" {
            screen = self.topController ?? self.rootController?.accountSettingsController
        } else {
            screen = self.currentProfile ?? self.topController
        }
        guard let screen, let root = screen.isNodeLoaded ? screen.displayNode.view : nil else {
            throw OfflineDemoTargetError(description: "\(name): no \(parsed.family) screen")
        }
        if let current = screen as? ProfileScreen, let view = current.offlineDemoTarget(name), view.window != nil {
            return try self.target(name, view: view, kind: "Profile v2 " + name)
        }
        switch parsed.element {
        case "row":
            guard let label = parsed.label else {
                throw OfflineDemoTargetError(description: "\(name): which row?")
            }
            // The profile's own rows first, with their parts (chevron, value); then any labelled row (item lists).
            var rows: [(row: PeerInfoScreenDemoRow, view: UIView, frame: CGRect, score: Int)] = []
            self.walk(root) { view in
                if let row = view.asyncdisplaykit_node as? PeerInfoScreenDemoRow, let score = Self.match(row.demoTitle, label), let frame = self.windowFrame(view) {
                    rows.append((row, view, frame, score))
                }
                return true
            }
            if let best = rows.max(by: { $0.score < $1.score }) {
                var frame = best.frame
                var kind = "profile row \"\(best.row.demoTitle ?? "")\""
                if let part = parsed.part {
                    if let partFrame = best.row.demoFrame(part: part) {
                        frame = best.view.convert(partFrame, to: nil)
                        kind += "." + part
                    } else if part == "chevron" {
                        frame = CGRect(x: frame.maxX - 32.0, y: frame.minY, width: 32.0, height: frame.height)
                        kind += ".chevron (approximate)"
                    }
                }
                return OfflineDemoResolvedTarget(name: name, view: best.view, frame: frame, kind: kind)
            }
            let candidates = self.labelMatches(label, in: [root], onlyElements: true)
            guard let best = candidates.first else {
                throw OfflineDemoTargetError(description: "\(name): no row titled \"\(label)\" on screen")
            }
            var frame = best.frame
            if parsed.part == "chevron" {
                frame = CGRect(x: frame.maxX - 32.0, y: frame.minY, width: 32.0, height: frame.height)
            } else if parsed.part == "value" {
                frame = CGRect(x: frame.maxX - 120.0, y: frame.minY, width: 90.0, height: frame.height)
            } else if parsed.part == "switch" {
                // last_seen: an item-list switch row's switch, at the row's trailing edge (the row tap does not toggle it)
                let width = best.view.window?.bounds.width ?? 402.0
                frame = CGRect(x: width - 16.0 - 52.0, y: frame.midY - 16.0, width: 52.0, height: 32.0)
            }
            return self.target(name, from: best).withFrame(frame)
        case "slider", "sliderValue":
            // message_privacy: the price slider's knob (Privacy ▸ Messages), or where the knob rests at the price
            // `settings.sliderValue:<Stars>` (MessagePriceItem's logarithmic steps over 0…999)
            guard let slider = self.demoSlider(in: root), let window = slider.window else {
                throw OfflineDemoTargetError(description: "\(name): no slider on screen")
            }
            if parsed.element == "slider" {
                let knob: UIView = (slider.knobView as UIView?) ?? slider
                return OfflineDemoResolvedTarget(name: name, view: knob, frame: knob.convert(knob.bounds, to: window), kind: "slider knob")
            }
            guard let stars = parsed.label.flatMap({ Int($0) }) else {
                throw OfflineDemoTargetError(description: "\(name): which value?")
            }
            let value = OfflineDemoTargets.demoPriceSliderValue(stars: stars, maxStars: Int(TelegramOfflineDemo.paidMessagesMaxStars))
            let center = OfflineDemoTargets.demoSliderKnobCenter(slider, value: value)
            let knobSize = slider.knobView?.bounds.size ?? CGSize(width: 28.0, height: 28.0)
            let frame = slider.convert(CGRect(x: center.x - knobSize.width / 2.0, y: center.y - knobSize.height / 2.0, width: knobSize.width, height: knobSize.height), to: window)
            return OfflineDemoResolvedTarget(name: name, view: slider, frame: frame, kind: "slider at \(stars) (\(value))")
        case "tab":
            guard let label = parsed.label else {
                throw OfflineDemoTargetError(description: "\(name): which tab?")
            }
            guard let best = self.labelMatches(label, in: [root]).first else {
                throw OfflineDemoTargetError(description: "\(name): no tab \"\(label)\" on screen")
            }
            return self.target(name, from: best)
        case "avatar":
            if let profile = screen as? PeerInfoScreenImpl, let avatarView = profile.demoAvatarView {
                return try self.target(name, view: avatarView, kind: "profile avatar")
            }
            throw OfflineDemoTargetError(description: "\(name): no avatar on screen")
        case "status":
            // emoji_status: the icon after the header's name (the status once set, else the Premium star)
            if let profile = screen as? PeerInfoScreenImpl, let iconView = profile.demoStatusIconView {
                return try self.target(name, view: iconView, kind: "profile status icon")
            }
            throw OfflineDemoTargetError(description: "\(name): no status icon on screen")
        case "subtitleBadge":
            // last_seen: the "when?" pill after "last seen recently"
            guard let profile = self.topController as? PeerInfoScreenImpl, let badge = profile.demoSubtitleBadgeView, badge.window != nil else {
                throw OfflineDemoTargetError(description: "\(name): no status pill on screen")
            }
            return try self.target(name, view: badge, kind: "status pill")
        case "action", "button":
            guard let label = parsed.label else {
                throw OfflineDemoTargetError(description: "\(name): which action?")
            }
            guard let best = self.labelMatches(label, in: [root], onlyElements: true).first ?? self.labelMatches(label, in: [root]).first else {
                throw OfflineDemoTargetError(description: "\(name): no action \"\(label)\" on screen")
            }
            return self.target(name, from: best)
        default:
            return try self.resolveByLabel(name, parsed, roots: [root], onlyElements: false)
        }
    }
}

extension OfflineDemoTargets {
    /// message_privacy: the first visible `TGPhotoEditorSliderView` under `root`.
    func demoSlider(in root: UIView) -> TGPhotoEditorSliderView? {
        var found: TGPhotoEditorSliderView?
        func visit(_ view: UIView) {
            if found != nil || view.isHidden || view.alpha < 0.01 {
                return
            }
            if let slider = view as? TGPhotoEditorSliderView {
                found = slider
                return
            }
            for subview in view.subviews {
                visit(subview)
            }
        }
        visit(root)
        return found
    }

    /// MessagePriceItem's slider value (0…999) for a price: the logarithmic steps, linear inside a step.
    static func demoPriceSliderValue(stars: Int, maxStars: Int) -> CGFloat {
        var steps = [1, 10, 50, 100, 500, 1_000, 2_000, 5_000, 7_500, 10_000]
        steps.removeAll(where: { $0 >= maxStars })
        steps.append(maxStars)
        let maxSlider: CGFloat = 999.0
        guard stars > steps[0] else {
            return 0.0
        }
        for i in 0 ..< steps.count - 1 where stars >= steps[i] && stars <= steps[i + 1] {
            let fraction = CGFloat(stars - steps[i]) / CGFloat(steps[i + 1] - steps[i])
            return (CGFloat(i) + fraction) * maxSlider / CGFloat(steps.count - 1)
        }
        return maxSlider
    }

    /// The knob's centre (in the slider's coordinates) for a slider value: `TGPhotoEditorSliderView`'s layout for a
    /// non-negative range (7 pt margins).
    static func demoSliderKnobCenter(_ slider: TGPhotoEditorSliderView, value: CGFloat) -> CGPoint {
        let margin: CGFloat = 7.0
        let totalLength = slider.bounds.width - margin * 2.0
        let range = max(slider.maximumValue - slider.minimumValue, 0.0001)
        let position = slider.knobPadding + totalLength * (value - slider.minimumValue) / range
        return CGPoint(x: max(slider.knobPadding, min(position, slider.knobPadding + totalLength)), y: slider.bounds.height / 2.0)
    }
}
