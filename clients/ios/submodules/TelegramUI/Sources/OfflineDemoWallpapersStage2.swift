import Foundation
import UIKit
import AsyncDisplayKit
import Display
import SwiftSignalKit
import TelegramCore
import AccountContext
import Emoji
import AnimatedStickerNode
import ChatControllerInteraction
import ChatMessageItemView
import ChatMessageAnimatedStickerItemNode
import ChatMessageTransitionNode
import WallpaperGridScreen

/// The wallpapers clip, stage 2 (DECISIONS 56), iOS: three script commands and the state the app's demo hooks read.
///
/// - `wallpapersSetup {deferUpload, uploadDuration, holdUploadingWallpaper, prerenderEffect}` (t = 0, hidden):
///   `deferUpload: true` arms `OfflineDemoWallpaperUpload.deferStart` (WallpaperGridScreen, `uploadCustomPeerWallpaper`):
///   "Apply for Me and <name>" closes the preview at once and hands the upload over instead of starting it, and
///   `startWallpaperUpload` starts it on its beat, so "Setting new wallpaper… N%" counts from 0 % in the visible chat
///   (stage 1: the offline upload started 0.35 s before the preview's dismissal and showed from 88 %).
///   `uploadDuration` sets `TelegramOfflineDemo.wallpaperUploadDuration` (s, the offline upload's 0 → 100 %).
///   `holdUploadingWallpaper: true` keeps the chat's wallpaper while the upload counts (ChatControllerImpl's
///   uploading-wallpaper signal; the product shows the uploading picture at once): the chat takes the new wallpaper from
///   the peer's data at 100 %, with the background's own 0.3 s cross-fade, as the old clip revealed it.
///   `prerenderEffect: "<emoji>"` arms the prerendered effects (`installEffectPrerender`) and has the emoji's
///   full-screen effect rendered once, off the main thread, while the warm-up runs (the take plays those frames).
/// - `startWallpaperUpload`: the handed-over upload starts now (or as soon as it is handed over, if the beat is earlier).
/// - `playEmojiEffect {emoji, fadeAt, fade, prerendered}`: the newest incoming lone `emoji` plays its full-screen effect
///   (index 1 of the `.animatedEmojiAnimations` pack: the profile's `emojiEffects`), as when its sender taps it. The
///   product plays that effect for a new incoming emoji only when the emoji is drawn as text; the demo's ❤️‍🔥 is a
///   custom-emoji file, which loops and plays no effect (stage 1: no flames). Same frame as the product's
///   `ChatMessageAnimatedStickerItemNode.playEffectAnimation` (3× the emoji's animation node, shifted toward the screen,
///   mirrored for an incoming message) without its random ±30 pt offset, played from prerendered frames on the render
///   server (`ChatMessageItemView.offlineDemoEffectLayer`: key k from half a frame before the k-th vsync), so the app's
///   main-thread stalls cannot hold it. `fadeAt` (clip s) and `fade` (s) fade it out (the effect lasts 3 s; the clip's
///   reset must start, and rest, before its end). `prerendered: false` or no frames yet (the warm-up's first play): the
///   app's own renderer plays it (`playAdditionalEmojiAnimation(index: 1)`, no fade).
enum OfflineDemoWallpapers {
    /// Read by ChatControllerImpl's uploading-wallpaper signal (demo only).
    static var holdsUploadingWallpaper = false
    // During reset, the outgoing photograph can still supply its luminance to layout
    // callbacks after the light default wallpaper has already replaced it.
    static var restoringDefault = false
    /// The upload `uploadCustomPeerWallpaper` handed over, until `startWallpaperUpload` starts it.
    static var parkedUpload: (() -> Void)?
    /// `startWallpaperUpload` came before the upload was handed over: it starts as soon as it is.
    static var uploadRequested = false
    /// The effect frames are asked for once per app run (the warm-up's setup).
    static var effectPrerenderRequested = false
    /// The product renders the emoji's effect at 1.6× the emoji's 384-px animation size
    /// (`ChatMessageAnimatedStickerItemNode.playEffectAnimation`).
    static let effectPixelSize = CGSize(width: 384.0 * 1.6, height: 384.0 * 1.6)
}

extension OfflineDemoScriptRunner {
    func wallpapersSetup(_ params: [String: OfflineDemoScript.JSONValue]) {
        OfflineDemoWallpapers.restoringDefault = false
        OfflineDemoWallpapers.parkedUpload = nil
        OfflineDemoWallpapers.uploadRequested = false
        OfflineDemoWallpapers.holdsUploadingWallpaper = params["holdUploadingWallpaper"]?.boolValue ?? false
        if let duration = params["uploadDuration"]?.doubleValue {
            TelegramOfflineDemo.wallpaperUploadDuration = max(0.05, duration)
        }
        let deferUpload = params["deferUpload"]?.boolValue ?? false
        if deferUpload {
            OfflineDemoWallpaperUpload.deferStart = { [weak self] start in
                if OfflineDemoWallpapers.uploadRequested {
                    OfflineDemoWallpapers.uploadRequested = false
                    start()
                    self?.log("wallpaper upload: handed over at \(String(format: "%.3f", self?.now ?? 0.0)) after its beat, started now")
                } else {
                    OfflineDemoWallpapers.parkedUpload = start
                    self?.log("wallpaper upload: handed over at \(String(format: "%.3f", self?.now ?? 0.0)), parked until startWallpaperUpload")
                }
            }
        } else {
            OfflineDemoWallpaperUpload.deferStart = nil
        }
        if let effectEmoji = params["prerenderEffect"]?.stringValue {
            if ChatMessageItemView.offlineDemoEffectLayer == nil {
                self.installEffectPrerender()
            }
            if !OfflineDemoWallpapers.effectPrerenderRequested {
                OfflineDemoWallpapers.effectPrerenderRequested = true
                let key = effectEmoji.strippedEmoji
                let context = self.context
                let _ = (context.additionalAnimatedEmojiStickers
                |> take(1)
                |> deliverOnMainQueue).startStandalone(next: { [weak self] stickers in
                    guard let self else {
                        return
                    }
                    guard let file = stickers[key]?[1]?.file._parse(), let path = context.engine.resources.completedResourcePath(id: EngineMediaResource.Id(file.resource.id)) else {
                        self.log("wallpapersSetup: no stored effect for \(effectEmoji) (index 1 of the emoji animations pack); its first play renders it")
                        return
                    }
                    // the first request renders the frames off the main thread and shows nothing; the plays use them
                    if let makeLayer = ChatMessageItemView.offlineDemoEffectLayer, makeLayer(path, OfflineDemoWallpapers.effectPixelSize) != nil {
                        self.log("wallpapersSetup: the \(effectEmoji) effect frames already exist")
                    }
                })
            }
        }
        self.log("command wallpapersSetup: deferUpload \(deferUpload), upload \(TelegramOfflineDemo.wallpaperUploadDuration) s, hold \(OfflineDemoWallpapers.holdsUploadingWallpaper)")
    }

    func wallpapersStartUpload() {
        if let start = OfflineDemoWallpapers.parkedUpload {
            OfflineDemoWallpapers.parkedUpload = nil
            start()
            self.log("command startWallpaperUpload: started at \(String(format: "%.3f", self.now)), 0 → 100 % over \(TelegramOfflineDemo.wallpaperUploadDuration) s")
        } else if OfflineDemoWallpaperUpload.deferStart != nil {
            OfflineDemoWallpapers.uploadRequested = true
            self.log("command startWallpaperUpload: nothing handed over yet at \(String(format: "%.3f", self.now)); starts when it is")
        } else {
            self.fail("startWallpaperUpload: no wallpapersSetup {deferUpload: true} before it")
        }
    }

    func wallpapersPlayEmojiEffect(_ params: [String: OfflineDemoScript.JSONValue]) {
        self.wallpapersPlayEmojiEffectAttempt(params, attempt: 0)
    }

    private func wallpapersPlayEmojiEffectAttempt(_ params: [String: OfflineDemoScript.JSONValue], attempt: Int) {
        let emoji = (params["emoji"]?.stringValue ?? "❤️‍🔥").strippedEmoji
        guard let chat = self.targets.currentChat else {
            self.fail("playEmojiEffect: no chat on screen")
            return
        }
        let accountPeerId = self.context.account.peerId
        var target: ChatMessageItemView?
        var targetId: Int32 = Int32.min
        chat.chatDisplayNode.historyNode.forEachItemNode { itemNode in
            guard let node = itemNode as? ChatMessageItemView, let item = node.item, node.view.window != nil else {
                return
            }
            guard item.message.text.strippedEmoji == emoji, item.message.effectivelyIncoming(accountPeerId) else {
                return
            }
            if item.message.id.id > targetId {
                targetId = item.message.id.id
                target = node
            }
        }
        guard let node = target, let item = node.item else {
            if attempt < 30 {
                // the arrival's row is laid out a frame or two after the message is stored
                Queue.mainQueue().after(1.0 / 60.0) { [weak self] in
                    self?.wallpapersPlayEmojiEffectAttempt(params, attempt: attempt + 1)
                }
            } else {
                var seen: [String] = []
                chat.chatDisplayNode.historyNode.forEachItemNode { itemNode in
                    if let node = itemNode as? ChatMessageItemView, let item = node.item {
                        seen.append("\(type(of: node)) '\(item.message.text.prefix(12))' in \(item.message.effectivelyIncoming(accountPeerId)) win \(node.view.window != nil)")
                    }
                }
                self.log("playEmojiEffect: on screen: " + seen.joined(separator: "; "))
                self.fail("playEmojiEffect: no incoming \(emoji) on screen after 0.5 s")
            }
            return
        }
        guard let effectFile = item.associatedData.additionalAnimatedEmojiStickers[emoji]?[1]?.file._parse() else {
            self.fail("playEmojiEffect: no effect for \(emoji) (index 1 of the emoji animations pack: profile emojiEffects)")
            return
        }
        let incoming = item.message.effectivelyIncoming(accountPeerId)
        // ChatMessageAnimatedStickerItemNode.playEffectAnimation(resource:isStickerEffect: false), minus the random offset
        // a custom-emoji message (the demo's ❤️‍🔥) has no animation node: its emoji is a text layer filling the content
        let nodeFrame = (node as? ChatMessageAnimatedStickerItemNode)?.animationNode?.frame ?? node.contentFrame()
        var effectFrame = nodeFrame.insetBy(dx: -nodeFrame.width, dy: -nodeFrame.height).offsetBy(dx: incoming ? nodeFrame.width - 10.0 : -nodeFrame.width + 10.0, dy: 0.0)
        effectFrame = effectFrame.offsetBy(dx: 0.0, dy: node.insets.top)

        let usePrerendered = params["prerendered"]?.boolValue ?? true
        if usePrerendered, let transitionNode = item.controllerInteraction.getMessageTransitionNode() as? ChatMessageTransitionNode, let path = self.context.engine.resources.completedResourcePath(id: EngineMediaResource.Id(effectFile.resource.id)), let makeLayer = ChatMessageItemView.offlineDemoEffectLayer, let (effectLayer, duration) = makeLayer(path, OfflineDemoWallpapers.effectPixelSize) {
            let effectView = UIView(frame: effectFrame)
            effectView.isUserInteractionEnabled = false
            effectLayer.frame = effectView.bounds
            effectView.layer.addSublayer(effectLayer)
            if incoming {
                effectView.layer.transform = CATransform3DMakeScale(-1.0, 1.0, 1.0)
            }
            let decorationNode = transitionNode.add(decorationView: effectView, itemNode: node, aboveEverything: true)
            var lifetime = duration + 0.05
            var fadeDescription = "no fade"
            if let fadeAt = params["fadeAt"]?.doubleValue {
                let fade = max(1.0 / 60.0, params["fade"]?.doubleValue ?? 0.2)
                let delay = max(0.0, fadeAt - self.now)
                let animation = CABasicAnimation(keyPath: "opacity")
                animation.fromValue = 1.0 as NSNumber
                animation.toValue = 0.0 as NSNumber
                animation.duration = fade
                // on the render server, from its clip time on (a main-thread stall cannot delay it)
                animation.beginTime = effectView.layer.convertTime(CACurrentMediaTime() + delay, from: nil)
                animation.fillMode = .forwards
                animation.isRemovedOnCompletion = false
                effectView.layer.add(animation, forKey: "demoEffectFade")
                lifetime = min(lifetime, delay + fade + 0.05)
                fadeDescription = "fades \(String(format: "%.3f", fadeAt))–\(String(format: "%.3f", fadeAt + fade))"
            }
            Queue.mainQueue().after(lifetime) { [weak transitionNode, weak decorationNode] in
                guard let transitionNode, let decorationNode else {
                    return
                }
                transitionNode.remove(decorationNode: decorationNode)
            }
            // the product's effect also plays the emoji itself once more if it rests
            let _ = ((node as? ChatMessageAnimatedStickerItemNode)?.animationNode as? AnimatedStickerNode)?.playIfNeeded()
            self.log("command playEmojiEffect \(emoji): prerendered at \(String(format: "%.3f", self.now)), message \(item.message.id.id), frame \(Int(effectFrame.minX)),\(Int(effectFrame.minY)),\(Int(effectFrame.width)),\(Int(effectFrame.height)) in the row, \(String(format: "%.2f", duration)) s, \(fadeDescription)")
        } else {
            (node as? ChatMessageAnimatedStickerItemNode)?.playAdditionalEmojiAnimation(index: 1)
            self.log("command playEmojiEffect \(emoji): the app's renderer at \(String(format: "%.3f", self.now)) (prerendered \(usePrerendered): no frames yet), message \(item.message.id.id)")
        }
    }
}
