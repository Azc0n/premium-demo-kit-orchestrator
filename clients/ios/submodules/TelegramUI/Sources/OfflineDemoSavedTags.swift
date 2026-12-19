import Foundation
import UIKit
import Display
import AsyncDisplayKit
import SwiftSignalKit
import TelegramCore
import ChatMessageItem
import ChatSearchNavigationContentNode
import ChatMessageItemView
import ChatMessageBubbleItemNode
import ReactionSelectionNode

/// saved_tags, stage 2 (DECISIONS 51; review `pipeline/review-2026-11-09/saved_tags.md`, iOS fixes 1, 2, 4 and 5).
///
/// `command savedTagsDemo {singleTagEffect, forwardAuthorOnMedia}` (both default true; a hidden beat at t 0, before the
/// chat opens):
/// - `singleTagEffect`: the ✅ picked in the message menu only flies into its tag chip. Without it the app plays the
///   generic custom-emoji effect around the chip (a pink disc, rings and a dozen ✅ copies over the bubble, take
///   f214-f265; the old clip showed one ✅ settling by f229) — `ReactionContextNode.demoSuppressesApplicationEffect`.
/// - `forwardAuthorOnMedia`: a saved forward's photo keeps its author line ("Rwanda Awaits" above the Travel post's
///   picture, as the old clip); a media bubble hides it otherwise (`hidesSimpleAuthorHeader`) —
///   `ChatMessageBubbleItemNode.demoSavedForwardAuthorOnMedia`.
///
/// `command tagFilterCrossfade {chip, land, inset, windowBottom, maxCut, fade, hold, scaleFrom, scaleDelay, springOmega,
/// springDamping, springDuration, groupOpacity}` (a hidden beat ≥ 0.2 s before a chip's tap, on a still screen) arms the
/// next tag-filter swap of the open chat. A still picture of the list is taken now (`drawHierarchy`, not `snapshotView`:
/// that is a live replica which keeps its source hidden while on screen, see OfflineDemoArchiveFly). When the filter's
/// first list has been applied (`ChatHistoryListNodeImpl`'s transaction completion with
/// `transition.animateFromPreviousFilter`) the picture goes under the list and the list
///  1. lands: the bubble of the message whose text starts with `land` gets its top `inset` pt (8) below the tag strip's
///     bottom line, moved down at once (only down: the newest message is pinned to the list's bottom), never further than
///     keeps that bubble's bottom within `windowBottom` (603, the clip's window) + `maxCut` (2);
///  2. fades in over `fade` s (0.1) after `hold` frames (1) while the picture fades out, so its first frame — drawn
///     half, the text of bubbles, chips and the date pill comes a frame later (take f393, f483) — is never seen;
///  3. grows from `scaleFrom` (0.88) to 1 on a damped spring (`springOmega` 29.7 rad/s, `springDamping` 0.58,
///     `springDuration` 0.35 s: +1.3 % at 0.13 s, settled by ~0.23 s), starting `scaleDelay` frames (2) into the fade,
///     about the tapped `chip`'s centre on the strip's bottom line. Old clip, measured: the cross-fade f391-f395
///     (f481-f485), the new list's width 0.91 → 1.013 → 1.0 over f395-f407 (f485-f500) — this spring started at f393
///     (f483) fits both within 0.9 %.
/// `groupOpacity` (true): the list fades as one picture (the app turns group opacity off for every layer, and a list
/// faded layer by layer shows each bubble's layers through each other). What was found and done is logged
/// ("tagFilterCrossfade: …") for the take's check.
final class OfflineDemoSavedTags {
    final class Pending {
        let image: UIImage
        /// The tapped chip's centre on the strip's bottom line, window pt.
        let anchor: CGPoint?
        let land: String?
        let inset: CGFloat
        let windowBottom: CGFloat
        let maxCut: CGFloat
        let fade: Double
        let hold: Double
        let scaleFrom: Double
        /// The growth starts this much after the fade (s): the old clip's list scaled from 2 frames into its cross-fade.
        let scaleDelay: Double
        let springOmega: Double
        let springDamping: Double
        let springDuration: Double
        let groupOpacity: Bool
        var cover: UIImageView?
        var revealFrames = 0
        var reverse = false
        var bottom: (id: EngineMessage.Id, y: CGFloat)?

        init(image: UIImage, anchor: CGPoint?, land: String?, inset: CGFloat, windowBottom: CGFloat, maxCut: CGFloat, fade: Double, hold: Double, scaleFrom: Double, scaleDelay: Double, springOmega: Double, springDamping: Double, springDuration: Double, groupOpacity: Bool) {
            self.image = image
            self.anchor = anchor
            self.land = land
            self.inset = inset
            self.windowBottom = windowBottom
            self.maxCut = maxCut
            self.fade = fade
            self.hold = hold
            self.scaleFrom = scaleFrom
            self.scaleDelay = scaleDelay
            self.springOmega = springOmega
            self.springDamping = springDamping
            self.springDuration = springDuration
            self.groupOpacity = groupOpacity
        }
    }

    /// Armed by `tagFilterCrossfade`, consumed by the next tag-filter swap.
    static var pendingFilterSwap: Pending?

    private static func log(_ text: String) {
        OfflineDemoScriptRunner.shared?.log(text)
    }

    private static func r1(_ value: CGFloat) -> String {
        return String(format: "%.1f", Double(value))
    }

    /// Called by `ChatHistoryListNodeImpl` after each history transaction while a swap is armed.
    static func filterTransitionApplied(historyNode: ChatHistoryListNodeImpl, isFilterSwap: Bool, hasMessages: Bool) {
        guard OfflineDemoScript.isEnabled, let pending = self.pendingFilterSwap else {
            return
        }
        if pending.cover == nil {
            guard isFilterSwap else {
                // a transaction of the old list before the swap
                return
            }
            guard let superview = historyNode.view.superview else {
                self.pendingFilterSwap = nil
                self.log("tagFilterCrossfade: the list is in no view, no cross-fade")
                return
            }
            let cover = UIImageView(image: pending.image)
            cover.isUserInteractionEnabled = false
            cover.frame = historyNode.view.frame
            superview.insertSubview(cover, belowSubview: historyNode.view)
            pending.cover = cover
            if !hasMessages {
                // the filter's first list came empty: it stays hidden over the old list's picture until its messages come
                historyNode.alpha = 0.0
                self.log("tagFilterCrossfade: the filter's first list is empty, waiting for its messages")
                Queue.mainQueue().after(1.0, { [weak historyNode] in
                    guard let historyNode, let current = self.pendingFilterSwap, current === pending else {
                        return
                    }
                    self.pendingFilterSwap = nil
                    self.log("tagFilterCrossfade: no messages after 1 s, revealed as it is")
                    self.reveal(historyNode: historyNode, pending: current)
                })
                return
            }
        } else if !hasMessages {
            return
        }
        self.pendingFilterSwap = nil
        self.reveal(historyNode: historyNode, pending: pending)
    }

    private static func reveal(historyNode: ChatHistoryListNodeImpl, pending: Pending, attempt: Int = 0) {
        let landing = self.land(historyNode: historyNode, pending: pending)
        if !landing.found && attempt < 2 {
            // the message is not laid out yet: the list stays hidden over the picture for another frame
            historyNode.alpha = 0.0
            Queue.mainQueue().after(1.0 / 60.0, { [weak historyNode] in
                guard let historyNode else {
                    return
                }
                self.reveal(historyNode: historyNode, pending: pending, attempt: attempt + 1)
            })
            return
        }
        historyNode.alpha = 1.0
        guard let cover = pending.cover else {
            return
        }
        if pending.revealFrames > 0, let anchor = pending.anchor {
            self.revealChanges(historyNode: historyNode, cover: cover, pending: pending, anchor: anchor)
            return
        }
        let layer = historyNode.layer
        let now = CACurrentMediaTime()
        let begin = layer.convertTime(now, from: nil) + pending.hold
        let coverBegin = cover.layer.convertTime(now, from: nil) + pending.hold
        let fade = max(1.0 / 60.0, pending.fade)
        let previousGroupOpacity = layer.allowsGroupOpacity
        if pending.groupOpacity {
            layer.allowsGroupOpacity = true
        }

        CATransaction.begin()
        CATransaction.setCompletionBlock({ [weak cover, weak layer] in
            cover?.removeFromSuperview()
            layer?.allowsGroupOpacity = previousGroupOpacity
        })

        let fadeIn = CABasicAnimation(keyPath: "opacity")
        fadeIn.fromValue = NSNumber(value: Float(0.0))
        fadeIn.toValue = NSNumber(value: Float(1.0))
        fadeIn.duration = fade
        fadeIn.beginTime = begin
        fadeIn.fillMode = .backwards
        fadeIn.timingFunction = CAMediaTimingFunction(name: .easeInEaseOut)
        layer.add(fadeIn, forKey: "demoTagFilterFadeIn")

        let fadeOut = CABasicAnimation(keyPath: "opacity")
        fadeOut.fromValue = NSNumber(value: Float(1.0))
        fadeOut.toValue = NSNumber(value: Float(0.0))
        fadeOut.duration = fade
        fadeOut.beginTime = coverBegin
        fadeOut.fillMode = .both
        fadeOut.isRemovedOnCompletion = false
        fadeOut.timingFunction = CAMediaTimingFunction(name: .easeInEaseOut)
        cover.layer.add(fadeOut, forKey: "demoTagFilterFadeOut")

        var growth = "no growth"
        if pending.scaleFrom < 0.999 {
            let values = self.springSamples(from: pending.scaleFrom, omega: pending.springOmega, damping: pending.springDamping, duration: pending.springDuration)
            let steps = values.count - 1
            let keyTimes = (0 ... steps).map { NSNumber(value: Double($0) / Double(steps)) }
            let duration = Double(steps) / 60.0

            // the list's layer is turned by 180° (the history's own transform): a scale key path keeps that turn, as the
            // app's own `animateScaleX` on this layer does (ChatController's side-panel layout)
            let scale = CAKeyframeAnimation(keyPath: "transform.scale")
            scale.values = values.map { NSNumber(value: $0) }
            scale.keyTimes = keyTimes
            scale.duration = duration
            scale.beginTime = begin + pending.scaleDelay
            scale.fillMode = .backwards
            scale.calculationMode = .linear
            layer.add(scale, forKey: "demoTagFilterScale")
            growth = "grows from \(pending.scaleFrom) over \(steps) frames, \(Int((pending.scaleDelay * 60.0).rounded())) f after the fade's start"

            if let anchorInWindow = pending.anchor, let superview = historyNode.view.superview {
                // scaled about the layer's centre, moved so that the anchor stays put: Δ = (1 − s)(a − p), additive
                let anchor = superview.convert(anchorInWindow, from: nil)
                let position = layer.position
                let offset = CAKeyframeAnimation(keyPath: "position")
                offset.values = values.map { value in
                    return NSValue(cgPoint: CGPoint(x: CGFloat(1.0 - value) * (anchor.x - position.x), y: CGFloat(1.0 - value) * (anchor.y - position.y)))
                }
                offset.keyTimes = keyTimes
                offset.duration = duration
                offset.beginTime = begin + pending.scaleDelay
                offset.fillMode = .backwards
                offset.calculationMode = .linear
                offset.isAdditive = true
                layer.add(offset, forKey: "demoTagFilterAnchor")
                growth += " about (\(self.r1(anchorInWindow.x)), \(self.r1(anchorInWindow.y)))"
            }
        }
        CATransaction.commit()

        let at = OfflineDemoScriptRunner.shared.map { String(format: "%.3f", $0.now) } ?? "?"
        self.log("tagFilterCrossfade at \(at) (attempt \(attempt)): hold \(Int((pending.hold * 60.0).rounded())) f, fade \(fade) s, \(growth); \(landing.text)")
    }

    static func bottomMessage() -> (id: EngineMessage.Id, y: CGFloat)? {
        guard let newest = OfflineDemoScriptRunner.shared?.targets.visibleMessages().first else { return nil }
        return (newest.id, newest.node.view.convert(newest.node.contentFrame(), to: nil).minY)
    }

    /// Drive two soft, disjoint masks from a single clock. At each position
    /// the old ink clears before the new ink appears. The unchanged last
    /// bubble stays in place, including during the first list layout.
    private static func revealChanges(historyNode: ChatHistoryListNodeImpl, cover: UIImageView, pending: Pending, anchor: CGPoint) {
        let layer = historyNode.layer
        let height = cover.bounds.height
        let origin = cover.convert(cover.bounds, to: nil).minY
        var cut = height
        if let old = pending.bottom, let current = self.bottomMessage(), current.id == old.id,
           abs(old.y - current.y) < 1, current.y > anchor.y + 4 {
            cut = min(height, floor(current.y - origin - 2))
        }
        let start = max(0, anchor.y - origin - 20)
        let end = min(cut, pending.windowBottom - origin)
        let track = OfflineDemoMotion.Track(duration: Double(pending.revealFrames) / 60.0, bezier: [0.34, 0, 0.39, 1])
        let soft = min(58, max(8, (end - start) * 0.16))
        let clock = CACurrentMediaTime()
        let oldMask = layer.mask
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        func mask(_ target: CALayer, incoming: Bool, flipped: Bool) -> CALayer {
            let root = CALayer()
            root.frame = target.bounds
            // The history is rotated by 180 degrees, the outgoing view is upright.
            if flipped { root.sublayerTransform = CATransform3DMakeScale(1, -1, 1) }
            target.mask = root
            let band = CALayer()
            band.frame = CGRect(x: 0, y: 0, width: root.bounds.width, height: cut)
            band.masksToBounds = true
            root.addSublayer(band)
            let black = UIColor.black.cgColor
            let clear = UIColor.clear.cgColor
            let gradient = CAGradientLayer()
            gradient.bounds = CGRect(x: 0, y: 0, width: root.bounds.width, height: 3 * height)
            let above = incoming != pending.reverse
            gradient.colors = above ? [black, black, clear, clear] : [clear, clear, black, black]
            let span = Double(soft / gradient.bounds.height)
            gradient.locations = [0, NSNumber(value: 0.5 - span), NSNumber(value: 0.5 + span), 1]
            band.addSublayer(gradient)
            let positions = track.values.map { value -> CGFloat in
                let t = CGFloat(pending.reverse ? 1 - value : value)
                let edge = start - 2 * soft + (end - start + 4 * soft) * t
                return edge + (above ? -soft : soft)
            }
            gradient.position = CGPoint(x: root.bounds.midX, y: positions.last!)
            let sweep = CAKeyframeAnimation(keyPath: "position.y")
            sweep.values = positions
            sweep.duration = track.duration
            sweep.beginTime = target.convertTime(clock, from: nil) + pending.hold
            sweep.fillMode = .backwards
            sweep.timingFunction = CAMediaTimingFunction(name: .linear)
            gradient.add(sweep, forKey: "demoTagReveal")
            if cut < height {
                let bottom = CALayer()
                bottom.frame = CGRect(x: 0, y: cut, width: root.bounds.width, height: height - cut)
                bottom.backgroundColor = black
                bottom.opacity = incoming ? 1 : 0
                root.addSublayer(bottom)
                let wait = CABasicAnimation(keyPath: "opacity")
                wait.fromValue = incoming ? 0 : 1
                wait.toValue = wait.fromValue
                wait.duration = pending.hold
                wait.beginTime = target.convertTime(clock, from: nil)
                bottom.add(wait, forKey: "demoTagLayout")
            }
            return root
        }
        var liveMask: CALayer?
        CATransaction.setCompletionBlock { [weak cover, weak layer] in
            if layer?.mask === liveMask { layer?.mask = oldMask }
            cover?.removeFromSuperview()
        }
        _ = mask(cover.layer, incoming: false, flipped: false)
        liveMask = mask(layer, incoming: true, flipped: historyNode.rotated)
        CATransaction.commit()
        let at = OfflineDemoScriptRunner.shared.map { String(format: "%.3f", $0.now) } ?? "?"
        self.log("tagFilterReveal at \(at) \(pending.reverse ? "off" : "on") over \(pending.revealFrames) frames, hold \(Int((pending.hold * 60).rounded())) about (\(self.r1(anchor.x)), \(self.r1(anchor.y))) pinned \(cut < height)")
    }

    /// Moves the list down at once until the `land` message's bubble top is `inset` pt below the tag strip. `found` is
    /// false only when the message is not laid out (worth another frame).
    private static func land(historyNode: ChatHistoryListNodeImpl, pending: Pending) -> (found: Bool, text: String) {
        guard let prefix = pending.land, !prefix.isEmpty else {
            return (true, "no landing asked")
        }
        guard let panel = OfflineDemoScriptRunner.shared?.targets.searchTagsPanel(), panel.view.window != nil else {
            return (true, "landing skipped: no tag strip on screen")
        }
        let strip = panel.demoScrollView.convert(panel.demoScrollView.bounds, to: nil)
        let stripBottom = strip.maxY

        func bubbles() -> [(text: String, frame: CGRect)] {
            var result: [(text: String, frame: CGRect)] = []
            historyNode.forEachItemNode { node in
                guard let itemNode = node as? ChatMessageItemView, let item = itemNode.item, itemNode.view.window != nil, !itemNode.isHidden else {
                    return
                }
                result.append((text: item.message.text, frame: itemNode.view.convert(itemNode.contentFrame(), to: nil)))
            }
            return result.sorted(by: { $0.frame.minY < $1.frame.minY })
        }

        let before = bubbles()
        guard let target = before.first(where: { $0.text.hasPrefix(prefix) }) else {
            return (false, "landing skipped: \"\(prefix)\" not laid out (\(before.count) bubbles)")
        }
        let wanted = max(0.0, stripBottom + pending.inset - target.frame.minY)
        let cap = max(0.0, pending.windowBottom + pending.maxCut - target.frame.maxY)
        let shift = min(wanted, cap)
        if shift >= 0.5 {
            // + = the content up on screen (the runner's convention, as its toMessage scrolls): down is negative. CoreList
            // clamps one programmatic scroll to its preload margin (`CoreVirtualListView.scroll(by:)`): steps of ≤ 150 pt
            var remaining = shift
            while remaining >= 0.5 {
                let step = min(150.0, remaining)
                historyNode.demoScroll(by: -step)
                remaining -= step
            }
        }

        let after = bubbles()
        guard let landed = after.first(where: { $0.text.hasPrefix(prefix) }) else {
            return (true, "landed \"\(prefix.prefix(18))…\": shift \(self.r1(shift)), then not laid out")
        }
        var text = "landed \"\(prefix.prefix(18))…\" top \(self.r1(target.frame.minY)) -> \(self.r1(landed.frame.minY)) (strip \(self.r1(stripBottom)) + \(self.r1(pending.inset)); shift \(self.r1(shift)) of wanted \(self.r1(wanted)), cap \(self.r1(cap)))"
        let moved = landed.frame.minY - target.frame.minY
        if shift >= 0.5 && abs(moved - shift) > 1.0 {
            text += " MOVED \(self.r1(moved)) INSTEAD OF \(self.r1(shift))"
        }
        text += ", bottom \(self.r1(landed.frame.maxY)) (window \(self.r1(pending.windowBottom)))"
        if let above = after.last(where: { $0.frame.maxY <= landed.frame.minY + 0.5 }) {
            let hidden = above.frame.maxY <= stripBottom + 0.5
            text += "; above: \"\(above.text.prefix(18))…\" bottom \(self.r1(above.frame.maxY)) " + (hidden ? "(behind the strip)" : "(SHOWS \(self.r1(above.frame.maxY - stripBottom)) pt BELOW THE STRIP)")
        }
        if let below = after.first(where: { $0.frame.minY >= landed.frame.maxY - 0.5 }) {
            text += "; below: \"\(below.text.prefix(18))…\" top \(self.r1(below.frame.minY))"
        }
        return (true, text)
    }

    /// A damped spring from `start` to 1, one value per display frame (the last one exactly 1).
    private static func springSamples(from start: Double, omega: Double, damping: Double, duration: Double) -> [Double] {
        let zeta = max(0.05, min(0.95, damping))
        let w0 = max(1.0, omega)
        let wd = w0 * (1.0 - zeta * zeta).squareRoot()
        let steps = max(2, Int((duration * 60.0).rounded()))
        var values: [Double] = []
        for k in 0 ... steps {
            if k == steps {
                values.append(1.0)
            } else {
                let t = Double(k) / 60.0
                let decay = exp(-zeta * w0 * t)
                values.append(1.0 - (1.0 - start) * decay * (cos(wd * t) + (zeta * w0 / wd) * sin(wd * t)))
            }
        }
        return values
    }
}

extension OfflineDemoScriptRunner {
    func savedTagsDemo(_ params: [String: OfflineDemoScript.JSONValue]) {
        let singleTagEffect = params["singleTagEffect"]?.boolValue ?? true
        let forwardAuthorOnMedia = params["forwardAuthorOnMedia"]?.boolValue ?? true
        ReactionContextNode.demoSuppressesApplicationEffect = singleTagEffect
        ReactionContextNode.demoRevealTagsInPlace = params["revealInPlace"]?.boolValue ?? false
        ChatMessageBubbleItemNode.demoSavedForwardAuthorOnMedia = forwardAuthorOnMedia
        self.log("command savedTagsDemo: singleTagEffect \(singleTagEffect), forwardAuthorOnMedia \(forwardAuthorOnMedia)")
    }

    // SearchBarTextField repositions its placeholder in a single layout
    // pass while the token is still animating. Fade just the native label
    // through that pass, keeping the field, magnifier and chip live.
    func easeTagPlaceholder(hold: Double) {
        guard let root = self.targets.currentChat?.chatDisplayNode.searchNavigationNode?.view else { return }
        let labels = OfflineDemoTargets.views(in: root, where: { view in
            guard view.superview is UITextField, let text = view.asyncdisplaykit_node as? ImmediateTextNode else { return false }
            return (text.attributedText?.length ?? 0) > 0
        })
        guard let label = labels.first else { return }
        let duration = hold + 0.29
        let fade = CAKeyframeAnimation(keyPath: "opacity")
        fade.duration = duration
        fade.keyTimes = [0, NSNumber(value: hold * 0.8 / duration), NSNumber(value: (hold + 0.09) / duration), 1]
        fade.values = [1, 0, 0, 1]
        fade.timingFunctions = Array(repeating: CAMediaTimingFunction(name: .easeInEaseOut), count: 3)
        label.layer.add(fade, forKey: "demoTagPlaceholder")
        self.log("tagFilterPlaceholder")
    }

    func armTagFilterCrossfade(_ params: [String: OfflineDemoScript.JSONValue]) {
        guard let chat = self.targets.currentChat else {
            self.fail("tagFilterCrossfade: no chat on screen")
            return
        }
        let historyNode = chat.chatDisplayNode.historyNode
        let historyView = historyNode.view
        guard historyView.window != nil, historyView.bounds.width > 1.0, historyView.bounds.height > 1.0 else {
            self.fail("tagFilterCrossfade: the chat's list is not on screen")
            return
        }
        let started = CACurrentMediaTime()
        let size = historyView.bounds.size
        let rotated = historyNode.rotated
        let format = UIGraphicsImageRendererFormat()
        format.scale = UIScreenScale
        format.opaque = false
        let image = UIGraphicsImageRenderer(size: size, format: format).image { context in
            if rotated {
                // the list is drawn turned by 180° (its view's transform): pictured turned back, as the app's own picture of
                // it (ChatControllerNode.updateIsBlurred), so the picture stands untransformed in the list's frame
                context.cgContext.translateBy(x: size.width / 2.0, y: size.height / 2.0)
                context.cgContext.scaleBy(x: -1.0, y: -1.0)
                context.cgContext.translateBy(x: -size.width / 2.0, y: -size.height / 2.0)
            }
            let _ = historyView.drawHierarchy(in: CGRect(origin: CGPoint(), size: size), afterScreenUpdates: false)
        }
        let pictureMs = Int(((CACurrentMediaTime() - started) * 1000.0).rounded())

        var anchor: CGPoint?
        var chipText = "no chip"
        if let panel = self.targets.searchTagsPanel() {
            let strip = panel.demoScrollView.convert(panel.demoScrollView.bounds, to: nil)
            if let name = params["chip"]?.stringValue, let reaction = OfflineDemoTargets.demoTagReaction(name), let chip = panel.demoItemView(reaction: reaction) {
                let chipFrame = chip.convert(chip.bounds, to: nil)
                anchor = CGPoint(x: chipFrame.midX, y: strip.maxY)
                chipText = "chip \(name) at x \(Int(chipFrame.midX.rounded()))"
            } else {
                anchor = CGPoint(x: strip.midX, y: strip.maxY)
                chipText = "chip \(params["chip"]?.stringValue ?? "-") not found: the strip's centre"
            }
        }

        let pending = OfflineDemoSavedTags.Pending(
            image: image,
            anchor: anchor,
            land: params["land"]?.stringValue,
            inset: CGFloat(params["inset"]?.doubleValue ?? 8.0),
            windowBottom: CGFloat(params["windowBottom"]?.doubleValue ?? 603.0),
            maxCut: CGFloat(params["maxCut"]?.doubleValue ?? 2.0),
            fade: params["fade"]?.doubleValue ?? 0.06,
            hold: (params["hold"]?.doubleValue ?? 1.0) / 60.0,
            scaleFrom: params["scaleFrom"]?.doubleValue ?? 0.88,
            scaleDelay: (params["scaleDelay"]?.doubleValue ?? 2.0) / 60.0,
            springOmega: params["springOmega"]?.doubleValue ?? 29.7,
            springDamping: params["springDamping"]?.doubleValue ?? 0.58,
            springDuration: params["springDuration"]?.doubleValue ?? 0.35,
            groupOpacity: params["groupOpacity"]?.boolValue ?? true
        )
        if let frames = params["revealFrames"]?.doubleValue, (2 ... 120).contains(frames) {
            pending.revealFrames = Int(frames)
            pending.reverse = params["reverse"]?.boolValue ?? false
            pending.bottom = OfflineDemoSavedTags.bottomMessage()
        }
        if let previous = OfflineDemoSavedTags.pendingFilterSwap, previous.cover == nil {
            self.log("tagFilterCrossfade: the previous arming was never used (replaced)")
        }
        OfflineDemoSavedTags.pendingFilterSwap = pending
        self.log("command tagFilterCrossfade at \(String(format: "%.3f", self.now)): picture \(Int(size.width))x\(Int(size.height)) pt in \(pictureMs) ms, \(chipText), land \"\(pending.land ?? "-")\" + \(pending.inset) pt")
    }
}
