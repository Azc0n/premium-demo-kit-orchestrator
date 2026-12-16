import Foundation
import UIKit
import Display
import SwiftSignalKit
import TelegramCore
import AccountContext
import RichTextAttachmentScreen
import ChatMessageItemView

/// rich_formatting: the script's commands for the article editor (`RichTextAttachmentScreen`). The editor's content
/// comes from the seeded article itself (the newest rich post of the chat on screen): its top-level blocks are
/// picked by index, so the editor builds the same page that the chat shows, photos included.
extension OfflineDemoScriptRunner {
    static var richArticleCache: InstantPage?

    /// The seeded article: the newest visible message with a rich page (cached: the editor covers the chat later).
    func richArticlePage() -> InstantPage? {
        if let cached = OfflineDemoScriptRunner.richArticleCache {
            return cached
        }
        for message in self.targets.visibleMessages() {
            guard let item = message.node.item else {
                continue
            }
            for attribute in item.message.attributes {
                if let rich = attribute as? RichTextMessageAttribute {
                    OfflineDemoScriptRunner.richArticleCache = rich.instantPage
                    var lines: [String] = []
                    for (index, block) in rich.instantPage.blocks.enumerated() {
                        lines.append("\(index) \(String(String(describing: block).prefix(70)))")
                    }
                    self.log("rich article: \(rich.instantPage.blocks.count) blocks, \(rich.instantPage.media.count) media: " + lines.joined(separator: " | "))
                    return rich.instantPage
                }
            }
        }
        return nil
    }

    /// Block indices from params: `blocks` [n, …] or `from` n (to the page's end; `to` m inclusive).
    private func richBlockIndices(_ params: [String: OfflineDemoScript.JSONValue], count: Int) -> [Int] {
        if let list = params["blocks"]?.arrayValue {
            return list.compactMap { $0.doubleValue.map { Int($0) } }.filter { $0 >= 0 && $0 < count }
        }
        if let from = params["from"]?.doubleValue {
            let to = params["to"]?.doubleValue.map { Int($0) } ?? (count - 1)
            let start = Int(from)
            guard start <= to else {
                return []
            }
            return Array(max(0, start) ... min(count - 1, to))
        }
        return []
    }

    /// The article's blocks at these indices as composer content (the editor converts it into its document).
    func richArticleContent(_ indices: [Int]) -> ChatInputContent? {
        guard let page = self.richArticlePage(), !indices.isEmpty else {
            return nil
        }
        let blocks = indices.map { page.blocks[$0] }
        let subPage = InstantPage(blocks: blocks, media: page.media, isComplete: true, rtl: page.rtl, url: page.url, views: nil)
        return chatInputContent(fromInstantPage: subPage)
    }

    /// params.caret: "titleEnd" (the end of the first block) or "end" (the document's end). The editor takes the
    /// focus without a keyboard (`EmptyInputView`): Heading restyles the caret's block only.
    func richEditorFocus(_ params: [String: OfflineDemoScript.JSONValue]) {
        guard let editor = RichTextAttachmentScreen.demoCurrent else {
            self.log("command richEditorFocus: no editor")
            return
        }
        let caret = params["caret"]?.stringValue ?? "end"
        editor.demoFocus(firstBlockEnd: caret == "titleEnd")
        self.log("command richEditorFocus \(caret)")
    }

    /// The attach button's pick: the article's photo n (params.photo, 0-based among its image blocks).
    func richEditorArmPhoto(_ params: [String: OfflineDemoScript.JSONValue]) {
        guard let page = self.richArticlePage() else {
            self.log("command richEditorArmPhoto: no article in the chat")
            return
        }
        let wanted = Int(params["photo"]?.doubleValue ?? 0.0)
        var found = 0
        for block in page.blocks {
            if case let .image(id, _, _, _, _) = block {
                if found == wanted, let media = page.media[id], case let .image(image) = media {
                    RichTextAttachmentScreen.demoPendingAttachment = image
                    self.log("command richEditorArmPhoto \(wanted): \(image.imageId)")
                    return
                }
                found += 1
            }
        }
        self.log("command richEditorArmPhoto: no photo \(wanted) (\(found) image blocks)")
    }

    /// The table button's table: the article's blocks (params.blocks, a table).
    func richEditorArmTable(_ params: [String: OfflineDemoScript.JSONValue]) {
        guard let page = self.richArticlePage() else {
            self.log("command richEditorArmTable: no article in the chat")
            return
        }
        let indices = self.richBlockIndices(params, count: page.blocks.count)
        RichTextAttachmentScreen.demoPendingTable = self.richArticleContent(indices)
        self.log("command richEditorArmTable \(indices)")
    }

    /// Inserts the article's blocks (params.blocks or from/to) at the caret; params.atEnd moves the caret to the
    /// document's end first, params.stagger (s) inserts them one by one, params.suppressReveal keeps the editor from
    /// scrolling to the caret (the script scrolls), params.unfocus drops the caret first (no caret reveal).
    func richEditorInsert(_ params: [String: OfflineDemoScript.JSONValue]) {
        guard let editor = RichTextAttachmentScreen.demoCurrent else {
            self.log("command richEditorInsert: no editor")
            return
        }
        guard let page = self.richArticlePage() else {
            self.log("command richEditorInsert: no article in the chat")
            return
        }
        let indices = self.richBlockIndices(params, count: page.blocks.count)
        let atEnd = params["atEnd"]?.boolValue ?? false
        let stagger = params["stagger"]?.doubleValue ?? 0.0
        if params["suppressReveal"]?.boolValue == true {
            RichTextAttachmentScreen.demoSuppressCaretReveal = true
        }
        if stagger > 0.0 {
            for (step, index) in indices.enumerated() {
                Queue.mainQueue().after(Double(step) * stagger) { [weak self, weak editor] in
                    guard let self, let editor, let content = self.richArticleContent([index]) else {
                        return
                    }
                    editor.demoInsert(content, atEnd: atEnd || step > 0)
                }
            }
        } else if let content = self.richArticleContent(indices) {
            editor.demoInsert(content, atEnd: atEnd)
        }
        self.log("command richEditorInsert \(indices) atEnd \(atEnd) stagger \(stagger)")
    }
}
