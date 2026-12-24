import Foundation
import UIKit
import Display
import SwiftSignalKit
import TelegramCore
import AccountContext
import ChatMessageItemView

/// The away_message clip's ending (stage 2), `command splitClearChat` with `params`
/// `duration` (s, default 0.233), `curve` ("standard" = cubic-bezier(0.4, 0, 0.2, 1) default, "easeIn", "easeInOut",
/// "easeOut", "linear"), `distance` (pt; default: what takes each bubble just off the screen), `cardScale` (default
/// 0.65) and `cardDuration` (s, default 0.2): the chat's messages leave sideways — the account's own to the right, the
/// others to the left — and the chat is cleared under them, so the empty chat's greeting card comes back while they
/// go: the app fades it in over 0.2 s, and it grows from `cardScale` to 1 over `cardDuration` on an ease-out, as the
/// old clips ended (measured there: the bubbles move over frames 241-254 on ~cubic-bezier(0.4, 0, 0.2, 1), the card
/// zooms from ~0.65 over frames 243-250). Each message leaves as the picture the app's deletion dust starts from
/// (`makeContentSnapshot`: the bubble with its wallpaper background); the real rows are hidden and deleted locally
/// (`offlineDemoDeleteSessionMessages`, what `clearChat` does). The pictures cost ~90 ms to make (the screen is
/// still meanwhile): schedule the beat that much before the motion's first frame.
extension OfflineDemoScriptRunner {
    func splitClearChat(duration: Double, curve: String, distance: Double?, cardScale: Double, cardDuration: Double) {
        guard let chat = self.targets.currentChat, let peerId = chat.chatLocation.peerId else {
            self.fail("splitClearChat: no chat on screen")
            return
        }
        let node = chat.chatDisplayNode
        guard let parent = node.historyNodeContainer.view.superview else {
            self.fail("splitClearChat: the chat list is in no view")
            return
        }
        let container = UIView(frame: parent.bounds)
        container.isUserInteractionEnabled = false
        parent.insertSubview(container, aboveSubview: node.historyNodeContainer.view)

        var timingFunction = CAMediaTimingFunctionName.easeIn.rawValue
        var mediaTimingFunction: CAMediaTimingFunction?
        switch curve {
        case "easeIn":
            break
        case "easeInOut":
            timingFunction = CAMediaTimingFunctionName.easeInEaseOut.rawValue
        case "easeOut":
            timingFunction = CAMediaTimingFunctionName.easeOut.rawValue
        case "linear":
            timingFunction = CAMediaTimingFunctionName.linear.rawValue
        default:
            mediaTimingFunction = CAMediaTimingFunction(controlPoints: 0.4, 0.0, 0.2, 1.0)
        }
        let accountPeerId = self.context.account.peerId
        let width = parent.bounds.width
        let started = CACurrentMediaTime()
        var moved: [String] = []
        node.historyNode.forEachItemNode { itemNode in
            guard let itemNode = itemNode as? ChatMessageItemView, let item = itemNode.item, !itemNode.isHidden else {
                return
            }
            guard item.content.contains(where: { self.ownsDemoMessage($0.0.id, includeLegacyHistory: true) }) else { return }
            guard let (image, subFrame) = itemNode.makeContentSnapshot() else {
                return
            }
            let frame = itemNode.view.convert(subFrame, to: container)
            let layer = CALayer()
            layer.contents = image.cgImage
            layer.frame = frame
            container.layer.addSublayer(layer)
            itemNode.isHidden = true
            let incoming = item.message.effectivelyIncoming(accountPeerId)
            let offset: CGFloat
            if let distance {
                offset = incoming ? -CGFloat(distance) : CGFloat(distance)
            } else {
                offset = incoming ? -(frame.maxX + 8.0) : (width - frame.minX + 8.0)
            }
            layer.animatePosition(from: CGPoint(), to: CGPoint(x: offset, y: 0.0), duration: duration, timingFunction: timingFunction, mediaTimingFunction: mediaTimingFunction, removeOnCompletion: false, additive: true)
            moved.append("\(incoming ? "in" : "out") [\(Int(frame.minX)), \(Int(frame.minY)), \(Int(frame.width)), \(Int(frame.height))] by \(Int(offset))")
        }
        self.log("command splitClearChat: \(moved.count) messages \(moved.joined(separator: "; ")); snapshots \(Int((CACurrentMediaTime() - started) * 1000.0)) ms; \(duration) s \(curve)")
        Queue.mainQueue().after(duration + 0.1) { [weak container] in
            container?.removeFromSuperview()
        }
        let _ = (self.removePassMessages(peerIds: [peerId])
        |> deliverOnMainQueue).startStandalone(completed: { [weak self] in
            guard let self else {
                return
            }
            self.log("command splitClearChat: deleted at " + String(format: "%.3f", self.now))
        })
        // the card: the app adds the empty node with its 0.2 s fade a frame or two after the delete; it grows too
        if cardScale < 0.999 {
            let deadline = CACurrentMediaTime() + 0.5
            var poll: (() -> Void)?
            poll = { [weak self, weak node] in
                guard let self, let node else {
                    return
                }
                if let emptyNode = node.emptyNode, emptyNode.view.superview != nil {
                    emptyNode.layer.animateScale(from: CGFloat(cardScale), to: 1.0, duration: cardDuration, timingFunction: CAMediaTimingFunctionName.easeOut.rawValue)
                    self.log("command splitClearChat: the card grows from \(cardScale) at " + String(format: "%.3f", self.now))
                    return
                }
                if CACurrentMediaTime() < deadline {
                    Queue.mainQueue().after(1.0 / 120.0) {
                        poll?()
                    }
                } else {
                    self.log("command splitClearChat: no empty-chat card appeared in 0.5 s")
                }
            }
            poll?()
        }
    }
}
