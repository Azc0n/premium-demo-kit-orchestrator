import Foundation
import UIKit
import Display
import SwiftSignalKit
import TelegramCore
import TelegramPresentationData
import AccountContext
import ChatListUI
import HorizontalTabsComponent
import EmojiStatusComponent

/// The folder_tags clip's `command folderTagsGeometry` (`params.tag`): where the post-production spotlight's elements
/// are, in points of the 402 pt screen, as one line of `autopilot.log`
///
///     folderTagsGeometry {"event":"geometry","tag":"t0","folderTags":{…}}
///
/// the shape of the Android autopilot's geometry line, so `pipeline/tools/spotlight.py` reads both. `folderTags`
/// holds `screen` [w, h] and `scale`; the `statusBar`, `header` (the navigation bar band) and `tabStrip` (the folder
/// tabs' capsule) rects; `tabs` (every tab: `title`, `tab` index, `filter` id (0 = All), `selected`, the label text's
/// `rect`, the whole item's `item` rect, `textColour`, and the folder's `color` index and resolved `colour`); `pills`
/// (every tag pill of every visible row: `row`, `text` as drawn, the folder `title`, `filter`, `color`, `colour`,
/// `rect`, or `more: true` for the "+N" pill); `rows` (title and rect); `folders` (every folder with its colour).
/// Rects are [x, y, w, h] in pt, `px` the same in pixels. The folders' colours come from the account's filters, read
/// once from the account's filter state, so the line lands a few milliseconds after the beat (the screen is static).
extension OfflineDemoScriptRunner {
    /// `command playTitleEmojiStatus` (folder_tags, stage 2): the emoji status beside the Chats title plays again from
    /// its first frame. The product plays a status twice after it appears and then rests on frame 0; `playOnce()` on
    /// a resting status runs the same two loops again (`InlineStickerItemLayer` counts loops against the component's
    /// `.count(2)`), so with a status retimed to the clip's length the clip is one whole cycle and the second cycle
    /// covers the tail.
    func playTitleEmojiStatus() {
        guard let chatList = self.chatListController, chatList.isNodeLoaded, let window = chatList.view.window else {
            self.log("command playTitleEmojiStatus error: the chat list is not on screen")
            return
        }
        var rects: [String] = []
        func visit(_ view: UIView) {
            if let status = view as? EmojiStatusComponent.View, !status.isHidden {
                let frame = status.convert(status.bounds, to: nil)
                if frame.midY < 120.0 {
                    status.playOnce()
                    rects.append("[\(Int(frame.minX)), \(Int(frame.minY)), \(Int(frame.width)), \(Int(frame.height))]")
                }
            }
            for subview in view.subviews {
                visit(subview)
            }
        }
        visit(window)
        self.log("command playTitleEmojiStatus: \(rects.count) status view(s) " + rects.joined(separator: " "))
    }

    func logFolderTagsGeometry(tag: String) {
        guard let chatList = self.chatListController, chatList.isNodeLoaded else {
            self.log("folderTagsGeometry error: the chat list is not on screen")
            return
        }
        let _ = (self.context.engine.peers.currentChatListFilters()
        |> take(1)
        |> deliverOnMainQueue).startStandalone(next: { [weak self, weak chatList] filters in
            guard let self, let chatList else {
                return
            }
            let geometry = self.folderTagsGeometry(filters: filters, chatList: chatList)
            let line: [String: Any] = ["event": "geometry", "tag": tag, "folderTags": geometry]
            if let data = try? JSONSerialization.data(withJSONObject: line, options: [.sortedKeys]), let string = String(data: data, encoding: .utf8) {
                self.log("folderTagsGeometry " + string)
            } else {
                self.log("folderTagsGeometry error: the geometry did not serialize")
            }
        })
    }

    private func folderTagsGeometry(filters: [ChatListFilter], chatList: ChatListControllerImpl) -> [String: Any] {
        let scale = UIScreen.main.scale
        let screen = UIScreen.main.bounds.size
        func round1(_ value: CGFloat) -> Double {
            return (Double(value) * 10.0).rounded() / 10.0
        }
        func rect(_ frame: CGRect) -> [Double] {
            return [round1(frame.minX), round1(frame.minY), round1(frame.width), round1(frame.height)]
        }
        func px(_ frame: CGRect) -> [Int] {
            return [Int((frame.minX * scale).rounded()), Int((frame.minY * scale).rounded()), Int((frame.width * scale).rounded()), Int((frame.height * scale).rounded())]
        }
        func hex(_ color: UIColor) -> String {
            return String(format: "#%06X", color.rgb)
        }
        let theme = self.context.sharedContext.currentPresentationData.with({ $0 }).theme
        func colour(_ colorId: Int32) -> String {
            return hex(self.context.peerNameColors.getChatFolderTag(PeerNameColor(rawValue: colorId), dark: theme.overallDarkAppearance).main)
        }

        var folderTitles: [Int32: String] = [:]
        var folderColors: [Int32: Int32] = [:]
        var folders: [[String: Any]] = []
        for case let .filter(id, title, _, data) in filters {
            folderTitles[id] = title.text
            var entry: [String: Any] = ["filter": id, "title": title.text]
            if let color = data.color {
                folderColors[id] = color.rawValue
                entry["color"] = color.rawValue
                entry["colour"] = colour(color.rawValue)
            }
            folders.append(entry)
        }

        var result: [String: Any] = [
            "screen": [Double(screen.width), Double(screen.height)],
            "scale": Double(scale),
            "folders": folders,
        ]
        let header = chatList.demoHeaderGeometry
        result["statusBar"] = [0.0, 0.0, Double(screen.width), round1(header?.statusBarHeight ?? 0.0)]
        if let frame = header?.navigationBar {
            result["header"] = rect(frame)
        }
        if let frame = header?.tabs {
            result["tabStrip"] = rect(frame)
        }

        var tabs: [[String: Any]] = []
        if let tabsView = chatList.demoFolderTabsView as? HorizontalTabsComponent.View, let labels = tabsView.demoTabLabels() {
            for (index, label) in labels.enumerated() {
                var entry: [String: Any] = [
                    "name": "chatList.folderTab:\(label.title)",
                    "title": label.title,
                    "tab": index,
                    "selected": label.isSelected,
                    "rect": rect(label.frame),
                    "px": px(label.frame),
                    "item": rect(label.itemFrame),
                    "textColour": hex(label.textColor),
                ]
                if let id = label.id.base as? Int32, id != Int32.min {
                    entry["filter"] = id
                    if let colorId = folderColors[id] {
                        entry["color"] = colorId
                        entry["colour"] = colour(colorId)
                    }
                } else {
                    entry["filter"] = 0
                }
                tabs.append(entry)
            }
        }
        result["tabs"] = tabs

        var rows: [(y: CGFloat, entry: [String: Any])] = []
        var pills: [(y: CGFloat, x: CGFloat, entry: [String: Any])] = []
        if let listNode = chatList.demoChatListNode {
            listNode.forEachItemNode { node in
                guard let itemNode = node as? ChatListItemNode, itemNode.view.window != nil else {
                    return
                }
                let title = itemNode.titleNode.currentText?.string ?? ""
                let frame = itemNode.view.convert(itemNode.view.bounds, to: nil)
                rows.append((frame.minY, ["title": title, "rect": rect(frame), "px": px(frame)]))
                for pill in itemNode.demoTagPills() ?? [] {
                    var entry: [String: Any] = [
                        "name": "chatList.row:\(title).tag:\(pill.text)",
                        "row": title,
                        "text": pill.text,
                        "rect": rect(pill.frame),
                        "px": px(pill.frame),
                        "textColour": hex(pill.textColor),
                    ]
                    if pill.filterId == Int32.max {
                        entry["title"] = "+"
                        entry["more"] = true
                    } else {
                        entry["filter"] = pill.filterId
                        entry["title"] = pill.folderTitle ?? folderTitles[pill.filterId] ?? pill.text
                        if let colorId = pill.colorId ?? folderColors[pill.filterId] {
                            entry["color"] = colorId
                            entry["colour"] = colour(colorId)
                        }
                    }
                    pills.append((pill.frame.minY, pill.frame.minX, entry))
                }
            }
        }
        result["rows"] = rows.sorted(by: { $0.y < $1.y }).map(\.entry)
        result["pills"] = pills.sorted(by: { ($0.y, $0.x) < ($1.y, $1.x) }).map(\.entry)
        return result
    }
}
