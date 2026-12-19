import Foundation
import UIKit
import Display
import SwiftSignalKit
import TelegramPresentationData
import ContextUI
import DustEffect
import ChatMessageBubbleItemNode
import ChatMessageActionBubbleContentNode
import TextNodeWithEntities
import WallpaperBackgroundNode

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

/// Add weight to the same glyph outlines. Preserve the original advances and
/// baseline even when a translated label wraps. The optional glint travels on
/// the service bubble's own clipped layer, underneath the text.
func offlineDemoTextWave(on label: TextNode, text: NSAttributedString, alignment: NSTextAlignment,
                         color: UIColor, stroke: CGFloat, rtl: Bool, delay: Double, duration: Double,
                         plate: CALayer? = nil) {
    let bounds = label.bounds
    let heavier = ImmediateTextNode()
    heavier.isUserInteractionEnabled = false
    heavier.isAccessibilityElement = false
    heavier.displaysAsynchronously = false
    heavier.attributedText = text
    heavier.textAlignment = alignment
    heavier.textStroke = (color, stroke)
    if plate != nil { heavier.maximumNumberOfLines = 0 }
    _ = heavier.updateLayout(bounds.size)
    heavier.frame = bounds
    label.addSubnode(heavier)

    let startTime = CACurrentMediaTime() + delay
    func sweep(_ gradient: CAGradientLayer, in rect: CGRect, radius: CGFloat, alphas: [CGFloat]) {
        gradient.startPoint = CGPoint(x: 0, y: 0.5)
        gradient.endPoint = CGPoint(x: 1, y: 0.5)
        gradient.colors = alphas.map { UIColor(white: 1, alpha: $0).cgColor }
        gradient.bounds = CGRect(x: 0, y: 0, width: radius * 2, height: rect.height * 2)
        let start = rtl ? rect.maxX + radius : rect.minX - radius
        let end = rtl ? rect.minX - radius : rect.maxX + radius
        gradient.position = CGPoint(x: end, y: rect.midY)
        let travel = CABasicAnimation(keyPath: "position.x")
        travel.fromValue = start
        travel.toValue = end
        travel.beginTime = gradient.convertTime(startTime, from: nil)
        travel.duration = duration
        travel.fillMode = .backwards
        travel.timingFunction = CAMediaTimingFunction(controlPoints: 0.23, 0.11, 0.68, 0.92)
        gradient.add(travel, forKey: "demoTextWave")
    }

    let wave = CAGradientLayer()
    let glint = CAGradientLayer()
    let radius = min(54.0, bounds.width * 0.36)
    CATransaction.begin()
    CATransaction.setDisableActions(true)
    CATransaction.setCompletionBlock {
        heavier.removeFromSupernode()
        glint.removeFromSuperlayer()
    }
    heavier.layer.mask = wave
    sweep(wave, in: bounds, radius: radius, alphas: [0, 0.12, 0.85, 1, 0.85, 0.12, 0])
    if let plate {
        plate.addSublayer(glint)
        glint.setAffineTransform(CGAffineTransform(rotationAngle: rtl ? 0.34 : -0.34))
        sweep(glint, in: plate.bounds, radius: radius, alphas: [0, 0.015, 0.09, 0.30, 0.09, 0.015, 0])
    }
    CATransaction.commit()
}

extension OfflineDemoScriptRunner {
    func emphasizeSharingNotice(duration: Double) {
        guard let chat = self.targets.currentChat else {
            self.fail("sharing notice: no chat")
            return
        }
        let target = chat.presentationData.strings.Notification_CopyProtection_EnabledYou
        for message in self.targets.visibleMessages() {
            guard let bubble = message.node as? ChatMessageBubbleItemNode else { continue }
            for case let action as ChatMessageActionBubbleContentNode in bubble.contentNodes {
                let label = action.labelNode.textNode
                guard let layout = label.cachedLayout, let text = layout.attributedString,
                      text.string.contains(target), !label.bounds.isEmpty,
                      let plate = action.backgroundNode, !plate.bounds.isEmpty else { continue }
                let rtl = action.view.effectiveUserInterfaceLayoutDirection == .rightToLeft
                let color = text.attribute(.foregroundColor, at: 0, effectiveRange: nil) as? UIColor ?? .white
                offlineDemoTextWave(on: label, text: text, alignment: layout.resolvedAlignment,
                    color: color, stroke: 0.84, rtl: rtl, delay: 0, duration: duration, plate: plate.layer)
                self.log("sharingNotice wave+glint \(duration) s at \(self.now)")
                return
            }
        }
        self.fail("sharing notice: missing localized service message")
    }
}

/// Keep the same chat and sticker clock running while the history is redacted.
/// The keyboard strip is part of the screenshot illustration, below the crop.
final class OfflineDemoBlockedScreenshot {
    private let screen: UIView
    private let history: UIView
    private let ground = UIView()
    private let shutter = CALayer()
    private let outline = CAShapeLayer()
    private let heading = UIView()
    private let keys = UIView()
    private let restoreStatus: () -> Void
    private let clipped: Bool
    private let height: CGFloat

    init?(screen: UIView, history: UIView, height: CGFloat, title: String, restoreStatus: @escaping () -> Void) {
        guard let parent = screen.superview, screen.window != nil, height > 0, height < screen.bounds.height,
              let dir = OfflineDemoScript.scriptDirectory,
              let image = UIImage(contentsOfFile: dir.appendingPathComponent("pm-keyboard.png").path)?.cgImage,
              let icon = UIImage(bundleImageName: "Stories/ScreenshotsOffIcon") else { return nil }
        self.screen = screen
        self.history = history
        self.restoreStatus = restoreStatus
        self.height = height
        self.clipped = screen.clipsToBounds

        let w = screen.bounds.width
        self.ground.frame = screen.frame
        self.ground.isUserInteractionEnabled = false
        let backdrop = CAGradientLayer()
        backdrop.frame = self.ground.bounds
        backdrop.colors = [UIColor(rgb: 0x5d386f).cgColor, UIColor(rgb: 0x32224e).cgColor]
        self.ground.layer.addSublayer(backdrop)
        parent.insertSubview(self.ground, belowSubview: screen)

        let label = UILabel()
        label.textColor = .white
        label.text = title
        label.font = UIFont.systemFont(ofSize: 18, weight: .semibold)
        label.adjustsFontSizeToFitWidth = true
        label.minimumScaleFactor = 0.65
        label.sizeToFit()
        let textWidth = min(ceil(label.bounds.width), w - 76)
        let camera = UIImageView(image: icon.withRenderingMode(.alwaysTemplate))
        camera.tintColor = .white
        camera.contentMode = .scaleAspectFit
        camera.frame = CGRect(x: 0, y: 1, width: 32, height: 32)
        label.frame = CGRect(x: 42, y: 0, width: textWidth, height: 34)
        self.heading.bounds.size = CGSize(width: textWidth + 42, height: 34)
        self.heading.center = CGPoint(x: w * 0.5, y: height * 0.15)
        self.heading.addSubview(camera)
        self.heading.addSubview(label)
        self.ground.addSubview(self.heading)

        // Five guide marks follow the display itself. A dashed rectangle
        // changes its phase at the second corner on taller screens.
        let unit = w / 402
        let gap = 7 * unit
        let radius = 37 * unit
        let guides = CGMutablePath()
        for direction: CGFloat in [-1, 1] {
            let x = w * 0.5 + direction * (w * 0.5 + gap)
            let top = -gap
            guides.move(to: CGPoint(x: x - direction * 46 * unit, y: top))
            guides.addArc(tangent1End: CGPoint(x: x, y: top),
                          tangent2End: CGPoint(x: x, y: top + 46 * unit), radius: radius)
            guides.addLine(to: CGPoint(x: x, y: top + 46 * unit))
            let side = height * 0.68
            guides.move(to: CGPoint(x: x, y: side))
            guides.addLine(to: CGPoint(x: x, y: side + 52 * unit))
        }
        guides.move(to: CGPoint(x: w * 0.5 - 26 * unit, y: -gap))
        guides.addLine(to: CGPoint(x: w * 0.5 + 26 * unit, y: -gap))
        self.outline.frame = screen.bounds
        self.outline.path = guides
        self.outline.fillColor = nil
        self.outline.strokeColor = UIColor.white.withAlphaComponent(0.73).cgColor
        self.outline.lineWidth = 3.4 * unit
        self.outline.lineCap = .round
        self.ground.layer.addSublayer(self.outline)
        // The RGB keyboard capture includes its original wallpaper outside
        // the key plane. Keep only the interior and let the real chat show
        // through the continuous corners, including during the zoom.
        let pixels = CGSize(width: image.width, height: image.height)
        self.keys.frame = CGRect(x: 0, y: height, width: w, height: w * pixels.height / pixels.width)
        let keyLayer = self.keys.layer
        keyLayer.contents = image
        keyLayer.contentsRect = CGRect(x: 0, y: 0, width: 1, height: 1)
            .insetBy(dx: 3 / pixels.width, dy: 3 / pixels.height)
        keyLayer.masksToBounds = true
        keyLayer.maskedCorners = [.layerMinXMinYCorner, .layerMaxXMinYCorner]
        keyLayer.cornerCurve = .continuous
        keyLayer.cornerRadius = 30 * unit
        keyLayer.borderColor = UIColor.white.withAlphaComponent(0.55).cgColor
        keyLayer.borderWidth = 0.65 * unit
        self.keys.isUserInteractionEnabled = false
        screen.addSubview(self.keys)
        screen.clipsToBounds = true
    }

    func animate(_ move: OfflineDemoMotion.Track, entering: Bool, completion: @escaping () -> Void) {
        let travel = move.values.map { CGFloat(entering ? $0 : 1 - $0) }
        let transforms = travel.map { progress -> NSValue in
            let scale = 1 - 0.30 * progress
            // Move the top edge and scale around the same point on the live screen.
            let y = self.height * 0.22 * progress - self.screen.bounds.midY * (1 - scale)
            let transform = CGAffineTransform(a: scale, b: 0, c: 0, d: scale, tx: 0, ty: y)
            return NSValue(caTransform3D: CATransform3DMakeAffineTransform(transform))
        }
        func play(_ layer: CALayer, _ key: String, _ values: [Any]) {
            let animation = CAKeyframeAnimation(keyPath: key)
            animation.duration = move.duration
            animation.values = values
            animation.isRemovedOnCompletion = false
            animation.fillMode = .forwards
            layer.add(animation, forKey: "blocked." + key)
        }
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        CATransaction.setCompletionBlock(completion)
        play(self.screen.layer, "transform", transforms)
        play(self.outline, "transform", transforms)
        play(self.screen.layer, "cornerRadius", travel.map { 30 * $0 })
        play(self.heading.layer, "opacity", travel.map { max(0, ($0 - 0.60) / 0.40) })
        play(self.outline, "opacity", travel.map { max(0, ($0 - 0.55) / 0.45) })
        if entering {
            // Layout may restore history opacity when sharing changes.
            // Keep the entire list hidden until the return animation owns it.
            self.history.isHidden = true
            let shutter = self.shutter
            shutter.frame = self.screen.bounds
            shutter.backgroundColor = UIColor.white.cgColor
            self.screen.layer.addSublayer(shutter)
            play(shutter, "opacity", travel.map { max(0, 0.96 - $0 * 1.65) })
        } else {
            self.history.isHidden = false
            play(self.history.layer, "opacity", travel.map { max(0, 1 - $0 * 2.4) })
        }
        CATransaction.commit()
    }

    func remove() {
        self.history.isHidden = false
        self.history.layer.removeAnimation(forKey: "blocked.opacity")
        self.screen.layer.removeAnimation(forKey: "blocked.transform")
        self.screen.layer.removeAnimation(forKey: "blocked.cornerRadius")
        self.screen.clipsToBounds = self.clipped
        self.shutter.removeFromSuperlayer()
        self.ground.removeFromSuperview()
        self.keys.removeFromSuperview()
        self.restoreStatus()
    }
}
