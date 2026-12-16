import Foundation
import UIKit
import Display
import SwiftSignalKit
import TelegramCore
import AccountContext
import Lottie
import AppBundle
import TextFormat
import EmojiTextAttachmentView
import EmojiStatusComponent
import ChatMessageItemView

/// emoji_status (offline demo, `command` beats): live emoji status changes and the old clip's post effects done in-app.
///
/// - `setEmojiStatus`: params.peer (a profile name, or "me") gets params.emoji (a customEmoji / pack item name; absent =
///   no status, the Premium star); params.burst names a target (a chat list row, a member row) whose status icon then
///   pops in with the app's status-set burst (the generic effect with the emoji's copies) after params.delay s;
///   params.peers [{peer, emoji}] sets several at once (the reset), without bursts.
/// - `statusBurst`: the burst alone at the status icon inside params.target.
/// - `rowPulse`: params.target (a row) lifts and grows params.scale and back (params.up / params.down s): a copy of the
///   window's pixels at the row, so its card grows with it.
/// The bursts played so far: kept on their (empty) last frame until the reset, so the end of a burst is no change of
/// the screen (a removal after the effect's still tail read as a dropped frame). The reset hands them back to the pool,
/// so a take replays the views its warm-up built (building one, the effect's layers and seven emoji layers, stalls the
/// main thread for a few frames).
private var demoBurstViews: [(fileId: Int64, view: AnimationView)] = []
private var demoBurstPool: [Int64: [AnimationView]] = [:]
private var demoBurstComposition: Animation?

extension OfflineDemoScriptRunner {
    private func demoEmojiFileId(_ name: String?) -> Int64? {
        guard let name, !name.isEmpty else {
            return nil
        }
        return TelegramOfflineDemo.customEmojiFileIds[name] ?? TelegramOfflineDemo.emojiPackItemNames[name]
    }

    private func demoPeerId(_ name: String) -> EnginePeer.Id? {
        if name == "me" || name == "self" {
            return self.context.account.peerId
        }
        return TelegramOfflineDemo.peerIdsByName[name]
    }

    func demoSetEmojiStatus(_ params: [String: OfflineDemoScript.JSONValue]) {
        var entries: [(peer: String, emoji: String?)] = []
        if let peers = params["peers"]?.arrayValue {
            // the reset: the finished bursts go too
            for entry in demoBurstViews {
                entry.view.stop()
                entry.view.removeFromSuperview()
                entry.view.currentProgress = 0.0
                demoBurstPool[entry.fileId, default: []].append(entry.view)
            }
            demoBurstViews.removeAll()
            for entry in peers {
                if case let .object(object) = entry, let peer = object["peer"]?.stringValue {
                    entries.append((peer, object["emoji"]?.stringValue))
                }
            }
        } else if let peer = params["peer"]?.stringValue {
            entries.append((peer, params["emoji"]?.stringValue))
        }
        for entry in entries {
            guard let peerId = self.demoPeerId(entry.peer) else {
                self.log("command setEmojiStatus: no peer \(entry.peer)")
                continue
            }
            let fileId = self.demoEmojiFileId(entry.emoji)
            if entry.emoji != nil && fileId == nil {
                self.log("command setEmojiStatus: no emoji \(entry.emoji ?? "")")
                continue
            }
            let _ = offlineDemoSetEmojiStatus(account: self.context.account, peerId: peerId, fileId: fileId).startStandalone()
            self.log("command setEmojiStatus \(entry.peer) = \(entry.emoji ?? "none")")
        }
        if let burst = params["burst"]?.stringValue, !burst.isEmpty {
            self.demoStatusBurst(target: burst, delay: params["delay"]?.doubleValue ?? 0.12)
        }
    }

    /// The status icon inside a target (a row): the leftmost visible `EmojiStatusComponent` view whose centre lies in
    /// the target's frame.
    private func demoStatusIconView(inTarget name: String) -> UIView? {
        if let view = self.demoScopedStatusIconView(label: String(name.split(separator: ":", maxSplits: 1).last ?? Substring(name))) {
            return view
        }
        self.log("statusIcon \(name): the scoped lookup found none, whole-window search")
        guard let resolved = try? self.targets.resolve(name), let window = resolved.view.window else {
            return nil
        }
        var best: (view: UIView, frame: CGRect)?
        for view in OfflineDemoTargets.views(in: window, where: { $0 is EmojiStatusComponent.View }) {
            guard view.window != nil, !view.isHidden, view.alpha > 0.01, view.bounds.width > 1.0 else {
                continue
            }
            let frame = view.convert(view.bounds, to: window)
            guard resolved.frame.contains(CGPoint(x: frame.midX, y: frame.midY)) else {
                continue
            }
            if best == nil || frame.minX < best!.frame.minX {
                best = (view, frame)
            }
        }
        return best?.view
    }

    /// The cheap lookup (a whole-window search stalls a frame): one walk of the top screen for the views labelled
    /// `label` (a row) and the status icons; the icon on a labelled view's line, the leftmost.
    private func demoScopedStatusIconView(label: String) -> UIView? {
        guard let root = self.targets.topController?.view, let window = root.window, !label.isEmpty else {
            return nil
        }
        var rows: [CGRect] = []
        var icons: [(view: UIView, frame: CGRect)] = []
        func visit(_ view: UIView) {
            if view.isHidden || view.alpha < 0.01 {
                return
            }
            if view is EmojiStatusComponent.View {
                if view.bounds.width > 1.0 {
                    icons.append((view, view.convert(view.bounds, to: window)))
                }
                return
            }
            if let text = view.accessibilityLabel, text.hasPrefix(label) {
                rows.append(view.convert(view.bounds, to: window))
            }
            for subview in view.subviews {
                visit(subview)
            }
        }
        visit(root)
        var best: (view: UIView, frame: CGRect)?
        for icon in icons where icon.frame.intersects(window.bounds) {
            guard rows.contains(where: { $0.minY - 4.0 <= icon.frame.midY && icon.frame.midY <= $0.maxY + 4.0 && $0.height < 120.0 }) else {
                continue
            }
            if best == nil || icon.frame.minX < best!.frame.minX {
                best = icon
            }
        }
        return best?.view
    }

    func demoStatusBurst(target: String, delay: Double) {
        let start = { [weak self] in
            guard let self else {
                return
            }
            guard let iconView = self.demoStatusIconView(inTarget: target), let statusView = iconView as? EmojiStatusComponent.View else {
                self.log("command statusBurst: no status icon in \(target)")
                return
            }
            guard let fileId = statusView.demoFileId else {
                self.log("command statusBurst: the icon in \(target) shows no emoji")
                return
            }
            let _ = (self.context.engine.stickers.resolveInlineStickers(fileIds: [fileId])
            |> deliverOnMainQueue).startStandalone(next: { [weak self, weak iconView] files in
                guard let self, let iconView, let file = files[fileId] else {
                    return
                }
                self.demoPlayStatusBurst(on: iconView, file: file)
                self.log("command statusBurst \(target) at \(String(format: "%.3f", self.now))")
            })
        }
        if delay > 0.0 {
            DispatchQueue.main.asyncAfter(deadline: .now() + delay, execute: start)
        } else {
            start()
        }
    }

    /// `EmojiStatusSelectionComponent.animateOutToStatus`'s landing: the icon scales in from 0.3 and the generic small
    /// effect plays around it with the emoji in its seven placeholders.
    /// ai_compose (stage 2, DECISIONS 43): `frame` (window points) instead of around an icon, and then no icon pop.
    private func demoPlayStatusBurst(on iconView: UIView?, frame explicitFrame: CGRect? = nil, window explicitWindow: UIWindow? = nil, file: TelegramMediaFile) {
        guard let window = explicitWindow ?? iconView?.window else {
            return
        }
        let effectFrame: CGRect
        if let explicitFrame {
            effectFrame = explicitFrame
        } else if let iconView {
            let frame = iconView.convert(iconView.bounds, to: window)
            let size = max(frame.width, frame.height)
            effectFrame = frame.insetBy(dx: -size * 1.45, dy: -size * 1.45)
        } else {
            return
        }
        let fileId = file.fileId.id
        if var pooled = demoBurstPool[fileId], let view = pooled.popLast() {
            demoBurstPool[fileId] = pooled
            view.frame = effectFrame
            view.currentProgress = 0.0
            window.addSubview(view)
            iconView?.layer.zPosition = 50.0
            if let iconLayer = iconView?.layer {
                let pop = CAKeyframeAnimation(keyPath: "transform.scale")
                pop.values = [1.0, 1.78, 0.975, 1.0]
                pop.keyTimes = [0.0, 0.34, 0.72, 1.0]
                pop.duration = 0.62
                pop.timingFunctions = [
                    CAMediaTimingFunction(controlPoints: 0.22, 1.0, 0.36, 1.0),
                    CAMediaTimingFunction(name: .easeInEaseOut),
                    CAMediaTimingFunction(name: .easeOut)
                ]
                iconLayer.add(pop, forKey: "offlineDemoStatusBurstScale")
            }
            demoBurstViews.append((fileId, view))
            view.play(completion: nil)
            return
        }
        if demoBurstComposition == nil, let url = getAppBundle().url(forResource: "generic_reaction_small_effect", withExtension: "json"), let data = try? Data(contentsOf: url) {
            demoBurstComposition = try? Animation.from(data: data)
        }
        guard let composition = demoBurstComposition else {
            self.log("command statusBurst: no effect")
            return
        }
        let view = AnimationView(animation: composition, configuration: LottieConfiguration(renderingEngine: .mainThread, decodingStrategy: .codable))
        view.animationSpeed = 1.0
        view.backgroundColor = nil
        view.isOpaque = false
        view.isUserInteractionEnabled = false
        for i in 1 ... 7 {
            for animationLayer in view.allLayers(forKeypath: AnimationKeypath(keypath: "placeholder_\(i)")) {
                let itemLayer = InlineStickerItemLayer(
                    context: self.context,
                    userLocation: .other,
                    attemptSynchronousLoad: false,
                    emoji: ChatTextInputTextCustomEmojiAttribute(interactivelySelectedFromPackId: nil, fileId: file.fileId.id, file: file),
                    file: file,
                    cache: self.context.animationCache,
                    renderer: self.context.animationRenderer,
                    placeholderColor: UIColor(white: 0.0, alpha: 0.0),
                    pointSize: CGSize(width: 32.0, height: 32.0)
                )
                for sublayer in animationLayer.sublayers ?? [] {
                    sublayer.isHidden = true
                }
                itemLayer.isVisibleForAnimations = true
                itemLayer.frame = CGRect(origin: CGPoint(), size: CGSize(width: 500.0, height: 500.0))
                animationLayer.addSublayer(itemLayer)
            }
        }
        view.frame = effectFrame
        window.addSubview(view)
        iconView?.layer.zPosition = 50.0
        if let iconLayer = iconView?.layer {
            let pop = CAKeyframeAnimation(keyPath: "transform.scale")
            pop.values = [1.0, 1.78, 0.975, 1.0]
            pop.keyTimes = [0.0, 0.34, 0.72, 1.0]
            pop.duration = 0.62
            pop.timingFunctions = [
                CAMediaTimingFunction(controlPoints: 0.22, 1.0, 0.36, 1.0),
                CAMediaTimingFunction(name: .easeInEaseOut),
                CAMediaTimingFunction(name: .easeOut)
            ]
            iconLayer.add(pop, forKey: "offlineDemoStatusBurstScale")
        }
        demoBurstViews.append((fileId, view))
        view.play(completion: nil)
    }

    /// ai_compose (stage 2, DECISIONS 43): the burst around ✨ — the same generic small effect with params.emoji (a
    /// profile customEmoji / pack item name) in its seven placeholders, params.size pt square around params.at (screen
    /// points) or params.target's centre; nothing pops. params.release hands the played bursts back to the pool (the
    /// warm-up's view replays in the take: building one stalls the main thread for a few frames).
    func demoEffectBurst(_ params: [String: OfflineDemoScript.JSONValue]) {
        if params["release"]?.boolValue == true {
            for entry in demoBurstViews {
                entry.view.stop()
                entry.view.removeFromSuperview()
                entry.view.currentProgress = 0.0
                demoBurstPool[entry.fileId, default: []].append(entry.view)
            }
            demoBurstViews.removeAll()
            self.log("command effectBurst: released")
            return
        }
        guard let fileId = self.demoEmojiFileId(params["emoji"]?.stringValue), let window = self.targets.topController?.view.window else {
            self.log("command effectBurst: no emoji \(params["emoji"]?.stringValue ?? "") or no window")
            return
        }
        var center: CGPoint?
        if let at = params["at"]?.arrayValue, at.count == 2, let x = at[0].doubleValue, let y = at[1].doubleValue {
            center = CGPoint(x: x, y: y)
        } else if let target = params["target"]?.stringValue, let resolved = try? self.targets.resolve(target) {
            center = resolved.center
        }
        guard let center else {
            self.log("command effectBurst: no position")
            return
        }
        let size = CGFloat(params["size"]?.doubleValue ?? 140.0)
        let frame = CGRect(x: center.x - size / 2.0, y: center.y - size / 2.0, width: size, height: size)
        // The interactive writing effect is already authored around its own centre.
        // The warm-up requests the TGS frames once. Reuse Telegram's message-effect
        // renderer and its display-link clock for the actual run.
        if let relativePath = params["directTGS"]?.stringValue, let base = OfflineDemoScript.scriptDirectory {
            let path = base.appendingPathComponent(relativePath).standardizedFileURL.path
            if FileManager.default.fileExists(atPath: path) {
                if ChatMessageItemView.offlineDemoEffectLayer == nil {
                    self.installEffectPrerender()
                }
                let pixels = min(CGFloat(512.0), max(CGFloat(128.0), floor(size * 2.0)))
                if let makeLayer = ChatMessageItemView.offlineDemoEffectLayer {
                    guard let (layer, duration) = makeLayer(path, CGSize(width: pixels, height: pixels)) else {
                        self.log("effectBurst: preparing direct effect \(relativePath)")
                        return
                    }
                    let effect = UIView(frame: frame)
                    effect.backgroundColor = .clear
                    effect.isUserInteractionEnabled = false
                    // Upload the prepared writing animation during the lead,
                    // before the composer needs the main thread for typing.
                    var delay: Double = 0.0
                    if let playAt = params["playAt"]?.doubleValue,
                       let contents = layer.animation(forKey: "demoEffect")?.copy() as? CAKeyframeAnimation {
                        delay = max(0.0, playAt - self.now)
                        contents.beginTime += delay
                        layer.contents = nil
                        layer.add(contents, forKey: "demoEffect")
                    }
                    layer.frame = effect.bounds
                    effect.layer.addSublayer(layer)
                    if params["mirror"]?.boolValue == true {
                        effect.transform = CGAffineTransform(scaleX: -1.0, y: 1.0)
                    }
                    window.addSubview(effect)
                    DispatchQueue.main.asyncAfter(deadline: .now() + delay + duration + 0.05) { [weak effect] in
                        effect?.removeFromSuperview()
                    }
                    self.log("effectBurst: direct TGS \(relativePath) at \(frame)")
                    return
                }
            }
        }
        let _ = (self.context.engine.stickers.resolveInlineStickers(fileIds: [fileId])
        |> deliverOnMainQueue).startStandalone(next: { [weak self] files in
            guard let self, let file = files[fileId] else {
                return
            }
            self.demoPlayStatusBurst(on: nil, frame: frame, window: window, file: file)
            self.log("command effectBurst at \(String(format: "%.3f", self.now)): \(frame)")
        })
    }

    func demoRowPulse(target: String, scale: CGFloat, up: Double, down: Double, inset: CGFloat, cornerRadius: CGFloat) {
        guard let resolved = try? self.targets.resolve(target), let window = resolved.view.window else {
            self.log("command rowPulse: no \(target) on screen")
            return
        }
        let frame = resolved.frame.insetBy(dx: inset, dy: 0.0)
        guard let copy = window.resizableSnapshotView(from: frame, afterScreenUpdates: false, withCapInsets: .zero) else {
            self.log("command rowPulse: no snapshot")
            return
        }
        let container = UIView(frame: frame)
        container.isUserInteractionEnabled = false
        container.backgroundColor = .clear
        container.layer.cornerCurve = .continuous
        container.layer.cornerRadius = cornerRadius
        container.layer.shadowColor = UIColor.black.cgColor
        container.layer.shadowOpacity = 0.0
        container.layer.shadowRadius = 14.0
        container.layer.shadowOffset = CGSize(width: 0.0, height: 4.0)
        container.layer.shadowPath = UIBezierPath(roundedRect: container.bounds, cornerRadius: cornerRadius).cgPath
        copy.frame = container.bounds
        copy.backgroundColor = .white
        copy.layer.cornerCurve = .continuous
        copy.layer.cornerRadius = cornerRadius
        copy.clipsToBounds = true
        container.addSubview(copy)
        window.addSubview(container)
        let total = max(up + down, 0.01)
        // Keep scaled card cleanly inside screen bounds with margin so rounded corners & shadow never clip off edges.
        let safeScale = min(scale, max(1.0, (window.bounds.width - 18.0) / max(1.0, frame.width)))
        // The new inset group is already almost as wide as the canvas. Move
        // its icon and title together inside the pill, independently of the shadow.
        let title = target.hasPrefix("settings.row:") ? String(target.dropFirst("settings.row:".count)) : ""
        let titleWidth = ceil((title as NSString).size(withAttributes: [.font: UIFont.systemFont(ofSize: 17.0)]).width)
        // The snapshot includes the leading status glyph. Keep the trailing
        // control outside it and scale down the pulse for longer languages.
        let focusWidth = min(max(211.0, 64.0 + titleWidth + 8.0), frame.width - 36.0)
        let focusFrame = CGRect(x: 6, y: 8, width: focusWidth, height: frame.height - 16.0)
        let peak = min(1.32, max(1.0, (frame.width - 36.0) / max(1.0, focusWidth)))
        if let label = window.resizableSnapshotView(from: focusFrame.offsetBy(dx: frame.minX, dy: frame.minY), afterScreenUpdates: false, withCapInsets: .zero) {
            let backing = UIView(frame: focusFrame)
            backing.backgroundColor = .white
            copy.addSubview(backing)
            label.layer.anchorPoint = CGPoint(x: 0.0, y: 0.5)
            label.frame = focusFrame
            label.isUserInteractionEnabled = false
            copy.addSubview(label)
            let swell = CAKeyframeAnimation(keyPath: "transform.scale")
            swell.values = [1.0, peak, 1.0 + (peak - 1.0) * 0.89, 1.0]
            swell.keyTimes = [0, 0.39, 0.60, 1.0]
            swell.duration = total
            swell.timingFunctions = [CAMediaTimingFunction(name: .easeInEaseOut),CAMediaTimingFunction(name: .easeInEaseOut),CAMediaTimingFunction(name: .easeInEaseOut)]
            label.layer.add(swell, forKey: "labelFocus")
        }
        let animation = CAKeyframeAnimation(keyPath: "transform.scale")
        animation.values = [1.0, safeScale, 1.0]
        animation.keyTimes = [0.0, NSNumber(value: up / total), 1.0]
        let ease = CAMediaTimingFunction(name: .easeInEaseOut)
        animation.timingFunctions = [ease, ease]
        animation.duration = total
        animation.isRemovedOnCompletion = true
        let shadow = CAKeyframeAnimation(keyPath: "shadowOpacity")
        shadow.values = [0.0, 0.115, 0.0]
        shadow.keyTimes = animation.keyTimes
        shadow.timingFunctions = animation.timingFunctions
        shadow.duration = total
        container.layer.add(animation, forKey: "offlineDemoRowPulse")
        container.layer.add(shadow, forKey: "offlineDemoRowPulseShadow")
        DispatchQueue.main.asyncAfter(deadline: .now() + total) { [weak container] in
            container?.removeFromSuperview()
        }
        self.log("command rowPulse \(target): \(frame) x\(scale) over \(total) s")
    }
}
