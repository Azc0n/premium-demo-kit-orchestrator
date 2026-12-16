import Foundation
import UIKit
import AsyncDisplayKit
import Display
import ComponentFlow
import ChatEmptyNode

/// Business intro. Keep the live text nodes in both chats, revealing the glyphs
/// in reading order. Only the backgrounds blend during the navigation handoff.
final class OfflineDemoChatDissolve {
    static let oldTitleFrom = 0.00, oldTitleTo = 0.29
    static let oldLinesFrom = 0.08, oldLinesSpan = 0.43
    static let oldStickerFrom = 0.288, oldStickerTo = 0.503
    static let oldNameFrom = 0.125, oldNameTo = 0.355
    static let pushAt = 0.06
    static let coverFrom = 0.204, coverTo = 0.731
    static let newNameFrom = 0.37, newNameTo = 0.60
    static let newTitleFrom = 0.25, newTitleTo = 0.51
    static let newLinesFrom = 0.315, newLinesSpan = 0.512
    // The outgoing silhouette clears the tray before the next duck opens.
    static let newStickerFrom = 0.49, newStickerTo = 0.988

    private static var running: [OfflineDemoChatDissolve] = []
    private var link: CADisplayLink?
    private var newChat: (() -> ChatControllerImpl?)?
    private let start: CFTimeInterval
    private let fade: Double
    private let oldChat: ChatControllerImpl?
    private var newDone = false
    private let log: (String) -> Void
    private var maskedText: [CALayer] = []

    private init(start: CFTimeInterval, fade: Double, oldChat: ChatControllerImpl?, log: @escaping (String) -> Void) {
        self.start = start
        self.fade = fade
        self.oldChat = oldChat
        self.log = log
    }

    static func cardContent(in view: UIView) -> UIView? {
        if view.asyncdisplaykit_node is ChatEmptyNodeGreetingChatContent {
            return view
        }
        for subview in view.subviews {
            if let found = OfflineDemoChatDissolve.cardContent(in: subview) {
                return found
            }
        }
        return nil
    }

    private static func animateOpacity(_ layer: CALayer, from: Float, to: Float, begin: CFTimeInterval, duration: Double, key: String) {
        let animation = CABasicAnimation(keyPath: "opacity")
        animation.fromValue = from
        animation.toValue = to
        animation.beginTime = layer.convertTime(begin, from: nil)
        animation.duration = max(1.0 / 60.0, duration)
        animation.timingFunction = CAMediaTimingFunction(name: .easeInEaseOut)
        animation.fillMode = .both
        animation.isRemovedOnCompletion = false
        layer.add(animation, forKey: key)
    }

    private static func animateScale(_ layer: CALayer, from: CGFloat, to: CGFloat, begin: CFTimeInterval, duration: Double, spring: Bool, key: String) {
        let animation: CABasicAnimation
        if spring {
            let s = CASpringAnimation(keyPath: "transform.scale")
            s.damping = 25.0
            s.stiffness = 415.0
            s.mass = 0.9
            s.initialVelocity = 0.0
            animation = s
        } else {
            animation = CABasicAnimation(keyPath: "transform.scale")
            animation.timingFunction = CAMediaTimingFunction(name: .easeInEaseOut)
        }
        animation.fromValue = from
        animation.toValue = to
        animation.beginTime = layer.convertTime(begin, from: nil)
        animation.duration = max(1.0 / 60.0, duration)
        animation.fillMode = .both
        animation.isRemovedOnCompletion = false
        layer.add(animation, forKey: key)
    }

    private static func animateSlideY(_ layer: CALayer, fromDelta: CGFloat, toDelta: CGFloat, begin: CFTimeInterval, duration: Double, key: String) {
        let animation = CABasicAnimation(keyPath: "transform.translation.y")
        animation.fromValue = fromDelta
        animation.toValue = toDelta
        animation.beginTime = layer.convertTime(begin, from: nil)
        animation.duration = max(1.0 / 60.0, duration)
        animation.timingFunction = CAMediaTimingFunction(name: .easeInEaseOut)
        animation.fillMode = .both
        animation.isRemovedOnCompletion = false
        layer.add(animation, forKey: key)
    }

    private static func animateBlur(_ layer: CALayer, fromRadius: CGFloat, toRadius: CGFloat, begin: CFTimeInterval, duration: Double) {
        let delay = max(0.0, begin - CACurrentMediaTime())
        ComponentTransition(animation: .curve(duration: max(1.0 / 60.0, duration), curve: .easeInOut))
            .animateBlur(layer: layer, fromRadius: fromRadius, toRadius: toRadius, delay: delay)
    }

    // Moving a feathered mask across each baseline retains the actual type
    // metrics, kerning, and subpixel antialiasing of the rendered text.
    private func revealText(_ view: UIView, lines: Int, incoming: Bool, offset: Double, span: Double) {
        let bounds = view.bounds
        guard bounds.width > 1, bounds.height > 1 else { return }
        let mask = CALayer()
        mask.frame = bounds
        let rows = max(lines, 1)
        let rowHeight = bounds.height / CGFloat(rows)
        let lag = rows == 1 ? 0 : span * 0.484 / Double(rows - 1)
        let duration = span - lag * Double(rows - 1)
        let scale = max(1.0, view.traitCollection.displayScale)
        let clear = UIColor.clear.cgColor
        let ink = UIColor.black.cgColor
        let rtl = view.effectiveUserInterfaceLayoutDirection == .rightToLeft
        for row in 0 ..< rows {
            let band = CAGradientLayer()
            let y0 = round(CGFloat(row) * rowHeight * scale) / scale
            let y1 = round(CGFloat(row + 1) * rowHeight * scale) / scale
            band.bounds = CGRect(x: 0, y: 0, width: bounds.width * 3.0, height: y1 - y0)
            band.colors = incoming ? [ink, ink, clear, clear] : [clear, clear, ink, ink]
            band.locations = [0, 0.441, 0.559, 1]
            band.startPoint = CGPoint(x: rtl ? 1 : 0, y: 0.5)
            band.endPoint = CGPoint(x: rtl ? 0 : 1, y: 0.5)
            let start = bounds.width * (rtl ? 1.15 : -0.15)
            let end = bounds.width - start
            band.position = CGPoint(x: end, y: (y0 + y1) / 2)
            mask.addSublayer(band)
            let sweep = CABasicAnimation(keyPath: "position.x")
            sweep.fromValue = start
            sweep.toValue = end
            sweep.beginTime = view.layer.convertTime(self.start + self.fade * (offset + Double(row) * lag), from: nil)
            sweep.duration = self.fade * duration
            sweep.timingFunction = CAMediaTimingFunction(controlPoints: 0.30, 0.04, 0.70, 0.96)
            sweep.fillMode = .both
            sweep.isRemovedOnCompletion = false
            band.add(sweep, forKey: "demoTextReveal")
        }
        view.layer.mask = mask
        self.maskedText.append(view.layer)
    }

    static func begin(oldChat: ChatControllerImpl?, fade: Double, log: @escaping (String) -> Void) -> OfflineDemoChatDissolve {
        let now = CACurrentMediaTime()
        let dissolve = OfflineDemoChatDissolve(start: now, fade: fade, oldChat: oldChat, log: log)
        OfflineDemoChatDissolve.running.append(dissolve)
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        var wiped = false
        if let oldView = oldChat?.view, let content = OfflineDemoChatDissolve.cardContent(in: oldView), content.subviews.count >= 3 {
            let titleView = content.subviews[0]
            let bodyView = content.subviews[1]
            let stickerView = content.subviews[2]

            dissolve.revealText(titleView, lines: 1, incoming: false, offset: Self.oldTitleFrom, span: Self.oldTitleTo - Self.oldTitleFrom)
            let lineCount = max(1, min(5, Int(round(bodyView.bounds.height / 18.0))))
            dissolve.revealText(bodyView, lines: lineCount, incoming: false, offset: Self.oldLinesFrom, span: Self.oldLinesSpan)
            // 3. Outgoing sticker: shrink + gentle blur + fade out
            let stickerStart = now + fade * Self.oldStickerFrom
            let stickerDur = fade * (Self.oldStickerTo - Self.oldStickerFrom)
            stickerView.layer.allowsGroupOpacity = true
            Self.animateOpacity(stickerView.layer, from: 1.0, to: 0.0, begin: stickerStart, duration: stickerDur, key: "dissolve.oldStickerAlpha")
            Self.animateScale(stickerView.layer, from: 1.0, to: 0.48, begin: stickerStart, duration: stickerDur, spring: false, key: "dissolve.oldStickerScale")
            Self.animateBlur(stickerView.layer, fromRadius: 0.0, toRadius: 2.0, begin: stickerStart, duration: stickerDur)
            wiped = true
        }
        if let title = oldChat?.chatTitleView {
            let nameStart = now + fade * Self.oldNameFrom
            let nameDur = fade * (Self.oldNameTo - Self.oldNameFrom)
            title.layer.allowsGroupOpacity = true
            Self.animateOpacity(title.layer, from: 1.0, to: 0.0, begin: nameStart, duration: nameDur, key: "dissolve.oldName")
            Self.animateSlideY(title.layer, fromDelta: 0.0, toDelta: -8.0, begin: nameStart, duration: nameDur, key: "dissolve.oldNameY")
        }
        CATransaction.commit()
        log("switchChat lines (text wave): old card=\(wiped), old name=\(oldChat?.chatTitleView != nil)")
        return dissolve
    }

    func handOver(oldView: UIView, newChat: @escaping () -> ChatControllerImpl?) {
        self.newChat = newChat
        let now = CACurrentMediaTime()
        let coverStart = max(now, self.start + self.fade * Self.coverFrom)
        let coverEnd = max(coverStart + 1.0 / 60.0, self.start + self.fade * Self.coverTo)
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        oldView.layer.allowsGroupOpacity = true
        Self.animateOpacity(oldView.layer, from: 1.0, to: 0.0, begin: coverStart, duration: coverEnd - coverStart, key: "dissolve.cover")
        CATransaction.commit()
        self.log("switchChat lines: handed over at \(Int(((now - self.start) / self.fade * 100.0).rounded()))%")
        self.applyNew()
        if !self.newDone {
            let link = CADisplayLink(target: DisplayLinkTarget(self), selector: #selector(DisplayLinkTarget.tick))
            link.add(to: .main, forMode: .common)
            self.link = link
        }
        let cleanupAt = max(self.start + self.fade + 0.08, coverEnd + 0.08)
        let oldChat = self.oldChat
        DispatchQueue.main.asyncAfter(deadline: .now() + max(0.05, cleanupAt - now), execute: { [weak self] in
            CATransaction.begin()
            CATransaction.setDisableActions(true)
            for layer in self?.maskedText ?? [] {
                layer.mask = nil
            }
            self?.maskedText.removeAll()
            if let content = OfflineDemoChatDissolve.cardContent(in: oldView) {
                content.layer.mask = nil
                for subview in content.subviews.prefix(3) {
                    subview.alpha = 1.0
                    subview.layer.removeAllAnimations()
                    subview.layer.filters = nil
                    subview.layer.allowsGroupOpacity = false
                }
            }
            oldChat?.chatTitleView?.layer.removeAnimation(forKey: "dissolve.oldName")
            oldChat?.chatTitleView?.layer.removeAnimation(forKey: "dissolve.oldNameY")
            oldChat?.chatTitleView?.layer.allowsGroupOpacity = false
            oldView.layer.removeAnimation(forKey: "dissolve.cover")
            oldView.removeFromSuperview()
            oldView.alpha = 1.0
            oldView.layer.allowsGroupOpacity = false
            if let chat = newChat(), let content = OfflineDemoChatDissolve.cardContent(in: chat.view) {
                for subview in content.subviews.prefix(3) {
                    subview.alpha = 1.0
                    subview.layer.removeAnimation(forKey: "dissolve.newTitle")
                    subview.layer.removeAnimation(forKey: "dissolve.newBody")
                    subview.layer.removeAnimation(forKey: "dissolve.newStickerAlpha")
                    subview.layer.removeAnimation(forKey: "dissolve.newStickerScale")
                    subview.layer.filters = nil
                    subview.layer.allowsGroupOpacity = false
                }
                chat.chatTitleView?.layer.removeAnimation(forKey: "dissolve.newName")
                chat.chatTitleView?.layer.removeAnimation(forKey: "dissolve.newNameY")
                chat.chatTitleView?.layer.allowsGroupOpacity = false
            }
            CATransaction.commit()
            if let self {
                self.link?.invalidate()
                self.link = nil
                OfflineDemoChatDissolve.running.removeAll(where: { $0 === self })
            }
        })
    }

    private final class DisplayLinkTarget: NSObject {
        weak var dissolve: OfflineDemoChatDissolve?

        init(_ dissolve: OfflineDemoChatDissolve) {
            self.dissolve = dissolve
        }

        @objc func tick() {
            self.dissolve?.applyNew()
        }
    }

    private func applyNew() {
        guard !self.newDone, let chat = self.newChat?(), chat.isNodeLoaded else {
            return
        }
        guard let content = OfflineDemoChatDissolve.cardContent(in: chat.view), content.subviews.count >= 3 else {
            return
        }
        self.newDone = true
        self.link?.invalidate()
        self.link = nil
        CATransaction.begin()
        CATransaction.setDisableActions(true)

        let titleView = content.subviews[0]
        let bodyView = content.subviews[1]
        let stickerView = content.subviews[2]

        self.revealText(titleView, lines: 1, incoming: true, offset: Self.newTitleFrom, span: Self.newTitleTo - Self.newTitleFrom)
        let lineCount = max(1, min(5, Int(round(bodyView.bounds.height / 18.0))))
        self.revealText(bodyView, lines: lineCount, incoming: true, offset: Self.newLinesFrom, span: Self.newLinesSpan)
        // 3. Incoming sticker: spring pop-in + unblur
        let stickerStart = self.start + self.fade * Self.newStickerFrom
        let stickerDur = self.fade * (Self.newStickerTo - Self.newStickerFrom)
        stickerView.layer.allowsGroupOpacity = true
        Self.animateOpacity(stickerView.layer, from: 0.0, to: 1.0, begin: stickerStart, duration: stickerDur * 0.57, key: "dissolve.newStickerAlpha")
        Self.animateScale(stickerView.layer, from: 0.553, to: 1.0, begin: stickerStart, duration: stickerDur, spring: true, key: "dissolve.newStickerScale")
        Self.animateBlur(stickerView.layer, fromRadius: 2.0, toRadius: 0.0, begin: stickerStart, duration: stickerDur * 0.75)

        // 4. Incoming header title: slide up from +8pt -> 0 + unblur + opacity 0 -> 1
        if let title = chat.chatTitleView {
            let nameStart = self.start + self.fade * Self.newNameFrom
            let nameDur = self.fade * (Self.newNameTo - Self.newNameFrom)
            title.layer.allowsGroupOpacity = true
            Self.animateOpacity(title.layer, from: 0.0, to: 1.0, begin: nameStart, duration: nameDur, key: "dissolve.newName")
            Self.animateSlideY(title.layer, fromDelta: 8.0, toDelta: 0.0, begin: nameStart, duration: nameDur, key: "dissolve.newNameY")
        }

        CATransaction.commit()
        self.log("switchChat lines (text wave): new card armed at \(Int(((CACurrentMediaTime() - self.start) / self.fade * 100.0).rounded()))%")
    }
}
