import Foundation
import UIKit
import Display
import SwiftSignalKit
import TelegramPresentationData
import ContextUI
import DustEffect

/// pm_noforwards, stage 2 (DECISIONS 52; review `pipeline/review-2026-11-09/pm_noforwards.md`, iOS fix 3).
///
/// `command removeRestrictedItems {items, speed, hideAfterFrames, collapseDelay, tipDelay}`: the rows that sharing
/// removes (`items`, menu titles, comma-separated) dissolve in the app's dust and the open message menu closes the gap
/// in place.
/// 1. At the beat: a picture of each row goes to a `DustEffectLayer` over the window at the row's own frame, its grains
///    running `speed` times the app's speed (1 = the app's; faster, the row's text has crumbled before the rows below
///    reach its place). The rows themselves stay as they are, so nothing blinks while the Metal layer draws its first
///    frame (~2 frames after the command in the stage-1 take).
/// 2. `hideAfterFrames` display frames later (3): the rows are hidden (the dust is then the only picture of them) and,
///    `collapseDelay` s after that (0), the menu takes a list in which each removed row is an empty action 0 pt high
///    (`ContextMenuActionItemFont.custom(height: 0)`). That list has the same count and kinds of items under the menu's
///    demo id (`OfflineDemoNoForwards.menuId`, set where the armed menu was built), so ContextControllerActionsStackNode
///    updates the menu in place and the rows below slide up with its 0.3 s spring. 13.2 replaces a list of another
///    shape by pushing a new one: the old list slides out to the left and the new one in from the right (stage-1 take
///    f504-f530: "ForwarForward", Delete over Forward, then the dust over Delete).
/// 3. `tipDelay` s after the collapse (0.3): the same list with the protected chat's footer ("You disabled copying and
///    forwarding in this chat."), which the menu unrolls under its rows with the same spring. That needs the demo branch
///    in `ContextControllerActionsStackNode.replace(item:animated:)`, which takes the tip on an in-place update; without
///    it the menu ends without the footer.
/// Without the demo id (a menu not built while `menuShowsAll`), `setItems(animated: false)` swaps the list at once: a
/// jump, still no sideways push. The log tells which happened ("in place" / "by a new list").
extension OfflineDemoNoForwards {
    /// The id of the armed message menu (Chat/ChatControllerOpenMessageContextMenu.swift, while `menuShowsAll`).
    static let menuId = "offlineDemo.noForwards"
}

extension OfflineDemoScriptRunner {
    func noForwardsDissolve(_ params: [String: OfflineDemoScript.JSONValue]) {
        let titles = (params["items"]?.stringValue ?? "").components(separatedBy: ",").map { $0.trimmingCharacters(in: .whitespaces) }.filter { !$0.isEmpty }
        let speed = max(0.1, params["speed"]?.doubleValue ?? 1.0)
        let hideAfterFrames = max(0, Int((params["hideAfterFrames"]?.doubleValue ?? 3.0).rounded()))
        let collapseDelay = max(0.0, params["collapseDelay"]?.doubleValue ?? 0.18)
        let tipDelay = max(0.0, params["tipDelay"]?.doubleValue ?? 0.0)
        OfflineDemoNoForwards.menuShowsAll = false
        guard let chat = self.targets.currentChat, let controller = chat.currentContextController, let items = OfflineDemoNoForwards.menuItems, case let .list(list) = items.content else {
            self.log("removeRestrictedItems: no open menu")
            return
        }
        var rows: [OfflineDemoResolvedTarget] = []
        for title in titles {
            do {
                rows.append(try self.targets.resolve("contextMenu.item:\(title)"))
            } catch {
                self.log("removeRestrictedItems: \(error)")
            }
        }

        // 1. the rows' pictures to the dust at their own frames; the rows stay until the dust has drawn
        if let window = rows.first?.window {
            let dust = DustEffectLayer()
            dust.frame = window.bounds
            dust.zPosition = 1000.0
            dust.animationSpeed = Float(speed)
            dust.becameEmpty = { [weak dust] in
                dust?.removeFromSuperlayer()
            }
            window.layer.addSublayer(dust)
            let format = UIGraphicsImageRendererFormat()
            format.scale = UIScreenScale
            format.opaque = false
            format.preferredRange = .standard
            for row in rows {
                let image = UIGraphicsImageRenderer(size: row.frame.size, format: format).image { context in
                    row.view.layer.render(in: context.cgContext)
                }
                dust.addItem(frame: row.frame, image: image)
            }
        }

        // 2. and 3. the list with each removed row as an empty action 0 pt high, then the same with the footer
        let emptyRow = ContextMenuActionItem(text: "", textFont: .custom(font: Font.regular(17.0), height: 0.0, verticalOffset: nil), icon: { _ in
            return nil
        }, action: nil as ((ContextControllerProtocol?, @escaping (ContextMenuActionResult) -> Void) -> Void)?)
        var collapsed = items
        collapsed.content = .list(list.map { item -> ContextMenuItem in
            if case let .action(action) = item, titles.contains(action.text) {
                return .action(emptyRow)
            }
            return item
        })
        collapsed.tip = nil
        collapsed.tipSignal = nil
        var withTip = collapsed
        withTip.tip = .messageCopyProtection(text: chat.presentationData.strings.Conversation_CopyProtectionInfoPrivateYou)

        let hasDemoId = (items.id?.base as? String) == OfflineDemoNoForwards.menuId
        let rowViews = rows.map { $0.view }
        self.log("removeRestrictedItems: \(rows.count) rows to the dust (speed \(speed)) at \(rows.map { "\($0.frame)" }.joined(separator: ", ")); hidden after \(hideAfterFrames) frames, collapse +\(collapseDelay) s, footer +\(tipDelay) s; menu id \(hasDemoId ? "set" : "missing")")

        OfflineDemoNoForwardsCountdown.after(frames: hideAfterFrames) { [weak self, weak controller] in
            for view in rowViews {
                view.alpha = 0.0
            }
            let collapse: () -> Void = {
                guard let controller else {
                    self?.log("removeRestrictedItems: the menu closed before the collapse")
                    return
                }
                if tipDelay <= 0.01 {
                    controller.setItems(.single(withTip), minHeight: nil, animated: false)
                    let inPlace = !rowViews.isEmpty && rowViews.allSatisfy({ $0.window != nil })
                    self?.log("removeRestrictedItems: collapsed+footer \(inPlace ? "in place" : "by a new list")")
                } else {
                    controller.setItems(.single(collapsed), minHeight: nil, animated: false)
                    // an in-place update keeps the row nodes; a new list removes them from the window
                    let inPlace = !rowViews.isEmpty && rowViews.allSatisfy({ $0.window != nil })
                    self?.log("removeRestrictedItems: collapsed \(inPlace ? "in place" : "by a new list")")
                    DispatchQueue.main.asyncAfter(deadline: .now() + tipDelay, execute: { [weak controller] in
                        guard let controller else {
                            return
                        }
                        controller.setItems(.single(withTip), minHeight: nil, animated: false)
                        self?.log("removeRestrictedItems: footer set")
                    })
                }
            }
            if collapseDelay > 0.0 {
                DispatchQueue.main.asyncAfter(deadline: .now() + collapseDelay, execute: collapse)
            } else {
                collapse()
            }
        }
    }
}

/// Runs an action after a number of display frames (display link callbacks at 60 Hz): a stalled main thread delays the
/// count as it delays the dust's first frame, so the count follows the frames the screen really showed.
private final class OfflineDemoNoForwardsCountdown: NSObject {
    private var remaining: Int
    private var action: (() -> Void)?
    private var link: CADisplayLink?

    static func after(frames: Int, _ action: @escaping () -> Void) {
        guard frames > 0 else {
            action()
            return
        }
        let countdown = OfflineDemoNoForwardsCountdown(frames: frames, action: action)
        let link = CADisplayLink(target: countdown, selector: #selector(OfflineDemoNoForwardsCountdown.tick))
        if #available(iOS 15.0, *) {
            link.preferredFrameRateRange = CAFrameRateRange(minimum: 60.0, maximum: 60.0, preferred: 60.0)
        }
        countdown.link = link
        link.add(to: .main, forMode: .common)
    }

    private init(frames: Int, action: @escaping () -> Void) {
        self.remaining = frames
        self.action = action
        super.init()
    }

    @objc private func tick() {
        self.remaining -= 1
        guard self.remaining <= 0 else {
            return
        }
        self.link?.invalidate()
        self.link = nil
        let action = self.action
        self.action = nil
        action?()
    }
}
