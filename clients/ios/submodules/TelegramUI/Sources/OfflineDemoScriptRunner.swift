import Foundation
import WebKit
import LottieComponent
import BrowserUI
import UIKit
import AsyncDisplayKit
import Display
import SwiftSignalKit
import AnimatedStickerNode
import LottieBinding
import GZip
import TelegramCore
import RichTextAttachmentScreen
import EntityKeyboard
import PeerNameColorScreen
import ReactionSelectionNode
import WallpaperGalleryScreen
import ChatThemeScreen
import TelegramPresentationData
import AccountContext
import ChatInterfaceState
import ChatListUI
import ContextUI
import ItemListUI
import ContextControllerImpl
import ChatTextInputPanelNode
import PeerInfoScreen
import ProfileScreen
import LocalizedPeerData
import LocationUI
import ChatbotSetupScreen
import ComposeTodoScreen
import TextFormat
import EmojiTextAttachmentView
import MultiAnimationRenderer
import ComponentFlow
import GlassBackgroundComponent
import StoryContainerScreen
import ChatMessageItem
import ChatMessageItemView
import ChatSendMessageActionUI
import ChatControllerInteraction
import ChatMessageAnimatedStickerItemNode
import DustEffect
import ChatMessageBubbleItemNode
import ChatMessageMediaBubbleContentNode
import ListMessageItem
import TranslateUI
import SettingsUI
import LegacyComponents

private let offlineDemoScriptGoNotification = Notification.Name("OfflineDemoScriptGo")
/// `xcrun simctl spawn <udid> notifyutil -p ph.telegra.demo.scriptGo`: the recorder is rolling, the lead may start.
private let offlineDemoScriptGoObserver: Void = {
    CFNotificationCenterAddObserver(CFNotificationCenterGetDarwinNotifyCenter(), nil, { _, _, _, _, _ in
        DispatchQueue.main.async {
            NotificationCenter.default.post(name: offlineDemoScriptGoNotification, object: nil)
        }
    }, "ph.telegra.demo.scriptGo" as CFString, nil, .deliverImmediately)
}()

/// Plays a clip script (`OfflineDemoScript`, launch argument `--demo-script`) on the real screens:
///
/// 1. navigates to the start state (a chat list folder, a chat, a profile, Settings or one of its pages);
/// 2. with `warmup`, plays every beat once unrecorded and resets to the start (the first menu, first sheet and first
///    send of a process pay for loading and drop frames; the warm-up's sent messages are deleted, its composer state
///    cleared);
/// 3. logs the start geometry and `positioned` to `<out>/autopilot.log`, waits for the recorder's `go`
///    (`ph.telegra.demo.scriptGo`, or 10 s), waits `lead`, then plays the beats on a display-link clock, logging
///    each as `beat {"beat", "action", "target", "scheduled", "actual", "x", "y"}` in clip seconds (t = 0 is the
///    first frame of the clip: `go` + `lead`);
/// 4. at `duration + tail` logs the end geometry, writes `<out>/taps.json` from the visible finger beats and logs
///    `done`. A target that does not resolve logs `error: …` and ends the take at once.
///
/// Fingers are real touches (`OfflineDemoSyntheticTouch`): a tap is down/up 0.08 s apart, a long press holds, a drag
/// moves every frame along its easing. Typing is the quote clip's roll-in (`OfflineDemoRollInTextView`), with the
/// composer unfocused: no keyboard, no caret.
final class OfflineDemoScriptRunner: NSObject {
    typealias Effect = (OfflineDemoScriptRunner, [String: OfflineDemoScript.JSONValue], Double?) -> Void
    typealias Command = (OfflineDemoScriptRunner, [String: OfflineDemoScript.JSONValue]) -> Void

    static var shared: OfflineDemoScriptRunner?
    /// quick_replies: the "/" list's query that may filter it (`CommandChatInputContextPanelNode.updateResults`) while a
    /// `type {params.filterOnce}` beat types a shortcut's name; nil = filter as the app does.
    static var commandPanelHoldQuery: String?
    static var commandPanelReadyTime: CFTimeInterval = 0.0

    /// Demo-only overlays a clip does in-app (`effect` beats). Register more by name; `none` is the built-in no-op.
    static var effects: [String: Effect] = [
        "none": { runner, _, _ in
            runner.log("effect none")
        },
        // more_upload: the video's download pill (message n) grows about its top-left (in / hold / out seconds).
        "pillZoom": { runner, params, _ in
            runner.demoPillZoom(message: Int(params["message"]?.doubleValue ?? 0), scale: params["scale"]?.doubleValue ?? 2.0, inDuration: params["in"]?.doubleValue ?? 0.45, hold: params["hold"]?.doubleValue ?? 0.42, outDuration: params["out"]?.doubleValue ?? 0.23)
        },
        // more_upload: a file row's size ("4 GB" under params.title) pulses: scaled about its left edge, purple.
        "sizePulse": { runner, params, _ in
            runner.demoSizePulse(title: params["title"]?.stringValue ?? "", scale: params["scale"]?.doubleValue ?? 2.0, inDuration: params["in"]?.doubleValue ?? 0.2, hold: params["hold"]?.doubleValue ?? 0.4, outDuration: params["out"]?.doubleValue ?? 0.25)
        },
    ]

    /// App-specific hooks (`command` beats).
    static var commands: [String: Command] = [
        "confirmSentMessages": { runner, params in
            // voice_to_text (stage 2, DECISIONS 42): params.newest numbers the send above the chat's cloud ids
            runner.confirmSentMessages(markRead: params["read"]?.boolValue ?? false, newest: params["newest"]?.boolValue ?? false)
        },
        "injectMessage": { runner, params in
            runner.injectMessage(markdown: params["text"]?.stringValue ?? "", timestampOffset: Int32(params["timestampOffset"]?.doubleValue ?? 1.0))
        },
        "clearChat": { runner, params in
            runner.clearChat(dust: params["dust"]?.boolValue ?? false)
        },
        // profile_badge (stage 2, DECISIONS 33): the 3D star between the row's and the header's Premium badges (params:
        // kind "push" | "pop", row = the chat list row's title, delay s, dir / track relative to the script)
        "starFlight": { runner, params in
            runner.starFlight(kind: params["kind"]?.stringValue ?? "push", row: params["row"]?.stringValue ?? "", delay: params["delay"]?.doubleValue ?? 0.0, dir: params["dir"]?.stringValue ?? "../assets/star", track: params["track"]?.stringValue ?? "../star_flight.json")
        },
        "splitClearChat": { runner, params in
            runner.splitClearChat(duration: params["duration"]?.doubleValue ?? 0.233, curve: params["curve"]?.stringValue ?? "standard", distance: params["distance"]?.doubleValue, cardScale: params["cardScale"]?.doubleValue ?? 0.65, cardDuration: params["cardDuration"]?.doubleValue ?? 0.2)
        },
        "playGreetingSticker": { runner, params in
            runner.playGreetingSticker(frame: Int(params["frame"]?.doubleValue ?? 0.0), drive: params["drive"]?.boolValue ?? false)
        },
        // todo: the chat's party sticker driven as the greeting card's (params: frame).
        // ai_compose: params.message "emoji" drives the big (custom) emoji message instead of the sticker (both may run),
        // params.rate = sticker frames per clip frame (a sticker kept in phase over a clip that is no multiple of it).
        "playSticker": { runner, params in
            if params["message"]?.stringValue == "allStickers" {
                // faster_download: every sticker message of the chat on one frame clock (two copies in phase)
                if let names = params["gridEmoji"]?.arrayValue?.compactMap({ $0.stringValue }),
                   let index = params["gridMessage"]?.doubleValue, names.count == 4 {
                    runner.configureMessageGrid(names: names, index: Int(index))
                }
                runner.playAllStickers(frame: Int(params["frame"]?.doubleValue ?? 0.0), rate: params["rate"]?.doubleValue ?? 1.0)
                return
            }
            // voice_to_text stage 2 (DECISIONS 42): params.renderServer plays a sticker message from prerendered frames as a
            // contents keyframe animation, one key per display frame; params.period = the clip frames after which its frame
            // table repeats (default: one sticker loop at rate 1, else the clip's frames − 1: the seam convention f(N−1) = f0)
            runner.playMessageSticker(frame: Int(params["frame"]?.doubleValue ?? 0.0), emoji: params["message"]?.stringValue == "emoji", rate: params["rate"]?.doubleValue ?? 1.0, renderServer: params["renderServer"]?.boolValue ?? false, period: params["period"]?.doubleValue.map { Int($0) })
        },
        // faster_download: the old clip's bubble zoom — message n (from the newest) scaled about its bubble's leading edge
        // with a soft shadow (params: message, scale, duration; scale 1 brings it back).
        // more_upload: the scripted download of message n (from the newest) starts now (its video plays inline).
        // wallpapers (stage 3): every inline custom emoji in the chat's visible messages (🇫🇷, 😋) set to params.frame at
        // once on the emoji renderer (DCT `setFrameIndex`; one shared context per emoji and size), so the loop's two ends
        // see them in the same phase when the command runs at the same offset before t0 and before the seam.
        // infinite_reactions (stage 3, DECISIONS 57): the reaction effects still playing over the chat (StandaloneReactionAnimation
        // nodes on the chat node, outside the list) fade out over params.duration s, so none hangs over the scroll back.
        // Align repeated posts to the media clock without altering their download state.
        "seekInlineVideo": { runner, params in
            let n = Int(params["message"]?.doubleValue ?? 0)
            let at = params["at"]?.doubleValue ?? 0.0
            if let item = runner.demoHistoryMessage(n)?.node as? ChatMessageBubbleItemNode {
                for case let media as ChatMessageMediaBubbleContentNode in item.contentNodes {
                    media.demoSeekVideo(at)
                    runner.log("command seekInlineVideo message \(n) at \(at)")
                }
            }
        },
        "restoreStatusBar": { runner, _ in
            OfflineDemoWallpapers.restoringDefault = true
            if let chat = runner.targets.currentChat {
                chat.statusBar.updateStatusBarStyle(.Black, animated: true)
                runner.log("command restoreStatusBar: restored default wallpaper")
            }
        },
        "fadeReactionEffects": { runner, params in
            guard let chat = runner.targets.currentChat else {
                runner.log("command fadeReactionEffects: no chat")
                return
            }
            let duration = params["duration"]?.doubleValue ?? 0.25
            if params["suppressReplay"]?.boolValue == true {
                chat.chatDisplayNode.historyNode.demoFinishReactionAnimations(messageIds: runner.targets.visibleMessages().map { $0.id })
            }
            // Reactions launched from a menu still belong to that controller.
            // Finish both the extracted presentation and the standalone burst.
            chat.chatDisplayNode.messageTransitionNode.dismissMessageReactionContexts()
            let effects = (chat.chatDisplayNode.subnodes ?? []).filter { String(describing: type(of: $0)).contains("StandaloneReactionAnimation") }.map { $0.view }
            UIView.animate(withDuration: duration, delay: 0.0, options: [.curveEaseOut, .allowUserInteraction], animations: {
                for effect in effects {
                    effect.alpha = 0.0
                }
            }, completion: { _ in
                for effect in effects {
                    effect.isHidden = true
                }
            })
            runner.log("command fadeReactionEffects: \(effects.count) effects over \(duration) s")
        },
        // infinite_reactions (stage 3): the message stays visible below the expanded reaction panel (ContextControllerImpl)
        "contentBelowExpandedReactions": { runner, params in
            ContextControllerDemoLayout.contentBelowExpandedReactions = params["on"]?.boolValue ?? true
            ReactionContextNode.demoExpandedReactionHeight = params["height"]?.doubleValue.map { CGFloat($0) }
            runner.log("command contentBelowExpandedReactions \(ContextControllerDemoLayout.contentBelowExpandedReactions)")
        },
        // A short item list can reserve room below its rows before a later scroll.
        "itemListScroll": { runner, params in
            guard let controller = runner.targets.topController as? ItemListController, let node = controller.displayNode as? ItemListControllerNode else {
                runner.log("command itemListScroll: the top screen is no item list")
                return
            }
            let list = node.listNode
            let extra = CGFloat(params["bottomInset"]?.doubleValue ?? 250.0)
            var insets = list.insets
            insets.bottom += extra
            list.transaction(deleteIndices: [], insertIndicesAndItems: [], updateIndicesAndItems: [], options: [.Synchronous], updateSizeAndInsets: ListViewUpdateSizeAndInsets(size: list.bounds.size, insets: insets, duration: 0.0, curve: .Default(duration: nil)), updateOpaqueState: nil)
            if let offset = params["offset"]?.doubleValue, offset >= 0, let duration = params["duration"]?.doubleValue {
                guard let listView = list as? ListViewImpl, case .known = listView.visibleContentOffset(),
                      duration > 0, let curve = params["bezier"]?.arrayValue?.compactMap({ $0.doubleValue }), curve.count == 4 else {
                    runner.fail("itemListScroll: missing top row or invalid scroll curve")
                    return
                }
                // Match scrollToOffsetFromTop's coordinate space once. ListView can rebase
                // its scroller as soon as the first row leaves the loaded range.
                listView.stopScrolling()
                let origin = listView.scroller.contentOffset.y - listView.tempTopInset
                let travel = CGFloat(offset) - origin
                let start = runner.now
                var applied: CGFloat = 0
                runner.animations.append((end: start + duration, update: { now in
                    let t = CGFloat(min(1.0, max(0.0, (now - start) / duration)))
                    let progress = bezierPoint(CGFloat(curve[0]), CGFloat(curve[1]), CGFloat(curve[2]), CGFloat(curve[3]), t)
                    let target = t == 1 ? travel : (travel * progress * UIScreenScale).rounded() / UIScreenScale
                    let delta = target - applied
                    if delta != 0, listView.scrollWithDirection(delta > 0 ? .down : .up, distance: abs(delta)) {
                        applied = target
                    }
                }))
                runner.log("command itemListScroll: from \(origin) to \(offset) over \(duration) s bezier \(curve) at \(runner.round3(start))")
                return
            }
            if let by = params["by"]?.doubleValue, let duration = params["duration"]?.doubleValue, let listView = list as? ListViewImpl {
                // message_privacy_legacy: `by` pt towards the end on every display tick, a cosine with a little more
                // speed in the middle, so the navigation bar's edge effect samples the live rows all the way
                let start = runner.now
                var applied = 0.0
                runner.animations.append((end: start + duration, update: { now in
                    let t = min(1.0, max(0.0, (now - start) / duration))
                    let progress = 0.5 * (1.0 - cos(t * Double.pi)) + 0.062 * pow(sin(t * Double.pi), 3.0)
                    let target = by * progress
                    if target > applied {
                        let _ = listView.scrollWithDirection(.down, distance: CGFloat(target - applied))
                        applied = target
                    }
                }))
                runner.log("command itemListScroll: by \(by) over \(duration) s at \(runner.round3(start))")
                return
            }
            // params.offset < 0: only the inset (a list applies it with its next transaction, ~1 s later in last_seen A)
            let offset = CGFloat(params["offset"]?.doubleValue ?? 140.0)
            let ok = offset >= 0.0 ? list.scrollToOffsetFromTop(offset, animated: true) : false
            runner.log("command itemListScroll: bottom inset +\(extra), offset \(offset), scrolled \(ok)")
        },
        "restartInlineEmoji": { runner, params in
            runner.restartInlineEmoji(frame: Int(params["frame"]?.doubleValue ?? 0.0))
        },
        "startDownload": { runner, params in
            runner.demoStartDownload(message: Int(params["message"]?.doubleValue ?? -1))
        },
        // A covered player can seek to the phase of a previous cue, even if the sheet opened late.
        "restartDownload": { runner, params in
            let n = Int(params["message"]?.doubleValue ?? -1)
            if let source = params["loopFrom"]?.stringValue {
                guard let phase = runner.timeline?.loopPhase(from: source, at: runner.now, duration: runner.script.duration) else {
                    runner.fail("restartDownload: no loop phase for " + source)
                    return
                }
                runner.demoRestartDownload(message: n, at: phase, videoAt: phase)
            } else {
                runner.demoRestartDownload(message: n, at: params["at"]?.doubleValue ?? 0.0, videoAt: params["videoAt"]?.doubleValue)
            }
        },
        // more_upload's rewind: the session's sent messages deleted locally, message params.toMessage re-pinned at
        // params.topOffset (the list keeps its place).
        "deleteSent": { runner, params in
            runner.demoDeleteSent(toMessage: params["toMessage"]?.doubleValue.map { Int($0) }, topOffset: CGFloat(params["topOffset"]?.doubleValue ?? 0.0))
        },
        // translations: an incoming text (params.text, from params.from) in params.peer, stored read, with the app's own
        // in-app notification; params.translations its canned translations.
        "deliverIncomingMessage": { runner, params in
            runner.demoDeliverIncomingMessage(params)
        },
        // translations: params.peer untranslated again (its translation state off, the target language the default).
        // message_privacy: params.peer's requirement to message them — params.premium (only Premium users) or
        // params.stars per message — as the server would report it (user flags + cached data); the open chat follows.
        "setRequirement": { runner, params in
            runner.demoSetRequirement(peer: params["peer"]?.stringValue ?? "", premium: params["premium"]?.boolValue ?? false, stars: Int64(params["stars"]?.doubleValue ?? 0.0))
        },
        "resetTranslation": { runner, params in
            runner.demoResetTranslation(peer: params["peer"]?.stringValue ?? "")
        },
        // translations: the top screen popped with its animation (no back button); params.repin {toMessage, topOffset}
        // puts that message of the chat underneath back in place from the pop's first frames.
        "pop": { runner, params in
            runner.demoPop(repin: params["repin"])
        },
        // pm_noforwards: the next message menu is built as if sharing were still on (no footer).
        "contextMenuShowsRestrictedItemsOnce": { runner, params in
            OfflineDemoNoForwards.menuShowsAll = true
            if let duration = params["noticeWave"]?.doubleValue {
                runner.emphasizeSharingNotice(duration: duration)
            }
            runner.log("command contextMenuShowsRestrictedItemsOnce")
        },
        // pm_noforwards: red boxes around rows of the open menu (params: items "Copy,Save Image|Forward").
        "redHighlight": { runner, params in
            runner.noForwardsHighlight(params["items"]?.stringValue ?? "")
        },
        // pm_noforwards: the rows dissolve in the app's dust, the menu shrinks and gets its footer (params: items "A,B").
        "removeRestrictedItems": { runner, params in
            // stage 2 (DECISIONS 52, OfflineDemoNoForwardsDust.swift): the menu is updated in place, without 13.2's
            // sideways push; params also speed, hideAfterFrames, collapseDelay, tipDelay
            runner.noForwardsDissolve(params)
        },
        // no_ads: the ad's ✕ action (Premium: the app's dust + collapse) — the ring is the beat's touch-less tap.
        "openNoAdsDemo": { runner, params in
            guard let chat = runner.targets.currentChat, let interaction = chat.controllerInteraction else {
                runner.log("command openNoAdsDemo: no chat")
                return
            }
            if let flight = params["stickerFlight"] {
                runner.flyAdToSticker(flight, params: params)
                return
            }
            // card false: the ad leaves the list without its flying copy
            TelegramOfflineDemo.liftsRemovedAd = params["card"]?.boolValue ?? true
            interaction.openNoAdsDemo()
            runner.log("command openNoAdsDemo")
        },
        // no_ads: message params.message (from the newest) leaves the picture for params.duration s. Its row stays.
        "blinkMessage": { runner, params in
            let n = Int(params["message"]?.doubleValue ?? 0)
            guard let node = runner.demoHistoryMessage(n)?.node else {
                runner.fail("blinkMessage: message \(n) is not on screen")
                return
            }
            let duration = params["duration"]?.doubleValue ?? 1.0
            let start = runner.now
            node.alpha = 0.0
            runner.log("command blinkMessage \(n): hidden at \(runner.round3(start))")
            runner.animations.append((end: start + duration, update: { [weak runner, weak node] now in
                guard let runner, let node, now - start >= duration, node.alpha == 0.0 else {
                    return
                }
                node.alpha = 1.0
                runner.log("command blinkMessage \(n): back at \(runner.round3(now))")
            }))
        },
        // last_seen: the contact's status becomes "last seen today at <time>" (params: peer, time "9:41").
        "revealLastSeen": { runner, params in
            let name = params["peer"]?.stringValue ?? ""
            runner.resolvePeer(named: name) { peer in
                guard let peer else {
                    runner.log("command revealLastSeen: no peer \(name)")
                    return
                }
                let parts = (params["time"]?.stringValue ?? "9:41").split(separator: ":").compactMap { Int($0) }
                var components = Calendar.current.dateComponents([.year, .month, .day], from: TelegramOfflineDemo.referenceDate ?? Date())
                components.hour = parts.first ?? 9
                components.minute = parts.count > 1 ? parts[1] : 41
                let until = Int32((Calendar.current.date(from: components) ?? Date()).timeIntervalSince1970)
                if params["hidden"]?.boolValue == true {
                    // back to "last seen recently" + "when?" (a presence revealed by an earlier take persists)
                    let _ = offlineDemoSetPresence(account: runner.context.account, peerId: peer.id, until: 0).start()
                    runner.log("command revealLastSeen \(name) hidden")
                    return
                }
                if params["transition"]?.stringValue == "blur" {
                    guard let profile = runner.targets.topController as? ProfileScreen,
                          let status = profile.offlineDemoTarget("profile.subtitle"),
                          let badge = profile.offlineDemoTarget("profile.subtitleBadge"),
                          status.window != nil, badge.window != nil else {
                        runner.fail("revealLastSeen: missing profile status or when button")
                        return
                    }
                    runner.revealProfileTime(status: status, badge: badge) {
                        let _ = offlineDemoSetPresence(account: runner.context.account, peerId: peer.id, until: until).start()
                    }
                } else if let speed = params["dustSpeed"]?.doubleValue,
                   let badge = (runner.targets.topController as? ProfileScreen)?.offlineDemoTarget("profile.subtitleBadge") ?? (runner.targets.topController as? PeerInfoScreenImpl)?.demoSubtitleBadgeView,
                   !(runner.targets.topController is ProfileScreen),
                   let subtitle = badge.superview, let window = badge.window {
                    // The subtitle is centered by an unbounded container. Render it
                    // on transparent pixels, preserving its sublayer transform.
                    let badgeFrame = badge.convert(badge.bounds, to: window)
                    let frame = CGRect(x: 10.0, y: badgeFrame.minY - 5.0, width: max(1.0, badgeFrame.maxX - 6.0), height: badgeFrame.height + 10.0)
                    let origin = subtitle.convert(CGPoint.zero, to: window)
                    let format = UIGraphicsImageRendererFormat()
                    format.opaque = false
                    format.scale = UIScreenScale
                    let image = UIGraphicsImageRenderer(size: frame.size, format: format).image { renderer in
                        renderer.cgContext.translateBy(x: origin.x - frame.minX, y: origin.y - frame.minY)
                        subtitle.layer.render(in: renderer.cgContext)
                    }
                    let dust = DustEffectLayer()
                    dust.frame = window.bounds
                    dust.zPosition = 1000.0
                    dust.animationSpeed = Float(speed)
                    dust.becameEmpty = { [weak dust] in dust?.removeFromSuperlayer() }
                    window.layer.addSublayer(dust)
                    dust.addItem(frame: frame, image: image)
                    // Let Metal draw the first frame before handing it the text.
                    Queue.mainQueue().after(0.055) {
                        subtitle.alpha = 0.0
                    }
                    Queue.mainQueue().after(0.34) {
                        let _ = offlineDemoSetPresence(account: runner.context.account, peerId: peer.id, until: until).start()
                        UIView.animate(withDuration: 0.2, delay: 0.09, options: [.curveEaseOut], animations: {
                            subtitle.alpha = 1.0
                        })
                    }
                } else {
                    let _ = offlineDemoSetPresence(account: runner.context.account, peerId: peer.id, until: until).start()
                }
                runner.log("command revealLastSeen \(name) until \(until)")
            }
        },
        "hideMessages": { runner, _ in
            runner.targets.currentChat?.chatDisplayNode.historyNode.alpha = 0.0
            runner.log("command hideMessages")
        },
        "showMessages": { runner, _ in
            runner.targets.currentChat?.chatDisplayNode.historyNode.alpha = 1.0
            runner.log("command showMessages")
        },
        // pm_noforwards: sharing back on, the service message gone, the list at the bottom (under the finisher's scene).
        "resetNoForwards": { runner, _ in
            runner.noForwardsReset()
        },
        "bubbleZoom": { runner, params in
            runner.bubbleZoom(message: Int(params["message"]?.doubleValue ?? -1), scale: params["scale"]?.doubleValue ?? 1.27, duration: params["duration"]?.doubleValue ?? 0.27)
        },
        // todo: the chat history frozen under a snapshot until the next deletion's dust has started (params: none).
        "freezeHistory": { runner, _ in
            runner.freezeHistory()
        },
        // todo: a member marks a task of the chat's checklist done (params: itemId, by).
        "remoteTodoCompletion": { runner, params in
            runner.remoteTodoCompletion(taskId: Int32(params["itemId"]?.doubleValue ?? 0.0), by: params["by"]?.stringValue ?? "")
        },
        "setNetworkOnline": { runner, params in
            let online = params["online"]?.boolValue ?? true
            TelegramOfflineDemo.networkOnline.set(online)
            runner.log("command setNetworkOnline \(online)")
        },
        // saved_tags (stage 2, DECISIONS 51; OfflineDemoSavedTags.swift): the tag ✅ flies into its chip without the app's
        // burst, a saved forward's photo keeps its author line (params: singleTagEffect, forwardAuthorOnMedia; default true)
        "savedTagsDemo": { runner, params in
            runner.savedTagsDemo(params)
        },
        // saved_tags: the next tag filter's result cross-fades in over a still picture of the list, grows out of the tapped
        // chip and lands its params.land message under the strip (params: chip, land, inset, fade, hold, scaleFrom, …)
        "tagFilterCrossfade": { runner, params in
            runner.armTagFilterCrossfade(params)
        },
        "observeTagFilter": { runner, params in
            runner.observeTagFilter(params)
        },
        "logGeometry": { runner, params in
            if params["rememberPosition"]?.boolValue == true {
                runner.demoRecordStartTops()
            }
            if params["label"]?.stringValue == "t0" {
                // gifts: popToStart returns here
                OfflineDemoScriptRunner.startController = runner.navigationController?.topViewController as? ViewController
            }
            runner.logGeometry(params["label"]?.stringValue ?? "command")
        },
        "dismissOverlays": { runner, _ in
            runner.dismissOverlays()
        },
        "playTitleEmojiStatus": { runner, _ in
            runner.playTitleEmojiStatus()
        },
        "folderTagsGeometry": { runner, params in
            runner.logFolderTagsGeometry(tag: params["tag"]?.stringValue ?? params["label"]?.stringValue ?? "t0")
        },
        // advanced_chat_management: the next touch on a folder tab drags it at once; the release saves the order.
        "armTabReorder": { runner, _ in
            let ok = runner.chatListController?.demoArmTabReorder() ?? false
            runner.log("command armTabReorder " + (ok ? "armed" : "FAILED: no folder tabs"))
        },
        // business_links: the customer's website in the in-app browser (params: url; the page is the profile's, offline).
        "openWebsite": { runner, params in
            // stage 2 (DECISIONS 38): `under: true` = the browser goes in as a plain screen beneath the preset editor's
            // card (it loads there; the card sliding down reveals the page, as the old clip; no black page), and a t.me
            // link on the page pushes the chat over it (no Links to Chat list in between)
            runner.openWebsite(url: params["url"]?.stringValue ?? "", under: params["under"]?.boolValue ?? false)
        },
        // business_links: the preset editor's modal card slides down (params: none).
        "dismissEditor": { runner, _ in
            runner.dismissBusinessLinkEditor()
        },
        // business_links: a script on the browser's page; `measure` (default #cta) is measured for web.<element> targets.
        "webEval": { runner, params in
            runner.webEval(js: params["js"]?.stringValue ?? "", measure: params["measure"]?.stringValue ?? "#cta")
        },
        // business_links: the page's element clicked by script (a synthetic touch does not reach WebKit's links).
        "webClick": { runner, params in
            runner.webEval(js: "document.querySelector(\(offlineDemoJSString(params["selector"]?.stringValue ?? "#cta"))).click()", measure: nil)
        },
        // business_links: the Links to Chat header animation (frame 0 of MessageLinkEmoji is empty).
        "restartHeaderLottie": { runner, params in
            // business_bots stage 2 (DECISIONS 39): `renderServer: true` plays the prerendered frames on the render server
            runner.businessLinksHeader(play: true, frame: Int(params["frame"]?.doubleValue ?? 1.0), renderServer: params["renderServer"]?.boolValue ?? false)
        },
        "parkHeaderLottie": { runner, params in
            if params["holdOnly"]?.boolValue == true {
                // business_bots: only the next fresh Chatbots screen's robot is held (the hidden one is not re-rendered:
                // a synchronous Lottie render on the main thread drops a frame of the chat on screen)
                TelegramOfflineDemo.holdHeaderAnimation = true
                runner.log("command parkHeaderLottie: hold only")
                return
            }
            runner.businessLinksHeader(play: false, frame: Int(params["frame"]?.doubleValue ?? 1.0), prerender: params["prerender"]?.boolValue ?? false)
        },
        // quick_replies: the loop's reset as a list scroll (params: duration).
        "slideReset": { runner, params in
            runner.slideReset(duration: params["duration"]?.doubleValue ?? 0.667, distance: params["distance"]?.doubleValue, settleDelay: params["settleDelay"]?.doubleValue ?? 0.0)
        },
        // animated_emoji: the composer focused with the software keyboard up (the runner keeps it unfocused otherwise).
        // A cropped chat only exposes a small strip of the keyboard on a tall phone.
        // Pin its native pixels from the same device below the composer. Put them
        // inside the chat so the send menu and effects composite over them normally.
        "keyboardInCrop": { runner, _ in
            guard let chat = runner.targets.currentChat, let dir = OfflineDemoScript.scriptDirectory,
                  let image = UIImage(contentsOfFile: dir.appendingPathComponent("keyboard.png").path) else { return }
            let parent: UIView = chat.view
            let view = UIImageView(image: image)
            view.isUserInteractionEnabled = false
            let width = parent.bounds.width
            view.frame = CGRect(x: 0.0, y: CGFloat(runner.script.usefulHeight ?? 490.0), width: width, height: width * image.size.height / image.size.width)
            parent.addSubview(view)
            // The options sheet covers the keyboard. Keep its send target just
            // beneath the expanded grid even when the draft has several lines.
            TelegramOfflineDemo.contextMenuBottom = 594.0
            runner.log("keyboardInCrop: \(view.frame)")
        },
        "openKeyboard": { runner, _ in
            guard let panel = runner.targets.currentChat?.chatDisplayNode.textInputPanelNode else {
                runner.log("command openKeyboard: no composer")
                return
            }
            runner.trackKeyboardFrame()
            panel.ensureFocused()
            if let textView = runner.findTextView(in: panel.textInputNodeClippingContainer) {
                textView.tintColor = .clear // no caret (the old clip's field shows none)
            }
            runner.log("command openKeyboard at \(runner.round3(runner.now))")
        },
        // animated_emoji (stage 2, DECISIONS 44): the system keyboard slides down under the incoming emoji panel instead of
        // vanishing in one frame (the simulator's remote keyboard is hidden at once when the field resigns): a picture of
        // the keyboard taken now goes under the input panel container and slides down (params: duration, delay).
        "emojiButtonTurn": { runner, _ in
            runner.demoTurnEmojiButton()
        },
        "keyboardSlide": { runner, params in
            runner.keyboardSlide(duration: params["duration"]?.doubleValue ?? 0.25, delay: params["delay"]?.doubleValue ?? 0.0)
        },
        // voice_to_text: the peer's activity in the chat title (params: peer, action recordAudio | typing | none).
        "voiceTranscriptionHint": { runner, params in
            runner.voiceTranscriptionHint(params)
        },
        "setActivity": { runner, params in
            runner.setActivity(peerName: params["peer"]?.stringValue ?? "", action: params["action"]?.stringValue ?? "none")
        },
        // voice_to_text: the peer's reaction on the newest outgoing message on screen, unseen — the chat plays its
        // effect (params: emoji, from, big).
        "addReaction": { runner, params in
            runner.addReaction(emoji: params["emoji"]?.stringValue ?? "👍", from: params["from"]?.stringValue ?? "", big: params["big"]?.boolValue ?? false)
        },
        // business_bots: arrival n of the profile's "arrivals" stored as delivered (the open chat inserts it).
        "deliver": { runner, params in
            runner.deliver(index: Int(params["message"]?.doubleValue ?? -1), after: params["after"]?.boolValue ?? false, now: params["now"]?.boolValue ?? false, unseen: params["unseen"]?.boolValue ?? false)
        },
        // business_bots: a fresh Chatbots screen under the top screen's live view fading out (params: fade, drift).
        "returnToStart": { runner, params in
            runner.returnToStart(fade: params["fade"]?.doubleValue ?? 0.233, drift: params["drift"]?.doubleValue ?? 0.0)
        },
        // business_links: the app's own pop from the customer's chat straight back to the Links to Chat list.
        "backToLinks": { runner, _ in
            runner.backToBusinessLinks()
        },
        // business_intro: the empty chat's intro card grows and shrinks back (params: scale, up, hold, down; seconds).
        "cardPop": { runner, params in
            runner.cardPop(scale: params["scale"]?.doubleValue ?? 1.115, up: params["up"]?.doubleValue ?? 0.283, hold: params["hold"]?.doubleValue ?? 0.217, down: params["down"]?.doubleValue ?? 0.283)
        },
        // business_intro: the next chat behind a cross-fade (params: peer, fade, settle; seconds).
        "switchChat": { runner, params in
            // business_intro stage 2 (DECISIONS 37): style "lines" = the old clip's switch (OfflineDemoChatDissolve)
            runner.switchChat(peerName: params["peer"]?.stringValue ?? "", fade: params["fade"]?.doubleValue ?? 0.6, settle: params["settle"]?.doubleValue ?? 0.0, style: params["style"]?.stringValue ?? "fade")
        },
        // advanced_chat_management: a folder tab dragged over another by the strip's own reorder steps on a clock
        // (params: from, onto, duration); the drag ring is logged from the tab's own path.
        "dragTab": { runner, params in
            let from = params["from"]?.stringValue ?? "All"
            let onto = params["onto"]?.stringValue ?? ""
            let duration = params["duration"]?.doubleValue ?? 0.6
            // The folder page slides under the moving glass after pickup.
            let select = params["select"]?.stringValue ?? ((runner.script.selectTabOnDrag ?? false) ? "onto" : "none")
            let start = runner.now
            let pageLead = params["pageLead"]?.doubleValue ?? 0.12
            guard let path = runner.chatListController?.demoDragTab(from: from, onto: onto, duration: duration, select: select, pageLead: pageLead, log: params["log"]?.boolValue == true ? { [weak runner] line in runner?.log(line) } : nil),
                  let first = path.first, let last = path.last else {
                runner.fail("dragTab: missing tab \(from) or \(onto)")
                return
            }
            if (params["ring"]?.boolValue ?? true) && !runner.isWarmUp {
                let samples = path.map { [runner.round1($0.x), runner.round1($0.y)] }
                runner.taps.append(["t": runner.round3(start), "x": runner.round1(first.x), "y": runner.round1(first.y), "kind": "drag", "to": [runner.round1(last.x), runner.round1(last.y)], "duration": duration, "path": samples])
            }
            runner.log("command dragTab \(from) -> \(onto) (select \(select)): (\(first.x), \(first.y)) -> (\(last.x), \(last.y)) over \(duration) s")
        },
        // advanced_chat_management: the selection toolbar's Archive (the toolbar is below the clip's window).
        // advanced_chat_management (stage 2, DECISIONS 35): the rows fly as cards into the "Archived Chats" row, the chats
        // archived underneath (params: rows [titles], delays [s], scales [end scale], frames per card flight)
        "archiveFly": { runner, params in
            let rows = (params["rows"]?.arrayValue ?? []).compactMap { $0.stringValue }
            let delays = (params["delays"]?.arrayValue ?? []).compactMap { $0.doubleValue }
            let scales = (params["scales"]?.arrayValue ?? []).compactMap { $0.doubleValue }
            runner.archiveFly(rows: rows, delays: delays, scales: scales, frames: Int(params["frames"]?.doubleValue ?? 22.0), archiveRow: params["archiveRow"]?.stringValue ?? "Archived Chats")
        },
        // the cards of a coming archiveFly made ahead on a still screen (params: rows, archiveRow)
        "archivePrepare": { runner, params in
            let rows = (params["rows"]?.arrayValue ?? []).compactMap { $0.stringValue }
            runner.archivePrepare(rows: rows, archiveRow: params["archiveRow"]?.stringValue ?? "Archived Chats")
        },
        // the way back (MY-REMARKS 07 (3)): the archived chats' cards fly out of the archive row into their rows, each
        // chat unarchived just before its card lands (params: rows, delays [s], frames, landingLead [s])
        "unarchiveFly": { runner, params in
            let rows = (params["rows"]?.arrayValue ?? []).compactMap { $0.stringValue }
            if params["asList"]?.boolValue == true {
                let frames = Int(params["frames"]?.doubleValue ?? 40)
                runner.resolvePeers(named: rows) { [weak runner] ids in
                    guard let runner, let window = runner.chatListController?.view.window,
                          ids.count == rows.count else {
                        runner?.fail("archiveList: missing peers or chat list")
                        return
                    }
                    let ready = OfflineDemoArchiveFly.restoreList(keys: ids.map { AnyHashable($0) }, window: window, frames: frames, restore: {
                        let _ = runner.context.engine.peers.updatePeersGroupIdInteractively(peerIds: ids, groupId: .root).startStandalone()
                        runner.log("archiveList: restored \(ids.count) rows in one transaction")
                    }, landed: {
                        return rows.allSatisfy { title in
                            guard let row = runner.targets.chatListRowView(titled: title) else { return false }
                            return row.window === window && row.alpha > 0.99
                        }
                    }, log: { runner.log($0) })
                    if !ready { runner.fail("archiveList: missing original list layout") }
                }
                return
            }
            if params["offscreen"]?.boolValue == true {
                runner.resolvePeers(named: rows) { ids in
                    let _ = runner.context.engine.peers.updatePeersGroupIdInteractively(peerIds: ids, groupId: .root).startStandalone()
                    runner.log("archiveFly: restored \(ids.count) rows while Family is visible")
                }
                return
            }
            let delays = (params["delays"]?.arrayValue ?? []).compactMap { $0.doubleValue }
            runner.unarchiveFly(rows: rows, delays: delays, frames: Int(params["frames"]?.doubleValue ?? 22.0), landingLead: params["landingLead"]?.doubleValue ?? 0.05)
        },
        "archiveSelected": { runner, _ in
            let count = runner.chatListController?.demoArchiveSelected() ?? 0
            runner.log("command archiveSelected \(count)")
        },
        // gifts: the presented sheets close and the appearance screen (Profile | Name, USE A GIFT) is pushed.
        "openAppearance": { runner, _ in
            guard let navigationController = runner.navigationController else {
                return
            }
            navigationController.presentedViewController?.dismiss(animated: true)
            for controller in navigationController.overlayControllers {
                controller.dismiss()
            }
            if let top = navigationController.topViewController as? ViewController, top.presentingViewController == nil, String(describing: type(of: top)).contains("GiftViewScreen") {
                top.dismiss()
            }
            navigationController.pushViewController(UserAppearanceScreen(context: runner.context))
            runner.log("command openAppearance")
        },
        // gifts: params.peer's profile opens on its Gifts tab (pushed).
        // Prepare the next grid while the current page is at rest. The actual
        // push still goes through the normal Telegram navigation transition.
        "stageGiftPage": { runner, params in
            if let name = params["peer"]?.stringValue {
                runner.resolvePeer(named: name) { peer in
                    Task { @MainActor in
                        guard let peer, let controller = await runner.context.sharedContext.makePeerInfoController(context: runner.context, updatedPresentationData: nil, peer: peer, mode: .gifts, avatarInitiallyExpanded: false, fromChat: false, requestsContext: nil) else { return }
                        OfflineDemoScriptRunner.stagedGiftPeer = controller
                        runner.stageGiftPage(controller)
                    }
                }
            } else if let gift = TelegramOfflineDemo.resaleGift {
                let controller = runner.context.sharedContext.makeGiftStoreController(context: runner.context, peerId: runner.context.account.peerId, gift: gift)
                OfflineDemoScriptRunner.stagedGiftStore = controller
                runner.stageGiftPage(controller)
            }
        },
        "giftCollection": { runner, params in
            let id = Int32(params["id"]?.doubleValue ?? 0)
            let instant = runner.now
            let hit: (CGPoint) -> Void = { center in
                guard !runner.isWarmUp else { return }
                runner.taps.append(["t": runner.round3(instant), "x": runner.round1(center.x), "y": runner.round1(center.y), "kind": "tap"])
                runner.log("giftCollection: select \(id) at \(center)")
            }
            NotificationCenter.default.post(name: Notification.Name("OfflineDemoSelectGiftCollection"), object: NSNumber(value: id), userInfo: ["hit": hit])
        },
        "openPeerGifts": { runner, params in
            let name = params["peer"]?.stringValue ?? ""
            if let controller = OfflineDemoScriptRunner.stagedGiftPeer, let navigationController = runner.navigationController {
                OfflineDemoScriptRunner.stagedGiftPeer = nil
                navigationController.pushViewController(controller)
                runner.log("command openPeerGifts staged " + name)
                return
            }
            runner.resolvePeer(named: name) { peer in
                Task { @MainActor in
                    guard let peer, let navigationController = runner.navigationController, let controller = await runner.context.sharedContext.makePeerInfoController(context: runner.context, updatedPresentationData: nil, peer: peer, mode: .gifts, avatarInitiallyExpanded: false, fromChat: false, requestsContext: nil) else {
                        runner.log("command openPeerGifts: no peer \(name)")
                        return
                    }
                    navigationController.pushViewController(controller)
                    runner.log("command openPeerGifts \(name)")
                }
            }
        },
        // gifts: the start screen (a profile, covered now) back at its top without animation.
        "resetStartScroll": { runner, _ in
            if let profile = OfflineDemoScriptRunner.startController as? ProfileScreen {
                profile.offlineDemoPosition(infoCard: false, offset: 0.0)
            } else if let profile = OfflineDemoScriptRunner.startController as? PeerInfoScreenImpl, let scrollView = profile.demoScrollView {
                scrollView.setContentOffset(CGPoint(x: 0.0, y: 0.0), animated: false)
            }
            runner.log("command resetStartScroll")
        },
        // gifts: the resale store of the profile's listed gift (`resale` in the gift manifest) is pushed.
        "openResale": { runner, _ in
            guard let navigationController = runner.navigationController, let gift = TelegramOfflineDemo.resaleGift else {
                runner.log("command openResale: no listed gift")
                return
            }
            let controller = OfflineDemoScriptRunner.stagedGiftStore ?? runner.context.sharedContext.makeGiftStoreController(context: runner.context, peerId: runner.context.account.peerId, gift: gift)
            OfflineDemoScriptRunner.stagedGiftStore = nil
            navigationController.pushViewController(controller)
            runner.log("command openResale \(gift.title ?? "")")
        },
        // gifts: everything above the start screen goes (params.animated: false = at once, under a covering sheet).
        "popToStart": { runner, params in
            guard let navigationController = runner.navigationController, let start = OfflineDemoScriptRunner.startController else {
                runner.log("command popToStart: no start screen")
                return
            }
            let _ = navigationController.popToViewController(start, animated: params["animated"]?.boolValue ?? true)
            runner.log("command popToStart")
        },
        "popToRoot": { runner, params in
            guard let navigationController = runner.navigationController else {
                runner.log("command popToRoot: no navigation controller")
                return
            }
            let animated = params["animated"]?.boolValue ?? true
            let _ = navigationController.popToRoot(animated: animated)
            runner.log("command popToRoot animated=\(animated)")
        },
        "avatarVideo": { runner, params in
            guard let base = OfflineDemoScript.scriptDirectory else {
                runner.log("command avatarVideo: no script directory")
                return
            }
            let rel = params["path"]?.stringValue ?? "../assets/skye-avatar.mp4"
            let peer = params["peer"]?.stringValue ?? "Skye Simmons"
            let segments = Int(params["segments"]?.doubleValue ?? 5.0)
            let fullPath = base.appendingPathComponent(rel).standardizedFileURL.path
            OfflineDemoAvatarVideo.shared.configure(videoPath: fullPath, peerName: peer, segments: segments, targets: runner.targets, log: { runner.log($0) })
        },
        "restartAvatarVideos": { runner, _ in
            OfflineDemoAvatarVideo.shared.restart(log: { runner.log($0) })
        },
        "avatarPop": { _, params in
            let scale = CGFloat(params["scale"]?.doubleValue ?? 2.05)
            let up = params["up"]?.doubleValue ?? 0.26
            let hold = params["hold"]?.doubleValue ?? 1.05
            let down = params["down"]?.doubleValue ?? 0.26
            OfflineDemoAvatarVideo.shared.playListAvatarPop(scale: scale, up: up, hold: hold, down: down)
        },
        "avatarHeaderPop": { _, params in
            let scale = CGFloat(params["scale"]?.doubleValue ?? 1.95)
            let up = params["up"]?.doubleValue ?? 0.26
            let hold = params["hold"]?.doubleValue ?? 0.88
            let down = params["down"]?.doubleValue ?? 0.24
            OfflineDemoAvatarVideo.shared.playHeaderAvatarPop(scale: scale, up: up, hold: hold, down: down)
        },
        "avatarFlyToChat": { _, params in
            let duration = params["duration"]?.doubleValue ?? 0.38
            OfflineDemoAvatarVideo.shared.flyListAvatarToHeader(duration: duration)
        },
        // peer_colors: the colour studio over the chat (OfflineDemoPeerColorStudio.swift): params.peer (the contact),
        // params.message (its message's text prefix), namePatterns / profilePatterns [customEmoji names, one per pick],
        // cardBottom, zoom, zoomCenterY; the zoomed avatar opens the contact's profile with the profile-colour card.
        "historyPreloadMargin": { runner, params in
            // no_ads stage 2 (DECISIONS 53): the chat's rows along the scripted flings are created before t0
            let margin = CGFloat(params["margin"]?.doubleValue ?? 2000.0)
            let result = runner.targets.currentChat?.chatDisplayNode.historyNode.offlineDemoSetPreloadMargin(margin) ?? "no chat"
            runner.log("command historyPreloadMargin \(Int(margin)): \(result)")
        },
        "prerenderEffects": { runner, _ in
            // effects stage 2 (DECISIONS 46): message effects from prerendered frames on the render server (from the
            // second play of each effect: the first one, in the warm-up pass, renders them)
            runner.installEffectPrerender()
        },
        "studioIn": { runner, params in
            runner.peerColorStudioIn(params)
        },
        "studioOut": { runner, _ in
            OfflineDemoPeerColorStudio.current?.studioOut()
            for controller in runner.navigationController?.viewControllers ?? [] {
                (controller as? ChatControllerImpl)?.demoSlidesNavigationBar = false // the back pop morphs as in production
            }
            runner.log("command studioOut")
        },
        // peer_colors: params.peer's colours back (nameColor, backgroundEmoji, profileColor, profileBackgroundEmoji).
        "resetPeerColors": { runner, params in
            let name = params["peer"]?.stringValue ?? ""
            guard let peerId = name == "self" ? runner.context.account.peerId : TelegramOfflineDemo.peerIdsByName[name] else {
                runner.log("command resetPeerColors: no peer \(name)")
                return
            }
            let ids = TelegramOfflineDemo.customEmojiFileIds
            let _ = offlineDemoSetPeerColors(account: runner.context.account, peerId: peerId, nameColor: params["nameColor"]?.doubleValue.map { Int32($0) }, backgroundEmojiId: params["backgroundEmoji"]?.stringValue.flatMap { ids[$0] }, profileColor: params["profileColor"]?.doubleValue.map { Int32($0) }, profileBackgroundEmojiId: params["profileBackgroundEmoji"]?.stringValue.flatMap { ids[$0] }).start()
            runner.log("command resetPeerColors \(name)")
        },
        // infinite_reactions: the expanded reaction panel scrolls to the section titled params.section (eased, params.duration).
        "scrollReactionPanel": { runner, params in
            runner.scrollReactionPanel(section: params["section"]?.stringValue ?? "", duration: params["duration"]?.doubleValue ?? 0.5, easing: params["easing"]?.stringValue ?? "easeInOut", offset: CGFloat(params["offset"]?.doubleValue ?? 0.0))
        },
        // infinite_reactions: other users' reactions on the message starting with params.message:
        // params.reactions [{customEmoji | emoji, count, reactor}].
        "addReactions": { runner, params in
            runner.addReactions(params)
        },
        // infinite_reactions: the reactions of the messages starting with params.messages [prefix] are kept now and put
        // back by resetReactions (pending own reactions dropped, recently used reactions cleared).
        "snapshotReactions": { runner, params in
            runner.snapshotReactions(prefixes: (params["messages"]?.arrayValue ?? []).compactMap { $0.stringValue })
        },
        "resetReactions": { runner, _ in
            runner.resetReactions()
        },
        // infinite_reactions: the menu's pull-down: the reaction bar stretches by params.distance pt over params.duration
        // s (eased), then expands into the full panel (a synthetic drag does not reach the menu's scroll view).
        "pullReactionBar": { runner, params in
            runner.pullReactionBar(distance: CGFloat(params["distance"]?.doubleValue ?? 40.0), duration: params["duration"]?.doubleValue ?? 0.9)
        },
        // wallpapers: the theme sheet's carousel selects the theme with params.emoticon (no finger, as the old clip).
        "selectTheme": { runner, params in
            let emoticon = params["emoticon"]?.stringValue ?? ""
            guard let select = ChatThemeScreen.demoSelectTheme else {
                runner.log("command selectTheme: no theme sheet")
                return
            }
            select(emoticon)
            runner.log("command selectTheme \(emoticon)")
        },
        // wallpapers: "Apply for Me and <name>" shows the lock (params.lock true) / the lock opens (lock false).
        "applyForBothLock": { runner, params in
            if params["lock"]?.boolValue ?? true {
                WallpaperGalleryToolbarNode.demoLockApplyForBoth = true
            } else {
                WallpaperGalleryToolbarNode.demoUnlockApplyForBoth()
            }
            runner.log("command applyForBothLock \(params["lock"]?.boolValue ?? true)")
        },
        // wallpapers: params.peer's presence: "online" or "justNow" (last seen just now).
        "setPresence": { runner, params in
            let name = params["peer"]?.stringValue ?? ""
            guard let peerId = TelegramOfflineDemo.peerIdsByName[name] else {
                runner.log("command setPresence: no peer \(name)")
                return
            }
            let now = Int32(Date().timeIntervalSince1970)
            let online = (params["state"]?.stringValue ?? "online") == "online"
            let _ = offlineDemoSetPresence(account: runner.context.account, peerId: peerId, until: online ? now + 3600 : now - 30).start()
            runner.log("command setPresence \(name) \(online ? "online" : "justNow")")
        },
        // wallpapers: the open chat follows its own wallpaper from now on (the chat reads it once on open; the
        // offline apply and the reset change it later).
        "followChatWallpaper": { runner, _ in
            guard let chat = runner.targets.currentChat, let peerId = chat.chatLocation.peerId else {
                runner.log("command followChatWallpaper: no chat")
                return
            }
            chat.chatWallpaperPromise.set(runner.context.engine.data.subscribe(TelegramEngine.EngineData.Item.Peer.Wallpaper(id: peerId)))
            runner.log("command followChatWallpaper")
        },
        // wallpapers stage 2 (DECISIONS 56, OfflineDemoWallpapersStage2.swift): the upload parked by the Apply tap and
        // started on its beat (0 % in the visible chat), the chat's wallpaper held until 100 %, the ❤️‍🔥 full-screen effect.
        "wallpapersSetup": { runner, params in
            runner.wallpapersSetup(params)
        },
        "startWallpaperUpload": { runner, _ in
            runner.wallpapersStartUpload()
        },
        "playEmojiEffect": { runner, params in
            runner.wallpapersPlayEmojiEffect(params)
        },
        // wallpapers: params.peer's chat back to the start: the session's messages deleted, no chat wallpaper, the
        // presence "last seen just now".
        "resetWallpaperChat": { runner, params in
            let name = params["peer"]?.stringValue ?? ""
            guard let peerId = TelegramOfflineDemo.peerIdsByName[name] else {
                runner.log("command resetWallpaperChat: no peer \(name)")
                return
            }
            let now = Int32(Date().timeIntervalSince1970)
            let account = runner.context.account
            let _ = (offlineDemoSetChatWallpaper(account: account, peerId: peerId, wallpaper: nil)
            |> then(runner.removePassMessages(peerIds: [peerId]))
            |> then(offlineDemoSetPresence(account: account, peerId: peerId, until: now - 30))).start()
            runner.log("command resetWallpaperChat \(name)")
        },
        // rich_formatting: the article editor (OfflineDemoRichFormatting.swift).
        "richEditorFocus": { runner, params in
            runner.richEditorFocus(params)
        },
        "richEditorArmPhoto": { runner, params in
            runner.richEditorArmPhoto(params)
        },
        "richEditorArmTable": { runner, params in
            runner.richEditorArmTable(params)
        },
        "richEditorInsert": { runner, params in
            runner.richEditorInsert(params)
        },
        "richEditorSend": { runner, _ in
            guard let editor = RichTextAttachmentScreen.demoCurrent else {
                runner.log("command richEditorSend: no editor")
                return
            }
            editor.demoSend()
            runner.log("command richEditorSend")
        },
        // rich_formatting stage 2 (DECISIONS 55, OfflineDemoRichFormattingReveal.swift): the italic lead with the Heading
        // step, the photo flight, the table and the blocks fading in, one render-server scroll from the photo to Send.
        "richEditorAnimate": { runner, params in
            runner.richEditorAnimate(params)
        },
        "richEditorReveal": { runner, params in
            runner.richEditorReveal(params)
        },
        "richEditorScroll": { runner, params in
            runner.richEditorScroll(params)
        },
        "richEditorUnfocus": { runner, _ in
            RichTextAttachmentScreen.demoCurrent?.demoResignFocus()
            runner.log("command richEditorUnfocus")
        },
        // emoji_status (OfflineDemoEmojiStatus.swift): live status changes, the status-set burst at a row, the row pulse.
        "setEmojiStatus": { runner, params in
            runner.demoSetEmojiStatus(params)
        },
        // emoji_status stage 2 (DECISIONS 59, OfflineDemoEmojiStatusReturn.swift): the group profile's member rows scrolled
        // into the window by the screen's own scroll once the title expansion has handed its views back (params: by,
        // duration, easing, wait), and the root tab selected under the pushed screens, so the closing pop lands on it
        // (params: tab).
        "profileScroll": { runner, params in
            runner.demoProfileScroll(params)
        },
        "selectRootTab": { runner, params in
            runner.demoSelectRootTab(params)
        },
        "statusBurst": { runner, params in
            runner.demoStatusBurst(target: params["target"]?.stringValue ?? "", delay: params["delay"]?.doubleValue ?? 0.0)
        },
        // emoji_status (DECISIONS 60, OfflineDemoVideoChat.swift): the offline video chat — the group's staged call
        // (params: group, participants [{peer, about, speaking}], title) and its ending (params: step under | dismiss |
        // reset, tab).
        "videoChatSetup": { runner, params in
            runner.demoVideoChatSetup(params)
        },
        "videoChatEnd": { runner, params in
            runner.demoVideoChatEnd(params)
        },
        "rowPulse": { runner, params in
            runner.demoRowPulse(target: params["target"]?.stringValue ?? "", scale: CGFloat(params["scale"]?.doubleValue ?? 1.15), up: params["up"]?.doubleValue ?? 0.5, down: params["down"]?.doubleValue ?? 0.57, inset: CGFloat(params["inset"]?.doubleValue ?? 0.0), cornerRadius: CGFloat(params["cornerRadius"]?.doubleValue ?? 0.0))
        },
        // ai_compose (stage 2, DECISIONS 43): the burst around ✨ (params: emoji, at [x, y] | target, size; release).
        "effectBurst": { runner, params in
            runner.demoEffectBurst(params)
        },
        // advanced_chat_management: cross-fade back to the first frame (params: unarchive [names], settle, fade).
        "resetToStart": { runner, params in
            let names = (params["unarchive"]?.arrayValue ?? []).compactMap { $0.stringValue }
            let settle = params["settle"]?.doubleValue ?? 0.25
            let fade = params["fade"]?.doubleValue ?? 0.45
            runner.resolvePeers(named: names) { peerIds in
                runner.chatListController?.demoResetToStart(peerIds: peerIds, settle: settle, fade: fade, slide: params["slide"]?.boolValue ?? false)
                runner.log("command resetToStart unarchived \(peerIds.count) of \(names.count)")
            }
        },
    ]

    let context: AccountContext
    let script: OfflineDemoScript
    let outputDirectory: String
    private weak var navigationController: NavigationController?
    let targets: OfflineDemoTargets

    private var logHandle: FileHandle?
    private var displayLink: CADisplayLink?
    /// Out-of-crop frame-0 broadcast sync strip (V4): flashes #FF00FF on frame 0 and #00FFFF on frame 1 so
    /// normalize_take.py locks onto exact frame 0 with ±0-frame accuracy.
    private var syncBarWindow: UIWindow?
    private var syncBarView: UIView?
    private var syncFrameState: Int = 0
    /// The clock's origin: the clip's first frame (`go` + `lead`), in `CACurrentMediaTime()`.
    private var passStart: CFTimeInterval = 0.0
    private var stage = OfflineDemoStage()
    private var restoreScreen: ((Bool) -> Void)?
    private var storyTurn: OfflineDemoStoryTurn?
    private var blockedScreenshot: OfflineDemoBlockedScreenshot?
    private var effectMotion: OfflineDemoMotion?
    private var stickerMotion: [String: OfflineDemoMotion.Sticker]?
    private var tapBeat: OfflineDemoScript.Beat?
    private var timeline: OfflineDemoTimeline?
    private var pendingBeats: [(time: Double, index: Int, beat: OfflineDemoScript.Beat)] = []
    /// `type` beats whose placeholder fade has started (per pass).
    private var hintFadedBeats = Set<Int>()
    /// business_links: the header animation stepped from a frame (`restartHeaderLottie` with frame > 1)
    private var headerLottieLink: CADisplayLink?
    private var fingers: [OfflineDemoFinger] = []
    private var heldDrag: OfflineDemoFinger?
    private var animations: [(end: Double, update: (Double) -> Void)] = []
    /// playGreetingSticker's driver (the sticker stepped one frame per display-link tick, phase-locked to the display), until
    /// the next playGreetingSticker or the pass's end: the node, the clip time of the restart, the frames stepped since.
    private weak var greetingDriverNode: DefaultAnimatedStickerNodeImpl?
    private var greetingDriverStart: Double = 0.0
    private var greetingDriverStepped: Int = 0
    /// todo (playSticker): the chat sticker's phase clock — frame `stickerDriverFrame` at clip time `stickerDriverStart`,
    /// one frame per tick after — kept while its item node is off screen (the list drops it), so a re-created node is
    /// picked up again in phase.
    private var stickerDriverActive = false
    /// A chat sticker / big emoji message driven one frame per display tick (playSticker): frame `frame` at clip time
    /// `armedAt`, `rate` frames per clip frame after — kept while its item node is off screen (the list drops it), so a
    /// re-created node is picked up again in phase.
    private final class MessageStickerDriver {
        let emoji: Bool
        let frame: Int
        let armedAt: Double
        let rate: Double
        weak var node: DefaultAnimatedStickerNodeImpl?
        /// the frames elapsed (by the driver's clock) when the current node was picked up; steps are counted from the
        /// driver's own start, so a re-created node never adds a rounding step (a 1.109× rate drifted ±1 per pick-up)
        var pickedElapsed: Int = 0
        var stepped: Int = 0
        var corrections: Int = 0
        /// voice_to_text stage 2: played by the render server (playSticker renderServer): the frame table's period in clip
        /// frames, its keyframe animation once the frames are prerendered, the media time of key 0's start, the layer.
        var renderServer: Bool = false
        var period: Int?
        var renderAnimation: CAKeyframeAnimation?
        var renderBegin: CFTimeInterval = 0.0
        weak var renderLayer: CALayer?
        /// ai_compose stage 2: the big custom emoji's frames asked for once (pickUpBigCustomEmoji runs every tick)
        var renderPrepared: Bool = false

        init(emoji: Bool, frame: Int, armedAt: Double, rate: Double) {
            self.emoji = emoji
            self.frame = frame
            self.armedAt = armedAt
            self.rate = rate
        }
    }
    private var messageStickerDrivers: [Bool: MessageStickerDriver] = [:]
    /// voice_to_text stage 2: sticker frames rendered once off the main thread (by file path) — the warm-up renders them,
    /// the take reuses them. 96 frames × 384 × 384 × 4 B = 54 MiB for the party duck.
    private static var renderServerStickerFrames: [String: [CGImage]] = [:]
    private static var renderServerStickerPending = Set<String>()
    /// faster_download: the all-stickers clock (playSticker {message: "allStickers"}) and the nodes it drives.
    private var allStickersClock: (frame: Int, armedAt: Double, rate: Double)?
    private let allStickersNodes = NSHashTable<DefaultAnimatedStickerNodeImpl>.weakObjects()
    /// faster_download: item nodes zoomed by bubbleZoom and their transforms before it.
    private var zoomBaseTransforms: [ObjectIdentifier: CATransform3D] = [:]
    /// faster_download: the start scroll's one jump by the history's own scrollToMessage.
    private var demoScrollJumped = false
    /// faster_download: the history backend's scroll direction for "the content up on screen" (+1 / -1, calibrated by
    /// the start scroll) and the start scroll's last distance (the calibration).
    private var demoScrollSign: CGFloat = 1.0
    private var demoScrollLastError: CGFloat?
    /// more_upload: the bubble tops (window pt) of the laid-out messages in the start position ("message:" start
    /// scroll), so a scroll to a message off the laid-out range moves a laid-out one by their start offset instead.
    private var demoStartTops: [EngineMessage.Id: CGFloat] = [:]
    /// translations: the content displacement the demo's scrolls applied since the start position (+ = up), so a
    /// message laid out only later is recorded in start coordinates too (`demoNoteLaidOutTops`).
    private var demoScrollAccum: CGFloat = 0.0
    /// todo (freezeHistory): the snapshot over the chat history, removed on the first tick after the dust has started.
    private var freezeOverlay: UIView?
    private var freezeStart: Double = 0.0
    /// todo (stage 2, DECISIONS 41): the profile's custom emoji files by id (resolved in `start`) for the take's typed tasks.
    private var todoEmojiFiles: [Int64: TelegramMediaFile] = [:]
    private var stickerDriverFrame = 0
    private var stickerDriverStart: Double = 0.0
    private var taps: [[String: Any]] = []
    private var passCompletion: (() -> Void)?
    private var passEnd: Double = 0.0
    private(set) var isWarmUp = false
    private var isAborted = false
    private var didFinishPass = false
    private var touchedPeerIds = Set<EnginePeer.Id>()
    /// business_intro: the peers `switchChat` has looked up (the warm-up pass fills it; the take's switches need no query).
    private var switchPeers: [String: EnginePeer] = [:]
    private var goObserver: NSObjectProtocol?
    /// Targets resolved one frame ahead of their beat, so the resolution's cost never delays the touch.
    private var resolvedPoints: [String: (center: CGPoint, window: UIWindow, kind: String)] = [:]
    /// How late the current display-link callback runs after its frame, seconds.
    private var tickLateness: Double = 0.0
    private var lastTickTimestamp: Double = 0.0
    /// The clip time of the current tick's vsync: the sticker driver counts its frames from it (the clock at the tick
    /// jitters around a frame boundary under load: a 0-step tick next to a 2-step one, voice_to_text's near-holds).
    private var tickClipTime: Double = 0.0
    private var goTimeout: DispatchWorkItem?
    private var scriptStart = CACurrentMediaTime()
    /// The lead the clock's origin still has to be aligned with on the display link's first callback.
    private var pendingLead: Double?

    /// Called once the root screens exist (`ApplicationContext`).
    static func startIfNeeded(context: AccountContext, navigationController: NavigationController) {
        guard OfflineDemoScript.isEnabled, let script = OfflineDemoScript.current, OfflineDemoScriptRunner.shared == nil else {
            return
        }
        let outputDirectory = OfflineDemoScript.outputDirectory ?? NSTemporaryDirectory()
        let runner = OfflineDemoScriptRunner(context: context, navigationController: navigationController, script: script, outputDirectory: outputDirectory)
        OfflineDemoScriptRunner.shared = runner
        OfflineDemoScript.debugLog = { [weak runner] text in
            runner?.log(text)
        }
        // business_location stage 2 (script "zoomTransition"): the Location screen grows out of the profile's map thumbnail
        OfflineDemoLocationZoom.log = { [weak runner] text in
            runner?.log(text)
        }
        OfflineDemoLocationZoom.thumbnailFrame = { [weak runner] in
            return runner?.targets.profileRows().compactMap({ $0.thumbnail }).first
        }
        OfflineDemoLocationZoom.install()
        runner.start()
    }

    private init(context: AccountContext, navigationController: NavigationController, script: OfflineDemoScript, outputDirectory: String) {
        self.context = context
        self.navigationController = navigationController
        self.script = script
        self.outputDirectory = outputDirectory
        self.targets = OfflineDemoTargets(context: context, navigationController: navigationController)
        super.init()
        let _ = offlineDemoScriptGoObserver
    }

    // MARK: - Log

    private func openLog() {
        let _ = try? FileManager.default.createDirectory(atPath: self.outputDirectory, withIntermediateDirectories: true)
        let path = self.outputDirectory + "/autopilot.log"
        FileManager.default.createFile(atPath: path, contents: Data())
        self.logHandle = FileHandle(forWritingAtPath: path)
    }

    /// One line of `autopilot.log`, also in the system log as `ScriptDemo: …` (the wrapper streams that).
    func log(_ text: String) {
        let line = (self.isWarmUp ? "warmup " : "") + text
        NSLog("ScriptDemo: %@", line)
        Logger.shared.log("OfflineDemo", "script: \(line)")
        if let handle = self.logHandle, let data = (line + "\n").data(using: .utf8) {
            handle.write(data)
            handle.synchronizeFile()
        }
    }

    private func jsonLine(_ fields: [String: Any]) -> String {
        if let data = try? JSONSerialization.data(withJSONObject: fields, options: [.sortedKeys]), let string = String(data: data, encoding: .utf8) {
            return string
        }
        return "\(fields)"
    }

    private func round3(_ value: Double) -> Double {
        return (value * 1000.0).rounded() / 1000.0
    }

    private func round1(_ value: CGFloat) -> Double {
        return (Double(value) * 10.0).rounded() / 10.0
    }

    /// The take ends here: the error is logged, the clock stops and `done` follows so the recorder stops too.
    func fail(_ message: String) {
        self.log("error: \(message)")
        self.isAborted = true
        for finger in self.fingers {
            finger.cancel()
        }
        self.fingers.removeAll()
        self.heldDrag?.touch.cancel()
        self.heldDrag = nil
        self.pendingBeats.removeAll()
        if self.displayLink == nil {
            self.finishPass()
        }
    }

    // MARK: - Start

    private func start() {
        self.openLog()
        if self.script.beats.contains(where: { $0.params?["paymentStars"]?.boolValue == true }) {
            guard let path = Bundle.main.path(forResource: "star_reaction_effect", ofType: "tgs"),
                  let image = UIImage(bundleImageName: "Premium/Stars/StarLarge")?.cgImage else {
                self.fail("paymentStars: missing Stars resources")
                return
            }
            self.paymentStar = image
            self.warmEffect(path: path, pixelSize: CGSize(width: 336, height: 336))
        }
        // todo: the attachment sheet inside the clip's window, the deletion dust on service pills too
        if self.script.sheetInCrop == true, let usefulHeight = self.script.usefulHeight {
            TelegramOfflineDemo.attachmentSheetHeight = CGFloat(usefulHeight)
        }
        // rich_formatting: the article editor's toolbar on the crop line & expand button visible without AI sparkles
        TelegramOfflineDemo.expandInputEnabled = (self.script.editorInCrop == true)
        if self.script.editorInCrop == true, let usefulHeight = self.script.usefulHeight {
            RichTextAttachmentScreen.demoKeyboardSpace = max(0.0, UIScreen.main.bounds.height - CGFloat(usefulHeight))
        }
        if self.script.feature == "wallpapers" {
            offlineDemoInstallThemeThumbnails(self.context.engine)
        }
        // faster_download: no scroll-to-bottom button (the clip starts scrolled up)
        ChatHistoryNavigationButtons.demoHideDownButton = self.script.hidePagedown ?? false
        // more_upload: "Recently Sent Files" rows read "4 GB" (no date)
        TelegramOfflineDemo.fileRowsSizeOnly = self.script.fileRowsSizeOnly ?? false
        // effects: the send-options screen rests above the crop line (only with the clip's message effects seeded)
        if !TelegramOfflineDemo.messageEffects.isEmpty, let usefulHeight = self.script.usefulHeight {
            TelegramOfflineDemo.contextMenuBottom = CGFloat(usefulHeight)
        }
        TelegramOfflineDemo.extractedMenuBottom = self.script.menuBottom.map { CGFloat($0) }
        TelegramOfflineDemo.dustServiceMessages = self.script.dustServiceMessages ?? false
        DustEffectLayer.demoTimeScale = self.script.dustSpeed ?? 1.0
        TelegramOfflineDemo.attachmentSheetTopInset = self.script.sheetTopInset.map { CGFloat($0) }
        // todo (stage 2, DECISIONS 41): the custom emoji files the checklist composer's typed tasks carry in the take
        if self.script.beats.contains(where: { beat in
            if beat.params?["gridMessage"] != nil {
                return true
            }
            if case let .target(name)? = beat.target {
                return name.hasPrefix("todo.")
            }
            return false
        }) {
            let emojiIds = Array(TelegramOfflineDemo.customEmojiFileIds.values)
            let _ = (self.context.engine.stickers.resolveInlineStickersLocal(fileIds: emojiIds)
            |> deliverOnMainQueue).startStandalone(next: { [weak self] files in
                self?.todoEmojiFiles = files
                self?.log("todo: \(files.count) of \(emojiIds.count) custom emoji files resolved")
            })
        }
        self.log("script \(self.script.feature ?? "?") loaded: \(self.script.beats.count) beats, duration \(self.script.duration), lead \(self.script.lead), tail \(self.script.tail), warmup \(self.script.warmup); start \(self.script.start.screen) \(self.script.start.peer ?? self.script.start.folder ?? ""); out \(self.outputDirectory)")
        self.waitForRoot(attempt: 0) { [weak self] in
            guard let self else {
                return
            }
            self.navigate(screen: self.script.start.screen, peer: self.script.start.peer, folder: self.script.start.folder, path: self.script.start.path, scroll: self.script.start.scroll, animated: false, settle: 1.0) { [weak self] ok in
                guard let self else {
                    return
                }
                guard ok else {
                    self.fail("could not reach the start state")
                    return
                }
                if self.script.warmup {
                    self.runPass(warmUp: true) { [weak self] in
                        guard let self else {
                            return
                        }
                        self.resetAfterWarmUp { [weak self] in
                            guard let self else {
                                return
                            }
                            self.navigate(screen: self.script.start.screen, peer: self.script.start.peer, folder: self.script.start.folder, path: self.script.start.path, scroll: self.script.start.scroll, animated: false, settle: 1.0) { [weak self] ok in
                                guard let self else {
                                    return
                                }
                                guard ok else {
                                    self.fail("could not reach the start state after the warm-up")
                                    return
                                }
                                self.runPass(warmUp: false) {}
                            }
                        }
                    }
                } else {
                    self.runPass(warmUp: false) {}
                }
            }
        }
    }

    private var rootController: TelegramRootController? {
        return self.navigationController as? TelegramRootController
    }

    var chatListController: ChatListControllerImpl? {
        return self.rootController?.chatListController as? ChatListControllerImpl
    }

    private func waitForRoot(attempt: Int, completion: @escaping () -> Void) {
        var ready = false
        if let chatList = self.chatListController, chatList.isNodeLoaded, let listNode = chatList.demoChatListNode {
            var count = 0
            listNode.forEachItemNode { _ in
                count += 1
            }
            ready = count > 0
        }
        if ready {
            // The list's first layout and the stories row settle.
            Queue.mainQueue().after(0.5, completion)
        } else if attempt < 300 {
            Queue.mainQueue().after(0.1) { [weak self] in
                self?.waitForRoot(attempt: attempt + 1, completion: completion)
            }
        } else {
            self.fail("the chat list never appeared")
        }
    }

    // MARK: - Navigation

    private func normalized(_ text: String) -> String {
        return text.lowercased().components(separatedBy: .whitespacesAndNewlines).filter { !$0.isEmpty }.joined(separator: " ")
    }

    private func peerTitles(_ peer: EnginePeer) -> [String] {
        var titles = [peer.compactDisplayTitle]
        if case let .user(user) = peer {
            titles.append([user.firstName, user.lastName].compactMap { $0 }.filter { !$0.isEmpty }.joined(separator: " "))
            if let firstName = user.firstName {
                titles.append(firstName)
            }
        }
        return titles
    }

    /// A peer by name: the account itself (`Saved Messages`, `me`), then the chat list (users, groups, channels),
    /// then the contacts.
    func openWebsite(url: String, under: Bool = false) {
        guard let navigationController = self.navigationController, !url.isEmpty else {
            self.log("command openWebsite: no url or navigation")
            return
        }
        let controller = BrowserScreen(context: self.context, subject: .webPage(url: url))
        if under {
            // a plain screen (not the card) in the stack just below the preset editor, which stays on top
            controller.navigationPresentation = .default
            var controllers = navigationController.viewControllers
            if let editorIndex = controllers.firstIndex(where: { candidate in
                if let chat = candidate as? ChatControllerImpl, case .customChatContents = chat.subject {
                    return true
                }
                return false
            }) {
                controllers.insert(controller, at: editorIndex)
            } else {
                controllers.append(controller)
            }
            navigationController.setViewControllers(controllers, animated: false)
            self.log("command openWebsite \(url) under the editor (\(controllers.count) screens)")
            return
        }
        navigationController.pushViewController(controller)
        self.log("command openWebsite \(url)")
    }

    func dismissBusinessLinkEditor() {
        guard let navigationController = self.navigationController else {
            return
        }
        var dismissed = false
        for controller in navigationController.viewControllers.reversed() {
            if let chat = controller as? ChatControllerImpl, case .customChatContents = chat.subject {
                chat.dismiss()
                dismissed = true
                break
            }
        }
        self.log("command dismissEditor " + (dismissed ? "done" : "FAILED: no preset editor"))
    }

    func webEval(js: String, measure: String?, attempt: Int = 0, start: Double? = nil) {
        let startTime = start ?? self.now
        guard let webView = OfflineDemoTargets.currentWebView() else {
            if attempt < 30 {
                Queue.mainQueue().after(0.05) { [weak self] in
                    self?.webEval(js: js, measure: measure, attempt: attempt + 1, start: startTime)
                }
            } else {
                self.log("command webEval: no web page on screen")
            }
            return
        }
        // the page may still be loading (WebKit's first page of a session takes ~1 s): wait for its button
        let probe = "document.querySelector(\(offlineDemoJSString(measure ?? "body"))) ? 'ready' : ''"
        webView.evaluateJavaScript(probe, completionHandler: { [weak self, weak webView] value, _ in
            guard let self, let webView else {
                return
            }
            guard (value as? String) == "ready" else {
                if attempt < 30 {
                    Queue.mainQueue().after(0.05) { [weak self] in
                        self?.webEval(js: js, measure: measure, attempt: attempt + 1, start: startTime)
                    }
                } else {
                    self.log("command webEval: the page never became ready")
                }
                return
            }
            webView.evaluateJavaScript(js, completionHandler: nil)
            self.log("command webEval: \(js) (\(self.round3((self.now - startTime) * 1000.0)) ms after the beat)")
            guard let measure else {
                return
            }
            let script = "(function(){var e=document.querySelector(\(offlineDemoJSString(measure)));if(!e)return '';var b=e.getBoundingClientRect();return (b.left+window.scrollX)+','+(b.top+window.scrollY)+','+b.width+','+b.height;})()"
            webView.evaluateJavaScript(script, completionHandler: { [weak self, weak webView] value, error in
                guard let webView, let text = value as? String, !text.isEmpty else {
                    self?.log("command webEval: measuring \(measure) failed (\(String(describing: value)), \(String(describing: error)))")
                    return
                }
                let parts = text.split(separator: ",").compactMap { Double($0) }
                if parts.count == 4 {
                    // document coordinates = the scroll view's content coordinates (insets and offset included)
                    let scale = webView.scrollView.zoomScale
                    OfflineDemoTargets.webRects[measure] = webView.scrollView.convert(CGRect(x: parts[0] * scale, y: parts[1] * scale, width: parts[2] * scale, height: parts[3] * scale), to: nil)
                    self?.log("command webEval: \(measure) at \(OfflineDemoTargets.webRects[measure]!)")
                }
            })
        })
    }

    func businessLinksHeader(play: Bool, frame: Int, prerender: Bool = false, renderServer: Bool = false) {
        guard let root = self.targets.topController?.view ?? self.navigationController?.view else {
            return
        }
        var lottie: LottieComponent.View?
        func find(_ view: UIView) {
            if lottie != nil {
                return
            }
            if let candidate = view as? LottieComponent.View {
                lottie = candidate
                return
            }
            for subview in view.subviews {
                find(subview)
            }
        }
        // the Links to Chat screen, wherever it is in the stack
        if let navigationController = self.navigationController {
            for controller in navigationController.viewControllers.reversed() where (String(describing: type(of: controller)).contains("BusinessLinksSetupScreen") || String(describing: type(of: controller)).contains("ChatbotSetupScreen")) && controller.isViewLoaded {
                find(controller.view)
            }
        }
        if lottie == nil {
            find(root)
        }
        // business_bots: a fresh Chatbots screen keeps its robot on the first frame while parked
        TelegramOfflineDemo.holdHeaderAnimation = !play
        guard let lottie else {
            self.log("command \(play ? "restart" : "park")HeaderLottie: no header animation")
            return
        }
        if play && renderServer {
            // business_bots stage 2: the robot from its prerendered frames as a contents keyframe animation (a main-thread
            // stall at the typing beat no longer holds it, so it moves from the clip's start as the old robot did)
            self.headerLottieLink?.invalidate()
            self.headerLottieLink = nil
            if lottie.demoPlayOnRenderServer(from: frame) {
                self.log("command restartHeaderLottie: frames from \(frame) on the render server")
            } else {
                self.log("command restartHeaderLottie: frames not prerendered, played from the main thread")
                lottie.playOnce(force: true)
            }
        } else if play && frame > 1 {
            // stage 2 (DECISIONS 38): played on from `frame` (the whole chain, frame 24 of 125 at 60 fps — the old clip
            // opens on the chain, frame 1 is a speck), one frame per display frame to the end
            self.headerLottieLink?.invalidate()
            let start = CACurrentMediaTime()
            lottie.stop()
            lottie.setFrameIndex(index: frame)
            let target = OfflineDemoLottieStepper(lottie: lottie, from: frame, to: 124, start: start)
            let link = CADisplayLink(target: target, selector: #selector(OfflineDemoLottieStepper.tick(_:)))
            link.add(to: .main, forMode: .common)
            target.link = link
            self.headerLottieLink = link
        } else if play {
            lottie.playOnce(force: true)
        } else {
            self.headerLottieLink?.invalidate()
            self.headerLottieLink = nil
            lottie.demoStopRenderServerPlayback()
            lottie.stop()
            lottie.setFrameIndex(index: frame)
            if prerender {
                // business_bots: the robot's frames rendered ahead off the main thread (one costly frame dropped a
                // display frame at ~0.5 s when rendered on the main thread during playback)
                let start = self.now
                lottie.demoPrerender { [weak self] count in
                    guard let self else {
                        return
                    }
                    self.log("command parkHeaderLottie: \(count) frames prerendered in \(self.round3(self.now - start)) s")
                }
            }
        }
        self.log("command \(play ? "restart" : "park")HeaderLottie frame \(frame)")
    }

    func backToBusinessLinks() {
        guard let navigationController = self.navigationController else {
            return
        }
        if let list = navigationController.viewControllers.last(where: { String(describing: type(of: $0)).contains("BusinessLinksSetupScreen") }) {
            let _ = navigationController.popToViewController(list, animated: true)
            self.log("command backToLinks")
        } else {
            self.log("command backToLinks: FAILED, no Links to Chat screen in the stack")
        }
    }

    /// business_intro (`command cardPop`): the intro card (the empty node: its service background and content) scaled
    /// about the card's centre — up, hold, back, ease in-out — by a layer animation; nothing in the layout changes.
    func cardPop(scale: Double, up: Double, hold: Double, down: Double) {
        guard let emptyNode = self.targets.currentChat?.chatDisplayNode.emptyNode, let content = emptyNode.demoGreetingContent else {
            self.log("command cardPop: no intro card on screen")
            return
        }
        let center = content.view.convert(CGPoint(x: content.bounds.midX, y: content.bounds.midY), to: emptyNode.view)
        let dx = center.x - emptyNode.bounds.midX
        let dy = center.y - emptyNode.bounds.midY
        func transform(_ s: CGFloat) -> NSValue {
            var m = CATransform3DMakeTranslation(dx, dy, 0.0)
            m = CATransform3DScale(m, s, s, 1.0)
            m = CATransform3DTranslate(m, -dx, -dy, 0.0)
            return NSValue(caTransform3D: m)
        }
        let total = max(up + hold + down, 0.01)
        let animation = CAKeyframeAnimation(keyPath: "transform")
        animation.values = [transform(1.0), transform(CGFloat(scale)), transform(CGFloat(scale)), transform(1.0)]
        animation.keyTimes = [0.0, NSNumber(value: up / total), NSNumber(value: (up + hold) / total), 1.0]
        let ease = CAMediaTimingFunction(name: .easeInEaseOut)
        animation.timingFunctions = [ease, CAMediaTimingFunction(name: .linear), ease]
        animation.duration = total
        emptyNode.layer.add(animation, forKey: "offlineDemoCardPop")

        // V4 business_intro: glossy diagonal specular sheen + luminous border pulse sweeping across the card
        let cardRect = content.view.convert(content.bounds, to: emptyNode.view)
        if cardRect.width > 40.0 && cardRect.height > 40.0 {
            let sheenHost = UIView(frame: cardRect)
            sheenHost.isUserInteractionEnabled = false
            sheenHost.clipsToBounds = true
            sheenHost.layer.cornerRadius = 20.0
            sheenHost.layer.cornerCurve = .continuous
            sheenHost.layer.borderWidth = 0.75
            sheenHost.layer.borderColor = UIColor(white: 1.0, alpha: 0.42).cgColor
            emptyNode.view.addSubview(sheenHost)

            let borderAlpha = CAKeyframeAnimation(keyPath: "opacity")
            borderAlpha.values = [0.0, 1.0, 1.0, 0.0]
            borderAlpha.keyTimes = [0.0, NSNumber(value: min(0.25, up / total)), NSNumber(value: min(0.85, (up + hold) / total)), 1.0]
            borderAlpha.duration = total
            borderAlpha.fillMode = .both
            borderAlpha.isRemovedOnCompletion = false
            sheenHost.layer.add(borderAlpha, forKey: "demoCardSheenFade")

            let bandWidth = cardRect.width * 0.86
            let bandHeight = cardRect.height * 1.85
            let sheen = CAGradientLayer()
            sheen.colors = [
                UIColor(white: 1.0, alpha: 0.0).cgColor,
                UIColor(white: 1.0, alpha: 0.22).cgColor,
                UIColor(white: 1.0, alpha: 0.42).cgColor,
                UIColor(white: 1.0, alpha: 0.20).cgColor,
                UIColor(white: 1.0, alpha: 0.0).cgColor
            ]
            sheen.locations = [0.0, 0.34, 0.50, 0.66, 1.0]
            sheen.startPoint = CGPoint(x: 0.0, y: 0.25)
            sheen.endPoint = CGPoint(x: 1.0, y: 0.75)
            sheen.frame = CGRect(x: -bandWidth, y: -(bandHeight - cardRect.height) * 0.5, width: bandWidth, height: bandHeight)
            sheenHost.layer.addSublayer(sheen)

            let sweep = CABasicAnimation(keyPath: "position.x")
            sweep.fromValue = -bandWidth * 0.55
            sweep.toValue = cardRect.width + bandWidth * 0.55
            sweep.beginTime = sheen.convertTime(CACurrentMediaTime() + up * 0.35, from: nil)
            sweep.duration = max(0.32, total - up * 0.55)
            sweep.timingFunction = CAMediaTimingFunction(name: .linear)
            sweep.fillMode = .both
            sweep.isRemovedOnCompletion = false
            sheen.add(sweep, forKey: "demoCardSheenSweep")

            DispatchQueue.main.asyncAfter(deadline: .now() + total + 0.04) {
                sheenHost.removeFromSuperview()
            }
        }
        self.log("command cardPop: scale \(scale) about (\(self.round1(center.x)), \(self.round1(center.y))) over \(total) s")
    }

    /// business_intro (`command switchChat`): the chat of `peerName` replaces the stack above the chat list without
    /// animation (the script's usefulHeight applies to every chat), and the previous chat's own view — taken off the
    /// navigation container and laid back over the window, still live — fades out linearly over `fade` s from `settle`
    /// s after the command. A window snapshot would lose the wallpaper's and the glass header's compositing (the
    /// dissolve started with a darker frame). Peers are looked up once and kept, so a switch runs within its frame.
    func switchChat(peerName: String, fade: Double, settle: Double, style: String = "fade") {
        guard let window = self.targets.mainUIWindow else {
            self.log("command switchChat: no window")
            return
        }
        let start = self.now
        if let peer = self.switchPeers[peerName] {
            self.performSwitch(to: peer, name: peerName, window: window, start: start, fade: fade, settle: settle, style: style)
            return
        }
        self.resolvePeer(named: peerName) { [weak self] peer in
            guard let self else {
                return
            }
            guard let peer else {
                self.log("command switchChat: no peer named \"\(peerName)\"")
                return
            }
            self.switchPeers[peerName] = peer
            self.performSwitch(to: peer, name: peerName, window: window, start: start, fade: fade, settle: settle, style: style)
        }
    }

    private func performSwitch(to peer: EnginePeer, name: String, window: UIWindow, start: Double, fade: Double, settle: Double, style: String = "fade") {
        guard let navigationController = self.navigationController else {
            return
        }
        let previous = self.targets.currentChat
        let previousFrame: CGRect? = previous.flatMap { $0.isNodeLoaded && $0.view.window != nil ? $0.view.convert($0.view.bounds, to: window) : nil }
        self.touchedPeerIds.insert(peer.id)
        var overlaid = false
        // business_intro stage 2 (style "lines"): the old card's lines go first on the live old chat; the next chat is
        // pushed once the card is empty (OfflineDemoChatDissolve.pushAt)
        let dissolve: OfflineDemoChatDissolve? = (style == "lines" && previous != nil && previousFrame != nil) ? OfflineDemoChatDissolve.begin(oldChat: previous, fade: fade, log: { [weak self] line in
            self?.log(line)
        }) : nil
        if let previous, let previousFrame {
            // one fade step already on the first frame: a full-opacity first frame would repeat the frame before it
            let step = 1.0 / max(1.0, fade * 60.0)
            NavigationContainer.demoLeavingController = { [weak self] controller in
                guard controller === previous else {
                    return
                }
                NavigationContainer.demoLeavingController = nil
                let view = controller.view!
                window.addSubview(view)
                view.frame = previousFrame
                if let dissolve {
                    view.alpha = 1.0
                    dissolve.handOver(oldView: view, newChat: { [weak self] in
                        return self?.targets.currentChat
                    })
                    return
                }
                view.alpha = CGFloat(1.0 - step)
                UIView.animate(withDuration: fade * (1.0 - step), delay: 0.0, options: [.curveLinear], animations: {
                    view.alpha = 0.0
                }, completion: { _ in
                    view.removeFromSuperview()
                    view.alpha = 1.0
                    let _ = previous
                })
                if let self {
                    self.log("command switchChat \(name): the previous chat fades from \(self.round3(self.now)) s")
                }
            }
            overlaid = true
        }
        if dissolve != nil {
            let context = self.context
            DispatchQueue.main.asyncAfter(deadline: .now() + fade * OfflineDemoChatDissolve.pushAt, execute: { [weak self, weak navigationController] in
                guard let navigationController else {
                    return
                }
                context.sharedContext.navigateToChatController(NavigateToChatControllerParams(navigationController: navigationController, context: context, chatLocation: .peer(peer), keepStack: .never, animated: false))
                if let self {
                    self.log("command switchChat \(name): the old card's lines went first; opened \(self.round3((self.now - start) * 1000.0)) ms after the command")
                }
            })
            return
        }
        self.context.sharedContext.navigateToChatController(NavigateToChatControllerParams(navigationController: navigationController, context: self.context, chatLocation: .peer(peer), keepStack: .never, animated: false))
        self.log("command switchChat \(name): opened \(self.round3((self.now - start) * 1000.0)) ms after the command, previous chat \(overlaid ? "handed over for a \(fade) s fade" : "not on screen (cut)")")
    }

    /// Several peers by name, in order; the ones not found are left out.
    func resolvePeers(named names: [String], completion: @escaping ([EnginePeer.Id]) -> Void) {
        var result: [EnginePeer.Id] = []
        func next(_ index: Int) {
            guard index < names.count else {
                completion(result)
                return
            }
            self.resolvePeer(named: names[index]) { peer in
                if let peer {
                    result.append(peer.id)
                }
                next(index + 1)
            }
        }
        next(0)
    }

    private func resolvePeer(named name: String, completion: @escaping (EnginePeer?) -> Void) {
        let query = self.normalized(name)
        let context = self.context
        if ["saved messages", "me", "self", "myself"].contains(query) {
            let _ = (context.engine.data.get(TelegramEngine.EngineData.Item.Peer.Peer(id: context.account.peerId))
            |> deliverOnMainQueue).startStandalone(next: { peer in
                completion(peer)
            })
            return
        }
        // The main list and the Archive (a chat the script archived is found by its name too).
        let _ = (combineLatest(
            context.engine.messages.chatList(group: .root, count: 500) |> take(1),
            context.engine.messages.chatList(group: .archive, count: 100) |> take(1)
        )
        |> deliverOnMainQueue).startStandalone(next: { [weak self] chatList, archive in
            guard let self else {
                return
            }
            var best: (peer: EnginePeer, score: Int)?
            for item in chatList.items + archive.items {
                guard let peer = item.renderedPeer.chatMainPeer else {
                    continue
                }
                for title in self.peerTitles(peer) {
                    let normalizedTitle = self.normalized(title)
                    let score: Int
                    if normalizedTitle == query {
                        score = 2
                    } else if normalizedTitle.hasPrefix(query) {
                        score = 1
                    } else {
                        continue
                    }
                    if score > (best?.score ?? 0) {
                        best = (peer, score)
                    }
                }
            }
            if let best {
                completion(best.peer)
                return
            }
            let _ = (context.engine.data.get(TelegramEngine.EngineData.Item.Contacts.List(includePresences: false))
            |> deliverOnMainQueue).startStandalone(next: { [weak self] contacts in
                guard let self else {
                    return
                }
                let peer = contacts.peers.first(where: { peer in
                    return self.peerTitles(peer).contains(where: { self.normalized($0) == query || self.normalized($0).hasPrefix(query) })
                })
                if let peer {
                    completion(peer)
                    return
                }
                // A seeded peer that is in neither (a business whose chat is empty and who is not a contact): the
                // Postbox's name index covers only chats and contacts, so the seeded users are read by their ids
                // (`OfflineDemoSeeder.seedUsers`: 2_000_000_000 + index × 7_919, in the profile's order).
                let seededIds: [EnginePeer.Id] = (0 ..< 64).map { index in
                    return EnginePeer.Id(namespace: Namespaces.Peer.CloudUser, id: EnginePeer.Id.Id._internalFromInt64Value(2_000_000_000 + Int64(index) * 7_919))
                }
                let _ = (context.engine.data.get(EngineDataMap(
                    seededIds.map(TelegramEngine.EngineData.Item.Peer.Peer.init)
                ))
                |> deliverOnMainQueue).startStandalone(next: { [weak self] peers in
                    guard let self else {
                        return
                    }
                    let found = seededIds.compactMap { peers[$0] ?? nil }
                    let peer = found.first(where: { peer in
                        return self.peerTitles(peer).contains(where: { self.normalized($0) == query })
                    }) ?? found.first(where: { peer in
                        return self.peerTitles(peer).contains(where: { self.normalized($0).hasPrefix(query) })
                    })
                    completion(peer)
                })
            })
        })
    }

    private func selectTab(_ controller: ViewController?) -> Bool {
        guard let tabs = self.rootController?.rootTabController, let controller, let index = tabs.controllers.firstIndex(where: { $0 === controller }) else {
            return false
        }
        if tabs.selectedIndex != index {
            tabs.selectedIndex = index
        }
        return true
    }

    /// Navigates to a screen (the start state, or an `open` beat). `settle` seconds pass after the screen is up.
    func navigate(screen: String, peer: String?, folder: String?, path: [String]?, scroll: OfflineDemoScript.Scroll?, animated: Bool, settle: Double, completion: @escaping (Bool) -> Void) {
        guard let navigationController = self.navigationController else {
            completion(false)
            return
        }
        let settled: (Bool) -> Void = { ok in
            Queue.mainQueue().after(ok ? settle : 0.0) {
                completion(ok)
            }
        }
        switch screen {
        case "chatList", "chats":
            navigationController.popToRoot(animated: animated)
            guard self.selectTab(self.chatListController) else {
                self.log("navigate: no chats tab")
                completion(false)
                return
            }
            let applyScroll: () -> Void = { [weak self] in
                if let self, let scroll, let listNode = self.chatListController?.demoChatListNode {
                    switch scroll {
                    case let .points(offset):
                        let _ = listNode.scrollToOffsetFromTop(CGFloat(offset), animated: false)
                    case let .named(name):
                        if name == "top" {
                            let _ = listNode.scrollToOffsetFromTop(0.0, animated: false)
                        } else {
                            self.log("navigate: unknown chat list scroll \"\(name)\"")
                        }
                    }
                }
            }
            if let folder {
                self.selectFolder(named: folder) { ok in
                    applyScroll()
                    settled(ok)
                }
            } else {
                applyScroll()
                settled(true)
            }
        case "chat":
            guard let peerName = peer else {
                self.log("navigate: a chat needs a peer")
                completion(false)
                return
            }
            self.resolvePeer(named: peerName) { [weak self] peer in
                guard let self, let navigationController = self.navigationController else {
                    completion(false)
                    return
                }
                guard let peer else {
                    self.log("navigate: no peer named \"\(peerName)\"")
                    completion(false)
                    return
                }
                self.touchedPeerIds.insert(peer.id)
                self.context.sharedContext.navigateToChatController(NavigateToChatControllerParams(navigationController: navigationController, context: self.context, chatLocation: .peer(peer), animated: animated))
                self.waitForChat(peerId: peer.id, attempt: 0) { [weak self] ok in
                    if ok, let self, case let .named(name)? = scroll, name.hasPrefix("message:") {
                        // faster_download: "message:<n>:<y>" — message n from the newest with its bubble's top at y pt
                        let parts = name.split(separator: ":")
                        if parts.count == 3, let n = Int(parts[1]), let y = Double(parts[2]) {
                            Queue.mainQueue().after(0.3) {
                                self.demoScrollJumped = false
                                self.demoScrollMessage(n, toTop: CGFloat(y)) { done in
                                    self.demoRecordStartTops()
                                    self.log("navigate: start scroll \(name) \(done ? "done" : "NOT reached"), top \(self.demoHistoryMessage(n)?.node.flatMap { self.demoBubbleTop($0) }.map { "\(self.round1($0))" } ?? "?")")
                                    settled(true)
                                }
                            }
                            return
                        }
                    }
                    settled(ok)
                }
            }
        case "profile", "myProfile", "peerInfo":
            let peerName = peer ?? "me"
            self.resolvePeer(named: screen == "myProfile" ? "me" : peerName) { [weak self] peer in
                guard let self, let navigationController = self.navigationController else {
                    completion(false)
                    return
                }
                guard let peer else {
                    self.log("navigate: no peer named \"\(peerName)\"")
                    completion(false)
                    return
                }
                Task { @MainActor [self] in
                    let expandProfile = self.script.feature == "last_seen"
                    guard let controller = await self.context.sharedContext.makePeerInfoController(context: self.context, updatedPresentationData: nil, peer: peer, mode: screen == "myProfile" ? .myProfile : .generic, avatarInitiallyExpanded: expandProfile, fromChat: false, requestsContext: nil) else {
                        self.log("navigate: no profile for \"\(peerName)\"")
                        completion(false)
                        return
                    }
                    navigationController.pushViewController(controller, animated: animated, completion: {})
                    self.waitForTop(controller, attempt: 0) { [weak self] ok in
                        guard let self else {
                            return
                        }
                        if ok, let scroll {
                            if let profile = controller as? ProfileScreen {
                                self.positionDemoProfile(profile, scroll: scroll, attempts: 20)
                            } else if let profile = controller as? PeerInfoScreenImpl {
                                self.applyProfileScroll(profile, scroll)
                            }
                        }
                        settled(ok)
                    }
                }
            }
        case "settings":
            // Return to the same header the take began with. Restore the
            // covered settings list before the navigation stack reveals it.
            if self.script.feature == "last_seen", animated, let scroll,
               let profile = self.rootController?.accountSettingsController as? PeerInfoScreenImpl {
                self.applyProfileScroll(profile, scroll)
            }
            navigationController.popToRoot(animated: animated)
            guard self.selectTab(self.rootController?.accountSettingsController as? ViewController) else {
                self.log("navigate: no settings tab")
                completion(false)
                return
            }
            Queue.mainQueue().after(animated ? 0.6 : 0.3) { [weak self] in
                guard let self else {
                    return
                }
                if let scroll, let profile = self.rootController?.accountSettingsController as? PeerInfoScreenImpl {
                    self.applyProfileScroll(profile, scroll)
                }
                self.followPath(path ?? [], index: 0) { ok in
                    settled(ok)
                }
            }
        case "businessLinks":
            // business_links: Settings, then the Links to Chat screen pushed without animation (Settings › Telegram
            // Business opens the Premium business page, which waits for Premium data that never comes offline)
            navigationController.popToRoot(animated: false)
            guard self.selectTab(self.rootController?.accountSettingsController as? ViewController) else {
                self.log("navigate: no settings tab")
                completion(false)
                return
            }
            let context = self.context
            let _ = (context.sharedContext.makeBusinessLinksSetupScreenInitialData(context: context)
            |> take(1)
            |> deliverOnMainQueue).startStandalone(next: { [weak self, weak navigationController] data in
                guard let self, let navigationController else {
                    return
                }
                let controller = context.sharedContext.makeBusinessLinksSetupScreen(context: context, initialData: data)
                navigationController.pushViewController(controller, animated: false)
                Queue.mainQueue().after(0.6) {
                    settled(true)
                }
                self.log("navigate: Links to Chat pushed")
            })
        case "chatbots":
            // business_bots: Settings, then the Chatbots screen pushed without animation (its robot rests on frame 0
            // while TelegramOfflineDemo.holdHeaderAnimation, the script's parkHeaderLottie)
            navigationController.popToRoot(animated: false)
            guard self.selectTab(self.rootController?.accountSettingsController as? ViewController) else {
                self.log("navigate: no settings tab")
                completion(false)
                return
            }
            let context = self.context
            let _ = (context.sharedContext.makeChatbotSetupScreenInitialData(context: context)
            |> take(1)
            |> deliverOnMainQueue).startStandalone(next: { [weak self, weak navigationController] data in
                guard let self, let navigationController else {
                    return
                }
                let controller = context.sharedContext.makeChatbotSetupScreen(context: context, initialData: data)
                navigationController.pushViewController(controller, animated: false)
                Queue.mainQueue().after(0.6) {
                    settled(true)
                }
                self.log("navigate: Chatbots pushed")
            })
        case "messagePrivacy", "freshMessagePrivacy":
            // message_privacy: Settings, then Privacy ▸ Messages pushed without animation, on Everybody, with the profile's
            // "Remove Fee" exceptions (the Privacy and Security list waits for privacy settings that never come offline)
            if screen == "messagePrivacy" { navigationController.popToRoot(animated: false) }
            guard self.selectTab(self.rootController?.accountSettingsController as? ViewController) else {
                self.log("navigate: no settings tab")
                completion(false)
                return
            }
            let names = TelegramOfflineDemo.removeFeeExceptions
            var exceptionPeers: [EnginePeer.Id: SelectivePrivacyPeer] = [:]
            func push() {
                guard let navigationController = self.navigationController else {
                    completion(false)
                    return
                }
                let controller = incomingMessagePrivacyScreen(context: self.context, value: .everybody, exceptions: .enableContacts(enableFor: exceptionPeers, disableFor: [:], enableForPremium: false, enableForBots: false), update: { _ in })
                if screen == "freshMessagePrivacy", let root = navigationController.viewControllers.first {
                    navigationController.setViewControllers([root, controller], animated: animated)
                } else {
                    navigationController.pushViewController(controller, animated: false)
                }
                Queue.mainQueue().after(0.6) {
                    settled(true)
                }
                self.log("navigate: Privacy ▸ Messages pushed, \(exceptionPeers.count) of \(names.count) exceptions")
            }
            func next(_ index: Int) {
                guard index < names.count else {
                    push()
                    return
                }
                self.resolvePeer(named: names[index]) { peer in
                    if let peer {
                        exceptionPeers[peer.id] = SelectivePrivacyPeer(peer: peer._asPeer(), participantCount: nil)
                    }
                    next(index + 1)
                }
            }
            next(0)
        default:
            self.log("navigate: unknown screen \"\(screen)\" (chatList, chat, profile, myProfile, settings, businessLinks, chatbots, messagePrivacy)")
            completion(false)
        }
    }

    // The title, avatar and action row share the badge's superview in Profile v2.
    // Animate the two live controls, then wait for the real presence update
    // to remove the badge before exposing the new localized status.
    private func revealProfileTime(status: UIView, badge: UIView, updatePresence: @escaping () -> Void) {
        let start = self.now
        let exit = 0.18
        let deadline = start + 0.75
        for view in [status, badge] {
            ComponentTransition.animateTransientBlur(layer: view.layer, fromRadius: 0, toRadius: 3.5, duration: exit)
            view.layer.animateAlpha(from: 1.0, to: 0.0, duration: exit, removeOnCompletion: false)
        }
        status.layer.animatePosition(from: .zero, to: CGPoint(x: 0, y: -4), duration: exit, additive: true)
        var requested = false
        var finished = false
        self.animations.append((end: deadline, update: { [weak self] now in
            guard let self, !finished, now >= start + exit else { return }
            if !requested {
                status.isHidden = true
                requested = true
                updatePresence()
            }
            guard badge.superview == nil || now >= deadline else { return }
            finished = true
            status.layer.removeAnimation(forKey: "opacity")
            status.isHidden = false
            guard badge.superview == nil else {
                badge.layer.removeAnimation(forKey: "opacity")
                self.fail("revealLastSeen: presence did not change")
                return
            }
            let ease = CAMediaTimingFunction(controlPoints: 0.19, 0.84, 0.23, 1.0)
            status.layer.animatePosition(from: CGPoint(x: 0, y: 6), to: .zero, duration: 0.42, mediaTimingFunction: ease, additive: true)
            status.layer.animateAlpha(from: 0, to: 1, duration: 0.27)
            ComponentTransition.animateTransientBlur(layer: status.layer, fromRadius: 4.5, toRadius: 0, duration: 0.39)
            self.log("revealLastSeen: native status changed at \(self.round3(now))")
        }))
    }

    private func positionDemoProfile(_ profile: ProfileScreen, scroll: OfflineDemoScript.Scroll, attempts: Int) {
        let positioned: Bool
        switch scroll {
        case let .points(offset):
            positioned = profile.offlineDemoPosition(infoCard: false, offset: CGFloat(offset))
        case let .named(preset):
            positioned = profile.offlineDemoPosition(infoCard: preset == "infoBlockUnderNavBar" || preset == "infoUnderNavBar")
        }
        if !positioned && attempts > 0 {
            Queue.mainQueue().after(0.025) { [weak self, weak profile] in
                guard let self, let profile else { return }
                self.positionDemoProfile(profile, scroll: scroll, attempts: attempts - 1)
            }
        } else if !positioned {
            self.log("Profile v2 info card not laid out")
        }
    }

    private func applyProfileScroll(_ profile: PeerInfoScreenImpl, _ scroll: OfflineDemoScript.Scroll) {
        switch scroll {
        case let .points(offset):
            if let scrollView = profile.demoScrollView {
                scrollView.setContentOffset(CGPoint(x: 0.0, y: CGFloat(offset)), animated: false)
            }
        case let .named(name):
            if !profile.demoScroll(preset: name) {
                self.log("navigate: unknown profile scroll \"\(name)\"")
            }
        }
    }

    /// Taps (unrecorded) the rows of `path` one after another: the way to a settings sub-page.
    private func followPath(_ path: [String], index: Int, completion: @escaping (Bool) -> Void) {
        guard index < path.count else {
            completion(true)
            return
        }
        let title = path[index]
        let name = title.contains(".") && title.contains(":") ? title : "settings.row:\(title)"
        do {
            let target = try self.targets.resolve(name)
            guard let window = target.window else {
                self.log("navigate: \(name) is in no window")
                completion(false)
                return
            }
            let touch = OfflineDemoSyntheticTouch(at: target.center, in: window)
            touch.begin()
            Queue.mainQueue().after(0.08) {
                touch.end()
            }
            self.log("navigate: tapped \(name) at \(target.center) (\(target.kind))")
            Queue.mainQueue().after(0.9) { [weak self] in
                self?.followPath(path, index: index + 1, completion: completion)
            }
        } catch {
            self.log("navigate: \(error)")
            completion(false)
        }
    }

    private func selectFolder(named name: String, completion: @escaping (Bool) -> Void) {
        guard let chatList = self.chatListController else {
            completion(false)
            return
        }
        let query = self.normalized(name)
        let _ = (self.context.engine.peers.currentChatListFilters()
        |> take(1)
        |> deliverOnMainQueue).startStandalone(next: { [weak self] filters in
            guard let self else {
                return
            }
            var found = false
            var folderId: Int32?
            if ["all", "all chats"].contains(query) {
                found = true
            } else {
                for filter in filters {
                    if case let .filter(filterId, title, _, _) = filter, self.normalized(title.text) == query || self.normalized(title.text).hasPrefix(query) {
                        folderId = filterId
                        found = true
                        break
                    }
                }
            }
            guard found else {
                let names: [String] = filters.compactMap { filter -> String? in
                    if case let .filter(_, title, _, _) = filter {
                        return title.text
                    }
                    return nil
                }
                self.log("navigate: no folder named \"\(name)\" (folders: \(names.joined(separator: ", ")))")
                completion(false)
                return
            }
            chatList.demoSelectFolder(id: folderId)
            Queue.mainQueue().after(0.5) {
                completion(true)
            }
        })
    }

    private func waitForChat(peerId: EnginePeer.Id, attempt: Int, completion: @escaping (Bool) -> Void) {
        var loaded = false
        if let chat = self.targets.currentChat, chat.chatLocation.peerId == peerId, chat.isNodeLoaded, chat.view.window != nil {
            if !self.targets.visibleMessages().isEmpty {
                loaded = true
            } else if case .empty? = chat.chatDisplayNode.historyNode.loadState, chat.chatDisplayNode.emptyNode != nil {
                // An empty chat (the greeting card) has no message node to wait for.
                loaded = true
            }
        }
        if loaded {
            completion(true)
        } else if attempt < 150 {
            Queue.mainQueue().after(0.1) { [weak self] in
                self?.waitForChat(peerId: peerId, attempt: attempt + 1, completion: completion)
            }
        } else {
            self.log("navigate: the chat never appeared")
            completion(false)
        }
    }

    private func waitForTop(_ controller: ViewController, attempt: Int, completion: @escaping (Bool) -> Void) {
        if self.targets.topController === controller, controller.isNodeLoaded, controller.view.window != nil {
            completion(true)
        } else if attempt < 100 {
            Queue.mainQueue().after(0.1) { [weak self] in
                self?.waitForTop(controller, attempt: attempt + 1, completion: completion)
            }
        } else {
            self.log("navigate: \(type(of: controller)) never came up")
            completion(false)
        }
    }

    // MARK: - Passes

    private func timelineTargetSettled(_ name: String) -> Bool {
        if self.storyTurn != nil { return false }
        if name.hasPrefix("@effect:") {
            return self.messagePass.playing.contains(String(name.dropFirst("@effect:".count)))
        }
        if name.hasPrefix("@dust:") {
            return self.messagePass.dissolved.contains(String(name.dropFirst("@dust:".count)))
        }
        if name == "@idle" { return self.stage.settled }
        if name == "@chat" { return self.stage.settled && self.targets.currentChat != nil }
        if name == "@articleClosed" {
            if let editor = RichTextAttachmentScreen.demoCurrent, editor.isNodeLoaded, editor.view.window != nil { return false }
            guard let chat = self.targets.currentChat, self.targets.topController === chat else { return false }
            return chat.presentationInterfaceState.interfaceState.effectiveInputState.inputText.length == 0
        }
        if name == "@articleEnd" {
            guard OfflineDemoRichFormattingReveal.atDocumentEnd else { return false }
            return self.timelineTargetSettled("editor.send")
        }
        guard let target = try? self.targets.resolve(name), let window = target.window,
              window.bounds.contains(target.center),
              let layer = target.view.layer.presentation(), let root = window.layer.presentation() else {
            return false
        }
        let local = target.view.layer.convert(target.center, from: window.layer)
        let visible = layer.convert(local, to: root)
        return layer.opacity > 0.95 && hypot(visible.x - target.center.x, visible.y - target.center.y) < 0.75
    }

    private func scheduleReadyBeats(at now: Double) {
        guard let timeline = self.timeline else { return }
        do {
            let ready = try timeline.release(now: now, isSettled: self.timelineTargetSettled)
            guard !ready.isEmpty else { return }
            for item in ready {
                let beat = self.script.beats[item.index]
                self.pendingBeats.append((item.time, item.index, beat))
                if let cue = beat.cue, cue.settled != nil {
                    self.log("settled " + self.jsonLine(["id": cue.id, "at": self.round3(now)]))
                }
            }
            self.pendingBeats.sort { a, b in a.time == b.time ? a.index < b.index : a.time < b.time }
        } catch {
            self.fail("timeline: \(error)")
        }
    }

    private func runPass(warmUp: Bool, completion: @escaping () -> Void) {
        self.stage = OfflineDemoStage()
        self.restoreScreen = nil
        self.isWarmUp = warmUp
        self.isAborted = false
        self.didFinishPass = false
        self.taps = []
        self.fingers = []
        self.animations = []
        self.resolvedPoints = [:]
        self.passCompletion = completion
        let active = self.script.beats.enumerated().filter { warmUp ? ($0.element.warmup ?? true) : !($0.element.warmupOnly ?? false) }
        WallpaperGalleryToolbarNode.demoScrubFromEdge = self.script.feature == "wallpapers" && active.contains {
            $0.element.action == "drag" && $0.element.params?["keepDown"]?.boolValue == true
        }
        self.timeline = nil
        self.messagePass = MessagePass()
        self.tapBeat = nil
        self.stickerMotion = nil
        self.pendingBeats = []
        let entries = active.compactMap { index, beat in
            beat.cue.map { OfflineDemoTimeline.Entry(index: index, cue: $0, duration: beat.timelineDuration) }
        }
        guard active.allSatisfy({ ($0.element.cue == nil) != ($0.element.t == nil) }),
              entries.isEmpty || entries.count == active.count else {
            self.fail("expected either a list of timed beats or a list of timeline cues")
            return
        }
        if entries.isEmpty {
            self.pendingBeats = active.map { (time: $0.element.t ?? 0, index: $0.offset, beat: $0.element) }.sorted(by: { $0.time < $1.time })
        } else {
            do {
                self.timeline = try OfflineDemoTimeline(entries: entries, deadline: self.script.duration + self.script.tail)
                self.installMessageReceipts()
                self.log("timeline: \(entries.count) cues")
            } catch {
                self.fail("timeline: \(error)")
                return
            }
        }
        self.hintFadedBeats.removeAll()
        self.syncFrameState = 0
        if !warmUp {
            self.installSyncBar()
        } else {
            self.removeSyncBar()
        }
        self.passEnd = max(self.script.duration + self.script.tail, (self.pendingBeats.last?.time ?? 0.0) + 0.5)
        if warmUp {
            self.log("warm-up: the \(self.script.beats.count) beats play once unrecorded")
            self.startClock(lead: self.timeline == nil ? 0.5 : self.script.lead)
        } else {
            self.logGeometry("start")
            self.log("positioned " + self.jsonLine(["wall": Date().timeIntervalSince1970, "lead": self.script.lead, "duration": self.script.duration, "tail": self.script.tail, "uptime": ProcessInfo.processInfo.systemUptime, "missingSelectors": OfflineDemoSyntheticTouch.missingSelectors]))
            self.waitForGo { [weak self] source in
                guard let self else {
                    return
                }
                self.log("go " + self.jsonLine(["wall": Date().timeIntervalSince1970, "source": source, "lead": self.script.lead]))
                self.startClock(lead: self.script.lead)
            }
        }
    }

    private var goCompletion: ((String) -> Void)?

    private func waitForGo(completion: @escaping (String) -> Void) {
        self.goCompletion = completion
        self.goObserver = NotificationCenter.default.addObserver(forName: offlineDemoScriptGoNotification, object: nil, queue: .main) { [weak self] _ in
            self?.handleGo(source: "notification")
        }
        let timeout = DispatchWorkItem { [weak self] in
            self?.handleGo(source: "timeout")
        }
        self.goTimeout = timeout
        DispatchQueue.main.asyncAfter(deadline: .now() + 10.0, execute: timeout)
    }

    private func handleGo(source: String) {
        guard let completion = self.goCompletion else {
            return
        }
        self.goCompletion = nil
        if let observer = self.goObserver {
            NotificationCenter.default.removeObserver(observer)
            self.goObserver = nil
        }
        self.goTimeout?.cancel()
        self.goTimeout = nil
        completion(source)
    }

    private func startClock(lead: Double) {
        // The origin is re-aligned on the display link's first callback (`tick`), so that a beat at `t` (a multiple
        // of 1/60) fires on the tick exactly t × 60 frames later, instead of 0–16 ms after it (the phase between
        // `go` and the next vsync is random; it showed as a +10 ms offset on every beat of a take).
        self.passStart = CACurrentMediaTime() + lead
        self.tickClipTime = -lead
        self.pendingLead = lead
        let displayLink = CADisplayLink(target: self, selector: #selector(self.tick))
        if #available(iOS 15.0, *) {
            displayLink.preferredFrameRateRange = CAFrameRateRange(minimum: 60.0, maximum: 60.0, preferred: 60.0)
        }
        displayLink.add(to: .main, forMode: .common)
        self.displayLink = displayLink
    }

    /// Clip seconds now.
    var now: Double {
        return self.timeline == nil ? CACurrentMediaTime() - self.passStart : self.tickClipTime
    }

    @objc private func tick() {
        if let displayLink = self.displayLink {
            self.tickLateness = max(0.0, CACurrentMediaTime() - displayLink.timestamp)
            // a main-thread stall shows as a long gap between ticks: logged in clip seconds (a dropped frame's cause)
            if self.lastTickTimestamp > 0.0, displayLink.timestamp - self.lastTickTimestamp > 0.025, self.pendingLead == nil {
                self.log("stall: \(self.round3((displayLink.timestamp - self.lastTickTimestamp) * 1000.0)) ms before \(self.round3(displayLink.timestamp - self.passStart))\(self.isWarmUp ? " (warm-up)" : "")")
            }
            self.lastTickTimestamp = displayLink.timestamp
        }
        if let lead = self.pendingLead {
            self.pendingLead = nil
            let origin = self.timeline == nil ? CACurrentMediaTime() : (self.displayLink?.timestamp ?? CACurrentMediaTime())
            self.passStart = origin + lead
        }
        self.tickClipTime = (self.displayLink?.timestamp).map { $0 - self.passStart } ?? self.now
        let now = self.now
        if !self.isWarmUp, let bar = self.syncBarView {
            if self.timeline != nil && self.syncFrameState == 0 && now >= -0.6 && now < -0.004 {
                // simctl can coalesce the first updates after a static settings
                // screen. Wake the encoder before the two sync colors. Only the
                // off-crop strip changes, and neutral gray cannot trigger sync.
                bar.backgroundColor = Int((now * 60.0).rounded()).isMultiple(of: 2) ? .darkGray : .black
            } else if self.syncFrameState == 0 && now >= -0.004 {
                bar.backgroundColor = UIColor(red: 1.0, green: 0.0, blue: 1.0, alpha: 1.0)
                self.syncFrameState = 1
            } else if self.syncFrameState == 1 {
                bar.backgroundColor = UIColor(red: 0.0, green: 1.0, blue: 1.0, alpha: 1.0)
                self.syncFrameState = 2
            } else if self.syncFrameState == 2 {
                bar.backgroundColor = UIColor.black
                self.syncFrameState = 3
            }
        }
        // A beat at an exact frame time fires on that frame's tick (the clock is tick-aligned; the epsilon covers the
        // callback's sub-millisecond jitter).
        self.scheduleReadyBeats(at: now)
        while !self.isAborted, let first = self.pendingBeats.first, first.time <= now + 0.002 {
            self.pendingBeats.removeFirst()
            if let cue = first.beat.cue, now > (cue.latest ?? self.passEnd) + 0.020 {
                self.fail("timeline: missed deadline for \(cue.id)")
                break
            }
            self.perform(first.beat, index: first.index, scheduled: first.time)
            if let cue = first.beat.cue, !self.isAborted {
                self.timeline?.didStart(.init(index: first.index, cue: cue, duration: first.beat.timelineDuration), at: now)
                self.scheduleReadyBeats(at: now)
            }
        }
        // The next beat's targets are resolved a frame early (their live centre barely moves in a frame).
        if !self.isAborted, let next = self.pendingBeats.first, next.time - now <= 1.0 / 60.0 + 0.004 {
            self.preresolve(next.beat, index: next.index)
        }
        // Fade the hint on the same beat as the first character instead of hiding it in
        // one frame. The fade is armed one tick before a `type` beat of the chat composer (while the placeholder is
        // still shown) and starts `hintFadeLag` frames after the beat (default 0): a rolled-in glyph takes ~5 frames
        // to become visible, so the placeholder is gone as the first glyph shows (a fade that ended at the beat left
        // the field empty for 6-7 frames). `hintFade: false` in the beat's params opts out.
        if !self.isAborted {
            for pending in self.pendingBeats.prefix(4) where pending.beat.action == "type" && self.isComposerTypeTarget(pending.beat.target) && pending.time - now <= 1.0 / 60.0 + 0.004 && !self.hintFadedBeats.contains(pending.index) {
                self.hintFadedBeats.insert(pending.index)
                guard !(pending.beat.text ?? "").isEmpty, pending.beat.params?["append"]?.boolValue != true else { continue }
                let lag = pending.beat.params?["hintFadeLag"]?.doubleValue ?? 0.0
                let delay = max(0.0, pending.time - now) + lag / 60.0
                if (pending.beat.params?["hintFade"]?.boolValue ?? true), let panel = self.targets.currentChat?.chatDisplayNode.textInputPanelNode, panel.offlineDemoFadePlaceholder(duration: 0.08, delay: delay) {
                    self.log("placeholder fade armed at \(String(format: "%.3f", now)) for beat \(pending.index), starts in \(String(format: "%.3f", delay)) s")
                }
            }
        }
        for finger in self.fingers {
            finger.advance(to: now)
        }
        self.fingers.removeAll(where: { $0.isDone })
        for animation in self.animations {
            animation.update(now)
        }
        self.animations.removeAll(where: { now >= $0.end })
        if let overlay = self.freezeOverlay, TelegramOfflineDemo.lastDustTiming != nil || now - self.freezeStart > 0.8 {
            overlay.removeFromSuperview()
            self.freezeOverlay = nil
            self.log("freezeHistory: lifted at \(self.round3(now))\(TelegramOfflineDemo.lastDustTiming == nil ? " (timeout, no dust)" : "")")
        }
        if self.stickerDriverActive && (self.greetingDriverNode == nil || self.greetingDriverNode?.view.window == nil) {
            self.reacquireDrivenSticker(now: now)
        }
        if let node = self.greetingDriverNode {
            let due = Int(((self.tickClipTime - self.greetingDriverStart) * 60.0).rounded())
            while self.greetingDriverStepped < due {
                node.demoStepFrame()
                self.greetingDriverStepped += 1
            }
        }
        if let clock = self.allStickersClock {
            self.stepAllStickers(clock)
        }
        for driver in self.messageStickerDrivers.values {
            if driver.node == nil || driver.node?.view.window == nil {
                self.pickUpMessageSticker(driver)
            }
            if driver.renderServer, driver.renderAnimation != nil {
                // voice_to_text stage 2: the render server plays it; only (re-)attached here (a no-op while attached)
                if let node = driver.node {
                    self.attachRenderServerSticker(driver, node: node)
                }
                continue
            }
            if let node = driver.node, node.currentFrameCount > 0 {
                // the frame due on this tick by the driver's clock; the node is brought to it (a step or two forward,
                // else a seek): the chat's item node calls play() on visibility changes, and each such call shows the
                // next frame by itself (ai_compose: the frog 3 frames ahead, the 😋 off phase at the loop)
                let count = node.currentFrameCount
                let target = ((driver.frame + Int(((self.tickClipTime - driver.armedAt) * 60.0 * driver.rate).rounded())) % count + count) % count
                let ahead = ((target - node.currentFrameIndex) % count + count) % count
                if ahead >= 1 && ahead <= 3 {
                    for _ in 0 ..< ahead {
                        node.demoStepFrame()
                    }
                } else if ahead != 0 {
                    node.play(firstFrame: false, fromIndex: target)
                    driver.corrections += 1
                }
            }
        }
        if !self.isAborted && now >= self.passEnd && self.timeline?.hasWaitingCues == true {
            self.fail("timeline: missing native callback at the end of the pass")
        }
        if now >= self.passEnd && self.pendingBeats.isEmpty && self.heldDrag != nil {
            self.fail("timeline: drag still down at the end of the pass")
        }
        if self.isAborted || (now >= self.passEnd && self.pendingBeats.isEmpty && self.fingers.isEmpty && self.animations.isEmpty) {
            self.finishPass()
        }
    }

    private func preresolve(_ beat: OfflineDemoScript.Beat, index: Int) {
        var points: [(String, OfflineDemoScript.Point)] = []
        switch beat.action {
        case "tap", "longPress", "press", "hold":
            if let point = beat.point {
                points.append(("\(index)", point))
            }
        case "drag", "swipe":
            if let from = beat.from ?? beat.point {
                points.append(("\(index)", from))
            }
            if let to = beat.to {
                points.append(("\(index).to", to))
            }
        case "back":
            points.append(("\(index)", .target("nav.back")))
        default:
            break
        }
        for (key, point) in points where self.resolvedPoints[key] == nil {
            if let resolved = try? self.resolvePoint(point) {
                self.resolvedPoints[key] = resolved
            }
        }
    }

    private func point(_ point: OfflineDemoScript.Point, key: String) throws -> (center: CGPoint, window: UIWindow, kind: String) {
        if let resolved = self.resolvedPoints.removeValue(forKey: key) {
            return resolved
        }
        return try self.resolvePoint(point)
    }

    private func finishPass() {
        guard !self.didFinishPass else {
            return
        }
        if self.timeline != nil {
            TelegramOfflineDemo.captureEnqueue = nil
            self.stage.finish { self.log("stage " + self.jsonLine($0)) }
            if let preview = self.blockedScreenshot {
                self.blockedScreenshot = nil
                preview.remove()
                self.log("error: blocked screenshot unfinished")
            }
            if let turn = self.storyTurn {
                turn.remove()
                self.storyTurn = nil
                self.log("error: story transition unfinished")
            }
            self.restoreScreen = nil
            TelegramOfflineDemo.captureGeneratedMessages = nil
            if !self.isAborted && (self.timeline?.hasWaitingCues == true || !self.messagePass.inFlight.isEmpty || !self.messagePass.pending.isEmpty || self.messagePass.caption != nil) {
                self.log("error: incomplete timeline or native message callback")
                self.isAborted = true
            }
        }
        self.didFinishPass = true
        self.greetingDriverNode = nil
        self.stickerDriverActive = false
        for driver in self.messageStickerDrivers.values where driver.corrections > 0 {
            self.log("playSticker: the \(driver.emoji ? "emoji" : "sticker") driver re-seeked its node \(driver.corrections) times")
        }
        for driver in self.messageStickerDrivers.values {
            driver.renderLayer?.removeAnimation(forKey: "demoRenderServerSticker")
        }
        self.messageStickerDrivers.removeAll()
        self.freezeOverlay?.removeFromSuperview()
        self.freezeOverlay = nil
        self.removeSyncBar()
        self.displayLink?.invalidate()
        self.displayLink = nil
        if self.isWarmUp {
            self.log("warm-up done" + (self.isAborted ? " (aborted)" : ""))
        } else {
            self.logGeometry("end")
            self.writeTaps()
            self.log("done " + self.jsonLine(["at": self.round3(self.now), "aborted": self.isAborted]))
        }
        let completion = self.passCompletion
        self.passCompletion = nil
        if !self.isAborted {
            completion?()
        }
    }

    private func writeTaps() {
        let width = self.targets.mainUIWindow?.bounds.width ?? 402.0
        let document: [String: Any] = ["screen_width_pt": Double(width), "taps": self.taps]
        guard let data = try? JSONSerialization.data(withJSONObject: document, options: [.prettyPrinted, .sortedKeys]) else {
            return
        }
        let path = self.outputDirectory + "/taps.json"
        let _ = try? data.write(to: URL(fileURLWithPath: path))
        self.log("taps.json: \(self.taps.count) finger beats")
    }

    // MARK: - Beats

    // A native controller may start its transition asynchronously after
    // touch-up. Commands like confirmSentMessages must not reset that tap.
    // Bind once at presentation. The current tap can change while the sheet
    // animates, and a late warm-up callback must never release a capture cue.
    func attachmentOpening() -> (preloadFiles: Bool, durationScale: Double, dismissalScale: Double?, returnMotion: (duration: Double, curve: ContainedViewLayoutTransitionCurve)?, report: (String) -> Void)? {
        guard let cue = self.tapBeat?.cue, cue.native?.contains("glassIn") == true,
              let timeline = self.timeline else { return nil }
        let dismissalScale = self.tapBeat?.params?["glassDismissalScale"]?.doubleValue
        // A sheet that sends a list item can use its insertion clock. Keep
        // the attachment module independent of the offline script types.
        var returnMotion: (duration: Double, curve: ContainedViewLayoutTransitionCurve)?
        if let dismissalScale, let track = self.script.historySend, let p = track.bezier?.map({ Float($0) }) {
            returnMotion = (track.duration * dismissalScale, .custom(p[0], p[1], p[2], p[3]))
        }
        return (cue.preloadTab == "file", self.script.nativeDurationScale, dismissalScale, returnMotion, { [weak self, weak timeline] event in
            guard let self, let timeline, self.timeline === timeline,
                  !self.didFinishPass, !self.isAborted else { return }
            // A completion can arrive between display ticks or after a stall.
            let at = max(self.now, CACurrentMediaTime() - self.passStart)
            let closing = event == "closing" || event == "closed"
            let scale = closing ? (dismissalScale ?? 1.0) : self.script.nativeDurationScale
            self.log("sheet " + self.jsonLine(["cue": cue.id, "event": event, "at": self.round3(at), "durationScale": scale]))
            if event == "opened" {
                timeline.didComplete(cue.id, at: at)
            }
        })
    }

    func attachmentMotion(entering: Bool) -> (duration: Double, progress: [Double])? {
        guard let track = self.tapBeat?.motion?.sheet else { return nil }
        self.logMotion(entering ? "sheetIn" : "sheetOut", duration: track.duration)
        return (track.duration, track.values)
    }

    func tabMotion() -> (duration: Double, offsets: [Double])? {
        guard let bounce = self.tapBeat?.motion?.bounce else { return nil }
        self.logMotion("bounce", duration: bounce.duration)
        return (bounce.duration, bounce.offsets)
    }

    func fileMotion() -> OfflineDemoMotion.Flight? {
        guard let flight = self.tapBeat?.motion?.flight else { return nil }
        self.logMotion("flight", duration: flight.duration)
        if let reveal = flight.reveal { self.logMotion("reveal", duration: reveal.duration) }
        return flight
    }

    private func logMotion(_ part: String, duration: Double) {
        self.log("motion " + self.jsonLine(["id": self.tapBeat?.cue?.id ?? "", "part": part, "duration": duration, "at": self.round3(self.now)]))
    }

    private func perform(_ beat: OfflineDemoScript.Beat, index: Int, scheduled: Double) {
        let actual = self.now
        if let cue = beat.cue {
            if cue.tracksEffect == true {
                guard self.messagePass.awaitingEffect == nil else {
                    self.fail("A message effect has not started before \(cue.id)")
                    return
                }
                self.messagePass.awaitingEffect = cue.id
            }
            self.stage.start(cue, scale: self.script.nativeDurationScale,
                             dismissal: beat.name == "dismissOverlays" ? beat.motion?.move : nil)
            if beat.name == "folderTagsGeometry", let tabs = self.chatListController?.demoFolderTabsView {
                self.stage.accent(tabs.layer)
            }
        }
        // Once the picker covers the composer, move its attributed draft to the
        // attachment. Let the input collapse before measuring the file flight.
        if beat.cue != nil, beat.params?["prepareCaption"]?.boolValue == true {
            guard self.script.draftAsCaption == true, self.messagePass.caption == nil,
                  let chat = self.targets.currentChat, let peer = chat.chatLocation.peerId else {
                self.fail("no chat for the attachment caption")
                return
            }
            let draft = chat.presentationInterfaceState.interfaceState.effectiveInputState.inputText
            guard draft.length > 0 else {
                self.fail("empty attachment caption")
                return
            }
            self.messagePass.caption = (peer, NSAttributedString(attributedString: draft))
            chat.clearInputText()
        }
        if let cue = beat.cue, cue.checkBottom == true {
            guard let newest = self.demoHistoryMessage(0), let node = newest.node, node.view.window != nil,
                  let panel = self.targets.currentChat?.chatDisplayNode.textInputPanelNode?.view else {
                self.fail("latest message not visible at \(cue.id)")
                return
            }
            let gap = panel.convert(panel.bounds, to: nil).minY - node.view.convert(node.contentFrame(), to: nil).maxY
            self.log("bottom " + self.jsonLine(["cue": cue.id, "gap": self.round1(gap),
                "id": "\(newest.id.peerId.toInt64()):\(newest.id.namespace):\(newest.id.id)"]))
            guard gap >= 0 else {
                self.fail("latest message covered by the composer at \(cue.id)")
                return
            }
        }
        if let cue = beat.cue, cue.sends == true {
            guard self.messagePass.armed == nil, let peer = self.targets.currentChat?.chatLocation.peerId else {
                self.fail("overlapping or unbound send for " + cue.id)
                return
            }
            self.messagePass.armed = (cue.id, peer)
            self.messagePass.inFlight.insert(cue.id)
        }
        switch beat.action {
        case "tap":
            self.tapBeat = beat
            self.finger(beat, index: index, scheduled: scheduled, kind: "tap", hold: beat.hold ?? 0.033)
        case "longPress", "press", "hold":
            self.finger(beat, index: index, scheduled: scheduled, kind: "press", hold: beat.hold ?? 0.6)
        case "drag", "swipe":
            self.drag(beat, index: index, scheduled: scheduled)
        case "scroll":
            self.scroll(beat, index: index, scheduled: scheduled)
        case "type":
            self.typeText(beat, index: index, scheduled: scheduled)
        case "open":
            self.open(beat, index: index, scheduled: scheduled)
        case "back":
            self.back(beat, index: index, scheduled: scheduled)
        case "wait", "end":
            self.logBeat(beat, index: index, scheduled: scheduled, actual: actual, fields: [:])
        case "effect":
            guard let name = beat.name else {
                self.fail("beat \(index): an effect needs a name")
                return
            }
            guard let effect = OfflineDemoScriptRunner.effects[name] else {
                self.fail("beat \(index): unknown effect \"\(name)\" (known: \(OfflineDemoScriptRunner.effects.keys.sorted().joined(separator: ", ")))")
                return
            }
            self.logBeat(beat, index: index, scheduled: scheduled, actual: actual, fields: ["name": name])
            self.effectMotion = beat.motion
            effect(self, beat.params ?? [:], beat.until)
            self.effectMotion = nil
        case "command":
            guard let name = beat.name else {
                self.fail("beat \(index): a command needs a name")
                return
            }
            guard let command = OfflineDemoScriptRunner.commands[name] else {
                self.fail("beat \(index): unknown command \"\(name)\" (known: \(OfflineDemoScriptRunner.commands.keys.sorted().joined(separator: ", ")))")
                return
            }
            self.logBeat(beat, index: index, scheduled: scheduled, actual: actual, fields: ["name": name])
            if name == "playSticker" {
                self.stickerMotion = beat.motion?.stickers
            }
            if (name == "hideMessages" || name == "showMessages"), let move = beat.motion?.move {
                self.animateBlockedScreenshot(move, entering: name == "hideMessages")
            } else if let cue = beat.cue, name == "confirmSentMessages" {
                self.confirmEnqueued(cue, read: beat.params?["read"]?.boolValue ?? false, newest: beat.params?["newest"]?.boolValue ?? false)
            } else if let cue = beat.cue, cue.tracksMessage == true, name == "remoteTodoCompletion" {
                self.remoteTodoCompletion(taskId: Int32(beat.params?["itemId"]?.doubleValue ?? 0),
                                          by: beat.params?["by"]?.stringValue ?? "", cue: cue.id)
            } else if let cue = beat.cue, cue.tracksMessage == true, name == "injectMessage" {
                self.injectMessage(markdown: beat.params?["text"]?.stringValue ?? "",
                                   timestampOffset: Int32(beat.params?["timestampOffset"]?.doubleValue ?? 1), cue: cue.id)
            } else if let cue = beat.cue, name == "deliver", cue.tracksEffect == true || cue.tracksMessage == true {
                self.deliver(index: Int(beat.params?["message"]?.doubleValue ?? -1),
                             after: beat.params?["after"]?.boolValue ?? false,
                             now: beat.params?["now"]?.boolValue ?? false,
                             unseen: beat.params?["unseen"]?.boolValue ?? false, cue: cue.id)
            } else if let cue = beat.cue, cue.replyFromHistory != nil, name == "deliverIncomingMessage", let params = beat.params, let n = params["replyToMessage"]?.doubleValue {
                self.deliverReply(cue: cue.id, params: params, message: Int(n))
            } else if let cue = beat.cue, name == "deleteSent" {
                self.demoDeleteSent(toMessage: beat.params?["toMessage"]?.doubleValue.map { Int($0) },
                                    topOffset: CGFloat(beat.params?["topOffset"]?.doubleValue ?? 0),
                                    cue: cue.id, includeIncoming: beat.params?["includeIncoming"]?.boolValue ?? false,
                                    dust: beat.params?["dust"]?.boolValue ?? false,
                                    loadedBatch: beat.params?["loadedBatch"]?.boolValue ?? false)
            } else {
                command(self, beat.params ?? [:])
            }
        default:
            self.fail("beat \(index): unknown action \"\(beat.action)\"")
        }
    }

    private func logBeat(_ beat: OfflineDemoScript.Beat, index: Int, scheduled: Double, actual: Double, fields: [String: Any]) {
        var line: [String: Any] = ["beat": index, "action": beat.action, "target": beat.targetDescription, "scheduled": self.round3(scheduled), "actual": self.round3(actual), "late": (self.tickLateness * 1000.0).rounded() / 1000.0]
        for (key, value) in fields {
            line[key] = value
        }
        if let cue = beat.cue { line["cue"] = cue.id }
        if beat.motion != nil || beat.name == "dragTab" { line["motionDuration"] = self.round3(beat.timelineDuration) }
        if let note = beat.note {
            line["note"] = note
        }
        self.log("beat " + self.jsonLine(line))
    }

    /// A point of the script on screen now: a target's live centre, or the literal point in the main window.
    private func resolvePoint(_ point: OfflineDemoScript.Point) throws -> (center: CGPoint, window: UIWindow, kind: String) {
        switch point {
        case let .target(name):
            let target = try self.targets.resolve(name)
            guard let window = target.window else {
                throw OfflineDemoTargetError(description: "\(name): the \(target.kind) is in no window")
            }
            if name.hasPrefix("chat.") || name.hasPrefix("composer."), let peerId = self.targets.currentChat?.chatLocation.peerId {
                self.touchedPeerIds.insert(peerId)
            }
            return (target.center, window, target.kind)
        case let .point(point):
            guard let window = self.targets.mainUIWindow else {
                throw OfflineDemoTargetError(description: "no window for the point \(point)")
            }
            return (point, window, "point")
        }
    }

    /// Play the lift on the same live control as the touch, including a
    /// command-backed button. A segmented bar shares its glass between
    /// items, so lift only the pressed item and leave the bar at rest.
    private func pressControl(_ control: OfflineDemoResolvedTarget, scale: CGFloat, hold: Double) -> Bool {
        let view = control.view
        guard view.window != nil, !view.bounds.isEmpty else { return false }
        let name = control.name
        if name == "composer.expand" || name == "editor.send" {
            var surface: UIView? = view
            if name == "composer.expand" {
                while let current = surface, !(current is GlassBackgroundView) {
                    surface = current.superview
                }
            } else {
                surface = OfflineDemoTargets.views(in: view, where: { $0 is GlassBackgroundView }).first
            }
            guard let glass = surface as? GlassBackgroundView,
                  let lift = glass.gestureRecognizers?.compactMap({ $0 as? GlassHighlightGestureRecognizer }).first else { return false }
            let previous = lift.pressedScale
            lift.pressedScale = scale
            glass.simulatePress(at: glass.convert(control.center, from: control.window), hold: hold)
            lift.pressedScale = previous
            return true
        }

        let row = name.hasPrefix("contextMenu.item:")
        let lift = GlassHighlightGestureRecognizer(target: nil, action: nil)
        lift.isEnabled = false
        lift.pressedScale = scale
        view.addGestureRecognizer(lift)
        lift.simulatePress(at: nil, hold: hold)
        view.removeGestureRecognizer(lift)

        // After a sustained touch the menu draws its own rounded highlight.
        if row { return true }
        // Toolbar items have no individual glass background.
        let tint = CALayer()
        tint.frame = view.bounds.insetBy(dx: 5, dy: 3)
        tint.cornerRadius = tint.bounds.height / 2
        tint.backgroundColor = UIColor.label.resolvedColor(with: view.traitCollection).cgColor
        tint.opacity = 0
        let pulse = CAKeyframeAnimation(keyPath: "opacity")
        pulse.values = [0, 0.115, 0.115, 0]
        pulse.duration = hold + 0.18
        pulse.keyTimes = [0, NSNumber(value: hold * 0.65 / pulse.duration), NSNumber(value: hold / pulse.duration), 1]
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        CATransaction.setCompletionBlock { tint.removeFromSuperlayer() }
        view.layer.insertSublayer(tint, at: 0)
        tint.add(pulse, forKey: "demo.press")
        CATransaction.commit()
        return true
    }

    private func finger(_ beat: OfflineDemoScript.Beat, index: Int, scheduled: Double, kind: String, hold: Double) {
        guard let point = beat.point else {
            self.fail("beat \(index): \(beat.action) needs a target or x,y")
            return
        }
        let resolved: (center: CGPoint, window: UIWindow, kind: String)
        do {
            resolved = try self.point(point, key: "\(index)")
        } catch {
            self.fail("beat \(index): \(error)")
            return
        }
        if kind == "tap", let frames = beat.params?["reactionFlightFrames"]?.doubleValue {
            guard case let .target(name) = point, name.hasPrefix("reactions.item:"),
                  let item = try? self.targets.resolve(name), let menu = beat.params?["menuFrames"]?.doubleValue,
                  (1 ... 120).contains(frames), (1 ... frames).contains(menu), beat.cue?.stage != nil else {
                self.fail("beat \(index): invalid reaction flight")
                return
            }
            let landingScale = beat.params?["landingScale"]?.doubleValue ?? 1.0
            self.stage.directReaction(item.view.layer, center: resolved.center, window: resolved.window,
                                      flight: frames / 60, menu: menu / 60, landingScale: landingScale)
        }
        if kind == "tap", case let .target(name) = point, name.hasPrefix("searchTags.item:"),
           OfflineDemoSavedTags.nativeFilter, let history = self.targets.currentChat?.chatDisplayNode.historyNode {
            self.stage.nativeList = history.layer
            self.easeTagPlaceholder(hold: hold)
        }
        if kind == "tap", let lift = beat.params?["controlPressScale"]?.doubleValue {
            guard case let .target(name) = point, let control = try? self.targets.resolve(name),
                  let cue = beat.cue, self.pressControl(control, scale: CGFloat(lift), hold: hold) else {
                self.fail("beat \(index): missing press target")
                return
            }
            self.log("control press " + cue.id)
        }
        if kind == "tap", let lift = beat.params?["glassPressScale"]?.doubleValue {
            guard case let .target(name) = point, let profile = self.targets.topController as? ProfileScreen,
                  let button = profile.offlineDemoTarget(name),
                  let glass = OfflineDemoTargets.views(in: button, where: { $0 is GlassBackgroundView }).first as? GlassBackgroundView,
                  let recognizer = glass.gestureRecognizers?.compactMap({ $0 as? GlassHighlightGestureRecognizer }).first else {
                self.fail("beat \(index): missing profile glass")
                return
            }
            // Play the control's own lift without firing another action. The
            // status pill only reveals a presence, while Message gets one tap.
            let previous = recognizer.pressedScale
            recognizer.pressedScale = CGFloat(lift)
            glass.simulatePress(at: glass.convert(resolved.center, from: resolved.window), hold: hold)
            recognizer.pressedScale = previous
            self.log("glassPress \(name) scale \(lift) hold \(hold)")
        }
        if beat.touch == false {
            // The ring alone: the control's live centre at the beat's time, no touch sent (a real tap on the composer
            // would focus it and bring the keyboard up).
            let actual = self.now
            self.logBeat(beat, index: index, scheduled: scheduled, actual: actual, fields: ["x": self.round1(resolved.center.x), "y": self.round1(resolved.center.y), "kind": resolved.kind, "touch": false])
            if !(beat.hidden ?? false) && !self.isWarmUp {
                self.taps.append(["t": self.round3(actual), "x": self.round1(resolved.center.x), "y": self.round1(resolved.center.y), "kind": kind])
            }
            return
        }
        if kind == "tap", case let .target(name) = point, name.hasPrefix("effectPicker.") {
            // effects: the picker's cell is tapped by its own item action (a synthetic touch is skipped by its gesture
            // while the cell still counts as a placeholder); the ring comes from the log as for any tap
            let actual = self.now
            let performed = self.targets.tapEffectPickerItem(name)
            self.logBeat(beat, index: index, scheduled: scheduled, actual: actual, fields: ["x": self.round1(resolved.center.x), "y": self.round1(resolved.center.y), "kind": resolved.kind, "itemAction": performed])
            if !performed {
                self.fail("beat \(index): \(name): the picker's item action found no cell")
                return
            }
            if !(beat.hidden ?? false) && !self.isWarmUp {
                self.taps.append(["t": self.round3(actual), "x": self.round1(resolved.center.x), "y": self.round1(resolved.center.y), "kind": kind])
            }
            return
        }
        if kind == "tap", case let .target(name) = point, name.hasPrefix("quickReplies.row:") {
            if let cue = beat.cue, cue.tracksMessage == true {
                guard self.messagePass.shortcut == nil, let peer = self.targets.currentChat?.chatLocation.peerId else {
                    self.fail("overlapping or unbound quick reply for " + cue.id)
                    return
                }
                self.messagePass.shortcut = (cue.id, peer)
                self.messagePass.inFlight.insert(cue.id)
            }
            self.demoTypingCaret?.removeFromSuperview()
        }
        if kind == "tap", case let .target(name) = point, name == "composer.send" {
            if beat.params?["paymentStars"]?.boolValue == true {
                // Save both live targets before the payment dialog or input
                // collapse can hide the price button. The first tap only arms it.
                guard let chat = self.targets.currentChat, let peer = chat.chatLocation.peerId,
                      let avatar = try? self.targets.resolve("nav.avatar"), let window = avatar.window,
                      self.messagePass.payment == nil else {
                    self.fail("paymentStars: missing or overlapping payment")
                    return
                }
                self.messagePass.payment = (peer, chat.view.convert(resolved.center, from: resolved.window), chat.view.convert(avatar.center, from: window))
            }
            self.clearComposerRollInOverlays()
            if self.script.feature == "animated_emoji", let panel = self.targets.currentChat?.chatDisplayNode.textInputPanelNode {
                let count = InlineStickerItemLayer.carryDemoEmojiFrames(from: panel.view.layer)
                self.log("emoji send: retaining \(count) inline frames for the outgoing bubble")
            }
        }
        if kind == "tap", case let .target(name) = point, name.hasPrefix("emoji.tile:") {
            self.launchFlyingEmojiSnapshot(from: resolved.center, in: resolved.window)
        }
        if kind == "tap", beat.params?["pressControl"]?.boolValue == true {
            guard case let .target(name) = point, let target = try? self.targets.resolve(name),
                  let control = target.view as? UIControl, control.window === resolved.window else {
                self.fail("beat \(index): expected a live control")
                return
            }
            // Touch-up invokes the component's own action and starts the
            // progress stroke. This presentation-only spring leaves hit testing intact.
            let down = CAKeyframeAnimation(keyPath: "transform.scale")
            down.duration = hold + 0.29
            down.values = [1.0, 0.84, 1.035, 1.0]
            down.keyTimes = [0, NSNumber(value: hold / down.duration), 0.64, 1]
            down.timingFunctions = [CAMediaTimingFunction(name: .easeOut),
                                    CAMediaTimingFunction(controlPoints: 0.22, 0, 0.2, 1),
                                    CAMediaTimingFunction(name: .easeInEaseOut)]
            control.layer.add(down, forKey: "offlineDemo.control.press")
            self.log("pressControl: \(target.kind)")
        }
        let touch = OfflineDemoSyntheticTouch(at: resolved.center, in: resolved.window)
        let actual = self.now
        let handlingStart = CACurrentMediaTime()
        touch.begin()
        let handled = CACurrentMediaTime() - handlingStart
        self.fingers.append(OfflineDemoFinger(touch: touch, start: actual, hold: hold))
        var fields: [String: Any] = ["x": self.round1(resolved.center.x), "y": self.round1(resolved.center.y), "kind": resolved.kind, "hit": touch.hitView.map { "\(type(of: $0))" } ?? "none", "handledMs": (handled * 10000.0).rounded() / 10.0]
        if kind == "press" {
            fields["hold"] = hold
        }
        self.logBeat(beat, index: index, scheduled: scheduled, actual: actual, fields: fields)
        if !(beat.hidden ?? false) && !self.isWarmUp {
            var tap: [String: Any] = ["t": self.round3(actual), "x": self.round1(resolved.center.x), "y": self.round1(resolved.center.y), "kind": kind]
            if kind == "press" {
                tap["hold"] = hold
            }
            self.taps.append(tap)
        }
    }

    private func drag(_ beat: OfflineDemoScript.Beat, index: Int, scheduled: Double) {
        let by = beat.params?["by"]?.arrayValue?.compactMap { $0.doubleValue }
        guard let fromPoint = beat.from ?? beat.point, beat.to != nil || (by?.count ?? 0) == 2 else {
            self.fail("beat \(index): a drag needs from and to (or params.by [dx, dy] pt)")
            return
        }
        let from: (center: CGPoint, window: UIWindow, kind: String)
        let to: (center: CGPoint, window: UIWindow, kind: String)
        do {
            from = try self.point(fromPoint, key: "\(index)")
            if let toPoint = beat.to {
                to = try self.point(toPoint, key: "\(index).to")
            } else {
                // quick_replies: an offset from the start point (the "/" panel's expand drag)
                let offset = by ?? [0.0, 0.0]
                to = (CGPoint(x: from.center.x + CGFloat(offset[0]), y: from.center.y + CGFloat(offset[1])), from.window, from.kind)
            }
        } catch {
            self.fail("beat \(index): \(error)")
            return
        }
        let duration = beat.duration ?? 0.4
        let easing = OfflineDemoFinger.Easing(rawValue: beat.easing ?? "easeInOut") ?? .easeInOut
        func logDrag(at time: Double, endX: CGFloat, finger: Bool) {
            guard !(beat.hidden ?? false), !self.isWarmUp else { return }
            var tap: [String: Any] = [
                "t": self.round3(time), "x": self.round1(from.center.x), "y": self.round1(from.center.y),
                "kind": "drag", "to": [self.round1(endX), self.round1(to.center.y)],
                "duration": duration, "easing": easing.rawValue
            ]
            if beat.params?["keepDown"]?.boolValue == true { tap["keepDown"] = true }
            if beat.params?["resumeDrag"]?.boolValue == true { tap["resumeDrag"] = true }
            if beat.cue != nil {
                tap["progress"] = OfflineDemoMotion.dragProgress(
                    duration: duration, settle: finger ? (beat.motion?.settle ?? 0.05) : 0.0,
                    release: finger ? (beat.motion?.release ?? 0.05) : 0.0
                ) { beat.motion?.move?.value($0) ?? easing.apply($0) }
            }
            self.taps.append(tap)
        }
        if case let .target(fromName) = fromPoint, fromName == "settings.slider", case let .target(toName)? = beat.to, let stars = toName.split(separator: ":").last.flatMap({ Int($0) }), let top = self.navigationController?.topViewController as? ViewController, top.isNodeLoaded, let slider = self.targets.demoSlider(in: top.displayNode.view) {
            // message_privacy: the price slider driven along the finger's eased path (its pan recogniser would swallow
            // the first ~10 pt of a synthetic drag, so the knob would stop short); the item answers every value change
            // as it does for a finger, and the release as the finger's lift
            let fromValue = slider.value
            let toValue = OfflineDemoTargets.demoPriceSliderValue(stars: stars, maxStars: Int(TelegramOfflineDemo.paidMessagesMaxStars))
            let actual = self.now
            var lastSent = Int(fromValue)
            var ended = false
            self.animations.append((end: actual + duration, update: { now in
                let progress = min(1.0, max(0.0, (now - actual) / duration))
                let value = fromValue + (toValue - fromValue) * CGFloat(beat.motion?.move?.value(progress) ?? easing.apply(progress))
                slider.value = value
                slider.setNeedsLayout()
                if Int(value) != lastSent || progress >= 1.0 {
                    lastSent = Int(value)
                    slider.sendActions(for: .valueChanged)
                }
                if progress >= 1.0 && !ended {
                    ended = true
                    slider.interactionEnded?()
                }
            }))
            self.logBeat(beat, index: index, scheduled: scheduled, actual: actual, fields: ["x": self.round1(from.center.x), "y": self.round1(from.center.y), "to": [self.round1(to.center.x), self.round1(to.center.y)], "duration": duration, "easing": easing.rawValue, "kind": "slider \(Int(fromValue)) -> \(Int(toValue)) (\(stars) Stars)"])
            logDrag(at: actual, endX: to.center.x, finger: false)
            return
        }
        if beat.params?["scrollHorizontal"]?.boolValue == true {
            // Lockstep horizontal scroll strip drag (ai_compose style bar, infinite_reactions bar): moves the exact
            // UIScrollView pixel-for-pixel along the drag ring's easing curve with zero pan slop or inertial drift.
            let allWindows = UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.flatMap { $0.windows }
            var matchedScrollView: UIScrollView?
            for w in allWindows.reversed() where matchedScrollView == nil {
                let candidates = OfflineDemoTargets.views(in: w, where: { view in
                    guard let sv = view as? UIScrollView, sv.window != nil, !sv.isHidden, sv.alpha > 0.01 else {
                        return false
                    }
                    guard sv.contentSize.width > sv.bounds.width + 4.0 else {
                        return false
                    }
                    let frameInWindow = sv.convert(sv.bounds, to: from.window)
                    return frameInWindow.insetBy(dx: -8.0, dy: -24.0).contains(from.center)
                })
                matchedScrollView = candidates.last as? UIScrollView
            }
            if let sv = matchedScrollView {
                let actual = self.now
                let startX = sv.contentOffset.x
                let maxX = max(0.0, sv.contentSize.width - sv.bounds.width + sv.contentInset.right)
                let minX = -sv.contentInset.left
                let delta = from.center.x - to.center.x
                let targetX = min(maxX, max(minX, startX + delta))
                let effectiveToX = from.center.x - (targetX - startX)
                let dur = max(duration, 1.0 / 60.0)
                self.animations.append((end: actual + dur, update: { [weak sv] now in
                    guard let sv else {
                        return
                    }
                    let progress = min(1.0, max(0.0, (now - actual) / dur))
                    let x = startX + (targetX - startX) * CGFloat(beat.motion?.move?.value(progress) ?? easing.apply(progress))
                    sv.setContentOffset(CGPoint(x: x, y: sv.contentOffset.y), animated: false)
                }))
                self.logBeat(beat, index: index, scheduled: scheduled, actual: actual, fields: ["x": self.round1(from.center.x), "y": self.round1(from.center.y), "to": [self.round1(effectiveToX), self.round1(to.center.y)], "duration": duration, "easing": easing.rawValue, "kind": "scrollHorizontal \(self.round1(startX)) -> \(self.round1(targetX))"])
                logDrag(at: actual, endX: effectiveToX, finger: false)
                return
            }
        }
        // Consecutive legs of a scrub share one UITouch, including any
        // pause at the turnaround. Keep both cue times in the receipt.
        let resume = beat.params?["resumeDrag"]?.boolValue == true
        let touch: OfflineDemoSyntheticTouch
        if resume {
            // The scheduler fires before fingers advance on the same display
            // tick. Finish the previous leg even on a zero-dwell turnaround.
            if let held = self.heldDrag, self.now + 0.002 >= held.end {
                held.advance(to: held.end)
            }
            guard let held = self.heldDrag, held.isDone,
                  abs(held.touch.location.x - from.center.x) < 0.001,
                  abs(held.touch.location.y - from.center.y) < 0.001,
                  held.touch.hitView?.window === from.window else {
                self.fail("drag continuation must start at the held finger")
                return
            }
            touch = held.touch
        } else {
            guard self.heldDrag == nil else {
                self.fail("cannot begin a new drag with a finger down")
                return
            }
            touch = OfflineDemoSyntheticTouch(at: from.center, in: from.window)
        }
        let actual = self.now
        if !resume { touch.begin() }
        let finger = OfflineDemoFinger(touch: touch, start: actual, to: to.center, duration: duration, easing: easing, move: beat.motion?.move, settle: beat.motion?.settle ?? 0.05, release: beat.motion?.release ?? 0.05)
        finger.keepDown = beat.params?["keepDown"]?.boolValue == true
        self.heldDrag = finger.keepDown ? finger : nil
        self.fingers.append(finger)
        self.logBeat(beat, index: index, scheduled: scheduled, actual: actual, fields: ["x": self.round1(from.center.x), "y": self.round1(from.center.y), "to": [self.round1(to.center.x), self.round1(to.center.y)], "duration": duration, "easing": easing.rawValue, "kind": from.kind, "hit": touch.hitView.map { "\(type(of: $0))" } ?? "none"])
        logDrag(at: actual, endX: to.center.x, finger: true)
    }

    /// One render-server trajectory for both a tag strip and a vertical list.
    private func presentScroll(on layer: CALayer, horizontal: Bool, from: CGFloat, by delta: CGFloat,
                               move: OfflineDemoMotion.Track, cue: String, at time: Double, link: CADisplayLink) {
        let path = CAKeyframeAnimation(keyPath: horizontal ? "bounds.origin.x" : "bounds.origin.y")
        path.values = move.values.map { NSNumber(value: Double(from) + Double(delta) * $0) }
        path.duration = move.duration
        path.calculationMode = .linear
        path.beginTime = layer.convertTime(link.targetTimestamp, from: nil)
        path.fillMode = .backwards
        layer.add(path, forKey: "offlineDemoScroll")
        self.log("motion " + self.jsonLine(["id": cue, "part": "scroll",
            "at": self.round3(time), "duration": self.round3(move.duration)]))
    }

    /// A programmatic scroll of a list by `by` points (+ down) over `duration`, eased: a list's own scroll view
    /// (a `ListView`'s scroller) animates its content offset. Best effort; a `drag` is the finger's way.
    private func scroll(_ beat: OfflineDemoScript.Beat, index: Int, scheduled: Double) {
        var by = CGFloat(beat.by ?? 0.0)
        if case let .target(name)? = beat.point, name == "searchTags" {
            // saved_tags: the chat's tag strip until params.toItem's chip stands at the left edge (no finger), eased
            let item = (beat.params?["toItem"]?.stringValue ?? "").replacingOccurrences(of: "searchTags.item:", with: "")
            guard let panel = self.targets.searchTagsPanel(), let reaction = OfflineDemoTargets.demoTagReaction(item), let chip = panel.demoItemView(reaction: reaction) else {
                self.fail("beat \(index): scroll searchTags: no strip or no chip \(item)")
                return
            }
            let scrollView = panel.demoScrollView
            let startX = scrollView.contentOffset.x
            let maxX = max(0.0, scrollView.contentSize.width - scrollView.bounds.width)
            let endX = min(maxX, max(0.0, chip.frame.minX - 8.0))
            let duration = max(beat.motion?.move?.duration ?? beat.params?["duration"]?.doubleValue ?? beat.duration ?? 0.5, 1.0 / 60.0)
            let easing = OfflineDemoFinger.Easing(rawValue: beat.params?["easing"]?.stringValue ?? beat.easing ?? "easeOut") ?? .easeOut
            let startTime = self.now
            if beat.params?["nativeScroll"]?.boolValue == true {
                guard let move = beat.motion?.move, let cue = beat.cue, let link = self.displayLink,
                      abs(endX - startX) > 0.5 else {
                    self.fail("beat \(index): no tag strip travel or motion clock")
                    return
                }
                // All chips are already laid out. Set the destination once
                // and animate the presentation layer from its original edge.
                scrollView.setContentOffset(CGPoint(x: endX, y: scrollView.contentOffset.y), animated: false)
                self.presentScroll(on: scrollView.layer, horizontal: true, from: startX, by: endX - startX,
                                   move: move, cue: cue.id, at: startTime, link: link)
            } else {
                self.animations.append((end: startTime + duration, update: { now in
                    let progress = min(1.0, max(0.0, (now - startTime) / duration))
                    scrollView.setContentOffset(CGPoint(x: startX + (endX - startX) * CGFloat(beat.motion?.move?.value(progress) ?? easing.apply(progress)), y: 0.0), animated: false)
                }))
            }
            self.logBeat(beat, index: index, scheduled: scheduled, actual: startTime, fields: ["toItem": item, "from": Double(startX), "to": Double(endX), "duration": duration])
            return
        }
        if let n = beat.params?["toMessage"]?.doubleValue {
            // faster_download: message n (from the newest) to params.topOffset pt of the screen over the beat's duration,
            // moved through the history backend's own scroll, eased
            guard let history = self.targets.currentChat?.chatDisplayNode.historyNode, let found = self.demoHistoryMessage(Int(n)) else {
                self.fail("beat \(index): scroll toMessage \(Int(n)): the message is not loaded")
                return
            }
            let y: CGFloat
            if beat.params?["topAtStart"]?.boolValue == true {
                guard let start = self.demoStartTops[found.id] else {
                    self.fail("beat \(index): missing initial position for message \(found.id.id)")
                    return
                }
                y = start
            } else {
                y = CGFloat(beat.params?["topOffset"]?.doubleValue ?? 0.0)
            }
            let distance: CGFloat
            if let node = found.node, let top = self.demoBubbleTop(node) {
                distance = top - y
            } else if let anchored = self.demoAnchoredDistance(target: found.id, toTop: y) {
                // more_upload: the target is off the laid-out range (the chat went to the bottom on a send)
                distance = anchored
            } else {
                self.fail("beat \(index): scroll toMessage \(Int(n)): the message is not laid out")
                return
            }
            let duration = max(beat.duration ?? 0.5, 1.0 / 60.0)
            let easing = OfflineDemoFinger.Easing(rawValue: beat.easing ?? "easeOut") ?? .easeInOut
            let startTime = self.now
            var applied: CGFloat = 0.0
            let sign = self.demoScrollSign
            let track = beat.params?["track"]?.boolValue ?? false
            let targetId = found.id
            let startTop = y + distance
            self.animations.append((end: startTime + duration, update: { [weak self] now in
                let progress = min(1.0, max(0.0, (now - startTime) / duration))
                let target = distance * CGFloat(beat.motion?.move?.value(progress) ?? easing.apply(progress))
                if track, let self, let live = self.demoLiveTop(targetId) {
                    // more_upload: the message's live top follows the eased path, absorbing what moves the list meanwhile
                    // (the sent file deleted below, the composer growing with the retyped draft)
                    let step = live - (startTop - target)
                    history.demoScroll(by: step * sign)
                    self.demoScrollAccum += step
                } else {
                    history.demoScroll(by: (target - applied) * sign)
                    self?.demoScrollAccum += target - applied
                }
                applied = target
                self?.demoNoteLaidOutTops()
            }))
            self.logBeat(beat, index: index, scheduled: scheduled, actual: startTime, fields: ["toMessage": Int(n), "topOffset": Double(y), "distance": Double(distance), "duration": duration])
            return
        }
        let duration = max(beat.duration ?? 0.5, 1.0 / 60.0)
        if case let .target(name)? = beat.point, ["chat.history", "chat", "chat.list"].contains(name), by != 0.0, let history = self.targets.currentChat?.chatDisplayNode.historyNode {
            // translations: the chat history (CoreList: no UIScrollView) by `by` pt (+ = the content up, towards newer
            // messages), eased, through the backend's own scroll
            let easing = OfflineDemoFinger.Easing(rawValue: beat.easing ?? "easeInOut") ?? .easeInOut
            // One list update per display tick, even for compound motion.
            // Samples include the extra travel needed while the input grows.
            let travel = beat.params?["historyTravel"]?.arrayValue?.compactMap { $0.doubleValue } ?? []
            let startTime = self.now
            var applied: CGFloat = 0.0
            let sign = self.demoScrollSign
            self.animations.append((end: startTime + duration, update: { [weak self] now in
                let progress = min(1.0, max(0.0, (now - startTime) / duration))
                let fraction: Double
                if let move = beat.motion?.move {
                    fraction = move.value(progress)
                } else if travel.count > 1 {
                    let index = progress * Double(travel.count - 1)
                    let i = min(Int(index), travel.count - 2)
                    fraction = travel[i] + (travel[i + 1] - travel[i]) * (index - Double(i))
                } else {
                    fraction = easing.apply(progress)
                }
                let target = by * CGFloat(fraction)
                history.demoScroll(by: (target - applied) * sign)
                self?.demoScrollAccum += target - applied
                applied = target
                self?.demoNoteLaidOutTops()
            }))
            self.logBeat(beat, index: index, scheduled: scheduled, actual: startTime, fields: ["by": Double(by), "duration": duration, "backend": true])
            return
        }
        var root: UIView?
        if case let .target(name)? = beat.point {
            switch name {
            case "chat.history", "chat", "chat.list":
                root = self.targets.currentChat?.chatDisplayNode.historyNode.view
            case "emoji", "emoji.grid":
                // animated_emoji: the emoji keyboard's own scroll view
                if let chatView = self.targets.currentChat?.view {
                    root = OfflineDemoTargets.views(in: chatView, where: { String(reflecting: type(of: $0)).contains("EmojiPagerContentComponent.View") }).first
                }
            case "effectPicker", "reactionPanel":
                // With a software keyboard, the picker lives in the system keyboard
                // window. Use the exact window hierarchy and pager used for taps.
                for window in self.targets.windows().reversed() where root == nil {
                    if let pager = OfflineDemoTargets.views(in: window, where: { $0 is EmojiPagerContentComponent.View && $0.window != nil }).last as? EmojiPagerContentComponent.View {
                        root = pager.demoScrollView
                        if name == "reactionPanel" {
                            // Resolve the pack on the live pager once. The existing
                            // native scroll track then drives the entire trip.
                            guard let section = beat.params?["section"]?.stringValue,
                                  let top = pager.demoGroupOffset(title: section) else {
                                self.fail("beat \(index): missing reaction pack")
                                return
                            }
                            let view = pager.demoScrollView
                            let offset = CGFloat(beat.params?["offset"]?.doubleValue ?? 0)
                            let target = max(0, min(top + offset, view.contentSize.height - view.bounds.height))
                            by = target - view.contentOffset.y
                            self.log("reactionPanel \(section): \(self.round1(view.contentOffset.y)) -> \(self.round1(target))")
                        }
                    }
                }
            case "chatList", "chatList.list":
                root = self.chatListController?.demoChatListNode?.view
            case "profile", "settings":
                if let profile = self.targets.topController as? ProfileScreen {
                    root = profile.view
                } else {
                    root = (self.targets.topController as? PeerInfoScreenImpl)?.demoScrollView
                }
            default:
                root = (try? self.targets.resolve(name))?.view
            }
        } else {
            root = self.targets.topController?.view
        }
        guard let root else {
            self.fail("beat \(index): nothing to scroll for \(beat.targetDescription)")
            return
        }
        // emoji_status: a profile's own scroll view as it is (the search below would take its members pane's list)
        let currentProfile: ProfileScreen?
        if case let .target(name)? = beat.point, name == "profile" || name == "settings" {
            currentProfile = self.targets.topController as? ProfileScreen
        } else {
            currentProfile = nil
        }
        let scrollView = currentProfile == nil ? ((root as? UIScrollView) ?? self.scrollView(under: root)) : nil
        guard scrollView != nil || currentProfile != nil else {
            self.fail("beat \(index): no scroll view under \(type(of: root))")
            return
        }
        let start = scrollView?.contentOffset ?? CGPoint(x: 0.0, y: currentProfile?.offlineDemoOffset ?? 0.0)
        let startTime = self.now
        let easing = OfflineDemoFinger.Easing(rawValue: beat.easing ?? "easeInOut") ?? .easeInOut
        var scrollBy = by
        if beat.params?["toEnd"]?.boolValue == true, let scrollView {
            // rich_formatting: to the document's end (its measured height), params.margin pt short of it
            let end = scrollView.contentSize.height + scrollView.adjustedContentInset.bottom - scrollView.bounds.height - CGFloat(beat.params?["margin"]?.doubleValue ?? 0.0)
            scrollBy = max(0.0, end - start.y)
        }
        // Match the final gift geometry even if the address or track wraps.
        if self.script.feature == "gifts", let base = beat.params?["detailsBottom"]?.doubleValue,
           let measured = self.targets.profileRows().map({ $0.frame.maxY }).max() {
            scrollBy += max(0.0, min(135.0, measured - CGFloat(base)))
        }
        let finalBy = scrollBy
        if beat.params?["nativeScroll"]?.boolValue == true {
            guard let scrollView, let move = beat.motion?.move, let cue = beat.cue,
                  let link = self.displayLink else {
                self.fail("nativeScroll requires a scroll view, a motion track and a display clock")
                return
            }
            // Let Core Animation present a single trajectory. Still advance
            // the model below so the pager can load and recycle real cells.
            // An expensive layout tick must not freeze the visible offset.
            self.presentScroll(on: scrollView.layer, horizontal: false, from: start.y, by: finalBy,
                               move: move, cue: cue.id, at: startTime, link: link)
        }
        let profileCurve = beat.params?["galleryCurve"]?.boolValue == true
        let marketCurve = beat.params?["revealCurve"]?.boolValue == true
        self.animations.append((end: startTime + duration, update: { now in
            let elapsed = min(1.0, max(0.0, (now - startTime) / duration))
            var progress = easing.apply(elapsed)
            if let move = beat.motion?.move {
                progress = move.value(elapsed)
            } else if profileCurve || marketCurve {
                // Integrate a smooth velocity profile. The profile has a broad
                // middle and a soft finish. The catalog is a short flick,
                // where the finger leaves early and the list coasts to rest.
                let ramp = marketCurve ? 0.16 : 0.36
                let tail = marketCurve ? 0.74 : 0.39
                let speed = 1.0 / (1.0 - 0.5 * (ramp + tail))
                if elapsed < ramp {
                    let u = elapsed / ramp
                    progress = speed * ramp * u * u * u * (1.0 - 0.5 * u)
                } else if elapsed > 1.0 - tail {
                    let u = (1.0 - elapsed) / tail
                    progress = 1.0 - speed * tail * u * u * u * (1.0 - 0.5 * u)
                } else {
                    progress = speed * (elapsed - 0.5 * ramp)
                }
            }
            let y = start.y + finalBy * CGFloat(progress)
            if let currentProfile {
                currentProfile.offlineDemoPosition(infoCard: false, offset: y)
            } else {
                scrollView?.setContentOffset(CGPoint(x: start.x, y: y), animated: false)
            }
        }))
        let scrollerName = scrollView.map { String(describing: type(of: $0)) } ?? "ProfileScreen"
        self.logBeat(beat, index: index, scheduled: scheduled, actual: startTime, fields: ["by": Double(finalBy), "duration": duration, "scrollView": scrollerName, "from": Double(start.y), "contentHeight": Double(scrollView?.contentSize.height ?? root.bounds.height)])
    }

    private func scrollView(under view: UIView) -> UIScrollView? {
        if let listView = view.asyncdisplaykit_node as? ListViewImpl {
            return listView.scroller
        }
        var best: UIScrollView?
        func visit(_ view: UIView) {
            // the content insets count (rich_formatting: the article editor's document scrolls under its toolbar inset)
            if let scrollView = view as? UIScrollView, scrollView.contentSize.height + scrollView.adjustedContentInset.top + scrollView.adjustedContentInset.bottom > scrollView.bounds.height + 1.0 || scrollView.contentSize.width > scrollView.bounds.width + 1.0 {
                if let current = best {
                    if scrollView.bounds.width * scrollView.bounds.height > current.bounds.width * current.bounds.height {
                        best = scrollView
                    }
                } else {
                    best = scrollView
                }
            }
            for subview in view.subviews where !subview.isHidden {
                visit(subview)
            }
        }
        visit(view)
        return best
    }

    // Record the renderer starting, so a missing editor cannot pass as a typed beat.
    private func logTyping(_ beat: OfflineDemoScript.Beat, _ overlay: OfflineDemoRollInTextView, stagger: Double, glyph: Double, blur: Bool) {
        guard let cue = beat.cue else { return }
        let event: [String: Any] = ["cue": cue.id, "target": beat.targetDescription, "strips": overlay.animatedStrips, "stagger": stagger, "glyph": glyph, "blur": blur]
        self.log("typing " + self.jsonLine(event))
    }

    /// Keep the current keyboard state. All fields roll the glyphs into their final layout.
    private func typeText(_ beat: OfflineDemoScript.Beat, index: Int, scheduled: Double) {
        if case .target("chatbots.field")? = beat.target {
            self.typeIntoChatbotField(beat, index: index, scheduled: scheduled)
            return
        }
        if case let .target(name)? = beat.target, name.hasPrefix("todo.") {
            self.typeIntoTodoField(beat, target: name, index: index, scheduled: scheduled)
            return
        }
        guard let chat = self.targets.currentChat else {
            self.fail("beat \(index): type needs a chat on screen")
            return
        }
        if let peerId = chat.chatLocation.peerId {
            self.touchedPeerIds.insert(peerId)
        }
        let text = beat.text ?? ""
        let rollIn = beat.rollIn ?? true
        let stagger = beat.stagger ?? 0.042
        // stage 2 (DECISIONS 30): params.glyph — seconds one glyph takes to roll in (default 0.42, as the other fields'
        // type beats); with `stagger` it sets the frame on which the typed text is complete
        let glyph = beat.params?["glyph"]?.doubleValue ?? 0.42
        let actual = self.now
        // more_upload: `[🎉](tg://emoji?name=party)` in the text is the profile's animated custom emoji
        let (plainText, emojiEntities) = offlineDemoCustomEmojiText(text, ids: TelegramOfflineDemo.customEmojiFileIds)
        let attributedText: NSAttributedString = emojiEntities.isEmpty ? NSAttributedString(string: text) : chatInputStateStringWithAppliedEntities(plainText, entities: emojiEntities)
        if !rollIn && stagger > 0.0 && plainText.count > 1 {
            // quick_replies: plain typing, one character every `stagger` s (the "/" panel filters as the name grows);
            // params.append keeps the composer's text in front
            let prefix = (beat.params?["append"]?.boolValue ?? false) ? chat.presentationInterfaceState.interfaceState.composeInputState.inputText : NSAttributedString()
            let characters = Array(attributedText.string)
            var lengths: [Int] = []
            var utf16 = 0
            for character in characters {
                utf16 += String(character).utf16.count
                lengths.append(utf16)
            }
            // params.animated false: the composer's height jumps with each line (more_upload's fast retype must settle
            // before the loop's last frame)
            let animatedLayout = beat.params?["animated"]?.boolValue ?? true
            // quick_replies (stage 2, DECISIONS 40): params.filterOnce — the "/" list filters once, on the whole typed
            // name (CommandChatInputContextPanelNode holds its rows until its query is the name); released at the
            // latest a second after the last character
            var filterOnce: String?
            if beat.params?["filterOnce"]?.boolValue ?? false {
                let name = (plainText.hasPrefix("/") ? String(plainText.dropFirst()) : plainText).lowercased()
                filterOnce = name
                OfflineDemoScriptRunner.commandPanelHoldQuery = name
                Queue.mainQueue().after(Double(characters.count) * stagger + 1.0) { [weak self] in
                    if OfflineDemoScriptRunner.commandPanelHoldQuery == name {
                        OfflineDemoScriptRunner.commandPanelHoldQuery = nil
                        self?.log("type: the \"/\" list never got the query \"\(name)\" (hold released)")
                    }
                }
            }
            for count in 1 ... characters.count {
                Queue.mainQueue().after(Double(count - 1) * stagger) { [weak chat] in
                    let value = NSMutableAttributedString(attributedString: prefix)
                    value.append(attributedText.attributedSubstring(from: NSRange(location: 0, length: lengths[count - 1])))
                    chat?.updateChatPresentationInterfaceState(animated: animatedLayout, interactive: true, { state in
                        return state.updatedInterfaceState { $0.withUpdatedComposeInputState(ChatTextInputState(inputText: value)) }
                    })
                }
            }
            self.logBeat(beat, index: index, scheduled: scheduled, actual: actual, fields: ["text": text, "plain": true, "stagger": stagger, "emoji": emojiEntities.count, "filterOnce": filterOnce ?? ""])
            return
        }
        let append = beat.params?["append"]?.boolValue ?? false
        let prior = append ? chat.presentationInterfaceState.interfaceState.composeInputState.inputText : NSAttributedString()
        let draft = NSMutableAttributedString(attributedString: prior)
        draft.append(attributedText)
        self.clearComposerRollInOverlays()
        let generation = self.rollInGeneration
        let typing = rollIn && !plainText.isEmpty
        let grow = typing && (beat.params?["growLines"]?.boolValue ?? (plainText.count > 25 || plainText.contains("\n")))
        // The preset editor measures a narrower line than the editor actually
        // displays. Keep its three occupied lines until the card slides away.
        // The chat behind the link has a different panel and normal send rules.
        let holdPresetHeight = self.script.feature == "business_links" && grow
        let panelBefore = chat.chatDisplayNode.textInputPanelNode
        if grow {
            panelBefore?.offlineDemoTypingLines = 1
        }
        if typing && (beat.params?["filterOnce"]?.boolValue ?? false) {
            let query = draft.string
            OfflineDemoScriptRunner.commandPanelHoldQuery = (query.hasPrefix("/") ? String(query.dropFirst()) : query).lowercased()
            OfflineDemoScriptRunner.commandPanelReadyTime = CACurrentMediaTime() + Double(max(0, plainText.count - 1)) * stagger + glyph * 0.35
        }
        // One transaction for the text and its final line breaks. The editor
        // stays in its natural geometry under the glass clip as it opens.
        chat.updateChatPresentationInterfaceState(animated: true, interactive: true, { state in
            return state.updatedInterfaceState { $0.withUpdatedComposeInputState(ChatTextInputState(inputText: draft)) }
        })
        self.logBeat(beat, index: index, scheduled: scheduled, actual: actual, fields: ["text": text, "rollIn": rollIn, "stagger": stagger, "glyph": glyph])
        guard typing else { return }
        guard let panel = chat.chatDisplayNode.textInputPanelNode, let inputView = panel.richTextInputNode?.inputView, let textView = self.findTextView(in: inputView) else {
            panelBefore?.offlineDemoTypingLines = nil
            panelBefore?.updateHeight(true)
            self.log("type: no composer text view to roll in")
            return
        }
        let blur = beat.params?["blur"]?.boolValue ?? true
        let clip = panel.textInputNodeClippingContainer
        // Cover the editor before UIKit commits the replacement. In particular,
        // this also hides any live custom-emoji layers while their line is closed.
        inputView.alpha = 0.0
        func startRoll(_ attempt: Int) {
            guard self.rollInGeneration == generation else { return }
            inputView.layoutIfNeeded()
            textView.layoutIfNeeded()
            textView.layoutManager.ensureLayout(for: textView.textContainer)
            let used = textView.layoutManager.usedRect(for: textView.textContainer)
            let insets = textView.textContainerInset
            let pending = used.maxY + insets.top + insets.bottom > textView.bounds.height + 0.75
            if attempt < 4 && (pending || textView.bounds.isEmpty || (textView.text ?? "").isEmpty) {
                DispatchQueue.main.asyncAfter(deadline: .now() + 1.0 / 120.0) {
                    startRoll(attempt + 1)
                }
                return
            }
            CATransaction.begin()
            CATransaction.setDisableActions(true)
            let overlay = OfflineDemoRollInTextView(frame: clip.bounds)
            overlay.isUserInteractionEnabled = false
            overlay.autoresizingMask = [.flexibleWidth, .flexibleHeight]
            clip.addSubview(overlay)
            inputView.alpha = 1.0
            overlay.run(textView: textView, textFrame: textView.convert(textView.bounds, to: clip), stagger: stagger, glyph: glyph, blur: blur, prefixUTF16: prior.length, revealLines: { delays in
                if !grow { return }
                self.log("type: reveal lines at \(delays.map { self.round3(actual + $0) })")
                if delays.count < 2 {
                    panel.offlineDemoTypingLines = nil
                    if pending { panel.updateHeight(true) }
                    return
                }
                for line in 1 ..< delays.count {
                    // The preset's second and third line arrive in one
                    // uninterrupted expansion. Don't stop halfway through.
                    if holdPresetHeight && line != 1 { continue }
                    // The regular height transition takes 100 ms. At about its
                    // midpoint the first sharp pixels of the new line arrive.
                    let aiDraft = self.script.feature == "ai_compose"
                    let lead = holdPresetHeight ? 0.057 : (aiDraft ? 0.063 : max(0, 0.056 - glyph * 0.22))
                    let delay = max(0.0, delays[line] - lead)
                    DispatchQueue.main.asyncAfter(deadline: .now() + delay) { [weak self = self, weak panel = panel] in
                        guard let self, let panel, self.rollInGeneration == generation, panel.offlineDemoTypingLines != nil else { return }
                        panel.offlineDemoTypingLines = holdPresetHeight ? delays.count : (line == delays.count - 1 ? nil : line + 1)
                        panel.offlineDemoRevealDuration = holdPresetHeight ? 0.47 : (aiDraft ? 0.27 : nil)
                        panel.updateHeight(true)
                        panel.offlineDemoRevealDuration = nil
                    }
                }
            }, completion: { [weak self, weak overlay, weak panel, weak inputView] in
                guard let self, self.rollInGeneration == generation else {
                    overlay?.removeFromSuperview()
                    return
                }
                CATransaction.begin()
                CATransaction.setDisableActions(true)
                if let panel, panel.offlineDemoTypingLines != nil, !holdPresetHeight {
                    panel.offlineDemoTypingLines = nil
                    panel.updateHeight(true)
                }
                if self.script.draftAsCaption == true, let panel {
                    // The inline party emoji is a live attachment, outside
                    // TextKit's captured glyph strips. Soften its first four
                    // frames without changing the sticker's playhead.
                    func revealParty(_ view: UIView) {
                        if let emoji = view as? EmojiTextAttachmentView {
                            emoji.layer.animateAlpha(from: 0.0, to: 1.0, duration: 0.066)
                        } else {
                            for child in view.subviews { revealParty(child) }
                        }
                    }
                    revealParty(panel.textInputNodeClippingContainer)
                }
                inputView?.alpha = 1.0
                overlay?.removeFromSuperview()
                CATransaction.commit()
            })
            self.logTyping(beat, overlay, stagger: stagger, glyph: glyph, blur: blur)
            if overlay.superview != nil {
                inputView.alpha = 0.0
                let showCaret = self.script.feature == "quick_replies" || self.script.feature == "animated_emoji"
                if showCaret && (beat.params?["caret"]?.boolValue ?? true) {
                    self.demoShowTypingCaret(textView: textView, clip: clip, color: chat.presentationData.theme.rootController.navigationBar.accentTextColor, priorLength: prior.length, stagger: stagger, glyph: glyph)
                }
            }
            CATransaction.commit()
        }
        DispatchQueue.main.async { startRoll(0) }
    }

    /// todo: the checklist composer's title (`todo.title`) or task n (`todo.item[n]`, 0-based) gets the text as typed —
    /// `[🎂](tg://emoji?name=cake)` is the profile's animated custom emoji — and its glyphs roll in over the field (hidden
    /// until they land); the field never takes the focus (no keyboard). Task n exists once task n − 1 has text.
    private func typeIntoTodoField(_ beat: OfflineDemoScript.Beat, target: String, index: Int, scheduled: Double) {
        let text = beat.text ?? ""
        let stagger = beat.stagger ?? 0.042
        let glyph = beat.params?["glyph"]?.doubleValue ?? 0.42
        let actual = self.now
        var item = -1
        if target.hasPrefix("todo.item["), let close = target.firstIndex(of: "]") {
            item = Int(target[target.index(target.startIndex, offsetBy: 10) ..< close]) ?? -1
            if item < 0 {
                self.fail("beat \(index): bad target \(target)")
                return
            }
        } else if target != "todo.title" {
            self.fail("beat \(index): unknown target \(target) (todo.title, todo.item[n])")
            return
        }
        let (plain, entities) = offlineDemoCustomEmojiText(text, ids: TelegramOfflineDemo.customEmojiFileIds)
        let base = chatInputStateStringWithAppliedEntities(plain, entities: entities)
        // stage 2 (DECISIONS 41): in the take each custom emoji carries its file, as one picked from the keyboard does, so
        // the field's emoji view draws its first frame synchronously from the animation cache the warm-up's typing filled,
        // and the roll-in's picture has it (file-less, the view resolved the file and decoded the frame after that
        // picture: blank until the roll-in ended, f178/198/204/216/226). The warm-up keeps the app's async path, which
        // writes those first frames.
        let attributed = NSMutableAttributedString(attributedString: base)
        if !self.isWarmUp {
            base.enumerateAttribute(ChatTextInputAttributes.customEmoji, in: NSRange(location: 0, length: base.length), options: []) { value, range, _ in
                if let value = value as? ChatTextInputTextCustomEmojiAttribute, value.file == nil, let file = self.todoEmojiFiles[value.fileId] {
                    attributed.addAttribute(ChatTextInputAttributes.customEmoji, value: ChatTextInputTextCustomEmojiAttribute(interactivelySelectedFromPackId: nil, fileId: value.fileId, file: file), range: range)
                }
            }
        }
        var fieldView: UIView?
        let windows = UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.flatMap { $0.windows }
        for window in windows.reversed() {
            if let found = offlineDemoComposeTodoSetText(in: window, index: item, text: attributed) {
                fieldView = found
                break
            }
        }
        guard let fieldView else {
            self.fail("beat \(index): type \(target) needs the checklist composer with that row on screen")
            return
        }
        // the row's emoji views (made synchronously by the update above)
        var foundEmoji: [EmojiTextAttachmentView] = []
        func collectEmoji(_ view: UIView) {
            if let emojiView = view as? EmojiTextAttachmentView {
                foundEmoji.append(emojiView)
            }
            for subview in view.subviews {
                collectEmoji(subview)
            }
        }
        collectEmoji(fieldView)
        let emojiViews = foundEmoji
        // emojiDrawn: a first frame read from the animation cache at once (numFrames is set by a real frame only, not by
        // the placeholder the view shows when the cache has none)
        self.logBeat(beat, index: index, scheduled: scheduled, actual: actual, fields: ["text": plain, "emoji": entities.count, "emojiDrawn": emojiViews.filter({ $0.contentLayer.numFrames != nil }).count, "stagger": stagger, "glyph": glyph])
        guard beat.rollIn ?? true, !plain.isEmpty, let textView = self.findTextView(in: fieldView) else {
            return
        }
        textView.alpha = 0.0
        DispatchQueue.main.async {
            textView.alpha = 1.0
            textView.layoutIfNeeded()
            let overlay = OfflineDemoRollInTextView(frame: fieldView.bounds)
            overlay.isUserInteractionEnabled = false
            fieldView.addSubview(overlay)
            // stage 2 (DECISIONS 41): the emoji roll in playing, as in the old clip. They are left out of the still
            // picture and each is mirrored (InlineStickerItemLayer.mirrorLayer) by a layer that rises, fades in and
            // sharpens as its glyph does; the emoji plays on under the hidden field, so the field takes over on the
            // mirror's frame at the landing, and its loop (which the sent checklist's emoji inherit: same renderer item)
            // starts at the beat (a hold of frame 0 during the roll-in shifted the bubble emoji's phases by 32-41 frames)
            for emojiView in emojiViews {
                emojiView.isHidden = true
            }
            let blur = beat.params?["blur"]?.boolValue ?? true
            overlay.run(textView: textView, textFrame: textView.convert(textView.bounds, to: fieldView), stagger: stagger, glyph: glyph, blur: blur, completion: { [weak overlay] in
                textView.alpha = 1.0
                overlay?.removeFromSuperview()
                for emojiView in emojiViews {
                    emojiView.contentLayer.mirrorLayer = nil
                }
            })
            let lineHeight = textView.font?.lineHeight ?? 22.0
            for emojiView in emojiViews {
                emojiView.isHidden = false
                let mirror = SimpleLayer()
                mirror.frame = emojiView.convert(emojiView.bounds, to: fieldView)
                mirror.opacity = 0.0
                overlay.layer.addSublayer(mirror)
                emojiView.contentLayer.mirrorLayer = mirror
                // delay 0: each task's emoji is its first glyph, which the roll-in starts at once
                overlay.animateGlyph(mirror, lineHeight: lineHeight, stagger: stagger, glyph: glyph, blur: blur, delay: 0)
            }
            self.logTyping(beat, overlay, stagger: stagger, glyph: glyph, blur: blur)
            if overlay.superview != nil { textView.alpha = 0.0 }
        }
    }

    /// todo: the chat history held still under a snapshot of itself (the old clip's frozen final hold) until the next
    /// deletion's dust has taken its item snapshots — that pass blocks the main thread for ≈ 70 ms while the checklist's
    /// animated emoji move (a dropped frame); frozen, it is a pause. The overlay goes on the first tick after the dust
    /// started (`TelegramOfflineDemo.lastDustTiming`), at the latest after 0.8 s.
    func freezeHistory() {
        guard let chat = self.targets.currentChat else {
            self.fail("freezeHistory: no chat on screen")
            return
        }
        let historyView = chat.chatDisplayNode.historyNode.view
        guard let superview = historyView.superview, let snapshot = historyView.snapshotView(afterScreenUpdates: false) else {
            self.fail("freezeHistory: no history to snapshot")
            return
        }
        // the history list is drawn turned by 180° (its view's transform): the snapshot takes the same transform
        snapshot.bounds = historyView.bounds
        snapshot.center = historyView.center
        snapshot.transform = historyView.transform
        snapshot.isUserInteractionEnabled = false
        superview.insertSubview(snapshot, aboveSubview: historyView)
        TelegramOfflineDemo.lastDustTiming = nil
        self.freezeOverlay = snapshot
        self.freezeStart = self.now
        self.log("command freezeHistory at \(self.round3(self.now))")
    }

    /// todo: member `by` (a seeded contact's name) marks task `taskId` of the open chat's newest checklist done, as the
    /// server would deliver it (`offlineDemoRemoteTodoCompletion`: the completion and the "… marked … as done" service
    /// message, which the warm-up reset and clearChat delete with the session's messages).
    func remoteTodoCompletion(taskId: Int32, by name: String, cue: String? = nil) {
        guard let peerId = self.targets.currentChat?.chatLocation.peerId else {
            self.fail("remoteTodoCompletion: no chat on screen")
            return
        }
        guard taskId > 0 else {
            self.fail("remoteTodoCompletion needs params.itemId")
            return
        }
        let start = self.now
        let pass = self.messagePass
        if let cue { pass.inFlight.insert(cue) }
        self.resolvePeers(named: [name]) { [weak self, weak pass] ids in
            guard let self, let pass, self.messagePass === pass, !self.didFinishPass, !self.isAborted else { return }
            guard let authorId = ids.first else {
                self.fail("remoteTodoCompletion: no seeded peer '\(name)'")
                return
            }
            let timestamp = TelegramOfflineDemo.fixedSendTimestamp ?? Int32(Date().timeIntervalSince1970)
            let _ = (offlineDemoRemoteTodoCompletion(account: self.context.account, peerId: peerId, taskId: taskId, authorId: authorId, timestamp: timestamp)
            |> deliverOnMainQueue).startStandalone(next: { [weak self, weak pass] id in
                guard let self, let pass, self.messagePass === pass, !self.didFinishPass, !self.isAborted else { return }
                if let cue {
                    guard let id, id.peerId == peerId, pass.owned.insert(id).inserted else {
                        self.fail("remoteTodoCompletion: missing or duplicate service message for \(cue)")
                        return
                    }
                    pass.inFlight.remove(cue)
                    self.messageEvent("received", cue: cue, ids: [id])
                    self.timeline?.didComplete(cue, at: self.now)
                } else if let id {
                    pass.owned.insert(id)
                }
                self.log("command remoteTodoCompletion: task \(taskId) by \(name) -> service \(id.map { "\($0.id)" } ?? "none: no checklist") (asked \(self.round3(start)), stored \(self.round3(self.now)))")
            })
        }
    }

    /// The bot lookup starts immediately. Use its own text field for the glyphs.
    private func typeIntoChatbotField(_ beat: OfflineDemoScript.Beat, index: Int, scheduled: Double) {
        let text = beat.text ?? ""
        let stagger = beat.stagger ?? 0.01
        let glyph = beat.params?["glyph"]?.doubleValue ?? 0.42
        let actual = self.now
        guard let top = self.targets.topController, let field = offlineDemoChatbotSetupSetQuery(top, text: text) else {
            self.fail("beat \(index): type chatbots.field needs the Chatbots screen on top")
            return
        }
        field.resignFirstResponder()
        self.logBeat(beat, index: index, scheduled: scheduled, actual: actual, fields: ["text": text, "stagger": stagger, "glyph": glyph])
        guard beat.rollIn ?? true, !text.isEmpty, let parent = field.superview else {
            return
        }
        parent.layoutIfNeeded()
        field.layoutIfNeeded()
        let blur = beat.params?["blur"]?.boolValue ?? true
        let overlay = OfflineDemoRollInTextView(frame: field.frame)
        overlay.isUserInteractionEnabled = false
        parent.insertSubview(overlay, aboveSubview: field)
        let alpha = field.alpha
        overlay.run(field: field, stagger: stagger, glyph: glyph, blur: blur, completion: { [weak field, weak overlay] in
            field?.alpha = alpha
            overlay?.removeFromSuperview()
        })
        self.logTyping(beat, overlay, stagger: stagger, glyph: glyph, blur: blur)
        if overlay.animatedStrips > 0 { field.alpha = 0 }
    }

    /// quick_replies: the loop's reset as a list scroll — a snapshot of the history lies over it, every message the
    /// session added is deleted, and over `duration` s (ease in-out) the snapshot slides up out of the list while the
    /// restored history rises from one list height below into place, as if the start continued the list.
    private var demoKeyboardFrame: CGRect?
    private var demoKeyboardObserver: NSObjectProtocol?

    /// animated_emoji: the system keyboard's frame (screen coordinates) from its frame-change notifications.
    func trackKeyboardFrame() {
        if self.demoKeyboardObserver != nil {
            return
        }
        self.demoKeyboardObserver = NotificationCenter.default.addObserver(forName: UIResponder.keyboardWillChangeFrameNotification, object: nil, queue: .main, using: { [weak self] notification in
            if let self, let frame = (notification.userInfo?[UIResponder.keyboardFrameEndUserInfoKey] as? NSValue)?.cgRectValue {
                self.demoKeyboardFrame = frame
                let duration = (notification.userInfo?[UIResponder.keyboardAnimationDurationUserInfoKey] as? NSNumber)?.doubleValue ?? 0
                self.log("systemKeyboard " + self.jsonLine(["at": self.round3(self.now), "top": self.round1(frame.minY), "height": self.round1(frame.height), "duration": duration]))
            }
        })
    }

    /// Lift the emoji selector from its own glass button, turn it in the
    /// light and put it back there. Pose samples are on the 60 Hz film clock.
    private func demoTurnEmojiButton() {
        guard self.script.feature == "animated_emoji",
              let target = try? self.targets.resolve("composer.emoji"),
              let window = target.window, let scene = window.windowScene else { return }
        let anchor = target.center
        var button = window.hitTest(anchor, with: nil)
        while let node = button, let parent = node.superview, parent.bounds.width <= 50.0, parent.bounds.height <= 54.0 {
            button = parent
        }
        if let node = button, node.bounds.width > 50.0 || node.bounds.height > 54.0 { button = nil }

        // On iOS the remote keyboard is composited above the app's scene.
        // Rise just clear of it as the button grows, then settle back into
        // the native toggle as soon as its diameter allows.
        let overlay = UIWindow(windowScene: scene)
        overlay.windowLevel = UIWindow.Level.alert + 1200.0
        overlay.frame = window.frame
        overlay.isUserInteractionEnabled = false
        overlay.backgroundColor = .clear
        let host = UIViewController()
        host.view.backgroundColor = .clear
        overlay.rootViewController = host
        overlay.isHidden = false

        let pose: [(Double, Double, Double)] = [
            (0, 19, 0), (2, 22, 1), (3, 31, 2), (4, 49, 3),
            (6, 84, 6), (8, 117, 12), (10, 147, 25), (12, 167, 43),
            (14, 182, 60), (16, 194, 77), (18, 202, 87.5), (20, 210, 109),
            (22, 215, 128), (24, 217, 146), (26, 219, 163), (28, 220, 180),
            (30, 220, 198), (32, 213, 215), (34, 191, 235), (36, 159, 252),
            (38, 123, 266), (39, 108, 271), (40, 88, 277), (42, 62, 287),
            (44, 48, 296), (46, 38, 307), (48, 32, 313), (51, 24, 326),
            (54, 19, 348), (56, 19, 360)
        ]
        let duration = 56.0 / 60.0
        let size: CGFloat = 220.0
        let scale = window.bounds.width / 390.0
        let box = CGRect(x: 0.0, y: 0.0, width: size, height: size)
        let pivot = CGPoint(x: size * 0.5, y: size * 0.5)
        let stage = CATransformLayer()
        stage.bounds = box
        stage.position = anchor
        var projection = CATransform3DIdentity
        projection.m34 = -1.0 / 1800.0
        stage.sublayerTransform = projection
        let rotor = CATransformLayer()
        rotor.bounds = box
        rotor.position = pivot
        stage.addSublayer(rotor)
        host.view.layer.addSublayer(stage)
        // A single even-odd outline keeps both sides and the extrusion in
        // register, including the thin silhouette at the two edge-on poses.
        let path = CGMutablePath()
        path.addEllipse(in: box.insetBy(dx: 1.0, dy: 1.0))
        path.addEllipse(in: box.insetBy(dx: 21.0, dy: 21.0))
        for cx: CGFloat in [75.0, 145.0] {
            path.addEllipse(in: CGRect(x: cx - 13.0, y: 76.0, width: 26.0, height: 30.0))
        }
        let arch = CGMutablePath()
        arch.move(to: CGPoint(x: 74.0, y: 139.0))
        arch.addCurve(to: CGPoint(x: 146.0, y: 139.0), control1: CGPoint(x: 91.0, y: 165.0), control2: CGPoint(x: 129.0, y: 165.0))
        path.addPath(arch.copy(strokingWithWidth: 20.0, lineCap: .round, lineJoin: .round, miterLimit: 1.0))
        func color(_ r: CGFloat, _ g: CGFloat, _ b: CGFloat) -> CGColor {
            return UIColor(red: r / 255.0, green: g / 255.0, blue: b / 255.0, alpha: 1.0).cgColor
        }
        let light = color(246, 222, 226)
        let cool = color(145, 157, 190)
        let neutral = color(166, 162, 178)
        let times = pose.map { NSNumber(value: $0.0 / 56.0) }
        func animate(_ layer: CALayer, _ path: String, _ values: [Any]) {
            let track = CAKeyframeAnimation(keyPath: path)
            track.values = values
            track.keyTimes = times
            track.duration = duration
            track.fillMode = .both
            track.isRemovedOnCompletion = false
            layer.add(track, forKey: path)
        }
        let edgeColors: [CGColor] = [color(177, 207, 250), color(255, 221, 223), color(128, 133, 165), color(112, 125, 157)]
        for slice in -13 ... 13 {
            let mask = CAShapeLayer()
            mask.path = path
            mask.fillRule = .evenOdd
            mask.bounds = box
            mask.position = pivot
            mask.contentsScale = window.screen.scale
            let z = CGFloat(slice) * 0.77
            if abs(slice) == 13 {
                mask.zPosition = z
                mask.fillColor = neutral
                rotor.addSublayer(mask)
                let colors = pose.map { sample -> CGColor in
                    let angle = sample.2
                    if angle <= 6.0 || angle >= 335.0 { return neutral }
                    if angle < 89.0 || (angle > 173.0 && angle < 270.0) { return light }
                    return cool
                }
                animate(mask, "fillColor", colors)
            } else {
                let edge = CAGradientLayer()
                edge.bounds = box
                edge.position = pivot
                edge.zPosition = z
                edge.colors = edgeColors
                edge.locations = [0.0, 0.37, 0.68, 1.0]
                edge.mask = mask
                rotor.addSublayer(edge)
            }
        }
        let centers = pose.map { sample -> NSValue in
            let amount = CGFloat((sample.1 - 19.0) / 201.0)
            return NSValue(cgPoint: CGPoint(x: anchor.x, y: anchor.y - 4.0 * scale * amount))
        }
        // Keep the original turn, but keep the icon beside the newly typed words.
        let scales = pose.map { sample -> NSNumber in
            let diameter = 19.0 + (sample.1 - 19.0) * (30.0 / 201.0)
            return NSNumber(value: diameter / Double(size) * Double(scale))
        }
        let angles = pose.map { NSNumber(value: $0.2 * Double.pi / 180.0) }
        animate(stage, "position", centers)
        animate(stage, "transform.scale", scales)
        animate(rotor, "transform.rotation.y", angles)
        let saved = button?.isHidden ?? false
        button?.isHidden = true
        DispatchQueue.main.asyncAfter(deadline: .now() + duration) { [weak button] in
            button?.isHidden = saved
            overlay.isHidden = true
            overlay.rootViewController = nil
        }
    }

    func keyboardSlide(duration: Double, delay: Double) {
        guard let chat = self.targets.currentChat, let window = chat.view.window else {
            self.log("command keyboardSlide: no chat")
            return
        }
        guard let keyboard = self.demoKeyboardFrame, keyboard.height > 1.0, keyboard.minY < window.bounds.height - 1.0 else {
            self.log("command keyboardSlide: no keyboard on screen (\(String(describing: self.demoKeyboardFrame)))")
            return
        }
        // V5.1: Simulator's out-of-process UIRemoteKeyboardWindow draws transparent in drawHierarchy;
        // prefer pixel-identical bundled keyboard-light.png from the clip folder when present.
        let container = chat.chatDisplayNode.inputPanelContainerNode.view
        let clip = UIView()
        clip.clipsToBounds = true
        clip.isUserInteractionEnabled = false
        clip.backgroundColor = UIColor(white: 0.92, alpha: 1.0)
        clip.frame = container.convert(keyboard, from: nil)
        let kbImagePath = (self.outputDirectory as NSString).appendingPathComponent("keyboard-light.png")
        // Remote keyboards cannot be snapshotted in this process. Reuse the keyboard
        // from this demo's own simulator recording, only at the same device scale.
        let args = ProcessInfo.processInfo.arguments
        var kbImage = UIImage(contentsOfFile: kbImagePath)
        if kbImage == nil, let profile = args.firstIndex(of: "--demo-profile"), args.indices.contains(profile + 1) {
            let profileFolder = URL(fileURLWithPath: args[profile + 1]).deletingLastPathComponent()
            let local = profileFolder.appendingPathComponent("keyboard-light.png")
            let url = FileManager.default.fileExists(atPath: local.path) ? local : profileFolder.appendingPathComponent("assets/keyboard-light.png")
            if let image = UIImage(contentsOfFile: url.path), let pixels = image.cgImage,
               abs(CGFloat(pixels.width) - keyboard.width * window.screen.scale) < 1.0,
               abs(CGFloat(pixels.height) - keyboard.height * window.screen.scale) < 1.0 {
                kbImage = image
            }
        }
        var kbSource = "snapshot"
        if let kbImg = kbImage {
            let iv = UIImageView(image: kbImg)
            iv.contentMode = .scaleToFill
            iv.frame = CGRect(origin: .zero, size: keyboard.size)
            clip.addSubview(iv)
            kbSource = "keyboard-light.png"
        } else {
            let snapshot = UIScreen.main.snapshotView(afterScreenUpdates: false)
            snapshot.frame = CGRect(origin: CGPoint(x: -keyboard.minX, y: -keyboard.minY), size: window.bounds.size)
            clip.addSubview(snapshot)
        }
        // under the input panel and the incoming input node (both inside the container's clipping node), over the history
        container.insertSubview(clip, at: 0)
        UIView.animate(withDuration: duration, delay: delay, options: [.curveEaseIn], animations: {
            clip.transform = CGAffineTransform(translationX: 0.0, y: keyboard.height)
        }, completion: { _ in
            clip.removeFromSuperview()
        })
        self.log("command keyboardSlide at \(self.round3(self.now)): keyboard \(keyboard) slides \(self.round3(duration)) s after \(self.round3(delay)) s (source=\(kbSource))")
    }

    /// `distance` (pt, stage 2: animated_emoji, DECISIONS 44): how far the conversation and the start travel; default the
    /// history's height. In a short chat or a bottom-region window that left an empty chat between the leaving content and
    /// the arriving start — set it to the height the window shows of the list, so the start follows right behind.
    func slideReset(duration: Double, distance distanceParam: Double? = nil, settleDelay: Double = 0.0) {
        guard let chat = self.targets.currentChat, let peerId = chat.chatLocation.peerId else {
            self.fail("slideReset: no chat on screen")
            return
        }
        let historyView = chat.chatDisplayNode.historyNode.view
        guard let superview = historyView.superview, let snapshot = historyView.snapshotView(afterScreenUpdates: false) else {
            self.fail("slideReset: no history to snapshot")
            return
        }
        // the history list is drawn turned by 180° (its view's transform): the snapshot takes the same transform, or it
        // would show the chat upside down
        let original = historyView.transform
        snapshot.bounds = historyView.bounds
        snapshot.center = historyView.center
        snapshot.transform = original
        snapshot.isUserInteractionEnabled = false
        superview.insertSubview(snapshot, aboveSubview: historyView)
        // Default distance to the visible cropped chat stack height (~505pt) rather than full 874pt screen height
        // so quick_replies / voice_to_text never show an 80-85% blank wallpaper void at loop midpoint.
        let visibleCropH = min(historyView.bounds.height, CGFloat(self.script.usefulHeight ?? 603.0) - 20.0)
        let rawDist = distanceParam.map { CGFloat($0) } ?? max(320.0, visibleCropH)
        let distance = (self.script.region == "bottom") ? rawDist : max(rawDist, visibleCropH)
        // V5.3: Hide historyView while Postbox deletes & reloads so it can NEVER bleed behind the transparent snapshot!
        historyView.isHidden = true
        historyView.transform = original.concatenating(CGAffineTransform(translationX: 0.0, y: distance))
        let start = self.now
        let visibleBefore = self.targets.visibleMessages().map { $0.id }
        let _ = (self.removePassMessages(peerIds: [peerId])
        |> deliverOnMainQueue).startStandalone(completed: { [weak self] in
            guard let self else {
                historyView.isHidden = false
                return
            }
            // voice_to_text: an open chat's history view kept deleted arrivals on screen although the database no
            // longer held them — a fresh view at the newest end, and the slide once the list shows none of the
            // session's messages (checked every frame, at most 12 frames)
            let reload = visibleBefore.contains(where: { Self.isSessionMessage($0) && $0.namespace != Namespaces.Message.Local && $0.id >= 1_900_000 })
            if reload {
                chat.chatDisplayNode.historyNode.demoReloadHistoryAtEnd()
            }
            func slide(attempt: Int) {
                let stale = self.targets.visibleMessages().filter { Self.isSessionMessage($0.id) }.map { $0.id.id }
                if reload && !stale.isEmpty && attempt < 12 && !self.isAborted {
                    Queue.mainQueue().after(1.0 / 60.0) {
                        slide(attempt: attempt + 1)
                    }
                    return
                }
                // V5.3: Atomically unhide historyView + attach render-server CABasicAnimation in one CATransaction
                CATransaction.begin()
                historyView.transform = original
                historyView.isHidden = false
                let effects = (chat.chatDisplayNode.subnodes ?? []).filter { String(describing: type(of: $0)).contains("StandaloneReactionAnimation") }.map { $0.view }
                let timing = CAMediaTimingFunction(name: .easeInEaseOut)
                let snapAnim = CABasicAnimation(keyPath: "transform.translation.y")
                snapAnim.fromValue = 0.0
                snapAnim.toValue = -distance
                snapAnim.duration = duration
                snapAnim.timingFunction = timing
                snapAnim.fillMode = .forwards
                snapAnim.isRemovedOnCompletion = false
                snapshot.layer.add(snapAnim, forKey: "demoSlideResetSnap")

                let histAnim = CABasicAnimation(keyPath: "transform.translation.y")
                histAnim.fromValue = distance
                histAnim.toValue = 0.0
                histAnim.duration = duration
                histAnim.timingFunction = timing
                histAnim.fillMode = .both
                histAnim.isRemovedOnCompletion = true
                historyView.layer.add(histAnim, forKey: "demoSlideResetHist")

                for effect in effects {
                    let effAnim = CABasicAnimation(keyPath: "transform.translation.y")
                    effAnim.fromValue = 0.0
                    effAnim.toValue = -distance
                    effAnim.duration = duration
                    effAnim.timingFunction = timing
                    effAnim.fillMode = .forwards
                    effAnim.isRemovedOnCompletion = false
                    effect.layer.add(effAnim, forKey: "demoSlideResetEff")
                }
                CATransaction.commit()
                Queue.mainQueue().after(duration + 0.02) {
                    snapshot.removeFromSuperview()
                    historyView.layer.removeAnimation(forKey: "demoSlideResetHist")
                    historyView.isHidden = false
                    historyView.transform = original
                    for effect in effects {
                        effect.layer.removeAnimation(forKey: "demoSlideResetEff")
                        effect.isHidden = true
                    }
                }
                self.log("command slideReset: the session's messages deleted\(reload ? ", the history reloaded" : ""), the slide starts \(self.round3((self.now - start) * 1000.0)) ms after the command (frames waited \(attempt), still visible \(stale), effects sliding \(effects.count))")
                Queue.mainQueue().after(duration + 0.4) { [weak self] in
                    guard let self else {
                        return
                    }
                    let visibleAfter = self.targets.visibleMessages().map { $0.id }
                    self.log("slideReset +\(self.round3(duration + 0.4)) s after the slide: visible \(visibleAfter.map { $0.id })")
                }
            }
            // A freshly reloaded list can still be animating the removal
            // of its rows even when none of their IDs is visible anymore.
            // Keep it concealed until the first photo has settled.
            if settleDelay > 0.0 {
                Queue.mainQueue().after(settleDelay) {
                    slide(attempt: 0)
                }
            } else {
                slide(attempt: 0)
            }
        })
    }

    /// A message the session added: a send (Local, or confirmed to 1_000_000 + its local id) or an arrival (1_900_000 up).
    static func isSessionMessage(_ id: EngineMessage.Id) -> Bool {
        return id.namespace == Namespaces.Message.Local || (id.namespace == Namespaces.Message.Cloud && id.id >= 1_000_000)
    }

    /// Logs which of `ids` the database holds now (a diagnostic).
    func logStoredMessages(_ label: String, ids: [EngineMessage.Id]) {
        let unique = Array(Set(ids))
        let _ = (self.context.engine.data.get(EngineDataMap(unique.map { TelegramEngine.EngineData.Item.Messages.Message(id: $0) }))
        |> deliverOnMainQueue).startStandalone(next: { [weak self] map in
            let stored = map.filter { $0.value != nil }.keys.map { $0.id }.sorted()
            self?.log("\(label): stored \(stored) of \(unique.map { $0.id }.sorted())")
        })
    }

    /// business_bots: arrival `index` of the profile's "arrivals" stored as the server would deliver it, a second apart
    /// before the session's send time (so the owner's reply sorts after them).
    /// `after` (effects): dated just after the session's fixed send time (an answer to a sent message) instead of
    /// just before it (business_bots' arrivals precede the sends).
    /// `now` (message_privacy): dated now — after the chat's sends so far, before the next one.
    func deliver(index: Int, after: Bool = false, now: Bool = false, unseen: Bool = false, cue: String? = nil) {
        let arrivals = TelegramOfflineDemo.arrivals
        guard index >= 0 && index < arrivals.count else {
            self.fail("deliver: no arrival \(index) (\(arrivals.count) in the profile)")
            return
        }
        let arrival = arrivals[index]
        guard let peerId = TelegramOfflineDemo.peerIdsByName[arrival.peer] else {
            self.fail("deliver: \(arrival.peer) is not a seeded peer")
            return
        }
        let botId = arrival.viaBusinessBot.flatMap { TelegramOfflineDemo.peerIdsByName[$0] }
        self.touchedPeerIds.insert(peerId)
        let base = TelegramOfflineDemo.fixedSendTimestamp ?? Int32(Date().timeIntervalSince1970)
        let timestamp = now ? (TelegramOfflineDemo.nextFixedSendTimestamp() ?? Int32(Date().timeIntervalSince1970)) : (after ? base + 1 + Int32(index) : base - Int32(arrivals.count - index))
        if arrival.effectId != nil || unseen, arrival.incoming, let interaction = self.targets.currentChat?.controllerInteraction {
            // wallpapers (unseen): a lone emoji plays its full-screen effect under the same rule
            // effects: an incoming message plays its effect once, when inside the chat's unread range and not yet seen;
            // the seeded chat has no read state to open that range, and the take's arrivals reuse the warm-up's ids
            // (deleted by its reset), which the chat marked as seen
            let key = UnreadMessageRangeKey(peerId: peerId, namespace: Namespaces.Message.Cloud)
            let range: Range<Int32> = 1_900_000 ..< (Int32.max - 1)
            if interaction.unreadMessageRange[key] != range {
                interaction.unreadMessageRange[key] = range
            }
            interaction.seenOneTimeAnimatedMedia = interaction.seenOneTimeAnimatedMedia.filter { !($0.peerId == peerId && $0.namespace == Namespaces.Message.Cloud && $0.id >= 1_900_000) }
        }
        let start = self.now
        let pass = self.messagePass
        if let cue { pass.inFlight.insert(cue) }
        let _ = (offlineDemoAddArrival(account: self.context.account, peerId: peerId, arrival: arrival, botId: botId, customEmojiIds: TelegramOfflineDemo.customEmojiFileIds, timestamp: timestamp)
        |> deliverOnMainQueue).startStandalone(next: { [weak self, weak pass] ids in
            guard let self, let pass, pass === self.messagePass, !self.didFinishPass else { return }
            pass.owned.formUnion(ids)
            if let cue {
                guard ids.count == 1 else {
                    self.fail("Expected one incoming message for \(cue)")
                    return
                }
                pass.inFlight.remove(cue)
                self.messageEvent("received", cue: cue, ids: Array(ids))
                self.timeline?.didComplete(cue, at: self.now)
            }
            self.log("command deliver \(index): ids \(ids.map { $0.id }), stored \(self.round3((self.now - start) * 1000.0)) ms after the command")
        })
    }

    private func voiceTranscriptionHint(_ params: [String: OfflineDemoScript.JSONValue]) {
        guard let button = try? self.targets.resolve("chat.message[0].transcribe"),
              let window = button.window else {
            self.log("voiceTranscriptionHint: missing button")
            return
        }
        let start = self.now
        let duration = params["duration"]?.doubleValue ?? 1.06
        let origin = button.center
        if params["liveButton"]?.boolValue == true {
            // Keep the real transcription component in its bubble, including
            // its theme, glyph and current appearance. Never hide or clone it.
            let emphasis = CAKeyframeAnimation(keyPath: "transform.scale")
            emphasis.values = [1.0, 1.21, 1.0]
            emphasis.keyTimes = [0, 0.39, 1]
            emphasis.timingFunctions = [CAMediaTimingFunction(controlPoints: 0.26, 0, 0.19, 1),
                                       CAMediaTimingFunction(controlPoints: 0.32, 0, 0.18, 1)]
            emphasis.duration = duration
            button.view.layer.add(emphasis, forKey: "offlineDemo.transcription.focus")
            self.log("voiceTranscriptionHint live button from \(origin) for \(duration) s")
            return
        }
        let destination = CGPoint(x: min(window.bounds.width - 79.0, origin.x + 70.0), y: origin.y - 56.0)
        let holder = CATransformLayer()
        holder.bounds = CGRect(x: 0.0, y: 0.0, width: 112.0, height: 78.0)
        holder.position = origin
        holder.zPosition = 900.0
        let path = UIBezierPath()
        path.move(to: CGPoint(x: 5.0, y: 42.0))
        path.addLine(to: CGPoint(x: 48.0, y: 42.0))
        path.move(to: CGPoint(x: 29.0, y: 23.0))
        path.addLine(to: CGPoint(x: 48.0, y: 42.0))
        path.addLine(to: CGPoint(x: 29.0, y: 61.0))
        path.move(to: CGPoint(x: 59.0, y: 71.0))
        path.addLine(to: CGPoint(x: 80.0, y: 8.0))
        path.addLine(to: CGPoint(x: 84.0, y: 8.0))
        path.addLine(to: CGPoint(x: 106.0, y: 71.0))
        path.move(to: CGPoint(x: 67.0, y: 51.0))
        path.addLine(to: CGPoint(x: 99.0, y: 51.0))
        func glyph(_ color: UIColor) -> CAShapeLayer {
            let shape = CAShapeLayer()
            shape.frame = holder.bounds
            shape.path = path.cgPath
            shape.fillColor = nil
            shape.strokeColor = color.cgColor
            shape.lineWidth = 10.0
            shape.lineCap = .round
            shape.lineJoin = .round
            return shape
        }
        let side = CAReplicatorLayer()
        side.frame = holder.bounds
        side.instanceTransform = CATransform3DMakeTranslation(0.0, 0.0, 0.55)
        side.instanceCount = 23
        side.zPosition = -6.0
        side.addSublayer(glyph(UIColor(red: 0.48, green: 0.22, blue: 0.82, alpha: 1.0)))
        holder.addSublayer(side)
        var surfaces: [CAGradientLayer] = []
        for z: CGFloat in [-6.4, 6.6] {
            let surface = CAGradientLayer()
            surface.frame = holder.bounds
            surface.zPosition = z
            surface.mask = glyph(.white)
            surface.startPoint = CGPoint(x: 0.0, y: 0.0)
            surface.endPoint = CGPoint(x: 1.0, y: 1.0)
            holder.addSublayer(surface)
            surfaces.append(surface)
        }
        holder.opacity = 0.0
        window.layer.addSublayer(holder)
        let previousAlpha = button.view.alpha
        func smooth(_ x: CGFloat) -> CGFloat {
            let v = min(1.0, max(0.0, x))
            return v * v * (3.0 - 2.0 * v)
        }
        self.animations.append((end: start + duration, update: { now in
            let t = CGFloat(min(1.0, max(0.0, (now - start) / duration)))
            // Face away around f95, then catch the light face-on at f114.
            // The last phase is the descent into the live button, not a
            // second sideways turn while the glyph shrinks.
            let lift = smooth(t / 0.234) * smooth((1.0 - t) / 0.344)
            let turn = smooth((t + 0.06) / 0.797)
            let angle = CGFloat.pi * 2.0 * turn
            let size = 0.20 + lift * 0.986
            let float = sin(CGFloat.pi * t) * sin(CGFloat.pi * 2.0 * t)
            var transform = CATransform3DIdentity
            transform.m34 = -1.0 / 560.0
            transform = CATransform3DScale(transform, size, size, size)
            transform = CATransform3DRotate(transform, angle, 0.0, 1.0, 0.0)
            let light = 0.075 * sin(angle * 1.7)
            let top = UIColor(red: 0.89 + light, green: 0.78 + light, blue: 1.0, alpha: 1.0)
            let base = UIColor(red: 0.63 + light, green: 0.37 + light, blue: 0.94, alpha: 1.0)
            CATransaction.begin()
            CATransaction.setDisableActions(true)
            holder.position = CGPoint(x: origin.x + (destination.x - origin.x) * lift - 5.0 * float, y: origin.y + (destination.y - origin.y) * lift + 5.0 * float)
            holder.transform = transform
            holder.opacity = Float(min(1.0, lift * 5.0))
            button.view.alpha = previousAlpha * (1.0 - min(1.0, lift * 5.0))
            for surface in surfaces {
                surface.colors = [top.cgColor, base.cgColor]
            }
            if t >= 0.998 {
                holder.removeFromSuperlayer()
                button.view.alpha = previousAlpha
            }
            CATransaction.commit()
        }))
        Queue.mainQueue().after(duration + 0.02) {
            holder.removeFromSuperlayer()
            button.view.alpha = previousAlpha
        }
        self.log("voiceTranscriptionHint from \(origin) for \(duration) s")
    }

    func setActivity(peerName: String, action: String) {
        guard let peerId = TelegramOfflineDemo.peerIdsByName[peerName] else {
            self.fail("setActivity: \(peerName) is not a seeded peer")
            return
        }
        let activity: PeerInputActivity?
        switch action {
        case "recordAudio", "recordingVoice", "voice":
            activity = .recordingVoice
        case "recordRound", "recordingInstantVideo", "round":
            activity = .recordingInstantVideo
        case "typing", "typingText":
            activity = .typingText
        default:
            activity = nil
        }
        self.context.account.offlineDemoSetPeerActivity(peerId: peerId, activity: activity)
        self.log("command setActivity \(peerName) \(action) at \(self.round3(self.now))")
    }

    /// voice_to_text: `peerName`'s `emoji` on the newest outgoing message on screen, stored as the server's update
    /// would (one reactor, unseen): the open chat plays the reaction's own effect.
    func addReaction(emoji: String, from peerName: String, big: Bool) {
        guard let peerId = TelegramOfflineDemo.peerIdsByName[peerName] else {
            self.fail("addReaction: \(peerName) is not a seeded peer")
            return
        }
        guard let message = self.targets.visibleMessages().first(where: { entry in
            guard let item = entry.node.item else {
                return false
            }
            return !EngineMessage(item.message).flags.contains(.Incoming)
        }) else {
            self.fail("addReaction: no outgoing message on screen")
            return
        }
        let start = self.now
        let _ = (offlineDemoAddIncomingReaction(account: self.context.account, messageId: message.id, emoji: emoji, from: peerId, isLarge: big)
        |> deliverOnMainQueue).startStandalone(next: { [weak self] found in
            guard let self else {
                return
            }
            self.log("command addReaction \(emoji) from \(peerName) on \(message.id.id): \(found ? "stored" : "NOT FOUND") \(self.round3((self.now - start) * 1000.0)) ms after the command")
        })
    }

    // MARK: - infinite_reactions

    static var reactionsSnapshot: (ids: [EngineMessage.Id], attributes: [EngineMessage.Id: ReactionsMessageAttribute])?
    /// gifts: the screen on top at t 0 (popToStart returns to it).
    static weak var startController: ViewController?
    private static var stagedGiftPeer: ViewController?
    private static var stagedGiftStore: ViewController?
    private func stageGiftPage(_ controller: ViewController) {
        _ = controller.view
        if let layout = OfflineDemoScriptRunner.startController?.currentlyAppliedLayout {
            controller.view.frame = CGRect(origin: .zero, size: layout.size)
            controller.containerLayoutUpdated(layout, transition: .immediate)
            controller.view.layoutIfNeeded()
        }
    }

    /// The loaded message of the current chat whose text starts with `prefix` (not only the visible ones).
    private func loadedMessageId(prefix: String) -> EngineMessage.Id? {
        guard let view = self.targets.currentChat?.chatDisplayNode.historyNode.originalHistoryView else {
            return nil
        }
        for entry in view.entries.reversed() where entry.message.text.hasPrefix(prefix) {
            return entry.message.id
        }
        return nil
    }

    func scrollReactionPanel(section: String, duration: Double, easing: String, offset: CGFloat = 0.0) {
        var pager: EmojiPagerContentComponent.View?
        let windows = UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.flatMap { $0.windows }
        for window in windows.reversed() where pager == nil {
            pager = OfflineDemoTargets.views(in: window, where: { $0 is EmojiPagerContentComponent.View && $0.window != nil }).last as? EmojiPagerContentComponent.View
        }
        guard let pager else {
            self.fail("scrollReactionPanel: no reaction panel on screen")
            return
        }
        guard var target = pager.demoGroupOffset(title: section) else {
            self.fail("scrollReactionPanel: no section \(section)")
            return
        }
        let scrollView = pager.demoScrollView
        // emoji_status: params.offset pt past the section's top (clamped to the content)
        target = max(0.0, min(target + offset, scrollView.contentSize.height - scrollView.bounds.height))
        let start = scrollView.contentOffset.y
        let startTime = self.now
        let curve = OfflineDemoFinger.Easing(rawValue: easing) ?? .easeInOut
        let duration = max(duration, 1.0 / 60.0)
        self.animations.append((end: startTime + duration, update: { now in
            let progress = curve.apply(min(1.0, max(0.0, (now - startTime) / duration)))
            scrollView.setContentOffset(CGPoint(x: scrollView.contentOffset.x, y: start + (target - start) * CGFloat(progress)), animated: false)
        }))
        self.log("command scrollReactionPanel \(section): \(self.round1(start)) -> \(self.round1(target)) over \(duration) s")
    }

    func addReactions(_ params: [String: OfflineDemoScript.JSONValue]) {
        let prefix = params["message"]?.stringValue ?? ""
        guard let messageId = self.loadedMessageId(prefix: prefix) else {
            self.fail("addReactions: no loaded message starting with \(prefix)")
            return
        }
        var items: [(value: MessageReaction.Reaction, count: Int32, reactor: EnginePeer.Id?)] = []
        for entry in params["reactions"]?.arrayValue ?? [] {
            guard case let .object(object) = entry else {
                continue
            }
            let value: MessageReaction.Reaction
            if let name = object["customEmoji"]?.stringValue, let reaction = OfflineDemoTargets.demoTagReaction(name) {
                value = reaction
            } else if let emoji = object["emoji"]?.stringValue {
                value = .builtin(emoji)
            } else {
                self.log("addReactions: an entry without a known customEmoji / emoji")
                continue
            }
            let reactor = object["reactor"]?.stringValue.flatMap { TelegramOfflineDemo.peerIdsByName[$0] }
            items.append((value, Int32(object["count"]?.doubleValue ?? 1.0), reactor))
        }
        let _ = offlineDemoAddReactions(account: self.context.account, messageId: messageId, reactions: items).start()
        self.log("command addReactions \(prefix.prefix(16)) id \(messageId.id): \(items.count)")
    }

    func snapshotReactions(prefixes: [String]) {
        let ids = prefixes.compactMap { self.loadedMessageId(prefix: $0) }
        let _ = (offlineDemoSnapshotReactions(account: self.context.account, messageIds: ids)
        |> deliverOnMainQueue).start(next: { [weak self] attributes in
            OfflineDemoScriptRunner.reactionsSnapshot = (ids, attributes)
            self?.log("command snapshotReactions: \(ids.count) of \(prefixes.count) messages, \(attributes.count) with reactions")
        })
    }

    private static var demoEffectFrames: [String: (frames: [CGImage], fps: Double)] = [:]
    private static var demoEffectPending = Set<String>()

    private func warmEffect(path: String, pixelSize: CGSize) {
        if !OfflineDemoScriptRunner.demoEffectPending.contains(path) {
            OfflineDemoScriptRunner.demoEffectPending.insert(path)
            let started = CACurrentMediaTime()
            let size = CGSize(width: floor(pixelSize.width), height: floor(pixelSize.height))
            DispatchQueue.global(qos: .utility).async { [weak self] in
                var rendered: [CGImage] = []
                var fps = 60.0
                if let data = try? Data(contentsOf: URL(fileURLWithPath: path)), let instance = makeLottieInstance(data: TGGUnzipData(data, 32 * 1024 * 1024) ?? data, fitzModifier: .none, colorReplacements: nil) {
                    fps = Double(max(1, instance.frameRate))
                    for index in 0 ..< Int(instance.frameCount) {
                        guard let context = DrawingContext(size: size, scale: 1.0, opaque: false, clear: true) else {
                            rendered = []
                            break
                        }
                        instance.renderFrame(with: Int32(index), into: context.bytes.assumingMemoryBound(to: UInt8.self), width: Int32(size.width), height: Int32(size.height), bytesPerRow: Int32(context.bytesPerRow))
                        guard let image = context.generateImage()?.cgImage else {
                            rendered = []
                            break
                        }
                        rendered.append(image)
                    }
                }
                let frames = rendered
                let frameRate = fps
                DispatchQueue.main.async {
                    OfflineDemoScriptRunner.demoEffectPending.remove(path)
                    if !frames.isEmpty {
                        OfflineDemoScriptRunner.demoEffectFrames[path] = (frames, frameRate)
                    }
                    self?.log("effect: \((path as NSString).lastPathComponent) prerendered \(frames.count) frames \(Int(size.width))x\(Int(size.height)) at \(Int(frameRate)) fps in \(Int((CACurrentMediaTime() - started) * 1000.0)) ms")
                }
            }
        }
    }

    private func playWarmedEffect(_ entry: (frames: [CGImage], fps: Double)) -> (CALayer, Double) {
        // Handing CA 180 images at once stalls the display link
        // at precisely the moment the bubble enters. Reuse the
        // warmed frames on the same display clock as scrolling.
        let layer = CALayer()
        layer.contentsGravity = .resizeAspect
        layer.contents = entry.frames[0]
        let start = self.now
        let duration = Double(entry.frames.count) / entry.fps
        var previous = 0
        self.animations.append((end: start + duration, update: { [weak layer] now in
            guard let layer else { return }
            let frame = min(entry.frames.count - 1, max(0, Int(((now - start) * entry.fps).rounded())))
            guard frame != previous else { return }
            previous = frame
            CATransaction.begin()
            CATransaction.setDisableActions(true)
            layer.contents = entry.frames[frame]
            CATransaction.commit()
        }))
        return (layer, duration)
    }

    func installEffectPrerender() {
        ChatSendMessageContextScreenDemo.previewEffect = nil
        if self.script.warmup && self.script.beats.contains(where: { $0.cue?.tracksEffect == true }) {
            ChatSendMessageContextScreenDemo.previewEffect = { [weak self] path, pixelSize in
                guard let self, !self.didFinishPass else { return nil }
                let entry = OfflineDemoScriptRunner.demoEffectFrames[path]
                self.log("previewEffect " + self.jsonLine(["at": self.round3(self.now),
                    "frames": entry?.frames.count ?? 0, "fps": entry?.fps ?? 0.0]))
                if let entry, !entry.frames.isEmpty {
                    return self.playWarmedEffect(entry)
                }
                if self.isWarmUp {
                    self.warmEffect(path: path, pixelSize: pixelSize)
                } else {
                    self.fail("Effect preview was not warmed")
                }
                return nil
            }
        }
        ChatMessageItemView.offlineDemoEffectLayer = { [weak self] path, pixelSize in
            // A tracked effect belongs to a single live message. Register its
            // actual first frame, even when warm-up is using the stock renderer.
            if let self, let cue = self.messagePass.awaitingEffect, !self.didFinishPass {
                let entry = OfflineDemoScriptRunner.demoEffectFrames[path]
                self.messagePass.awaitingEffect = nil
                self.messagePass.playing.insert(cue)
                self.log("playback " + self.jsonLine(["id": cue, "at": self.round3(self.now),
                    "frames": entry?.frames.count ?? 0, "fps": entry?.fps ?? 0.0]))
                if let entry, !entry.frames.isEmpty {
                    return self.playWarmedEffect(entry)
                } else if !self.isWarmUp {
                    self.fail("Effect was not warmed for \(cue)")
                    return nil
                }
            }
            if let entry = OfflineDemoScriptRunner.demoEffectFrames[path], !entry.frames.isEmpty {
                let count = entry.frames.count
                let layer = CALayer()
                layer.contentsGravity = .resizeAspect
                layer.contents = entry.frames[0]
                let animation = CAKeyframeAnimation(keyPath: "contents")
                animation.values = entry.frames
                animation.keyTimes = (0 ... count).map { NSNumber(value: Double($0) / Double(count)) }
                animation.calculationMode = .discrete
                animation.duration = Double(count) / entry.fps
                animation.fillMode = .forwards
                animation.isRemovedOnCompletion = false
                // key k from half a frame before the k-th vsync after this one (as the render-server stickers): a begin
                // at the commit's arbitrary phase let the 60 Hz keys alias against the refresh — one key shown twice
                // and the next skipped (take ef_ios_s2_5: holds f241, f601). The first composite shows key 0.
                if let displayLink = self?.displayLink {
                    animation.beginTime = displayLink.targetTimestamp - 0.5 / 60.0
                }
                layer.add(animation, forKey: "demoEffect")
                self?.log("effect: \((path as NSString).lastPathComponent) from \(count) prerendered frames at \(Int(entry.fps)) fps")
                return (layer, animation.duration)
            }
            self?.warmEffect(path: path, pixelSize: pixelSize)
            return nil
        }
        self.log("command prerenderEffects: armed")
    }

    func peerColorStudioIn(_ params: [String: OfflineDemoScript.JSONValue]) {
        let name = params["peer"]?.stringValue ?? ""
        guard let peerId = TelegramOfflineDemo.peerIdsByName[name], let chat = self.targets.currentChat else {
            self.fail("studioIn: no chat or no peer \(name)")
            return
        }
        let ids = TelegramOfflineDemo.customEmojiFileIds
        let studio = OfflineDemoPeerColorStudio(
            context: self.context,
            chat: chat,
            peerId: peerId,
            messagePrefix: params["message"]?.stringValue ?? "",
            namePatterns: (params["namePatterns"]?.arrayValue ?? []).compactMap { $0.stringValue.flatMap { ids[$0] } },
            profilePatterns: (params["profilePatterns"]?.arrayValue ?? []).compactMap { $0.stringValue.flatMap { ids[$0] } },
            log: { [weak self] text in self?.log(text) }
        )
        OfflineDemoPeerColorStudio.current = studio
        let cardBottom = CGFloat(params["profileCardBottom"]?.doubleValue ?? 587.0)
        studio.openProfile = { [weak self, weak studio, weak chat] in
            guard let self, let studio, let navigationController = self.navigationController else {
                return
            }
            let _ = (self.context.engine.data.get(TelegramEngine.EngineData.Item.Peer.Peer(id: peerId))
            |> deliverOnMainQueue).start(next: { [weak self, weak studio] peer in
                let _ = Task<Void, Never> { @MainActor [weak self, weak studio, weak chat] in
                    guard let self, let studio, let peer, let controller = await self.context.sharedContext.makePeerInfoController(context: self.context, updatedPresentationData: nil, peer: peer, mode: .generic, avatarInitiallyExpanded: false, fromChat: false, requestsContext: nil) else {
                        return
                    }
                    // stage 2 (DECISIONS 58): the chat's bar slides with the chat, under the studio (no morph above it)
                    chat?.demoSlidesNavigationBar = true
                    navigationController.pushViewController(controller)
                    studio.showProfileCard(in: controller, cardBottom: cardBottom, delay: 0.2)
                    self.log("studio: profile pushed")
                }
            })
        }
        studio.studioIn(cardBottom: CGFloat(params["cardBottom"]?.doubleValue ?? 587.0), zoom: CGFloat(params["zoom"]?.doubleValue ?? 1.35), zoomCenterY: CGFloat(params["zoomCenterY"]?.doubleValue ?? 230.0))
        self.log("command studioIn \(name)")
    }

    func pullReactionBar(distance: CGFloat, duration: Double) {
        var bar: ReactionContextNode?
        let windows = UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.flatMap { $0.windows }
        for window in windows.reversed() where bar == nil {
            if let view = OfflineDemoTargets.views(in: window, where: { $0.asyncdisplaykit_node is ReactionContextNode && $0.window != nil }).last {
                bar = view.asyncdisplaykit_node as? ReactionContextNode
            }
        }
        guard let bar else {
            self.fail("pullReactionBar: no reaction bar on screen")
            return
        }
        let startTime = self.now
        let duration = max(duration, 1.0 / 60.0)
        var expanded = false
        self.animations.append((end: startTime + duration, update: { [weak bar] now in
            guard let bar, !expanded else {
                return
            }
            let progress = min(1.0, max(0.0, (now - startTime) / duration))
            let eased = OfflineDemoFinger.Easing.easeInOut.apply(progress)
            bar.updateExtension(distance: distance * CGFloat(eased))
            if progress >= 1.0 {
                expanded = true
                bar.expand()
            }
        }))
        self.log("command pullReactionBar \(distance) pt over \(duration) s")
    }

    func resetReactions() {
        guard let snapshot = OfflineDemoScriptRunner.reactionsSnapshot else {
            self.log("command resetReactions: no snapshot")
            return
        }
        let _ = offlineDemoRestoreReactions(account: self.context.account, messageIds: snapshot.ids, snapshot: snapshot.attributes).start()
        self.log("command resetReactions: \(snapshot.ids.count) messages")
    }

    /// business_bots (V4): native iOS navigation pop back to a fresh Chatbots screen (instead of an ugly linear
    /// cross-fade). Inserts `fresh` directly under `previous`, then executes `popViewController(animated: true)`.
    func returnToStart(fade: Double, drift: Double) {
        guard let navigationController = self.navigationController else {
            self.fail("returnToStart: no navigation")
            return
        }
        let context = self.context
        let start = self.now
        let _ = (context.sharedContext.makeChatbotSetupScreenInitialData(context: context)
        |> take(1)
        |> deliverOnMainQueue).startStandalone(next: { [weak self, weak navigationController] data in
            guard let self, let navigationController else {
                return
            }
            let fresh = context.sharedContext.makeChatbotSetupScreen(context: context, initialData: data)
            let previous = navigationController.viewControllers.last as? ViewController
            var controllers = navigationController.viewControllers
            if let root = controllers.first, let previous {
                controllers = [root, fresh, previous]
            } else if let previous {
                controllers = [fresh, previous]
            } else {
                controllers = [fresh]
            }
            navigationController.setViewControllers(controllers, animated: false)
            DispatchQueue.main.async {
                let _ = navigationController.popViewController(animated: true)
            }
            self.log("command returnToStart (native pop): fresh Chatbots \(self.round3((self.now - start) * 1000.0)) ms after command (legacy fade=\(fade), drift=\(drift))")
        })
    }

    private func isComposerTypeTarget(_ target: OfflineDemoScript.Point?) -> Bool {
        guard let target else {
            return true
        }
        if case .target("composer.input") = target {
            return true
        }
        return false
    }

    /// The two keyboard demonstrations keep a visible insertion point. TextKit
    /// provides its real position even for the thin spaces before custom emoji.
    /// A non-interactive subview keeps the system keyboard and selection state
    /// unchanged as the glyphs arrive. The view never enters outgoing snapshots.
    private weak var demoTypingCaret: UIView?

    private func demoShowTypingCaret(textView: UITextView, clip: UIView, color: UIColor, priorLength: Int, stagger: Double, glyph: Double) {
        let text = (textView.text ?? "") as NSString
        guard text.length > priorLength else { return }
        var stops: [CGPoint] = []
        var cursor = priorLength
        var height: CGFloat = 21.0
        while cursor <= text.length {
            guard let position = textView.position(from: textView.beginningOfDocument, offset: cursor) else { return }
            let frame = textView.convert(textView.caretRect(for: position), to: clip)
            guard frame.midX.isFinite, frame.midY.isFinite, frame.height > 0.0 else { return }
            height = min(22.0, max(18.0, frame.height))
            stops.append(CGPoint(x: min(clip.bounds.maxX - 1.0, frame.minX + 1.0), y: frame.midY))
            if cursor == text.length { break }
            cursor = NSMaxRange(text.rangeOfComposedCharacterSequence(at: cursor))
        }
        guard let final = stops.last else { return }
        let caret = UIView(frame: CGRect(x: 0.0, y: 0.0, width: 2.0, height: height))
        caret.isUserInteractionEnabled = false
        caret.layer.cornerRadius = 1.0
        caret.backgroundColor = color
        caret.center = final
        clip.addSubview(caret)
        self.demoTypingCaret = caret

        // Keep pace with the front of the roll-in. A leading slash survives
        // appending the shortcut and should not fade out between the two beats.
        let interval = max(1.0 / 60.0, stagger)
        let launch = max(0.0, glyph * 0.36 - interval)
        if stops.count > 2 {
            let slide = CAKeyframeAnimation(keyPath: "position")
            slide.values = stops.map { NSValue(cgPoint: $0) }
            slide.duration = interval * Double(stops.count - 1)
            slide.beginTime = caret.layer.convertTime(CACurrentMediaTime(), from: nil) + launch
            slide.fillMode = .backwards
            slide.calculationMode = .linear
            caret.layer.add(slide, forKey: "typedCaret")
        }
        if priorLength == 0 {
            let appear = CABasicAnimation(keyPath: "opacity")
            appear.fromValue = 0.0
            appear.toValue = 1.0
            appear.duration = 0.075
            appear.fillMode = .backwards
            appear.beginTime = caret.layer.convertTime(CACurrentMediaTime(), from: nil) + max(launch, 0.038)
            caret.layer.add(appear, forKey: "showCaret")
        }
        self.demoArmCaretBlink(caret, after: launch + interval * Double(stops.count - 1))
    }

    private func demoArmCaretBlink(_ caret: UIView, after delay: Double) {
        let blink = CAKeyframeAnimation(keyPath: "opacity")
        blink.keyTimes = [0, 0.39, 0.49, 0.89, 1.0]
        blink.values = [1.0, 1.0, 0.0, 0.0, 1.0]
        blink.duration = 1.0
        blink.beginTime = caret.layer.convertTime(CACurrentMediaTime(), from: nil) + delay
        blink.repeatCount = .infinity
        caret.layer.add(blink, forKey: "blinkCaret")
    }

    private func demoAdvanceEmojiCaret(_ textView: UITextView) {
        guard let caret = self.demoTypingCaret else { return }
        // The live inline emoji is revealed at 237 ms, while the travelling
        // copy covers the final few points of its flight.
        caret.layer.removeAnimation(forKey: "blinkCaret")
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.194) { [weak self, weak caret, weak textView] in
            guard let self, let caret, let clip = caret.superview, let textView, textView.window != nil else { return }
            let rect = textView.convert(textView.caretRect(for: textView.endOfDocument), to: clip)
            let target = CGPoint(x: min(clip.bounds.maxX - 1.0, rect.minX + 1.0), y: rect.midY)
            UIView.animate(withDuration: 0.084, delay: 0.0, options: [.curveEaseOut, .beginFromCurrentState], animations: {
                caret.center = target
            }, completion: nil)
            self.demoArmCaretBlink(caret, after: 0.084)
        }
    }

    private var rollInGeneration: Int = 0

    private func clearComposerRollInOverlays(bumpGeneration: Bool = true) {
        self.demoTypingCaret?.removeFromSuperview()
        if bumpGeneration {
            self.rollInGeneration += 1
        }
        guard let panel = self.targets.currentChat?.chatDisplayNode.textInputPanelNode else {
            return
        }
        if panel.offlineDemoTypingLines != nil, self.script.feature != "business_links" {
            panel.offlineDemoTypingLines = nil
            panel.updateHeight(true)
        }
        for subview in panel.textInputNodeClippingContainer.subviews where subview is OfflineDemoRollInTextView {
            subview.removeFromSuperview()
        }
        panel.richTextInputNode?.inputView.alpha = 1.0
    }

    private func launchFlyingEmojiSnapshot(from sourceCenter: CGPoint, in window: UIWindow) {
        guard let panel = self.targets.currentChat?.chatDisplayNode.textInputPanelNode,
              let inputView = panel.richTextInputNode?.inputView,
              let textView = self.findTextView(in: inputView) else {
            return
        }
        self.demoAdvanceEmojiCaret(textView)
        // Reuse the selected item's transparent animation surface. A screen crop carries
        // wallpaper, neighboring cells and the selection tint along the entire path.
        guard let chat = self.targets.currentChat else { return }
        func selectedLayer(_ root: CALayer) -> EmojiKeyboardItemLayer? {
            if root.isHidden || root.opacity < 0.01 { return nil }
            if let tile = root as? EmojiKeyboardItemLayer, tile.contents != nil {
                let rect = tile.convert(tile.bounds, to: window.layer)
                if abs(rect.midX - sourceCenter.x) < 3 && abs(rect.midY - sourceCenter.y) < 3 {
                    return tile
                }
            }
            for sub in root.sublayers ?? [] {
                if let item = selectedLayer(sub) { return item }
            }
            return nil
        }
        guard let item = selectedLayer(chat.view.layer) else {
            self.log("emoji flight: no visible animation surface")
            return
        }
        let tileSize = item.convert(item.bounds, to: window.layer).size
        // A tap inserts its attachment on touch-up. Let TextKit decide
        // which line it occupies, then mirror that exact animation surface
        // until it lands. A caret measured on touch-down predates wrapping.
        func attachments(in root: UIView) -> [EmojiTextAttachmentView] {
            if let emoji = root as? EmojiTextAttachmentView { return [emoji] }
            return root.subviews.flatMap { attachments(in: $0) }
        }
        let existing = Set(attachments(in: inputView).map { ObjectIdentifier($0) })
        let start = self.now
        let travel = 0.30 * self.script.nativeDurationScale
        let limit = start + travel * 0.55
        var launched = false
        self.animations.append((end: limit, update: { [weak self, weak inputView, weak window] now in
            guard !launched, let self, let inputView, let window else { return }
            let inserted = attachments(in: inputView).filter { !existing.contains(ObjectIdentifier($0)) }
            guard let emoji = inserted.last, emoji.window === window, !emoji.bounds.isEmpty else {
                if now >= limit {
                    self.fail("emoji flight: no attachment after the tile tap")
                }
                return
            }
            launched = true
            self.flyEmoji(emoji, from: sourceCenter, size: tileSize, in: window, duration: max(0.12, travel - (now - start)))
        }))
    }

    private func flyEmoji(_ emoji: EmojiTextAttachmentView, from sourceCenter: CGPoint, size tileSize: CGSize, in window: UIWindow, duration: Double) {
        let landing = emoji.convert(emoji.bounds, to: window)
        let targetCenter = CGPoint(x: landing.midX, y: landing.midY)
        let snap = UIView(frame: CGRect(origin: .zero, size: tileSize))
        snap.center = sourceCenter
        snap.layer.contentsScale = emoji.contentLayer.contentsScale
        snap.layer.contentsGravity = .resizeAspect
        snap.isUserInteractionEnabled = false
        snap.layer.zPosition = 500.0
        window.addSubview(snap)
        let previousAlpha = emoji.alpha
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        emoji.alpha = 0
        emoji.contentLayer.mirrorLayer = snap.layer
        CATransaction.commit()
        self.log("emoji flight: attachment at \(targetCenter)")
        let control = CGPoint(
            x: targetCenter.x + (sourceCenter.x - targetCenter.x) * 0.19,
            y: targetCenter.y + max(31.0, (sourceCenter.y - targetCenter.y) * 0.24)
        )
        let path = UIBezierPath()
        path.move(to: sourceCenter)
        path.addQuadCurve(to: targetCenter, controlPoint: control)

        let pos = CAKeyframeAnimation(keyPath: "position")
        pos.path = path.cgPath
        pos.duration = duration
        pos.timingFunction = CAMediaTimingFunction(controlPoints: 0.26, 0.13, 0.49, 1.0)
        pos.fillMode = .forwards
        pos.isRemovedOnCompletion = false

        let scale = CAKeyframeAnimation(keyPath: "transform.scale")
        scale.values = [1.0, 1.96, NSNumber(value: Double(landing.width / max(1.0, tileSize.width)))]
        scale.keyTimes = [0.0, 0.48, 1.0]
        scale.duration = duration
        scale.timingFunction = CAMediaTimingFunction(name: .easeOut)
        scale.fillMode = .forwards
        scale.isRemovedOnCompletion = false

        CATransaction.begin()
        CATransaction.setCompletionBlock { [weak self, weak emoji, weak window] in
            CATransaction.begin()
            CATransaction.setDisableActions(true)
            emoji?.contentLayer.mirrorLayer = nil
            emoji?.alpha = previousAlpha
            snap.removeFromSuperview()
            CATransaction.commit()
            guard let self, let emoji, let window, emoji.window === window else { return }
            let final = emoji.convert(emoji.bounds, to: window)
            let error = hypot(final.midX - targetCenter.x, final.midY - targetCenter.y)
            self.log("emojiLanding " + self.jsonLine(["at": self.round3(self.now), "errorPt": self.round1(error), "x": self.round1(final.midX), "y": self.round1(final.midY)]))
        }
        snap.layer.add(pos, forKey: "demoEmojiFlyPos")
        snap.layer.add(scale, forKey: "demoEmojiFlyScale")
        CATransaction.commit()
    }

    private func installSyncBar() {
        self.removeSyncBar()
        guard let scene = UIApplication.shared.connectedScenes.compactMap({ $0 as? UIWindowScene }).first else {
            return
        }
        let screenBounds = UIScreen.main.bounds
        let isBottomRegion = (self.script.region ?? "top") == "bottom"
        let y: CGFloat = isBottomRegion ? 4.0 : (screenBounds.height - 16.0)
        let barWindow = UIWindow(windowScene: scene)
        barWindow.frame = CGRect(x: 8.0, y: y, width: 64.0, height: 12.0)
        barWindow.windowLevel = UIWindow.Level.statusBar + 200.0
        barWindow.isUserInteractionEnabled = false
        barWindow.backgroundColor = .clear
        let vc = UIViewController()
        vc.view.backgroundColor = .clear
        let bar = UIView(frame: CGRect(x: 0.0, y: 0.0, width: 64.0, height: 12.0))
        bar.backgroundColor = UIColor.black
        bar.isUserInteractionEnabled = false
        vc.view.addSubview(bar)
        barWindow.rootViewController = vc
        barWindow.isHidden = false
        self.syncBarWindow = barWindow
        self.syncBarView = bar
    }

    private func removeSyncBar() {
        self.syncBarWindow?.isHidden = true
        self.syncBarWindow = nil
        self.syncBarView = nil
    }

    private func findTextView(in view: UIView) -> UITextView? {
        if let textView = view as? UITextView {
            return textView
        }
        for subview in view.subviews {
            if let found = self.findTextView(in: subview) {
                return found
            }
        }
        return nil
    }

    private func open(_ beat: OfflineDemoScript.Beat, index: Int, scheduled: Double) {
        guard let screen = beat.screen else {
            self.fail("beat \(index): open needs a screen")
            return
        }
        var scroll: OfflineDemoScript.Scroll?
        if let value = beat.params?["scroll"] {
            if let number = value.doubleValue, case .number = value {
                scroll = .points(number)
            } else if let name = value.stringValue {
                scroll = .named(name)
            }
        }
        let path = beat.params?["path"]?.arrayValue?.compactMap { $0.stringValue }
        self.logBeat(beat, index: index, scheduled: scheduled, actual: self.now, fields: ["screen": screen])
        if screen == "settings", beat.cue?.stage != nil, let scroll,
           let profile = self.rootController?.accountSettingsController as? PeerInfoScreenImpl {
            // Restore the underlying screen before it slides back into view.
            self.applyProfileScroll(profile, scroll)
        }
        let turn = beat.params?["storyTurn"]?.stringValue
        let animated = turn == nil && (beat.params?["animated"]?.boolValue ?? true)
        if let turn {
            guard self.storyTurn == nil, let outgoing = self.targets.topController,
                  let navigation = self.navigationController, let id = beat.cue?.id,
                  let height = self.script.usefulHeight, turn == "next" || turn == "previous",
                  let transition = OfflineDemoStoryTurn(controller: outgoing, navigation: navigation, height: CGFloat(height)) else {
                self.fail("beat \(index): no live pair for a Stories transition")
                return
            }
            self.storyTurn = transition
            let move = beat.motion?.move
            let duration = move?.duration ?? (0.4 * self.script.nativeDurationScale)
            transition.prepare(controller: outgoing, backwards: turn == "previous", duration: duration, move: move, started: { [weak self] in
                guard let self else { return }
                self.log("storyTurn " + self.jsonLine(["id": id, "direction": turn, "at": self.round3(self.now), "duration": duration]))
            }, completed: { [weak self, weak transition] finished in
                guard let self, let transition, self.storyTurn === transition else { return }
                self.storyTurn = nil
                if !finished { self.fail("beat \(index): story transition interrupted") }
            })
        }
        if screen == "resumeSettings" {
            guard let restore = self.restoreScreen else {
                self.fail("no saved settings controller")
                return
            }
            self.restoreScreen = nil
            restore(animated)
            self.log("navigation " + self.jsonLine(["id": beat.cue?.id ?? "", "screen": screen, "at": self.round3(self.now)]))
            return
        }
        if beat.params?["remember"]?.boolValue == true, let navigation = self.navigationController {
            let stack = navigation.viewControllers
            self.restoreScreen = { [weak navigation] animated in
                navigation?.setViewControllers(stack, animated: animated)
            }
        }
        let stage = self.stage
        stage.navigatingScreen(true)
        self.navigate(screen: screen, peer: beat.peer ?? beat.params?["peer"]?.stringValue, folder: beat.folder ?? beat.params?["folder"]?.stringValue, path: path, scroll: scroll, animated: animated, settle: 0.0) { [weak self, weak stage] ok in
            guard let stage, self?.stage === stage else { return }
            stage.navigatingScreen(false)
            if let self, ok, beat.cue?.stage != nil {
                self.log("navigation " + self.jsonLine(["id": beat.cue?.id ?? "", "screen": screen, "at": self.round3(self.now)]))
            }
            if !ok {
                self?.fail("beat \(index): could not open \(screen)")
            }
        }
    }

    /// The navigation bar's back control: a real (unrecorded unless `hidden: false`) tap on it, or the pop itself
    /// when the screen on top has no back button (a sheet is dismissed).
    private func back(_ beat: OfflineDemoScript.Beat, index: Int, scheduled: Double) {
        if let resolved = try? self.point(.target("nav.back"), key: "\(index)") {
            let touch = OfflineDemoSyntheticTouch(at: resolved.center, in: resolved.window)
            let actual = self.now
            touch.begin()
            self.fingers.append(OfflineDemoFinger(touch: touch, start: actual, hold: 0.08))
            self.logBeat(beat, index: index, scheduled: scheduled, actual: actual, fields: ["x": self.round1(resolved.center.x), "y": self.round1(resolved.center.y), "kind": resolved.kind])
            if beat.hidden == false && !self.isWarmUp {
                self.taps.append(["t": self.round3(actual), "x": self.round1(resolved.center.x), "y": self.round1(resolved.center.y), "kind": "tap"])
            }
            return
        }
        self.logBeat(beat, index: index, scheduled: scheduled, actual: self.now, fields: ["kind": "programmatic"])
        if let top = self.targets.topController, top.navigationController == nil || top.presentingViewController != nil {
            top.dismiss(completion: nil)
        } else {
            let _ = self.navigationController?.popViewController(animated: true)
        }
    }

    // MARK: - Commands

    // Each run owns its own native enqueue receipts. Neither pending messages
    // left by a different action nor callbacks from the warm-up can satisfy a cue.
    private final class MessagePass {
        var payment: (peer: EnginePeer.Id, from: CGPoint, to: CGPoint)?
        var caption: (peer: EnginePeer.Id, text: NSAttributedString)?
        var armed: (cue: String, peer: EnginePeer.Id)?
        var shortcut: (cue: String, peer: EnginePeer.Id)?
        var pending: [String: [EngineMessage.Id]] = [:]
        var owned = Set<EngineMessage.Id>()
        var sent = Set<EngineMessage.Id>()
        var inFlight = Set<String>()
        var awaitingEffect: String?
        var playing = Set<String>()
        var dissolved = Set<String>()
    }

    private var messagePass = MessagePass()
    private var paymentStar: CGImage?

    func takeAttachmentCaption(for peer: EnginePeer.Id?) -> NSAttributedString? {
        guard let peer, let caption = self.messagePass.caption, caption.peer == peer,
              let action = self.messagePass.armed, action.peer == peer else { return nil }
        self.messagePass.caption = nil
        self.log("attachment caption handed to " + action.cue)
        return caption.text
    }

    private func installMessageReceipts() {
        let pass = self.messagePass
        guard let timeline = self.timeline else { return }
        TelegramOfflineDemo.captureGeneratedMessages = { [weak self, weak pass, weak timeline] ids in
            guard let self, let pass, let timeline, self.messagePass === pass, !self.didFinishPass, !self.isAborted else { return }
            if let action = pass.shortcut {
                guard !ids.isEmpty, Set(ids).count == ids.count, pass.owned.isDisjoint(with: ids),
                      ids.allSatisfy({ $0.peerId == action.peer && $0.namespace == Namespaces.Message.Cloud }) else {
                    self.fail("invalid quick reply for " + action.cue)
                    return
                }
                pass.shortcut = nil
                pass.sent.formUnion(ids)
                pass.inFlight.remove(action.cue)
                self.messageEvent("shortcut", cue: action.cue, ids: ids)
                timeline.didComplete(action.cue, at: self.now)
            }
            pass.owned.formUnion(ids)
        }
        TelegramOfflineDemo.captureEnqueue = { [weak self, weak pass, weak timeline] peer in
            guard let self, let pass, let timeline, self.messagePass === pass else { return nil }
            guard let action = pass.armed, action.peer == peer else {
                self.fail("unexpected native enqueue without a matching send cue")
                return nil
            }
            pass.armed = nil
            return { [weak self, weak pass, weak timeline] result in
                guard let self, let pass, let timeline, self.messagePass === pass,
                      !self.didFinishPass, !self.isAborted else { return }
                let ids = result.compactMap { $0 }
                guard !ids.isEmpty, ids.count == result.count, Set(ids).count == ids.count,
                      ids.allSatisfy({ $0.peerId == peer && $0.namespace == Namespaces.Message.Local }) else {
                    self.fail("invalid native enqueue for \(action.cue)")
                    return
                }
                pass.pending[action.cue] = ids
                pass.inFlight.remove(action.cue)
                self.messageEvent("enqueued", cue: action.cue, ids: ids)
                timeline.didComplete(action.cue, at: self.now)
                if let payment = pass.payment, payment.peer == peer {
                    pass.payment = nil
                    self.playPaymentStars(cue: action.cue, from: payment.from, to: payment.to)
                }
            }
        }
    }

    // Marat's five arcs expressed relative to the price pill and the recipient.
    // The Stars icon and the reaction burst are Telegram's bundled resources.
    private func playPaymentStars(cue: String, from source: CGPoint, to target: CGPoint) {
        guard let chat = self.targets.currentChat, let image = self.paymentStar,
              let path = Bundle.main.path(forResource: "star_reaction_effect", ofType: "tgs"),
              let burst = Self.demoEffectFrames[path], !burst.frames.isEmpty else {
            self.fail("paymentStars: native effect was not warmed")
            return
        }
        let arcs: [(delay: CGFloat, span: CGFloat, ax: CGFloat, ay: CGFloat, bx: CGFloat, by: CGFloat, size: CGFloat, spin: CGFloat)] = [
            (-9, 64, 11, -242, -78, 120, 57, 24), (-1, 71, -55, -176, -110, 117, 68, -18),
            (3, 70, 21, -201, 6, 92, 53, 17), (-4, 77, -165, -88, -238, 95, 68, -22),
            (8, 65, -84, -72, -149, 172, 55, 30)
        ]
        let host = CALayer()
        host.frame = chat.view.bounds
        chat.view.layer.addSublayer(host)
        let stars = arcs.map { arc -> CALayer in
            let star = CALayer()
            star.contents = image
            star.bounds = CGRect(x: 0, y: 0, width: arc.size, height: arc.size)
            star.opacity = 0
            star.shadowColor = UIColor.black.cgColor
            star.shadowOffset = CGSize(width: 0, height: 1.5)
            star.shadowRadius = 2
            star.shadowOpacity = 0.13
            host.addSublayer(star)
            return star
        }
        let hit = CALayer()
        hit.bounds = CGRect(x: 0, y: 0, width: 112, height: 112)
        hit.position = target
        host.addSublayer(hit)
        let start = self.now
        let end = start + 2.15
        let direction: CGFloat = target.x < host.bounds.midX ? -1 : 1
        func smooth(_ value: CGFloat) -> CGFloat {
            let x = min(1, max(0, value))
            return x * x * (3 - 2 * x)
        }
        self.log("paymentStars " + self.jsonLine(["id": cue, "at": self.round3(start), "end": self.round3(end),
            "from": [source.x, source.y], "to": [target.x, target.y], "count": stars.count, "burstFrames": burst.frames.count]))
        // Commit all five paths together. Delivery callbacks can occupy a UI
        // tick without stopping the render server mid-flight.
        for (star, arc) in zip(stars, arcs) {
            var positions: [NSValue] = []
            var transforms: [NSValue] = []
            var opacity: [NSNumber] = []
            for step in 0 ... Int(arc.span) {
                let t = CGFloat(step) / arc.span
                let u = 0.48 * t + 0.52 * smooth(t)
                let a = 1 - u
                func coordinate(_ start: CGFloat, _ first: CGFloat, _ last: CGFloat, _ end: CGFloat) -> CGFloat {
                    let left = a * a * (a * start + 3 * u * first)
                    let right = u * u * (3 * a * last + u * end)
                    return left + right
                }
                let position = CGPoint(x: coordinate(source.x, source.x + direction * arc.ax, target.x + direction * arc.bx, target.x),
                                       y: coordinate(source.y, source.y + arc.ay, target.y + arc.by, target.y))
                positions.append(NSValue(cgPoint: position))
                let appear = smooth(t / 0.15)
                let fade = smooth((1 - t) / 0.17)
                let lift = 1 + 0.12 * sin(smooth((t - 0.12) / 0.31) * .pi)
                let scale = (0.15 + 0.85 * appear) * (0.31 + 0.69 * fade) * lift
                let angle = -direction * arc.spin * .pi / 180 * sin(.pi * (t * 1.6 - 0.2))
                let transform = CGAffineTransform(rotationAngle: angle).scaledBy(x: scale, y: scale)
                transforms.append(NSValue(caTransform3D: CATransform3DMakeAffineTransform(transform)))
                opacity.append(NSNumber(value: Double(appear * fade)))
            }
            func track(_ key: String, _ values: [Any]) -> CAKeyframeAnimation {
                let animation = CAKeyframeAnimation(keyPath: key)
                animation.values = values
                animation.duration = Double(arc.span) / 60
                return animation
            }
            let flight = CAAnimationGroup()
            flight.animations = [track("position", positions), track("transform", transforms), track("opacity", opacity)]
            flight.duration = Double(arc.span) / 60
            flight.beginTime = star.convertTime(CACurrentMediaTime(), from: nil) + Double(17 + arc.delay) / 60
            star.add(flight, forKey: "paidMessage")
        }
        self.animations.append((end: end, update: { now in
            if now >= end {
                host.removeFromSuperlayer()
                return
            }
            let frame = CGFloat((now - start) * 60) - 17
            if frame >= 50 {
                CATransaction.begin()
                CATransaction.setDisableActions(true)
                let index = min(burst.frames.count - 1, Int((frame - 50) * CGFloat(burst.frames.count) / 62))
                hit.contents = burst.frames[index]
                CATransaction.commit()
            }
        }))
    }

    private func messageEvent(_ event: String, cue: String, ids: [EngineMessage.Id]) {
        self.log("message " + self.jsonLine([
            "event": event, "cue": cue, "at": self.round3(self.now),
            "ids": ids.map { "\($0.peerId.toInt64()):\($0.namespace):\($0.id)" }
        ]))
    }

    // A reply in the open chat participates in the same pass as an outgoing
    // gesture. Its reference is resolved before inserting anything in history.
    private func deliverReply(cue: String, params: [String: OfflineDemoScript.JSONValue], message: Int) {
        guard let peer = self.targets.currentChat?.chatLocation.peerId,
              let name = params["peer"]?.stringValue, TelegramOfflineDemo.peerIdsByName[name] == peer,
              let from = params["from"]?.stringValue, let author = TelegramOfflineDemo.peerIdsByName[from],
              let text = params["text"]?.stringValue, !text.isEmpty,
              let target = self.demoHistoryMessage(message)?.id, target.peerId == peer else {
            self.fail("invalid incoming reply for \(cue)")
            return
        }
        let pass = self.messagePass
        pass.inFlight.insert(cue)
        let timestamp = (TelegramOfflineDemo.fixedSendTimestamp ?? Int32(Date().timeIntervalSince1970)) - 1
        let _ = (offlineDemoDeliverIncomingMessage(account: self.context.account, peerId: peer, authorId: author,
            text: text, translations: [:], timestamp: timestamp, replyTo: target, notify: false)
        |> deliverOnMainQueue).startStandalone(next: { [weak self, weak pass] id in
            guard let self, let pass, self.messagePass === pass, !self.didFinishPass, !self.isAborted else { return }
            pass.owned.insert(id)
            pass.inFlight.remove(cue)
            self.messageEvent("received", cue: cue, ids: [id])
            self.timeline?.didComplete(cue, at: self.now)
        })
    }

    private func confirmEnqueued(_ cue: OfflineDemoTimeline.Cue, read: Bool, newest: Bool) {
        let pass = self.messagePass
        guard let source = cue.when, let ids = pass.pending.removeValue(forKey: source),
              let peer = self.targets.currentChat?.chatLocation.peerId, ids.first?.peerId == peer else {
            self.fail("no native receipt for \(cue.id)")
            return
        }
        pass.inFlight.insert(cue.id)
        let _ = (offlineDemoConfirmEnqueuedMessages(account: self.context.account, ids: ids, markRead: read, newest: newest)
        |> deliverOnMainQueue).startStandalone(next: { [weak self, weak pass] confirmed in
            guard let self, let pass, self.messagePass === pass, !self.didFinishPass else { return }
            guard confirmed.count == ids.count, pass.owned.isDisjoint(with: confirmed) else {
                self.fail("confirmation failed for \(source)")
                return
            }
            pass.owned.formUnion(confirmed)
            pass.sent.formUnion(confirmed)
            pass.inFlight.remove(cue.id)
            self.log("command confirmSentMessages: \(ids.map { $0.id }) read=\(read) at \(self.round3(self.now))")
            self.messageEvent("confirmed", cue: cue.id, ids: confirmed)
            self.timeline?.didComplete(cue.id, at: self.now)
        })
    }

    func ownsDemoMessage(_ id: EngineMessage.Id, includeLegacyHistory: Bool = false) -> Bool {
        if self.timeline == nil { return includeLegacyHistory || Self.isSessionMessage(id) }
        return self.messagePass.owned.contains(id)
    }

    func removePassMessages(peerIds: [EnginePeer.Id], cue: String? = nil, includeIncoming: Bool = false) -> Signal<Void, NoError> {
        guard let timeline = self.timeline else {
            return offlineDemoDeleteSessionMessages(account: self.context.account, peerIds: peerIds)
        }
        let pass = self.messagePass
        // A loop may also remove arrivals from this pass. Earlier chat history
        // is never in scope, even when it contains other outgoing messages.
        let scope = cue == nil || includeIncoming ? pass.owned : pass.sent
        let ids = scope.filter { peerIds.contains($0.peerId) }
        if let cue { pass.inFlight.insert(cue) }
        return offlineDemoRemoveMessages(account: self.context.account, ids: Array(ids))
        |> deliverOnMainQueue
        |> map { [weak self, weak pass, weak timeline] removed -> Void in
            guard let self, let pass, let timeline, self.messagePass === pass else { return }
            guard removed else {
                self.fail("could not restore the message history")
                return
            }
            pass.owned.subtract(ids)
            pass.sent.subtract(ids)
            if let cue {
                pass.inFlight.remove(cue)
                self.messageEvent("removed", cue: cue, ids: Array(ids))
                timeline.didComplete(cue, at: self.now)
            }
        }
    }

    /// Offline a send is never answered: every pending outgoing message of the chat on screen becomes a sent one
    /// (clock to check), in place; `params.read` also marks it read (check-check). The Postbox holds the pending
    /// message a frame or two after the send button's touch-up, so the command retries every frame for up to half a
    /// second until one is there.
    func confirmSentMessages(markRead: Bool, newest: Bool = false, attempt: Int = 0) {
        guard let peerId = self.targets.currentChat?.chatLocation.peerId else {
            self.log("command confirmSentMessages: no chat on screen")
            return
        }
        let _ = (offlineDemoConfirmPendingMessages(account: self.context.account, peerId: peerId, timestamp: nil, markRead: markRead, newest: newest)
        |> deliverOnMainQueue).startStandalone(next: { [weak self] ids in
            guard let self else {
                return
            }
            if ids.isEmpty {
                if attempt < 30 && !self.isAborted {
                    Queue.mainQueue().after(1.0 / 60.0) { [weak self] in
                        self?.confirmSentMessages(markRead: markRead, newest: newest, attempt: attempt + 1)
                    }
                } else {
                    self.log("command confirmSentMessages: nothing pending after \(attempt) retries")
                }
                return
            }
            self.log("command confirmSentMessages: \(ids.map { $0.id }) read=\(markRead) at \(self.round3(self.now)) (retries \(attempt))")
        })
    }

    /// The away_message clip: an incoming text from the chat's peer, stored as the server would deliver it
    /// (`offlineDemoAddIncomingMessage`); `**…**` marks bold. Its time is the pinned send time (`sendTime`) plus
    /// `timestampOffset` seconds, or the clock's, so both bubbles read the same minute.
    func injectMessage(markdown: String, timestampOffset: Int32, cue: String? = nil) {
        guard let peerId = self.targets.currentChat?.chatLocation.peerId else {
            self.fail("injectMessage: no chat on screen")
            return
        }
        let (text, entities) = OfflineDemoScriptRunner.parseBoldMarkdown(markdown)
        let base = TelegramOfflineDemo.fixedSendTimestamp ?? Int32(Date().timeIntervalSince1970)
        let pass = self.messagePass
        if let cue { pass.inFlight.insert(cue) }
        let _ = (offlineDemoAddIncomingMessage(account: self.context.account, peerId: peerId, text: text, entities: entities, timestamp: base + timestampOffset)
        |> deliverOnMainQueue).startStandalone(next: { [weak self, weak pass] id in
            pass?.owned.insert(id)
            guard let self else {
                return
            }
            if let cue, let pass, self.messagePass === pass, !self.didFinishPass, !self.isAborted {
                pass.inFlight.remove(cue)
                self.messageEvent("received", cue: cue, ids: [id])
                self.timeline?.didComplete(cue, at: self.now)
            }
            self.log("command injectMessage: id \(id.id), \(text.count) chars, \(entities.count) entities, stored at \(self.round3(self.now))")
        })
    }

    /// `**bold**` spans → the plain text and its `.Bold` entities (UTF-16 offsets, as message entities count).
    static func parseBoldMarkdown(_ markdown: String) -> (String, [MessageTextEntity]) {
        var text = ""
        var entities: [MessageTextEntity] = []
        var rest = Substring(markdown)
        var open: Int?
        while let range = rest.range(of: "**") {
            text += rest[rest.startIndex ..< range.lowerBound]
            let position = (text as NSString).length
            if let start = open {
                if position > start {
                    entities.append(MessageTextEntity(range: start ..< position, type: .Bold))
                }
                open = nil
            } else {
                open = position
            }
            rest = rest[range.upperBound...]
        }
        text += rest
        return (text, entities)
    }

    /// The away_message loop reset: every message the session added to the chat on screen (the sends, confirmed or
    /// not, and the injected replies) is deleted locally; the history list removes them with its own animation and
    /// the greeting card fades back in.
    /// profile_badge (stage 2, DECISIONS 33): the 3D star flies between the chat list row's Premium badge and the chat
    /// header's over the push ("push": row → header) or the pop ("pop": header → row), `delay` s after the beat (the
    /// beat sits on the tap, before the transition moves the source). `dir` (the rendered frames) and `track`
    /// (star_flight.json) are relative to the script's directory.
    func starFlight(kind: String, row: String, delay: Double, dir: String, track: String) {
        guard let base = OfflineDemoScript.scriptDirectory else {
            self.fail("starFlight: no script directory")
            return
        }
        let trackURL = base.appendingPathComponent(track)
        guard let data = try? Data(contentsOf: trackURL), let decoded = try? JSONDecoder().decode(OfflineDemoStarFlight.Track.self, from: data) else {
            self.fail("starFlight: cannot read \(trackURL.path)")
            return
        }
        var headerDiagnosed = false
        let header: () -> UIView? = { [weak self] in
            guard let self else {
                return nil
            }
            let chat = self.targets.currentChat
            // a pushed chat joins the navigation stack only when its push ends: meanwhile its title view is found in the
            // window (the only chat title there during the push)
            var titleView: UIView? = chat?.chatTitleView
            var badge = titleView.flatMap { OfflineDemoStarFlight.badge(in: $0) }
            if badge == nil {
                titleView = OfflineDemoStarFlight.chatTitleViewInWindows()
                badge = titleView.flatMap { OfflineDemoStarFlight.badge(in: $0) }
            }
            if badge == nil && !headerDiagnosed {
                headerDiagnosed = true
                self.log("starFlight: no header badge: chat \(chat.map { "\(ObjectIdentifier($0).hashValue)" } ?? "nil"), titleView \(titleView != nil), \(OfflineDemoStarFlight.describeBadges(in: titleView))")
            }
            return badge
        }
        let rowBadge: () -> UIView? = { [weak self] in
            guard let rowView = self?.targets.chatListRowView(titled: row) else {
                return nil
            }
            return OfflineDemoStarFlight.badge(in: rowView)
        }
        let source = kind == "pop" ? header() : rowBadge()
        guard let source else {
            self.fail("starFlight \(kind): no source badge (\(kind == "pop" ? "chat header" : "chat list row \(row)"))")
            return
        }
        let started = OfflineDemoStarFlight.start(kind: kind, track: decoded, folder: base.appendingPathComponent(dir), source: source, target: kind == "pop" ? rowBadge : header, delay: delay, log: { [weak self] line in
            self?.log(line)
        })
        if !started {
            self.fail("starFlight \(kind): could not start")
        }
    }

    /// The avatar's centre in a chat list row's coordinates.
    private func archiveAvatarCenter(in row: UIView) -> CGPoint {
        var found: UIView?
        func walk(_ view: UIView) {
            if found == nil, NSStringFromClass(type(of: view)).contains("AvatarNode"), view.bounds.width > 20.0 {
                found = view
                return
            }
            for subview in view.subviews {
                walk(subview)
            }
        }
        walk(row)
        if let found {
            return found.convert(CGPoint(x: found.bounds.midX, y: found.bounds.midY), to: row)
        }
        return CGPoint(x: 46.0, y: row.bounds.height / 2.0)
    }

    /// The archive row, its window and the cards' end point: aimed cleanly at the archive icon so cards glide
    /// into the folder without colliding over the Archived Chats subtitle text.
    private func archiveFlightTarget(archiveRow: String) -> (window: UIWindow, target: CGPoint)? {
        guard let archiveView = self.targets.chatListRowView(titled: archiveRow), let window = archiveView.window else {
            return nil
        }
        let archiveAvatar = archiveView.convert(self.archiveAvatarCenter(in: archiveView), to: window)
        return (window, CGPoint(x: archiveAvatar.x + 12.0, y: archiveAvatar.y))
    }

    func archivePrepare(rows: [String], archiveRow: String) {
        self.resolvePeers(named: rows) { [weak self] peerIds in
            guard let self else {
                return
            }
            guard peerIds.count == rows.count, let flightTarget = self.archiveFlightTarget(archiveRow: archiveRow) else {
                self.fail("archivePrepare: rows \(rows) (peers \(peerIds.count)) or the archive row \(archiveRow) not on screen")
                return
            }
            var items: [(key: AnyHashable, row: UIView)] = []
            var avatarInRow = CGPoint(x: 46.0, y: 38.0)
            for (index, title) in rows.enumerated() {
                guard let rowView = self.targets.chatListRowView(titled: title) else {
                    self.fail("archivePrepare: no row \(title)")
                    return
                }
                avatarInRow = self.archiveAvatarCenter(in: rowView)
                items.append((AnyHashable(peerIds[index]), rowView))
            }
            OfflineDemoArchiveFly.prepare(rows: items, window: flightTarget.window, avatarInRow: avatarInRow, target: flightTarget.target, log: { [weak self] line in
                self?.log(line)
            })
        }
    }

    func archiveFly(rows: [String], delays: [Double], scales: [Double], frames: Int, archiveRow: String) {
        self.resolvePeers(named: rows) { [weak self] peerIds in
            guard let self else {
                return
            }
            guard peerIds.count == rows.count, let flightTarget = self.archiveFlightTarget(archiveRow: archiveRow) else {
                self.fail("archiveFly: rows \(rows) (peers \(peerIds.count)) or the archive row \(archiveRow) not on screen")
                return
            }
            var cards: [OfflineDemoArchiveFly.Card] = []
            var avatarInRow = CGPoint(x: 46.0, y: 38.0)
            for (index, title) in rows.enumerated() {
                guard let rowView = self.targets.chatListRowView(titled: title) else {
                    self.fail("archiveFly: no row \(title)")
                    return
                }
                avatarInRow = self.archiveAvatarCenter(in: rowView)
                let peerId = peerIds[index]
                let context = self.context
                cards.append(OfflineDemoArchiveFly.Card(key: AnyHashable(peerId), row: rowView, delay: index < delays.count ? delays[index] : Double(index) * 0.12, endScale: CGFloat(index < scales.count ? scales[index] : 0.65), archive: {
                    let _ = context.engine.peers.updatePeersGroupIdInteractively(peerIds: peerIds, groupId: .archive).startStandalone()
                }))
            }
            OfflineDemoArchiveFly.run(cards: cards, window: flightTarget.window, avatarInRow: avatarInRow, target: flightTarget.target, flightFrames: frames, log: { [weak self] line in
                self?.log(line)
            })
        }
    }

    func unarchiveFly(rows: [String], delays: [Double], frames: Int, landingLead: Double) {
        self.resolvePeers(named: rows) { [weak self] peerIds in
            guard let self else {
                return
            }
            guard peerIds.count == rows.count, let window = self.chatListController?.view.window else {
                self.fail("unarchiveFly: rows \(rows) (peers \(peerIds.count)) or the chat list not on screen")
                return
            }
            var cards: [OfflineDemoArchiveFly.BackCard] = []
            for (index, title) in rows.enumerated() {
                let peerId = peerIds[index]
                let context = self.context
                let targets = self.targets
                cards.append(OfflineDemoArchiveFly.BackCard(key: AnyHashable(peerId), delay: index < delays.count ? delays[index] : Double(index) * 0.12, unarchive: {
                    let _ = context.engine.peers.updatePeersGroupIdInteractively(peerIds: [peerId], groupId: .root).startStandalone()
                }, rowView: {
                    return targets.chatListRowView(titled: title)
                }))
            }
            OfflineDemoArchiveFly.runBack(cards: cards, window: window, flightFrames: frames, landingLead: landingLead, log: { [weak self] line in
                self?.log(line)
            })
        }
    }

    func clearChat(dust: Bool = false) {
        guard let peerId = self.targets.currentChat?.chatLocation.peerId else {
            self.fail("clearChat: no chat on screen")
            return
        }
        if dust, let chat = self.targets.currentChat {
            // todo: the session's messages on screen dissolve with the app's deletion dust (the stable ids the delete
            // animation looks for; dustServiceMessages lets the service pills dissolve too)
            var stableIds = Set<UInt32>()
            chat.chatDisplayNode.historyNode.forEachItemNode { itemNode in
                guard let itemNode = itemNode as? ChatMessageItemView, let item = itemNode.item else {
                    return
                }
                for (message, _) in item.content {
                    if self.ownsDemoMessage(message.id) {
                        stableIds.insert(message.stableId)
                    }
                }
            }
            chat.chatDisplayNode.historyNode.setCurrentDeleteAnimationCorrelationIds(stableIds)
            self.log("command clearChat: dust for \(stableIds.count) messages")
        }
        let _ = (self.removePassMessages(peerIds: [peerId])
        |> deliverOnMainQueue).startStandalone(completed: { [weak self] in
            guard let self else {
                return
            }
            self.log("command clearChat: deleted at \(self.round3(self.now))")
            Queue.mainQueue().after(0.3) { [weak self] in
                if let timing = TelegramOfflineDemo.lastDustTiming {
                    self?.log("clearChat dust snapshots: \(timing)")
                    TelegramOfflineDemo.lastDustTiming = nil
                }
            }
        })
    }

    /// The greeting card's sticker restarted at `frame` on this tick, so that its phase at the clip's first and last
    /// frames matches (the loop seam): the card a clear rebuilds starts its sticker whenever the file loads.
    /// Restarts the greeting card's sticker at `frame`. With `drive` (default) the sticker no longer runs on its own timer
    /// (a 60 Hz timer on the sticker's queue, not phase-locked to the display: every ~20 frames it showed a frame twice and
    /// then skipped one, and the phase at the loop's two ends came out a frame apart): `play` stores its frame step
    /// (`DefaultAnimatedStickerNodeImpl.demoExternalClock`), shows `frame` at once, and every display-link tick after that
    /// steps it to `frame` + the ticks elapsed (catching up if a tick was missed), so two restarts an exact number of frames
    /// apart leave it in the same phase. The driver runs until the next playGreetingSticker or the pass's end.
    /// todo: the chat's animated sticker message's node, if the list has one now.
    private func chatStickerNode() -> DefaultAnimatedStickerNodeImpl? {
        var found: DefaultAnimatedStickerNodeImpl?
        self.targets.currentChat?.chatDisplayNode.historyNode.forEachItemNode { itemNode in
            if found == nil, let node = itemNode as? ChatMessageAnimatedStickerItemNode, let impl = node.animationNode as? DefaultAnimatedStickerNodeImpl, impl.view.window != nil {
                found = impl
            }
        }
        return found
    }

    /// The visible chat sticker (a sticker file message) or big emoji (a text message drawn as one animated emoji) node.
    private func chatStickerNode(emoji: Bool) -> DefaultAnimatedStickerNodeImpl? {
        var found: DefaultAnimatedStickerNodeImpl?
        self.targets.currentChat?.chatDisplayNode.historyNode.forEachItemNode { itemNode in
            guard found == nil, let node = itemNode as? ChatMessageAnimatedStickerItemNode, let item = node.item, let impl = node.animationNode as? DefaultAnimatedStickerNodeImpl, impl.view.window != nil else {
                return
            }
            let isStickerFile = item.message.media.contains(where: { $0 is TelegramMediaFile })
            // infinite_reactions (stage 3): a still sticker (one frame: the 🍎) is never the driven one — the rocket's
            // driver picked it up on the scroll to Henry and drew the rocket over it
            if impl.currentFrameCount == 1 {
                return
            }
            if isStickerFile != emoji {
                found = impl
            }
        }
        return found
    }

    // MARK: faster_download

    /// The n-th message from the newest of the chat's loaded history (service messages skipped) and its item node when
    /// laid out.
    func demoHistoryMessage(_ n: Int) -> (id: EngineMessage.Id, node: ChatMessageItemView?)? {
        guard let chat = self.targets.currentChat, let view = chat.chatDisplayNode.historyNode.originalHistoryView else {
            return nil
        }
        var ids: [EngineMessage.Id] = []
        for entry in view.entries.reversed() {
            if entry.message.media.contains(where: { $0 is TelegramMediaAction }) {
                continue
            }
            ids.append(entry.message.id)
        }
        guard n >= 0 && n < ids.count else {
            return nil
        }
        let id = ids[n]
        var found: ChatMessageItemView?
        chat.chatDisplayNode.historyNode.forEachVisibleMessageItemNode { node in
            if node.item?.message.id == id {
                found = node
            }
        }
        return (id, found)
    }

    /// A message item's bubble top on screen (window pt).
    func demoBubbleTop(_ node: ChatMessageItemView) -> CGFloat? {
        guard node.view.window != nil else {
            return nil
        }
        return node.view.convert(node.contentFrame(), to: nil).minY
    }

    /// The history's scroller and the sign that turns "the content up on screen by d" into a content-offset change
    /// (the chat history is drawn rotated by 180°).
    func demoHistoryScroller() -> (UIScrollView, CGFloat)? {
        guard let chat = self.targets.currentChat, let scroller = self.scrollView(under: chat.chatDisplayNode.historyNode.view) else {
            return nil
        }
        let rotated = chat.chatDisplayNode.historyNode.view.transform.d < 0.0 || chat.chatDisplayNode.historyNode.layer.transform.m22 < 0.0
        return (scroller, rotated ? -1.0 : 1.0)
    }

    /// Message n moved at once until its bubble's top is at y (pt), stepping the history while it is not laid out.
    func demoScrollMessage(_ n: Int, toTop y: CGFloat, attempt: Int = 0, completion: @escaping (Bool) -> Void) {
        guard let chat = self.targets.currentChat, let found = self.demoHistoryMessage(n) else {
            // the history not loaded that far yet: wait for it
            if attempt < 60 {
                if attempt % 10 == 0 {
                    self.log("demoScrollMessage: waiting for message \(n) (history entries \(self.targets.currentChat?.chatDisplayNode.historyNode.originalHistoryView?.entries.count ?? -1))")
                }
                Queue.mainQueue().after(0.1) { [weak self] in
                    self?.demoScrollMessage(n, toTop: y, attempt: attempt + 1, completion: completion)
                }
            } else {
                completion(false)
            }
            return
        }
        let history = chat.chatDisplayNode.historyNode
        if let node = found.node, let top = self.demoBubbleTop(node) {
            let d = top - y
            if abs(d) < 0.5 || attempt > 60 {
                self.demoScrollLastError = nil
                completion(abs(d) < 0.5)
                return
            }
            if let last = self.demoScrollLastError, abs(d) > abs(last) + 0.5 {
                // the last step moved the content the wrong way: the backend's direction is the other one
                self.demoScrollSign = -self.demoScrollSign
                self.log("demoScrollMessage: direction flipped (\(self.round1(last)) -> \(self.round1(d)))")
            }
            self.demoScrollLastError = d
            history.demoScroll(by: d * self.demoScrollSign)
        } else {
            if !self.demoScrollJumped, let view = history.originalHistoryView, let last = view.entries.last, let target = view.entries.first(where: { $0.message.id == found.id }) {
                // not laid out: the history's own jump to the message first (then refined)
                self.demoScrollJumped = true
                self.log("demoScrollMessage: jump to id=\(found.id.id)")
                history.scrollToMessage(from: last.message.index, to: target.message.index, animated: false, highlight: false, scrollPosition: .top(0.0))
                Queue.mainQueue().after(0.3) { [weak self] in
                    self?.demoScrollMessage(n, toTop: y, attempt: attempt + 1, completion: completion)
                }
                return
            }
            if attempt > 60 {
                completion(false)
                return
            }
            // still not laid out: towards older messages (the content down on screen)
            history.demoScroll(by: -300.0 * self.demoScrollSign)
        }
        Queue.mainQueue().after(0.05) { [weak self] in
            self?.demoScrollMessage(n, toTop: y, attempt: attempt + 1, completion: completion)
        }
    }

    // MARK: translations

    fileprivate func demoDeliverIncomingMessage(_ params: [String: OfflineDemoScript.JSONValue]) {
        let peerName = params["peer"]?.stringValue ?? ""
        let fromName = params["from"]?.stringValue ?? ""
        let text = params["text"]?.stringValue ?? ""
        var translations: [String: String] = [:]
        if case let .object(object)? = params["translations"] {
            for (key, value) in object {
                if let string = value.stringValue {
                    translations[key] = string
                }
            }
        }
        let account = self.context.account
        self.resolvePeer(named: peerName) { [weak self] peer in
            guard let self, let peer else {
                self?.fail("deliverIncomingMessage: no peer named \"\(peerName)\"")
                return
            }
            self.resolvePeer(named: fromName) { [weak self] author in
                guard let self, let author else {
                    self?.fail("deliverIncomingMessage: no author named \"\(fromName)\"")
                    return
                }
                let timestamp = Int32(Date().timeIntervalSince1970)
                let pass = self.messagePass
                let _ = (offlineDemoDeliverIncomingMessage(account: account, peerId: peer.id, authorId: author.id, text: text, translations: translations, timestamp: timestamp)
                |> deliverOnMainQueue).startStandalone(next: { [weak self, weak pass] id in
                    pass?.owned.insert(id)
                    self?.log("command deliverIncomingMessage: id=\(id.id) in \(peerName) at \(self.map { "\($0.round3($0.now))" } ?? "?")")
                })
            }
        }
    }

    fileprivate func demoSetRequirement(peer peerName: String, premium: Bool, stars: Int64) {
        let account = self.context.account
        self.resolvePeer(named: peerName) { [weak self] peer in
            guard let self, let peer else {
                self?.fail("setRequirement: no peer named \"\(peerName)\"")
                return
            }
            let _ = (offlineDemoSetRequirementToContact(account: account, peerId: peer.id, premium: premium, stars: stars)
            |> deliverOnMainQueue).startStandalone(completed: { [weak self] in
                guard let self else {
                    return
                }
                self.log("command setRequirement: \(peerName) premium=\(premium) stars=\(stars) at \(self.round3(self.now))")
            })
        }
    }

    fileprivate func demoResetTranslation(peer peerName: String) {
        let engine = self.context.engine
        self.resolvePeer(named: peerName) { [weak self] peer in
            guard let self, let peer else {
                self?.fail("resetTranslation: no peer named \"\(peerName)\"")
                return
            }
            let _ = updateChatTranslationStateInteractively(engine: engine, peerId: peer.id, threadId: nil, { current in
                return current?.withIsEnabled(false).withToLang(nil)
            }).startStandalone()
            self.log("command resetTranslation: \(peerName) at \(self.round3(self.now))")
        }
    }

    fileprivate func demoPop(repin: OfflineDemoScript.JSONValue?) {
        guard let navigationController = self.navigationController else {
            self.fail("pop: no navigation controller")
            return
        }
        let _ = navigationController.popViewController(animated: true)
        self.log("command pop at \(self.round3(self.now))")
        if case let .object(object)? = repin, let n = object["toMessage"]?.doubleValue {
            let y = CGFloat(object["topOffset"]?.doubleValue ?? 0.0)
            self.demoScrollJumped = true
            self.demoScrollMessage(Int(n), toTop: y) { [weak self] done in
                self?.log("command pop: message \(Int(n)) re-pinned \(done ? "" : "NOT ")at \(y)")
            }
        }
    }

    private var preparedAd: (id: Data, card: UIImageView)?

    // Keep the sticker on its own clock. Only the localized card leaves the list.
    private func flyAdToSticker(_ flight: OfflineDemoScript.JSONValue, params: [String: OfflineDemoScript.JSONValue]) {
        guard let chat = self.targets.currentChat, let interaction = chat.controllerInteraction,
              let index = params["message"]?.doubleValue, let sticker = self.demoHistoryMessage(Int(index))?.node as? ChatMessageAnimatedStickerItemNode,
              let window = sticker.view.window, case let .array(samples) = flight,
              let release = params["releaseFrame"]?.doubleValue, release >= 1, release < Double(samples.count) else {
            self.fail("sticker flight: missing sticker or clock")
            return
        }
        var ad: ChatMessageItemView?
        chat.chatDisplayNode.historyNode.forEachVisibleMessageItemNode { node in
            if node.item?.message.adAttribute != nil {
                ad = node
            }
        }
        guard let ad, let id = ad.item?.message.adAttribute?.opaqueId else {
            self.fail("sticker flight: no sponsored card")
            return
        }
        let frame = ad.view.convert(ad.contentFrame(), to: window)
        // Avoid drawing the bubble on the tap tick. Only reuse the same
        // localized message at the same size, and take its live position.
        let card: UIImageView
        if !self.isWarmUp, let prepared = self.preparedAd, prepared.id == id, prepared.card.bounds.size == frame.size {
            card = prepared.card
            card.frame = frame
        } else if let snapshot = chat.demoSponsoredCard(ad) {
            card = snapshot
            card.layer.minificationFilter = .trilinear
        } else {
            self.fail("sticker flight: cannot lift sponsored card")
            return
        }
        if self.isWarmUp {
            self.preparedAd = (id, card)
            self.log("sticker flight: prepared")
            return
        }
        self.preparedAd = nil
        var poses: [[CGFloat]] = []
        for sample in samples {
            guard case let .array(values) = sample, values.count == 7 else {
                self.fail("sticker flight: invalid sample")
                return
            }
            let pose = values.compactMap { $0.doubleValue.map { CGFloat($0) } }
            guard pose.count == 7, pose.allSatisfy({ $0.isFinite }) else {
                self.fail("sticker flight: invalid transform")
                return
            }
            poses.append(pose)
        }
        let initial = card.frame
        let anchor = sticker.view.convert(sticker.contentFrame(), to: window)
        let start = self.now
        let end = start + Double(poses.count) / 60.0
        window.addSubview(card)
        ad.view.isHidden = true
        self.log("sticker flight: lifted \(initial) to \(anchor)")
        var released = false
        self.animations.append((end: end, update: { [weak self, weak sticker, weak window] now in
            // A rounded frame can reach the end just before the floating-point
            // deadline. The runner may call us once more on the next tick.
            guard card.superview != nil else { return }
            let frame = max(0, Int(((now - start) * 60.0).rounded()))
            if !released && frame >= Int(release) {
                released = true
                TelegramOfflineDemo.liftsRemovedAd = false
                interaction.openNoAdsDemo()
                self?.log("sticker flight: released \(frame)")
            }
            guard frame < poses.count, now < end else {
                card.removeFromSuperview()
                self?.log("sticker flight: finished \(frame)")
                return
            }
            guard let window, let sticker, sticker.view.window === window else {
                card.removeFromSuperview()
                self?.fail("sticker flight: sticker left the list")
                return
            }
            // Two independent weights: lift off the original bubble and follow
            // the list to its new layout. Positions and sizes are sticker units.
            let p = poses[frame]
            let target = sticker.view.convert(sticker.contentFrame(), to: window)
            let x = anchor.minX + p[2] * anchor.width
            let y = anchor.minY + p[3] * anchor.height + p[1] * (target.minY - anchor.minY)
            let sx = 1.0 + p[0] * (p[4] * anchor.width / initial.width - 1.0)
            let sy = 1.0 + p[0] * (p[5] * anchor.height / initial.height - 1.0)
            card.center = CGPoint(x: initial.midX + p[0] * (x - initial.midX), y: initial.midY + p[0] * (y - initial.midY))
            card.transform = CGAffineTransform(rotationAngle: p[6] * .pi / 180.0).scaledBy(x: sx, y: sy)
        }))
    }

    // MARK: more_upload

    /// The file flight finishes while the history is still easing into place.
    /// Keep the same live bubble until its chat cell takes over at the same origin.
    func settleDemoFile(_ flight: UIView, into cell: UIView, completion: @escaping () -> Void) {
        guard self.timeline != nil, self.script.draftAsCaption == true, self.displayLink != nil,
              let parent = flight.superview, let window = parent.window, cell.window === window else {
            completion()
            return
        }
        let start = self.now
        let easeDuration = 0.2
        let deadline = start + 0.5
        let tolerance = 0.5 / window.traitCollection.displayScale
        let origin = flight.frame.origin
        var finished = false
        self.animations.append((end: deadline, update: { [weak self, weak flight, weak cell, weak parent] now in
            guard !finished else { return }
            guard let flight, let cell, let parent, flight.superview === parent, parent.window != nil, cell.window === parent.window else {
                finished = true
                completion()
                return
            }
            // Follow the cell's model position as the caption clears.
            let target = cell.convert(flight.bounds.origin, to: parent)
            let t = CGFloat(min(1.0, max(0.0, (now - start) / easeDuration)))
            let weight = t * t * (3.0 - 2.0 * t)
            flight.frame.origin = CGPoint(x: origin.x + (target.x - origin.x) * weight,
                                          y: origin.y + (target.y - origin.y) * weight)

            // CoreList can still be scrolling even after the model reaches its
            // destination. Hand off only when the rendered origins also match.
            guard t >= 1.0 else { return }
            var aligned = false
            if let source = flight.layer.presentation(), let destination = cell.layer.presentation() {
                let a = source.convert(source.bounds.origin, to: nil)
                let b = destination.convert(source.bounds.origin, to: nil)
                aligned = hypot(a.x - b.x, a.y - b.y) <= tolerance
            }
            if aligned || now >= deadline {
                finished = true
                self?.log("file landing: \(aligned ? "aligned" : "timeout") at \(now)")
                completion()
            }
        }))
    }

    fileprivate func demoRecordStartTops() {
        self.demoStartTops = [:]
        self.demoScrollAccum = 0.0
        self.demoNoteLaidOutTops()
    }

    /// Every laid-out message not known yet recorded in start coordinates (its top + the displacement since then).
    fileprivate func demoNoteLaidOutTops() {
        self.targets.currentChat?.chatDisplayNode.historyNode.forEachVisibleMessageItemNode { node in
            if let id = node.item?.message.id, self.demoStartTops[id] == nil, let top = self.demoBubbleTop(node) {
                self.demoStartTops[id] = top + self.demoScrollAccum
            }
        }
    }

    /// The distance to scroll so that `target` (not laid out) gets its bubble's top to `y`: a laid-out message moved
    /// by the offset both had in the start position.
    fileprivate func demoAnchoredDistance(target: EngineMessage.Id, toTop y: CGFloat) -> CGFloat? {
        guard let startTarget = self.demoStartTops[target] else {
            return nil
        }
        var result: CGFloat?
        self.targets.currentChat?.chatDisplayNode.historyNode.forEachVisibleMessageItemNode { node in
            guard result == nil, let id = node.item?.message.id, let startAnchor = self.demoStartTops[id], let top = self.demoBubbleTop(node) else {
                return
            }
            result = top - (y + startAnchor - startTarget)
        }
        return result
    }

    /// A message's bubble top now (window pt): its node when laid out, else through a laid-out message and the offset
    /// both had in the start position.
    fileprivate func demoLiveTop(_ id: EngineMessage.Id) -> CGFloat? {
        var result: CGFloat?
        self.targets.currentChat?.chatDisplayNode.historyNode.forEachVisibleMessageItemNode { node in
            if result == nil, node.item?.message.id == id, let top = self.demoBubbleTop(node) {
                result = top
            }
        }
        if result != nil {
            return result
        }
        guard let startTarget = self.demoStartTops[id] else {
            return nil
        }
        self.targets.currentChat?.chatDisplayNode.historyNode.forEachVisibleMessageItemNode { node in
            guard result == nil, let anchorId = node.item?.message.id, let startAnchor = self.demoStartTops[anchorId], let top = self.demoBubbleTop(node) else {
                return
            }
            result = top + (startTarget - startAnchor)
        }
        return result
    }

    private func demoHistoryFile(_ n: Int, _ what: String) -> (id: EngineMessage.Id, file: TelegramMediaFile, node: ChatMessageItemView?)? {
        guard let found = self.demoHistoryMessage(n), let view = self.targets.currentChat?.chatDisplayNode.historyNode.originalHistoryView, let entry = view.entries.first(where: { $0.message.id == found.id }), let file = entry.message.media.first(where: { $0 is TelegramMediaFile }) as? TelegramMediaFile else {
            self.fail("\(what): message \(n) has no file")
            return nil
        }
        return (found.id, file, found.node)
    }

    fileprivate func demoStartDownload(message n: Int) {
        guard let found = self.demoHistoryFile(n, "startDownload") else {
            return
        }
        let account = self.context.account
        let id = found.id
        let ok = TelegramOfflineDemo.startScriptedDownload(resourceId: found.file.resource.id, started: {
            // the item laid out again: the video's autoplay gate opens
            offlineDemoTouchMessage(account: account, id: id)
        })
        if !ok {
            self.fail("startDownload: message \(n) has no scripted download")
            return
        }
        self.log("command startDownload message \(n) id=\(id.id) at \(self.round3(self.now))")
    }

    fileprivate func demoRestartDownload(message n: Int, at: Double, videoAt: Double?) {
        guard let found = self.demoHistoryFile(n, "restartDownload") else {
            return
        }
        if !TelegramOfflineDemo.restartScriptedDownload(resourceId: found.file.resource.id, at: at) {
            self.fail("restartDownload: message \(n) has no scripted download")
            return
        }
        var seeked = false
        if let node = found.node as? ChatMessageBubbleItemNode {
            for content in node.contentNodes {
                if let media = content as? ChatMessageMediaBubbleContentNode {
                    media.demoSeekVideo(videoAt ?? at)
                    seeked = true
                }
            }
        }
        self.log("command restartDownload message \(n) at \(at) video \(seeked ? "\(videoAt ?? at)" : "not laid out") at \(self.round3(self.now))")
    }

    fileprivate func demoDeleteSent(toMessage: Int?, topOffset: CGFloat, cue: String? = nil, includeIncoming: Bool = false, dust: Bool = false, loadedBatch: Bool = false) {
        guard let chat = self.targets.currentChat, let peerId = chat.chatLocation.peerId else {
            self.fail("deleteSent: no chat on screen")
            return
        }
        if dust, let cue {
            let history = chat.chatDisplayNode.historyNode
            let pass = self.messagePass
            let ids = (includeIncoming ? pass.owned : pass.sent).filter { $0.peerId == peerId }
            var stableIds = Set<UInt32>()
            func collect(_ node: ChatMessageItemView) {
                guard let item = node.item, !node.isHidden, loadedBatch || node.view.window != nil else { return }
                for (message, _) in item.content where ids.contains(message.id) {
                    stableIds.insert(message.stableId)
                }
            }
            if loadedBatch {
                // A video can push the first bubble just beyond the viewport.
                // Match the native dust renderer's loaded nodes, still requiring
                // snapshots for every single ID owned by this pass.
                history.forEachItemNode { node in
                    if let message = node as? ChatMessageItemView { collect(message) }
                }
            } else {
                history.forEachVisibleMessageItemNode(collect)
            }
            guard !ids.isEmpty, stableIds.count == ids.count, history.demoDustEvent == nil else {
                self.fail("deleteSent: matched \(stableIds.count) of \(ids.count) messages for native dust")
                return
            }
            // Register every bubble before the single Postbox transaction. The
            // list owns both the particle effect and the collapse of the gap.
            history.demoDustEvent = { [weak self, weak pass] snapshots in
                guard let self, let pass, self.messagePass === pass, !self.didFinishPass else { return }
                if let snapshots, snapshots != ids {
                    self.fail("deleteSent: incomplete native dust batch")
                    return
                }
                if snapshots == nil { pass.dissolved.insert(cue) }
                self.log("dust " + self.jsonLine([
                    "cue": cue, "event": snapshots == nil ? "finished" : "started",
                    "at": self.round3(self.now),
                    "ids": ids.map { "\($0.peerId.toInt64()):\($0.namespace):\($0.id)" }.sorted()
                ]))
            }
            history.setCurrentDeleteAnimationCorrelationIds(stableIds)
        }
        let _ = (self.removePassMessages(peerIds: [peerId], cue: cue, includeIncoming: includeIncoming)
        |> deliverOnMainQueue).startStandalone(completed: { [weak self] in
            guard let self else {
                return
            }
            self.log("command deleteSent: deleted at \(self.round3(self.now))")
            if let n = toMessage {
                self.demoScrollJumped = true
                self.demoScrollMessage(n, toTop: topOffset) { [weak self] done in
                    self?.log("command deleteSent: message \(n) re-pinned \(done ? "" : "NOT ")at \(topOffset)")
                }
            }
        })
    }

    private func zoomAnimation(_ zoomed: CATransform3D, inDuration: Double, hold: Double, outDuration: Double) -> CAKeyframeAnimation {
        let total = inDuration + hold + outDuration
        let animation = CAKeyframeAnimation(keyPath: "transform")
        var values = [NSValue(caTransform3D: CATransform3DIdentity)]
        var times: [NSNumber] = [0]
        var curves: [CAMediaTimingFunction] = []
        func phase(_ track: OfflineDemoMotion.Track?, start: Double, length: Double, expanding: Bool) {
            let samples = track?.values ?? [0, 1]
            let fallback: CAMediaTimingFunctionName = expanding ? .easeOut : .easeInEaseOut
            for index in 1 ..< samples.count {
                let progress = CGFloat(expanding ? samples[index] : 1 - samples[index])
                // Interpolate both translation and scale to keep the pivot fixed.
                var transform = CATransform3DIdentity
                transform.m11 += (zoomed.m11 - 1) * progress
                transform.m22 += (zoomed.m22 - 1) * progress
                transform.m41 = zoomed.m41 * progress
                transform.m42 = zoomed.m42 * progress
                values.append(NSValue(caTransform3D: transform))
                let time = start + length * (Double(index) / Double(samples.count - 1))
                times.append(NSNumber(value: time / total))
                curves.append(CAMediaTimingFunction(name: track == nil ? fallback : .linear))
            }
        }
        phase(self.effectMotion?.zoomIn, start: 0, length: inDuration, expanding: true)
        if hold > 0 {
            values.append(NSValue(caTransform3D: zoomed))
            times.append(NSNumber(value: (inDuration + hold) / total))
            curves.append(CAMediaTimingFunction(name: .linear))
        }
        phase(self.effectMotion?.zoomOut, start: inDuration + hold, length: outDuration, expanding: false)
        animation.values = values
        animation.keyTimes = times
        animation.timingFunctions = curves
        animation.duration = total
        return animation
    }

    fileprivate func demoPillZoom(message n: Int, scale: Double, inDuration: Double, hold: Double, outDuration: Double) {
        guard let found = self.demoHistoryMessage(n), let node = found.node as? ChatMessageBubbleItemNode, let badge = node.contentNodes.compactMap({ ($0 as? ChatMessageMediaBubbleContentNode)?.demoBadgeNode }).first else {
            self.fail("pillZoom: message \(n) has no pill on screen")
            return
        }
        let layer = badge.layer
        // The size and duration labels redraw independently as playback and
        // download progress advance. Changing their contentsScale mid-draw
        // shrinks the pending bitmap until the next update. Zoom the parent
        // only, keeping each text node's native rendering scale throughout.
        let size = layer.bounds.size
        let dx = -size.width * layer.anchorPoint.x, dy = -size.height * layer.anchorPoint.y
        var zoomed = CATransform3DMakeTranslation(dx, dy, 0.0)
        zoomed = CATransform3DScale(zoomed, CGFloat(scale), CGFloat(scale), 1.0)
        zoomed = CATransform3DTranslate(zoomed, -dx, -dy, 0.0)
        let total = inDuration + hold + outDuration
        let animation = self.zoomAnimation(zoomed, inDuration: inDuration, hold: hold, outDuration: outDuration)
        layer.zPosition = 10.0
        layer.add(animation, forKey: "demoPillZoom")
        Queue.mainQueue().after(total) {
            layer.zPosition = 0.0
        }
        self.log("command pillZoom message \(n) id=\(found.id.id) scale \(scale) pill \(layer.frame)")
    }

    fileprivate func demoSizePulse(title: String, scale: Double, inDuration: Double, hold: Double, outDuration: Double) {
        let windows = UIApplication.shared.connectedScenes.compactMap { $0 as? UIWindowScene }.flatMap { $0.windows }
        var row: ListMessageFileItemNode?
        for window in windows.reversed() where row == nil {
            let views = OfflineDemoTargets.views(in: window, where: { view in
                guard let node = view.asyncdisplaykit_node as? ListMessageFileItemNode, view.window != nil else {
                    return false
                }
                return node.demoTitleText == title
            })
            row = views.first.flatMap { $0.asyncdisplaykit_node as? ListMessageFileItemNode }
        }
        guard let row else {
            self.fail("sizePulse: no row \"\(title)\" on screen")
            return
        }
        let text = row.demoDescriptionTextNode
        let layer = text.layer
        let size = layer.bounds.size
        let dx = -size.width * layer.anchorPoint.x, dy: CGFloat = 0.0
        var zoomed = CATransform3DMakeTranslation(dx, dy, 0.0)
        zoomed = CATransform3DScale(zoomed, CGFloat(scale), CGFloat(scale), 1.0)
        zoomed = CATransform3DTranslate(zoomed, -dx, -dy, 0.0)
        let total = inDuration + hold + outDuration
        let animation = self.zoomAnimation(zoomed, inDuration: inDuration, hold: hold, outDuration: outDuration)
        layer.zPosition = 10.0
        layer.add(animation, forKey: "demoSizePulse")
        // the text drawn purple: a purple layer masked by the text's own rendering
        let tint = CALayer()
        tint.frame = layer.bounds
        tint.backgroundColor = UIColor(red: 0x7b / 255.0, green: 0x61 / 255.0, blue: 0xff / 255.0, alpha: 1.0).cgColor
        let mask = CALayer()
        mask.frame = layer.bounds
        mask.contents = layer.contents
        mask.contentsScale = layer.contentsScale
        mask.contentsGravity = layer.contentsGravity
        tint.mask = mask
        layer.addSublayer(tint)
        Queue.mainQueue().after(total) {
            tint.removeFromSuperlayer()
            layer.zPosition = 0.0
        }
        self.log("command sizePulse \"\(title)\" scale \(scale) text \(layer.frame)")
    }

    // The reaction demo uses four independent pack items, tiled inside a
    // single animation node's bounds. Each tile keeps its original frame
    // count. Prepare the native Lottie frames in the demo warm-up pass.
    private var gridEmojiNames: [String] = []
    private var gridEmojiFrames: [[CGImage]] = []
    private var gridMessageId: EngineMessage.Id?
    private var gridRoot: CALayer?
    private var gridTiles: [CALayer] = []

    private func configureMessageGrid(names: [String], index: Int) {
        self.gridMessageId = self.demoHistoryMessage(index)?.id
        if self.gridEmojiNames == names {
            return
        }
        let paths = names.compactMap { name -> String? in
            guard let id = TelegramOfflineDemo.customEmojiFileIds[name], let file = self.todoEmojiFiles[id] else {
                return nil
            }
            return self.context.engine.resources.completedResourcePath(id: EngineMediaResource.Id(file.resource.id))
        }
        guard paths.count == 4 else {
            self.log("message grid: resolved \(paths.count) of 4 files")
            return
        }
        self.gridEmojiNames = names
        self.gridEmojiFrames = []
        DispatchQueue.global(qos: .userInitiated).async { [weak self] in
            var tiles: [[CGImage]] = []
            for path in paths {
                guard let data = try? Data(contentsOf: URL(fileURLWithPath: path)),
                      let instance = makeLottieInstance(data: TGGUnzipData(data, 8 * 1024 * 1024) ?? data, fitzModifier: .none, colorReplacements: nil),
                      instance.frameCount > 0 else {
                    return
                }
                var frames: [CGImage] = []
                for j in 0 ..< Int(instance.frameCount) {
                    let size = CGSize(width: 264, height: 264)
                    guard let ctx = DrawingContext(size: size, scale: 1.0, opaque: false, clear: true) else {
                        return
                    }
                    instance.renderFrame(with: Int32(j), into: ctx.bytes.assumingMemoryBound(to: UInt8.self), width: 264, height: 264, bytesPerRow: Int32(ctx.bytesPerRow))
                    guard let image = ctx.generateImage()?.cgImage else {
                        return
                    }
                    frames.append(image)
                }
                tiles.append(frames)
            }
            let result = tiles
            DispatchQueue.main.async { [weak self] in
                if let self, self.gridEmojiNames == names {
                    self.gridEmojiFrames = result
                    self.log("message grid: \(result.map { $0.count }) frames ready")
                }
            }
        }
    }

    private func displayMessageGrid(_ impl: DefaultAnimatedStickerNodeImpl, frame: Int) {
        guard self.gridEmojiFrames.count == 4, let parent = impl.view.superview else {
            return
        }
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        defer { CATransaction.commit() }
        if self.gridRoot?.superlayer !== parent.layer {
            self.gridRoot?.removeFromSuperlayer()
            let container = CALayer()
            parent.layer.insertSublayer(container, above: impl.view.layer)
            self.gridRoot = container
            self.gridTiles = (0 ..< 4).map { _ in
                let tile = CALayer()
                tile.contentsGravity = .resizeAspect
                tile.magnificationFilter = .linear
                tile.minificationFilter = .trilinear
                container.addSublayer(tile)
                return tile
            }
        }
        impl.view.isHidden = true
        self.gridRoot?.frame = impl.view.frame
        let side = min(impl.view.bounds.width, impl.view.bounds.height) * 0.5
        for (k, tile) in self.gridTiles.enumerated() {
            let set = self.gridEmojiFrames[k]
            tile.frame = CGRect(x: CGFloat(k % 2) * side, y: CGFloat(k / 2) * side, width: side, height: side)
            tile.contents = set[((frame % set.count) + set.count) % set.count]
        }
    }

    func playAllStickers(frame: Int, rate: Double) {
        self.allStickersClock = (frame, self.tickClipTime, rate)
        self.allStickersNodes.removeAllObjects()
        self.log("command playSticker allStickers: frame \(frame) at \(self.round3(self.now))")
    }

    /// Every visible sticker message brought to the clock's frame (a step or two forward, else a seek).
    private func stepAllStickers(_ clock: (frame: Int, armedAt: Double, rate: Double)) {
        let elapsed = Int(((self.tickClipTime - clock.armedAt) * 60.0 * clock.rate).rounded())
        self.targets.currentChat?.chatDisplayNode.historyNode.forEachItemNode { itemNode in
            guard let node = itemNode as? ChatMessageAnimatedStickerItemNode, let item = node.item, item.message.media.contains(where: { $0 is TelegramMediaFile }), let impl = node.animationNode as? DefaultAnimatedStickerNodeImpl, impl.view.window != nil, impl.currentFrameCount > 0 else {
                return
            }
            if item.message.id == self.gridMessageId && self.gridEmojiFrames.count == 4 {
                self.displayMessageGrid(impl, frame: clock.frame + elapsed)
                return
            }
            let count = impl.currentFrameCount
            var target = ((clock.frame + elapsed) % count + count) % count
            if let styles = self.stickerMotion, let file = item.message.media.first(where: { $0 is TelegramMediaFile }) as? TelegramMediaFile {
                for attribute in file.attributes {
                    if case let .Sticker(emoji, _, _) = attribute, let style = styles[emoji] ?? styles["*"] {
                        target = style.frame(at: self.tickClipTime, count: count)
                        if !self.allStickersNodes.contains(impl) {
                            self.log("motion " + self.jsonLine(["part": "sticker", "emoji": emoji, "rate": style.rate, "phase": style.phase, "frames": count, "at": self.round3(self.now)]))
                        }
                        break
                    }
                }
            }
            if !self.allStickersNodes.contains(impl) {
                impl.demoExternalClock = true
                impl.play(firstFrame: false, fromIndex: target)
                self.allStickersNodes.add(impl)
                return
            }
            let ahead = ((target - impl.currentFrameIndex) % count + count) % count
            if ahead >= 1 && ahead <= 3 {
                for _ in 0 ..< ahead {
                    impl.demoStepFrame()
                }
            } else if ahead != 0 {
                impl.play(firstFrame: false, fromIndex: target)
            }
        }
    }

    func bubbleZoom(message n: Int, scale: Double, duration: Double) {
        guard let found = self.demoHistoryMessage(n), let node = found.node else {
            self.log("command bubbleZoom FAILED: message \(n) is not laid out")
            return
        }
        let layer = node.layer
        let key = ObjectIdentifier(node)
        let base = self.zoomBaseTransforms[key] ?? layer.transform
        let bubble = node.contentFrame()
        let bounds = node.bounds
        let up = scale > 1.001
        var target = base
        if up {
            // about the bubble's leading edge (vertical centre), in the node's own coordinates, before its own transform
            let dx = bubble.minX - bounds.midX
            // A large video has the counter at its top. Pin that edge while
            // expanding so its transport controls stay clear of the file above.
            let verticalAnchor = bubble.height > 160.0 ? bubble.minY : bubble.midY
            let dy = verticalAnchor - bounds.midY
            var local = CATransform3DMakeTranslation(dx, dy, 0.0)
            local = CATransform3DScale(local, CGFloat(scale), CGFloat(scale), 1.0)
            local = CATransform3DTranslate(local, -dx, -dy, 0.0)
            target = CATransform3DConcat(local, base)
            self.zoomBaseTransforms[key] = base
            layer.shadowPath = UIBezierPath(roundedRect: bubble, cornerRadius: 17.0).cgPath
            layer.shadowColor = UIColor.black.cgColor
            layer.shadowRadius = 14.0
            layer.shadowOffset = .zero
            layer.zPosition = 10.0
        }
        let from = layer.presentation()?.transform ?? layer.transform
        let animation = CABasicAnimation(keyPath: "transform")
        animation.fromValue = NSValue(caTransform3D: from)
        animation.toValue = NSValue(caTransform3D: target)
        animation.duration = duration
        animation.timingFunction = CAMediaTimingFunction(name: up ? .easeOut : .easeInEaseOut)
        layer.transform = target
        let zoom = self.stage.bubbleZoom(animation, from: from, to: target)
        layer.add(zoom, forKey: "demoBubbleZoom")
        if self.script.feature == "faster_download", n == 11 || n == 7 {
            // Keep the visual gutters as the document grows. Apply a presentation offset
            // in the history's own axis, without fighting the scrolling list's layout.
            let roomKey = "demoDocumentGutter"
            let extra = max(0.0, CGFloat(scale - 1.0) * bubble.height * 0.5 + 1.5)
            for index in 6 ... (n + 1) where index != n {
                guard let sibling = self.demoHistoryMessage(index)?.node,
                      let parent = sibling.view.superview else { continue }
                let first = parent.convert(CGPoint.zero, from: nil)
                let second = parent.convert(CGPoint(x: 0.0, y: index > n ? -extra : extra), from: nil)
                let siblingLayer = sibling.layer
                let movement = CABasicAnimation(keyPath: "position.y")
                movement.isAdditive = true
                movement.timingFunction = animation.timingFunction
                movement.duration = duration
                if up {
                    movement.fromValue = NSNumber(value: 0.0)
                    movement.toValue = NSNumber(value: Double(second.y - first.y))
                    movement.fillMode = .forwards
                    movement.isRemovedOnCompletion = false
                } else {
                    // The stage may have replaced the outward animation by
                    // sampled keys. Read the final additive offset in both cases.
                    let previous = siblingLayer.animation(forKey: roomKey)
                    guard let offset = (previous as? CABasicAnimation)?.toValue
                        ?? (previous as? CAKeyframeAnimation)?.values?.last else { continue }
                    movement.fromValue = offset
                    movement.toValue = NSNumber(value: 0.0)
                }
                siblingLayer.add(movement, forKey: roomKey)
            }
        }
        let shadow = CABasicAnimation(keyPath: "shadowOpacity")
        shadow.fromValue = layer.presentation()?.shadowOpacity ?? layer.shadowOpacity
        shadow.toValue = up ? 0.22 : 0.0
        shadow.duration = zoom.duration
        layer.shadowOpacity = up ? 0.22 : 0.0
        layer.add(shadow, forKey: "demoBubbleZoomShadow")
        if !up {
            self.zoomBaseTransforms[key] = nil
            Queue.mainQueue().after(zoom.duration) {
                layer.zPosition = 0.0
            }
        }
        self.log("command bubbleZoom message \(n) id=\(found.id.id) scale \(scale) over \(duration) s, bubble \(bubble)")
    }

    func playMessageSticker(frame: Int, emoji: Bool, rate: Double, renderServer: Bool = false, period: Int? = nil) {
        self.messageStickerDrivers[emoji]?.renderLayer?.removeAnimation(forKey: "demoRenderServerSticker")
        let driver = MessageStickerDriver(emoji: emoji, frame: frame, armedAt: self.tickClipTime, rate: rate)
        // a sticker file message; ai_compose stage 2 (DECISIONS 6): message "emoji" = the big custom emoji's inline layer
        driver.renderServer = renderServer
        driver.period = period
        self.messageStickerDrivers[emoji] = driver
        self.pickUpMessageSticker(driver)
        if driver.node == nil {
            self.log("command playSticker \(emoji ? "emoji" : "sticker"): frame \(frame) armed at \(self.round3(self.now)) (off screen)")
        } else {
            self.log("command playSticker \(emoji ? "emoji" : "sticker"): frame \(frame) rate \(rate) at \(self.round3(self.now)) driven")
        }
    }

    /// A driver's node (re-)acquired in phase: the frame due now from the driver's clock.
    private func pickUpMessageSticker(_ driver: MessageStickerDriver) {
        if driver.emoji && driver.renderServer {
            // ai_compose stage 2 (DECISIONS 6): no sticker node to step, the render server plays the inline emoji layer
            self.pickUpBigCustomEmoji(driver)
            return
        }
        let elapsed = Int(((self.tickClipTime - driver.armedAt) * 60.0 * driver.rate).rounded())
        // a node whose animation is not loaded yet is picked up only at the command itself (its frame is the beat's)
        guard let impl = self.chatStickerNode(emoji: driver.emoji), impl.currentFrameCount > 0 || elapsed == 0 else {
            return
        }
        let count = impl.currentFrameCount
        let frame = count > 0 ? ((driver.frame + elapsed) % count + count) % count : driver.frame
        impl.demoExternalClock = true
        impl.play(firstFrame: false, fromIndex: frame)
        let wasPickedUp = driver.node != nil
        driver.node = impl
        driver.pickedElapsed = elapsed
        driver.stepped = 0
        if wasPickedUp || elapsed > 0 {
            self.log("playSticker: the \(driver.emoji ? "emoji" : "sticker") node picked up at frame \(frame) at \(self.round3(self.now))")
        }
        if driver.renderServer {
            if driver.renderAnimation == nil {
                self.prepareRenderServerSticker(driver)
            } else {
                self.attachRenderServerSticker(driver, node: impl)
            }
        }
    }

    /// voice_to_text stage 2 (DECISIONS 42): the driven sticker message played by the render server. Stepped from the main
    /// thread, each new frame reached the simulator's screen in a commit of its own 3–5 ms after the render server's vsync
    /// composite whenever another Core Animation animation was running (the subtitle cross-fade, the transcribe arcs, the
    /// round video, the recorder): the recorder kept both pictures and the 60 fps normaliser showed the old frame on one
    /// slot and two steps on a later one (39 duck holds in the 11-08 take while the app stepped 60.0 times a second).
    /// The frames are rendered once off the main thread at the size the message node renders them (384 px for a 512 px
    /// sticker, as ChatMessageAnimatedStickerItemNode sets up its node), then a discrete `contents` keyframe animation
    /// shows the frame the main-thread driver would show on each clip frame, one key per display frame, its boundaries
    /// half-way between vsyncs. Until the frames exist (the warm-up pass) the main-thread driver runs.
    private func chatStickerItem() -> (node: DefaultAnimatedStickerNodeImpl, file: TelegramMediaFile)? {
        var found: (node: DefaultAnimatedStickerNodeImpl, file: TelegramMediaFile)?
        self.targets.currentChat?.chatDisplayNode.historyNode.forEachItemNode { itemNode in
            guard found == nil, let node = itemNode as? ChatMessageAnimatedStickerItemNode, let item = node.item, let impl = node.animationNode as? DefaultAnimatedStickerNodeImpl, impl.view.window != nil, let file = item.message.media.first(where: { $0 is TelegramMediaFile }) as? TelegramMediaFile else {
                return
            }
            found = (impl, file)
        }
        return found
    }

    private func prepareRenderServerSticker(_ driver: MessageStickerDriver, file explicitFile: TelegramMediaFile? = nil, size explicitSize: CGSize? = nil) {
        guard driver.renderAnimation == nil, let file = explicitFile ?? self.chatStickerItem()?.file else {
            return
        }
        guard let path = self.context.engine.resources.completedResourcePath(id: EngineMediaResource.Id(file.resource.id)) else {
            self.log("playSticker renderServer: the sticker file is not stored; stepped from the main thread")
            return
        }
        if let frames = OfflineDemoScriptRunner.renderServerStickerFrames[path] {
            self.buildRenderServerSticker(driver, frames: frames)
            return
        }
        if OfflineDemoScriptRunner.renderServerStickerPending.contains(path) {
            return
        }
        OfflineDemoScriptRunner.renderServerStickerPending.insert(path)
        let size = explicitSize ?? (file.dimensions?.cgSize ?? CGSize(width: 512.0, height: 512.0)).aspectFitted(CGSize(width: 384.0, height: 384.0))
        let started = CACurrentMediaTime()
        DispatchQueue.global(qos: .userInitiated).async { [weak self, weak driver] in
            var rendered: [CGImage] = []
            if let data = try? Data(contentsOf: URL(fileURLWithPath: path)), let instance = makeLottieInstance(data: TGGUnzipData(data, 8 * 1024 * 1024) ?? data, fitzModifier: .none, colorReplacements: nil) {
                for index in 0 ..< Int(instance.frameCount) {
                    guard let context = DrawingContext(size: size, scale: 1.0, opaque: false, clear: true) else {
                        rendered = []
                        break
                    }
                    instance.renderFrame(with: Int32(index), into: context.bytes.assumingMemoryBound(to: UInt8.self), width: Int32(size.width), height: Int32(size.height), bytesPerRow: Int32(context.bytesPerRow))
                    guard let image = context.generateImage()?.cgImage else {
                        rendered = []
                        break
                    }
                    rendered.append(image)
                }
            }
            let frames = rendered
            DispatchQueue.main.async {
                OfflineDemoScriptRunner.renderServerStickerPending.remove(path)
                guard let self else {
                    return
                }
                if frames.isEmpty {
                    self.log("playSticker renderServer: the frames could not be rendered; stepped from the main thread")
                    return
                }
                OfflineDemoScriptRunner.renderServerStickerFrames[path] = frames
                self.log("playSticker renderServer: \(frames.count) frames \(Int(size.width))x\(Int(size.height)) prerendered in \(Int((CACurrentMediaTime() - started) * 1000.0)) ms")
                if let driver, self.messageStickerDrivers[driver.emoji] === driver {
                    self.buildRenderServerSticker(driver, frames: frames)
                }
            }
        }
    }

    private func buildRenderServerSticker(_ driver: MessageStickerDriver, frames: [CGImage]) {
        guard let displayLink = self.displayLink, !frames.isEmpty else {
            return
        }
        let count = frames.count
        let armedFrame = Int((driver.armedAt * 60.0).rounded())
        let plainRate = abs(driver.rate - 1.0) < 1e-9
        let period = max(1, driver.period ?? (plainRate ? count : Int((self.script.duration * 60.0).rounded()) - 1))
        // clip frame k shows the main-thread driver's target for k (same rounding), so the phase bookkeeping is unchanged
        let values: [Any] = (0 ..< period).map { k -> Any in
            let elapsed = Int((Double(k - armedFrame) * driver.rate).rounded())
            return frames[((driver.frame + elapsed) % count + count) % count]
        }
        let animation = CAKeyframeAnimation(keyPath: "contents")
        animation.values = values
        animation.keyTimes = (0 ... period).map { NSNumber(value: Double($0) / Double(period)) }
        animation.calculationMode = .discrete
        animation.duration = Double(period) / 60.0
        animation.repeatCount = .infinity
        animation.fillMode = .both
        animation.isRemovedOnCompletion = false
        driver.renderAnimation = animation
        // key k from half a frame before clip frame k's vsync to half a frame after it (the vsync composite and the
        // app's commit 3–5 ms later show the same key)
        let nowFrame = Int((self.tickClipTime * 60.0).rounded())
        driver.renderBegin = displayLink.timestamp - Double(((nowFrame % period) + period) % period) / 60.0 - 0.5 / 60.0
        self.log("playSticker renderServer: \(count) frames, a table of \(period) clip frames, at \(self.round3(self.now))")
        if let node = driver.node {
            self.attachRenderServerSticker(driver, node: node)
        } else if driver.emoji {
            self.pickUpBigCustomEmoji(driver)
        }
    }

    private func attachRenderServerSticker(_ driver: MessageStickerDriver, node: DefaultAnimatedStickerNodeImpl) {
        // the node's renderer: its only view-backed subnode (a UIImageView); the other is the layer-backed events node
        guard let animation = driver.renderAnimation, node.isNodeLoaded, let layer = node.subnodes?.first(where: { !$0.isLayerBacked && $0.isNodeLoaded })?.layer else {
            return
        }
        if driver.renderLayer === layer, let existing = layer.animation(forKey: "demoRenderServerSticker") {
            // ai_compose (stage 3): an ancestor's timing can move under an attached table (the AI editor sheet pauses the
            // covered chat's layer time): the table then lags its clip-frame grid (the frog ~40 frames off at the seam);
            // re-synced as soon as the layer's own clock no longer puts key k on clip frame k
            let expected = layer.convertTime(driver.renderBegin, from: nil)
            if abs(existing.beginTime - expected) < 0.5 / 60.0 {
                return
            }
            self.log("playSticker renderServer: re-synced (\(Int(((existing.beginTime - expected) * 60.0).rounded())) frames) at \(self.round3(self.now))")
        }
        driver.renderLayer?.removeAnimation(forKey: "demoRenderServerSticker")
        guard let attached = animation.copy() as? CAKeyframeAnimation else {
            return
        }
        attached.beginTime = layer.convertTime(driver.renderBegin, from: nil)
        layer.add(attached, forKey: "demoRenderServerSticker")
        driver.renderLayer = layer
        self.log("playSticker renderServer: attached at \(self.round3(self.now))")
    }

    /// ai_compose stage 2 (DECISIONS 6): the big custom emoji message (a text message drawn as one emoji by
    /// ChatMessageAnimatedStickerItemNode's TextNodeWithEntities: an inline layer on the emoji renderer's own timer, which
    /// pauses while the AI sheet takes the focus and drops ticks over main-thread stalls) and its file.
    func restartInlineEmoji(frame: Int) {
        var keys = Set<String>()
        var count = 0
        let renderer = self.context.animationRenderer
        self.targets.currentChat?.chatDisplayNode.historyNode.forEachItemNode { itemNode in
            guard itemNode.view.window != nil else {
                return
            }
            var stack: [CALayer] = [itemNode.layer]
            while let layer = stack.popLast() {
                if let emojiLayer = layer as? InlineStickerItemLayer, let file = emojiLayer.file, emojiLayer.bounds.width > 0.0 {
                    let itemId = file.resource.id.stringRepresentation
                    let scale = min(2.0, UIScreenScale)
                    // TextNodeWithEntities lays the layer out at the item size; its point size is floor(size × 1.3)
                    for side in [floor(emojiLayer.bounds.width * 1.3), emojiLayer.bounds.width] {
                        let size = CGSize(width: side * scale, height: side * scale)
                        let key = "\(itemId)/\(Int(size.width))"
                        if keys.insert(key).inserted {
                            renderer.setFrameIndex(itemId: itemId, size: size, frameIndex: frame, placeholder: UIImage())
                            count += 1
                        }
                    }
                } else {
                    stack.append(contentsOf: layer.sublayers ?? [])
                }
            }
        }
        self.log("command restartInlineEmoji: frame \(frame), \(count) renderer keys at \(self.round3(self.now))")
    }

    private func chatBigCustomEmojiLayer() -> (layer: InlineStickerItemLayer, file: TelegramMediaFile)? {
        var found: (layer: InlineStickerItemLayer, file: TelegramMediaFile)?
        self.targets.currentChat?.chatDisplayNode.historyNode.forEachItemNode { itemNode in
            guard found == nil, let node = itemNode as? ChatMessageAnimatedStickerItemNode, let item = node.item, !item.message.media.contains(where: { $0 is TelegramMediaFile }), node.view.window != nil else {
                return
            }
            var stack: [CALayer] = [node.layer]
            while found == nil, let layer = stack.popLast() {
                if let emojiLayer = layer as? InlineStickerItemLayer, let file = emojiLayer.file {
                    found = (emojiLayer, file)
                } else {
                    stack.append(contentsOf: layer.sublayers ?? [])
                }
            }
        }
        return found
    }

    /// ai_compose stage 2 (DECISIONS 6): the render-server table on the big custom emoji's inline layer (its frames
    /// prerendered at the emoji renderer's pixel size); a no-op while attached, re-attached to a re-made layer.
    private func pickUpBigCustomEmoji(_ driver: MessageStickerDriver) {
        if self.script.feature == "animated_emoji" {
            // The bottom crop cuts through the date above the large emoji.
            // Keep the list geometry intact, including when a send recreates a header.
            self.targets.currentChat?.chatDisplayNode.historyNode.forEachItemHeaderNode { header in
                if header is ChatMessageDateHeaderNode, !header.isHidden {
                    header.isHidden = true
                }
            }
        }
        if self.script.feature == "animated_emoji", let layer = driver.renderLayer {
            // A history reset may retain the old renderer in a detached sub-tree. Reconnect to the
            // in-window emoji if it was replaced, even if the previous layer still has a superlayer.
            if let current = self.chatBigCustomEmojiLayer(), current.layer !== layer {
                driver.renderLayer = nil
            } else {
                self.positionPartyEmoji(layer)
            }
        }
        if let layer = driver.renderLayer, layer.superlayer != nil, let existing = layer.animation(forKey: "demoRenderServerSticker") {
            // stage 3: re-synced when an ancestor's timing moved (see attachRenderServerSticker)
            let expected = layer.convertTime(driver.renderBegin, from: nil)
            if abs(existing.beginTime - expected) < 0.5 / 60.0 {
                return
            }
            if self.script.feature == "ai_compose" || self.script.feature == "animated_emoji" {
                // During an outgoing history insertion a parent can be paused
                // for one transaction. Its local time is momentarily unrelated
                // to the clip clock. Do not replace a 600–1170 frame animation
                // twice. Once live again, adjust the phase on the leaf alone.
                let delta = existing.beginTime - expected
                let rate = layer.convertTime(driver.renderBegin + 1.0, from: nil) - expected
                if abs(rate - 1.0) < 0.01, abs(delta) < 0.4 {
                    CATransaction.begin()
                    CATransaction.setDisableActions(true)
                    layer.timeOffset += delta
                    CATransaction.commit()
                }
                return
            }
            layer.removeAnimation(forKey: "demoRenderServerSticker")
            if let animation = driver.renderAnimation, let attached = animation.copy() as? CAKeyframeAnimation {
                attached.beginTime = expected
                layer.add(attached, forKey: "demoRenderServerSticker")
                self.log("playSticker renderServer: the big custom emoji re-synced (\(Int(((existing.beginTime - expected) * 60.0).rounded())) frames) at \(self.round3(self.now))")
            }
            return
        }
        guard let found = self.chatBigCustomEmojiLayer(), found.layer.bounds.width > 0.0 else {
            return
        }
        guard let animation = driver.renderAnimation else {
            if !driver.renderPrepared {
                // TextNodeWithEntities: point size floor(item size × 1.3); InlineStickerItemLayer: scale at most 2
                driver.renderPrepared = true
                let side = floor(found.layer.bounds.width * 1.3) * min(2.0, UIScreenScale)
                self.prepareRenderServerSticker(driver, file: found.file, size: CGSize(width: side, height: side))
            }
            return
        }
        driver.renderLayer?.removeAnimation(forKey: "demoRenderServerSticker")
        guard let attached = animation.copy() as? CAKeyframeAnimation else {
            return
        }
        attached.beginTime = found.layer.convertTime(driver.renderBegin, from: nil)
        if self.script.feature == "animated_emoji" {
            self.positionPartyEmoji(found.layer)
        }
        found.layer.add(attached, forKey: "demoRenderServerSticker")
        driver.renderLayer = found.layer
        self.log("playSticker renderServer: the big custom emoji attached at \(self.round3(self.now))")
    }

    private func positionPartyEmoji(_ layer: CALayer) {
        // The system keyboard and the taller emoji panel use different message layouts. Keep the
        // presentation transform independent of TextNode's frame assignment during send and rewind.
        let key = "demoPartyEmojiPlacement"
        if layer.animation(forKey: key) != nil {
            return
        }
        let placement = NSValue(caTransform3D: CATransform3DMakeAffineTransform(
            CGAffineTransform(translationX: -2.0, y: 14.0).scaledBy(x: 0.96, y: 0.96)
        ))
        let fixed = CABasicAnimation(keyPath: "transform")
        fixed.fromValue = placement
        fixed.toValue = placement
        fixed.duration = 1.0
        fixed.repeatCount = .infinity
        fixed.isRemovedOnCompletion = false
        fixed.fillMode = .both
        layer.add(fixed, forKey: key)
    }

    /// todo: a chat sticker node made again (back on screen) continues the phase clock of the last playSticker.
    private func reacquireDrivenSticker(now: Double) {
        guard let impl = self.chatStickerNode(), impl.currentFrameCount > 0 else {
            return
        }
        let frame = (self.stickerDriverFrame + Int(((now - self.stickerDriverStart) * 60.0).rounded())) % impl.currentFrameCount
        impl.demoExternalClock = true
        impl.play(firstFrame: false, fromIndex: frame)
        self.greetingDriverNode = impl
        self.greetingDriverStart = self.tickClipTime
        self.greetingDriverStepped = 0
        self.log("playSticker: the sticker node picked up at frame \(frame) at \(self.round3(now))")
    }

    func playGreetingSticker(frame: Int, drive: Bool = false, messageSticker: Bool = false) {
        self.greetingDriverNode = nil
        var found: AnimatedStickerNode?
        if messageSticker {
            // todo: the chat's animated sticker message; off screen the clock is armed and the node picked up when it is back
            self.stickerDriverActive = true
            self.stickerDriverFrame = frame
            self.stickerDriverStart = self.now
            found = self.chatStickerNode()
            if found == nil {
                self.log("command playSticker: frame \(frame) armed at \(self.round3(self.now)) (the sticker is off screen)")
                return
            }
        } else {
            guard let content = self.targets.currentChat?.chatDisplayNode.emptyNode?.demoGreetingContent else {
                self.log("command playGreetingSticker: no greeting card on screen")
                return
            }
            found = content.stickerNode.animationNode
        }
        guard let animationNode = found else {
            self.log("command playGreetingSticker: the sticker has no animation node yet")
            return
        }
        let wasFrame = animationNode.currentFrameIndex
        let count = animationNode.currentFrameCount
        var driven = false
        if drive, let impl = animationNode as? DefaultAnimatedStickerNodeImpl {
            impl.demoExternalClock = true
            impl.play(firstFrame: false, fromIndex: frame)
            self.greetingDriverNode = impl
            self.greetingDriverStart = self.tickClipTime
            self.greetingDriverStepped = 0
            driven = true
        } else {
            animationNode.play(firstFrame: false, fromIndex: frame)
        }
        self.log("command playGreetingSticker: frame \(frame) (was \(wasFrame) of \(count)) at \(self.round3(self.now))\(driven ? " driven" : "")")
    }

    /// Closes what is above the navigation stack: context menus, sheets, alerts, and the chat's own menu.
    func dismissOverlays() {
        if let chat = self.targets.currentChat, let contextController = chat.currentContextController {
            contextController.dismiss(completion: nil)
        }
        if let navigationController = self.navigationController {
            for controller in navigationController.globalOverlayControllers {
                if let contextController = controller as? ContextController {
                    contextController.dismiss(completion: nil)
                } else {
                    controller.dismiss(completion: nil)
                }
            }
            for controller in navigationController.overlayControllers {
                controller.dismiss(completion: nil)
            }
        }
        if let top = self.targets.topController, let presented = top.presentedViewController {
            presented.dismiss(animated: false)
        }
    }

    /// Where things are, for the log: the clip's first and last frames of a loop must agree.
    func logGeometry(_ label: String) {
        for driver in self.messageStickerDrivers.values {
            if let node = driver.node, node.currentFrameCount > 0 {
                let count = node.currentFrameCount
                let target = ((driver.frame + Int(((self.tickClipTime - driver.armedAt) * 60.0 * driver.rate).rounded())) % count + count) % count
                self.log("driver \(driver.emoji ? "emoji" : "sticker") \(label): frame \(node.currentFrameIndex) of \(count), target \(target), corrections \(driver.corrections)")
            } else {
                self.log("driver \(driver.emoji ? "emoji" : "sticker") \(label): no node")
            }
        }
        var parts: [String] = []
        if let top = self.targets.topController {
            parts.append("top=\(type(of: top))")
        }
        if let navigationController = self.navigationController {
            parts.append("stack=\(navigationController.viewControllers.count) overlays=\(navigationController.overlayControllers.count)+\(navigationController.globalOverlayControllers.count)")
        }
        if self.targets.currentChat != nil {
            let messages = self.targets.visibleMessages()
            parts.append("messages=\(messages.count)")
            for message in messages.prefix(3) {
                let frame = message.node.view.convert(message.node.contentFrame(), to: nil)
                parts.append("msg\(message.id.id)=\(Int(frame.minX.rounded())),\(Int(frame.minY.rounded())),\(Int(frame.width.rounded())),\(Int(frame.height.rounded()))")
            }
            if let panel = self.targets.currentChat?.chatDisplayNode.textInputPanelNode {
                let frame = panel.view.convert(panel.view.bounds, to: nil)
                parts.append("composer=\(Int(frame.minY.rounded()))")
            }
            if let content = self.targets.currentChat?.chatDisplayNode.emptyNode?.demoGreetingContent {
                // The greeting card and its sticker (window pt, 0.1 pt) and the sticker's animation frame: a loop's
                // first and last frames must agree on the card, and the sticker's phase must match.
                let card = content.view.convert(content.view.bounds, to: nil)
                let sticker = content.stickerNode.view.convert(content.stickerNode.view.bounds, to: nil)
                var text = "greeting=\(self.round1(card.minX)),\(self.round1(card.minY)),\(self.round1(card.width)),\(self.round1(card.height)) sticker=\(self.round1(sticker.minX)),\(self.round1(sticker.minY)),\(self.round1(sticker.width))"
                if let animationNode = content.stickerNode.animationNode {
                    text += " stickerFrame=\(animationNode.currentFrameIndex)/\(animationNode.currentFrameCount)"
                } else {
                    text += " stickerFrame=none"
                }
                parts.append(text)
            }
        } else if let listNode = self.chatListController?.demoChatListNode, self.targets.topController is ChatListControllerImpl {
            var rows: [String] = []
            listNode.forEachItemNode { node in
                guard rows.count < 3, let itemNode = node as? ChatListItemNode, let title = itemNode.titleNode.currentText?.string else {
                    return
                }
                let frame = itemNode.view.convert(itemNode.view.bounds, to: nil)
                rows.append("\"\(title.prefix(12))\"=\(Int(frame.minY.rounded()))")
            }
            parts.append("rows=[\(rows.joined(separator: " "))]")
        } else if let profile = self.targets.topController as? ProfileScreen {
            parts.append("profileV2Offset=\(self.round1(profile.offlineDemoOffset))")
        } else if let profile = self.targets.topController as? PeerInfoScreenImpl, let scrollView = profile.demoScrollView {
            parts.append("profileOffset=\(self.round1(scrollView.contentOffset.y))")
            // The demo rows (bio, business hours, …) with their window y, height and chevron centre, 0.1 pt: a loop's
            // first and last frames must agree to the pixel.
            var rows: [String] = []
            for row in self.targets.profileRows() {
                var text = "\"\(row.title)\"=\(self.round1(row.frame.minY)),\(self.round1(row.frame.height))"
                if let chevron = row.chevron {
                    text += ",chevron=\(self.round1(chevron.midX)),\(self.round1(chevron.midY))"
                }
                if let thumbnail = row.thumbnail {
                    text += ",thumb=\(self.round1(thumbnail.midX)),\(self.round1(thumbnail.midY))"
                }
                rows.append(text)
            }
            if !rows.isEmpty {
                parts.append("rows=[\(rows.joined(separator: " "))]")
            }
        } else if let location = self.targets.topController as? LocationViewController, let geometry = location.demoGeometryDescription {
            // The Location card (business_location): the close button, the sheet's top, the map centre, the panel.
            parts.append(geometry)
        }
        self.log("geometry \(label): " + parts.joined(separator: " "))
    }

    // MARK: - Warm-up reset

    /// Back to the start after the warm-up: overlays closed, the warm-up's sent messages deleted and the composer
    /// state of every chat it touched cleared, the stack popped to the root.
    private func resetAfterWarmUp(completion: @escaping () -> Void) {
        // emoji_status (DECISIONS 60): a demo video chat the warm-up left open is left (its sheet would survive the pop)
        self.demoVideoChatWarmUpReset()
        // faster_download: the scripted files undownloaded again, the zoom state and the sticker clock dropped
        TelegramOfflineDemo.resetScriptedDownloads()
        self.zoomBaseTransforms.removeAll()
        self.allStickersClock = nil
        if !TelegramOfflineDemo.scriptedDownloads.isEmpty, let view = self.targets.currentChat?.chatDisplayNode.historyNode.originalHistoryView {
            for entry in view.entries where entry.message.media.contains(where: { ($0 as? TelegramMediaFile).map { TelegramOfflineDemo.scriptedDownloads[$0.resource.id] != nil } ?? false }) {
                // laid out again: a video's inline playback stops with its download undone
                offlineDemoTouchMessage(account: self.context.account, id: entry.message.id)
            }
        }
        self.dismissOverlays()
        let peerIds = Array(self.touchedPeerIds)
        self.log("warm-up reset: \(peerIds.count) chats to clean")
        let resetPeers = Set(peerIds).union(self.messagePass.owned.map { $0.peerId })
        var cleanup: Signal<Void, NoError> = self.removePassMessages(peerIds: Array(resetPeers))
        // animated_emoji: the warm-up's picks and sends must not leave a "Recently used" group in the emoji keyboard
        cleanup = cleanup |> then(self.context.engine.stickers.clearRecentlyUsedEmoji() |> map { _ -> Void in } |> then(.single(Void())))
        if TelegramOfflineDemo.translationsEnabled {
            // translations: no stored translation left (it would show at once, no shimmer), every chat untranslated with
            // the default target language (the warm-up's "Arabic" pick)
            cleanup = cleanup |> then(offlineDemoClearTranslations(account: self.context.account))
            // the group reached through the notification is not among the touched chats
            for peerId in Set(peerIds).union(TelegramOfflineDemo.translations.keys.map { $0.peerId }) {
                cleanup = cleanup |> then(updateChatTranslationStateInteractively(engine: self.context.engine, peerId: peerId, threadId: nil, { current in
                    return current?.withIsEnabled(false).withToLang(nil)
                }) |> map { _ -> Void in } |> then(.single(Void())))
            }
        }
        for (peerId, managed) in TelegramOfflineDemo.managedByBot {
            // business_bots: a Stop in the warm-up paused the bot
            cleanup = cleanup |> then(offlineDemoSetManagingBot(account: self.context.account, peerId: peerId, botId: managed.botId, isPaused: managed.isPaused))
        }
        for peerId in peerIds {
            let clearState: Signal<Void, NoError> = ChatInterfaceState.update(engine: self.context.engine, peerId: peerId, threadId: nil, { _ in
                return ChatInterfaceState()
            })
            |> map { _ -> Void in }
            |> then(.single(Void()))
            cleanup = cleanup |> then(clearState)
        }
        let _ = (cleanup
        |> deliverOnMainQueue).startStandalone(completed: { [weak self] in
            guard let self else {
                return
            }
            Queue.mainQueue().after(0.4) { [weak self] in
                guard let self else {
                    return
                }
                self.dismissOverlays()
                self.navigationController?.popToRoot(animated: false)
                Queue.mainQueue().after(0.8) {
                    completion()
                }
            }
        })
    }
}

/// A JavaScript string literal of `value`.
func offlineDemoJSString(_ value: String) -> String {
    if let data = try? JSONSerialization.data(withJSONObject: [value]), let text = String(data: data, encoding: .utf8) {
        return String(text.dropFirst().dropLast())
    }
    return "\"\""
}

/// pm_noforwards: the message menu shown once with the rows sharing removes, so the clip can dissolve them.
enum OfflineDemoNoForwards {
    static var menuShowsAll = false
    static var menuItems: ContextController.Items?
}

extension OfflineDemoScriptRunner {
    private func noForwardsRow(_ title: String) -> OfflineDemoResolvedTarget? {
        do {
            return try self.targets.resolve("contextMenu.item:\(title)")
        } catch {
            self.log("pm_noforwards: \(error)")
            return nil
        }
    }

    /// The stroke draws from the top centre around both sides, a translucent red fill holds, strengthens, and all of it
    /// is gone after `total` seconds (the old clip's 7.43-8.37).
    fileprivate func noForwardsHighlight(_ spec: String) {
        let total: Double = 0.94
        let red = UIColor(red: 1.0, green: 0.23, blue: 0.19, alpha: 1.0).cgColor
        var layers: [CALayer] = []
        for group in spec.components(separatedBy: "|") {
            var union: CGRect?
            var window: UIWindow?
            for title in group.components(separatedBy: ",") {
                guard let row = self.noForwardsRow(title) else {
                    continue
                }
                union = union?.union(row.frame) ?? row.frame
                window = row.window ?? window
            }
            guard let rect = union?.insetBy(dx: 6.0, dy: 1.0), let window else {
                continue
            }
            self.log("redHighlight \(group): \(rect)")
            let radius: CGFloat = 14.0
            let bounds = CGRect(origin: CGPoint(), size: rect.size)

            let fill = CAShapeLayer()
            fill.frame = rect
            fill.path = UIBezierPath(roundedRect: bounds, cornerRadius: radius).cgPath
            fill.fillColor = red
            fill.opacity = 0.0
            let fillAnimation = CAKeyframeAnimation(keyPath: "opacity")
            fillAnimation.values = [0.0, 0.42, 0.14, 0.14, 0.42, 0.0]
            fillAnimation.keyTimes = [0.0, 0.09, 0.27, 0.87, 0.95, 1.0]
            fillAnimation.duration = total
            window.layer.addSublayer(fill)
            fill.add(fillAnimation, forKey: "demoFill")
            layers.append(fill)

            for side: CGFloat in [1.0, -1.0] {
                let middle = bounds.midX
                let edge = middle + side * bounds.width * 0.5
                let inner = edge - side * radius
                let path = CGMutablePath()
                path.move(to: CGPoint(x: middle, y: 0.0))
                path.addLine(to: CGPoint(x: inner, y: 0.0))
                path.addArc(tangent1End: CGPoint(x: edge, y: 0.0), tangent2End: CGPoint(x: edge, y: radius), radius: radius)
                path.addLine(to: CGPoint(x: edge, y: bounds.height - radius))
                path.addArc(tangent1End: CGPoint(x: edge, y: bounds.height), tangent2End: CGPoint(x: inner, y: bounds.height), radius: radius)
                path.addLine(to: CGPoint(x: middle, y: bounds.height))

                let stroke = CAShapeLayer()
                stroke.frame = rect
                stroke.path = path
                stroke.fillColor = nil
                stroke.strokeColor = red
                stroke.lineWidth = 2.0
                stroke.lineCap = .round
                let draw = CABasicAnimation(keyPath: "strokeEnd")
                draw.fromValue = 0.0
                draw.toValue = 1.0
                draw.duration = 0.17
                draw.timingFunction = CAMediaTimingFunction(name: .easeOut)
                let fade = CAKeyframeAnimation(keyPath: "opacity")
                fade.values = [1.0, 1.0, 0.0]
                fade.keyTimes = [0.0, 0.95, 1.0]
                fade.duration = total
                stroke.opacity = 0.0
                window.layer.addSublayer(stroke)
                stroke.add(draw, forKey: "demoDraw")
                stroke.add(fade, forKey: "demoFade")
                layers.append(stroke)
            }
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + total + 0.05, execute: {
            for layer in layers {
                layer.removeFromSuperlayer()
            }
        })
    }

    /// Snapshots of the rows go to the app's own dust; the menu then takes the list the protected chat really has.
    fileprivate func noForwardsRemove(_ titles: [String]) {
        guard let chat = self.targets.currentChat, let controller = chat.currentContextController, var items = OfflineDemoNoForwards.menuItems else {
            self.log("removeRestrictedItems: no open menu")
            return
        }
        let rows = titles.compactMap { self.noForwardsRow($0) }
        if let window = rows.first?.window {
            let dust = DustEffectLayer()
            dust.frame = window.bounds
            dust.zPosition = 1000.0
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
        if case let .list(list) = items.content {
            items.content = .list(list.filter { item in
                if case let .action(action) = item {
                    return !titles.contains(action.text)
                }
                return true
            })
        }
        items.tip = .messageCopyProtection(text: chat.presentationData.strings.Conversation_CopyProtectionInfoPrivateYou)
        OfflineDemoNoForwards.menuShowsAll = false
        controller.setItems(.single(items), minHeight: nil, animated: true)
        self.log("removeRestrictedItems: \(rows.count) rows")
    }

    private func animateBlockedScreenshot(_ move: OfflineDemoMotion.Track, entering: Bool) {
        if entering {
            guard self.blockedScreenshot == nil, let chat = self.targets.currentChat,
                  let screen = self.navigationController?.view, let height = self.script.usefulHeight else {
                self.fail("blocked screenshot: missing live chat")
                return
            }
            let original = chat.statusBar.statusBarStyle
            self.blockedScreenshot = OfflineDemoBlockedScreenshot(
                screen: screen, history: chat.chatDisplayNode.historyNode.view, height: CGFloat(height),
                title: chat.presentationData.strings.Story_ScreenshotBlockedTitle,
                restoreStatus: { [weak chat] in chat?.statusBar.statusBarStyle = original }
            )
            if self.blockedScreenshot != nil { chat.statusBar.statusBarStyle = .White }
        }
        guard let preview = self.blockedScreenshot else {
            self.fail("blocked screenshot: missing preview or resources")
            return
        }
        preview.animate(move, entering: entering) { [weak self, weak preview] in
            guard let self, let preview, self.blockedScreenshot === preview else { return }
            if !entering {
                self.blockedScreenshot = nil
                preview.remove()
            }
            self.log("blockedScreenshot " + self.jsonLine(["state": entering ? "redacted" : "restored", "at": self.round3(self.now)]))
        }
    }

    fileprivate func noForwardsReset() {
        OfflineDemoNoForwards.menuShowsAll = false
        guard let chat = self.targets.currentChat, let peerId = chat.chatLocation.peerId else {
            self.log("resetNoForwards: no chat")
            return
        }
        let _ = chat.context.engine.peers.toggleMessageCopyProtection(peerId: peerId, enabled: false).start()
        chat.chatDisplayNode.historyNode.scrollToEndOfHistory()
        self.log("resetNoForwards")
    }
}

/// business_links stage 2: a Lottie header played on from a frame at 60 fps (LottieComponent's playOnce starts at 0).
final class OfflineDemoLottieStepper: NSObject {
    weak var lottie: LottieComponent.View?
    let from: Int
    let to: Int
    let start: CFTimeInterval
    var link: CADisplayLink?

    init(lottie: LottieComponent.View, from: Int, to: Int, start: CFTimeInterval) {
        self.lottie = lottie
        self.from = from
        self.to = to
        self.start = start
    }

    @objc func tick(_ link: CADisplayLink) {
        guard let lottie = self.lottie else {
            link.invalidate()
            return
        }
        let frame = min(self.to, self.from + Int(((link.targetTimestamp - self.start) * 60.0).rounded()))
        lottie.setFrameIndex(index: frame)
        if frame >= self.to {
            link.invalidate()
            self.link = nil
        }
    }
}

// The navigation controller installs the real destination synchronously after
// releasing the outgoing view. Keep the latter alive for just the turn. No
// snapshots of glass, sticker frames or the status bar are needed.
private final class OfflineDemoStoryTurn {
    private let front = UIView()
    private let back = UIView()
    private let belowCrop = CALayer()
    private let tint = CAGradientLayer()
    private let incoming: UIView
    private let rect: CGRect

    init?(controller: ViewController, navigation: NavigationController, height: CGFloat) {
        guard controller.isNodeLoaded, let incoming = navigation.view, incoming.window != nil,
              controller.view.window === incoming.window, let container = incoming.superview,
              height > 0, height <= incoming.bounds.height else { return nil }
        self.incoming = incoming
        self.rect = CGRect(origin: .zero, size: CGSize(width: incoming.bounds.width, height: height))
        self.back.frame = incoming.frame
        self.back.backgroundColor = .black
        // The far edges rotate *behind* the original screen plane. A sibling
        // at z = 0 would occlude both faces except for the central hinge.
        self.back.layer.zPosition = -4 * self.rect.width
        self.back.isUserInteractionEnabled = false
        container.insertSubview(self.back, belowSubview: incoming)
        self.front.frame = incoming.convert(self.rect, to: container)
        self.front.backgroundColor = .black
        self.front.clipsToBounds = true
        self.front.isUserInteractionEnabled = false
        self.front.isHidden = true
        container.insertSubview(self.front, aboveSubview: incoming)
    }

    func prepare(controller: ViewController, backwards: Bool, duration: Double, move: OfflineDemoMotion.Track?, started: @escaping () -> Void, completed: @escaping (Bool) -> Void) {
        NavigationContainer.demoLeavingController = { [weak self] previous in
            guard let self, previous === controller else { return }
            NavigationContainer.demoLeavingController = nil
            self.front.addSubview(previous.view)
            self.front.isHidden = false
            DispatchQueue.main.async { [weak self] in
                guard let self else { return }
                started()
                self.animate(backwards: backwards, duration: duration, move: move, completed: completed)
            }
        }
    }

    private func animate(backwards: Bool, duration: Double, move: OfflineDemoMotion.Track?, completed: @escaping (Bool) -> Void) {
        let geometry = StoryCubeTransform(width: self.rect.width)
        let sign: CGFloat = backwards ? -1 : 1
        // Both faces and their shadows share one timeline. Clamp authored
        // overshoot so the outer edge cannot expose the back of a page.
        let progress: [CGFloat] = OfflineDemoMotion.samples(duration) { time in
            let t = time / duration
            if let move {
                return CGFloat(min(1.0, max(0.0, move.value(t))))
            }
            return ComponentTransition.Animation.Curve.spring.solve(at: CGFloat(t))
        }
        // Move the pivot of the full-height navigation layer to the centre of
        // the delivered viewport. Its layout and hit testing remain unchanged.
        func face(_ layer: CALayer, _ shade: CAGradientLayer, entering: Bool) {
            let fractions = progress.map { sign * ((entering ? 1 : 0) - $0) }
            let dy = layer.bounds.midY - self.rect.midY
            let matrices = fractions.map { fraction -> NSValue in
                let rotation = CATransform3DConcat(geometry.faceTransform, geometry.transform(fraction))
                let centred = CATransform3DConcat(rotation, CATransform3DMakeTranslation(0, -dy, 0))
                return NSValue(caTransform3D: CATransform3DTranslate(centred, 0, dy, 0))
            }
            shade.frame = self.rect
            shade.colors = StoryCubeTransform.tintColors
            let right = entering != backwards
            shade.startPoint = CGPoint(x: right ? 1 : 0, y: 0)
            shade.endPoint = CGPoint(x: right ? 0 : 1, y: 0)
            shade.opacity = 0
            layer.addSublayer(shade)
            let shadows = CAKeyframeAnimation(keyPath: "opacity")
            shadows.values = fractions.map { NSNumber(value: Double(min(1, abs($0) * 1.3))) }
            shadows.duration = duration
            shade.add(shadows, forKey: "storyShade")
            let movement = CAKeyframeAnimation(keyPath: "transform")
            movement.values = matrices
            movement.duration = duration
            movement.fillMode = .forwards
            movement.isRemovedOnCompletion = false
            layer.add(movement, forKey: "storyTurn")
        }
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        CATransaction.setCompletionBlock { [weak self] in
            guard let self else { return }
            self.remove()
            completed(true)
        }
        // Apply the same depth offset to both pages without changing their
        // internal perspective or the navigation controller's model state.
        for layer in [self.incoming.layer, self.front.layer] {
            let depth = CAKeyframeAnimation(keyPath: "zPosition")
            depth.values = [self.rect.width * 2, self.rect.width * 2]
            depth.duration = duration
            depth.fillMode = .forwards
            depth.isRemovedOnCompletion = false
            layer.add(depth, forKey: "storyDepth")
        }
        // The native chat extends under the 603 pt movie. Keep the hidden
        // portion from rotating into view along the far edge.
        self.belowCrop.frame = CGRect(x: 0, y: self.rect.maxY, width: self.rect.width, height: self.incoming.bounds.height - self.rect.height)
        self.belowCrop.backgroundColor = UIColor.black.cgColor
        self.incoming.layer.addSublayer(self.belowCrop)
        face(self.front.layer, CAGradientLayer(), entering: false)
        face(self.incoming.layer, self.tint, entering: true)
        CATransaction.commit()
    }

    func remove() {
        NavigationContainer.demoLeavingController = nil
        self.incoming.layer.removeAnimation(forKey: "storyTurn")
        self.incoming.layer.removeAnimation(forKey: "storyDepth")
        self.tint.removeFromSuperlayer()
        self.belowCrop.removeFromSuperlayer()
        self.front.subviews.forEach { $0.removeFromSuperview() }
        self.front.removeFromSuperview()
        self.back.removeFromSuperview()
    }
}

// MARK: - Native cue motion


// Only staged promo cues can opt into this adapter. Limit it to short,
// non-repeating UI transitions. The renderers for stickers, video and the
// display-link scroll tracks keep their own clocks.
private final class OfflineDemoStage {
    private static var installed = false
    private static weak var current: OfflineDemoStage?
    private var cue: String = ""
    private var role: String = ""
    private var peak: Double = 0.34
    private var deadline: Double = 0
    private var scale: Double = 1
    private var busyUntil: Double = 0
    private var dismissal: OfflineDemoMotion.Track?
    weak var nativeList: CALayer?
    private weak var reactionLayer: CALayer?
    private weak var reactionWindow: UIWindow?
    private var reactionSource = CGPoint.zero
    private var barOffset = CGPoint.zero
    private var reactionLandingScale = 1.0
    private var visibleGlyphs = Set<ObjectIdentifier>()
    private var reactionFlight: OfflineDemoMotion.Track?
    private var navigating = 0
    private var counts: [String: Int] = [:]
    private var roles: [String: String] = [:]
    private var longest: [String: Double] = [:]
    private var layerKeys: [String: Set<String>] = [:]

    func start(_ cue: OfflineDemoTimeline.Cue, scale: Double, dismissal: OfflineDemoMotion.Track?) {
        guard let stage = cue.stage, TelegramOfflineDemo.isEnabled else { return }
        Self.install()
        Self.current = self
        self.cue = cue.id
        self.role = stage.role
        self.peak = stage.peak
        self.scale = scale
        self.dismissal = dismissal
        self.nativeList = nil
        self.reactionLayer = nil
        self.reactionWindow = nil
        self.visibleGlyphs.removeAll()
        self.reactionFlight = nil
        self.deadline = CACurrentMediaTime() + stage.window
        self.roles[cue.id] = stage.role
    }

    var settled: Bool { self.navigating == 0 && CACurrentMediaTime() >= self.busyUntil }
    func navigatingScreen(_ began: Bool) { self.navigating += began ? 1 : -1 }

    func finish(_ report: ([String: Any]) -> Void) {
        if Self.current === self { Self.current = nil }
        for (key, role) in self.roles.sorted(by: { $0.key < $1.key }) {
            report(["cue": key, "role": role, "layers": self.counts[key] ?? 0,
                    "longest": self.longest[key] ?? 0, "properties": (self.layerKeys[key] ?? []).sorted()])
        }
    }

    // Same hook mechanism as the demo-only frame-rate cap. Leave the caller's
    // animation object untouched and submit exactly one animation per key.
    private static func install() {
        guard !self.installed else { return }
        let selector = NSSelectorFromString("addAnimation:forKey:")
        guard let method = class_getInstanceMethod(CALayer.self, selector) else { return }
        typealias Add = @convention(c) (CALayer, Selector, CAAnimation, NSString?) -> Void
        let add = unsafeBitCast(method_getImplementation(method), to: Add.self)
        let block: @convention(block) (CALayer, CAAnimation, NSString?) -> Void = { layer, animation, key in
            if Thread.isMainThread, let current = Self.current, let replacement = current.retime(animation, layer: layer) {
                add(layer, selector, replacement, key)
            } else {
                add(layer, selector, animation, key)
            }
        }
        method_setImplementation(method, imp_implementationWithBlock(block))
        self.installed = true
    }

    private func register(_ key: String, _ duration: Double) {
        self.counts[self.cue, default: 0] += 1
        self.layerKeys[self.cue, default: []].insert(key)
        self.longest[self.cue] = max(duration, self.longest[self.cue, default: 0])
        self.busyUntil = max(self.busyUntil, CACurrentMediaTime() + duration)
    }

    func accent(_ layer: CALayer) {
        guard Self.current === self else { return }
        let track = OfflineDemoMotion.Track(duration: 0.32 * self.scale, peak: self.peak)
        let pulse = CAKeyframeAnimation(keyPath: "transform.scale")
        pulse.values = track.values.map { 1.0 + $0 * 0.035 } + track.values.dropFirst().map { 1.035 - $0 * 0.035 }
        pulse.duration = 2 * track.duration
        layer.add(pulse, forKey: "offlineDemo.tags")
        self.register("transform.scale", pulse.duration)
    }

    func bubbleZoom(_ original: CABasicAnimation, from: CATransform3D, to: CATransform3D) -> CAAnimation {
        guard Self.current === self, CACurrentMediaTime() <= self.deadline,
              CATransform3DIsAffine(from), CATransform3DIsAffine(to) else { return original }
        let a = CATransform3DGetAffineTransform(from)
        let b = CATransform3DGetAffineTransform(to)
        let track = OfflineDemoMotion.Track(duration: original.duration * self.scale, peak: self.peak)
        let zoom = CAKeyframeAnimation(keyPath: "transform")
        zoom.values = track.values.map { progress -> NSValue in
            func mix(_ start: CGFloat, _ end: CGFloat) -> CGFloat {
                return start + (end - start) * CGFloat(progress)
            }
            let value = CGAffineTransform(a: mix(a.a, b.a), b: mix(a.b, b.b), c: mix(a.c, b.c),
                                          d: mix(a.d, b.d), tx: mix(a.tx, b.tx), ty: mix(a.ty, b.ty))
            return NSValue(caTransform3D: CATransform3DMakeAffineTransform(value))
        }
        zoom.duration = track.duration
        self.register("transform", zoom.duration)
        return zoom
    }

    func directReaction(_ layer: CALayer, center: CGPoint, window: UIWindow, flight: Double, menu: Double, landingScale: Double) {
        self.reactionLayer = layer
        self.reactionLandingScale = landingScale
        self.reactionWindow = window
        self.reactionSource = center
        self.barOffset = .zero
        // Keep the original emoji renderer until the native inline handoff.
        // The expanded reaction's animation can have empty frames mid-flight.
        self.visibleGlyphs = Set((layer.sublayers ?? []).filter { !$0.isHidden && $0.opacity > 0.9 }.map { ObjectIdentifier($0) })
        self.reactionFlight = OfflineDemoMotion.Track(duration: flight, bezier: [0.34, 0.0, 0.26, 1.0])
        self.dismissal = OfflineDemoMotion.Track(duration: menu, bezier: [0.33, 0.0, 0.31, 1.0])
    }

    private func retime(_ animation: CAAnimation, layer: CALayer) -> CAAnimation? {
        guard CACurrentMediaTime() <= self.deadline else { return nil }
        // Keep the actual ListView springs, removal callbacks and geometry.
        // The motion profile changes only playback speed inside this list.
        if let root = self.nativeList {
            guard let property = animation as? CAPropertyAnimation, let key = property.keyPath,
                  ["opacity", "transform.scale", "position"].contains(key), property.speed > 0,
                  (0.08 ... 0.5).contains(property.duration / Double(property.speed)) else { return nil }
            var owner = layer.superlayer
            while let node = owner, node !== root { owner = node.superlayer }
            guard owner === root, let slowed = property.copy() as? CAPropertyAnimation else { return nil }
            slowed.speed /= Float(self.scale)
            slowed.delegate = property.delegate
            self.register("list." + key, slowed.duration / Double(slowed.speed))
            return slowed
        }
        // Keep the live item's native endpoints and completion (handoff to
        // the inline icon). Only the picked reaction gets the longer arc.
        if layer === self.reactionLayer, let track = self.reactionFlight,
           let native = animation as? CAKeyframeAnimation, native.keyPath == "position",
           !native.isAdditive, native.speed > 0, let points = native.values as? [NSValue],
           let b = points.last?.cgPointValue, let parent = layer.superlayer,
           let window = self.reactionWindow, let menu = self.dismissal,
           let arc = native.copy() as? CAKeyframeAnimation {
            // Adding the chip grows the message and relays out the menu.
            // Start at the original touch in window space. Subtract the
            // closing bar's additive travel from the child's local path.
            let a = parent.convert(self.reactionSource, from: window.layer)
            let offset = self.barOffset
            let lift = min(52, abs(b.y - a.y) * 0.22)
            arc.keyTimes = nil
            arc.timingFunctions = nil
            arc.timingFunction = CAMediaTimingFunction(name: .linear)
            arc.calculationMode = .linear
            arc.duration = track.duration * Double(native.speed)
            arc.values = OfflineDemoMotion.samples(track.duration) { time -> NSValue in
                let t = CGFloat(track.value(time / track.duration))
                let remaining = CGFloat(1 - menu.value(time / menu.duration))
                let x = a.x + (b.x - a.x) * t * (2 - t)
                let y = a.y + (b.y - a.y) * t * t - 2 * lift * t * (1 - t)
                return NSValue(cgPoint: CGPoint(x: x - offset.x * remaining, y: y - offset.y * remaining))
            }
            // The picker and the inline renderer use different optical
            // insets. Match their ink as the item's bounds shrink, and
            // keep the last sample until the native callback hides it.
            if self.reactionLandingScale != 1.0 {
                let fit = CAKeyframeAnimation(keyPath: "transform.scale")
                let ratio = self.reactionLandingScale
                fit.values = menu.values.map { 1.0 + (ratio - 1.0) * $0 }
                fit.duration = menu.duration
                fit.timingFunction = CAMediaTimingFunction(name: .linear)
                fit.fillMode = .forwards
                fit.isRemovedOnCompletion = false
                layer.add(fit, forKey: "demoReactionLanding")
            }
            arc.delegate = native.delegate
            self.reactionFlight = nil
            self.register("reactionFlight", track.duration)
            return arc
        }
        guard let basic = animation as? CABasicAnimation, let key = basic.keyPath,
              !basic.isCumulative, !basic.autoreverses, basic.repeatCount == 0, basic.repeatDuration == 0,
              basic.timeOffset == 0, basic.speed > 0, basic.byValue == nil,
              (0.10 ... 0.72).contains(basic.duration / Double(basic.speed)) else { return nil }
        if let flight = self.reactionFlight {
            if key == "position", basic.isAdditive,
               (layer.delegate as? UIView)?.asyncdisplaykit_node is ReactionContextNode,
               let offset = basic.fromValue as? CGPoint, (basic.toValue as? CGPoint) == .zero {
                self.barOffset = offset
                self.register("reactionBarTravel", flight.duration)
            }
            if key == "opacity", let item = self.reactionLayer, layer.superlayer === item,
               !self.visibleGlyphs.isEmpty, let hold = basic.copy() as? CABasicAnimation {
                hold.fromValue = self.visibleGlyphs.contains(ObjectIdentifier(layer)) ? 1.0 : 0.0
                hold.toValue = hold.fromValue
                // Completion runs on the next main-thread turn. The reaction
                // node leaves the hierarchy as soon as the inline icon takes over.
                hold.duration = (flight.duration + 3.0 / 60.0) * Double(basic.speed)
                hold.fillMode = .forwards
                hold.isRemovedOnCompletion = false
                hold.delegate = basic.delegate
                self.register("reactionGlyph", flight.duration)
                return hold
            }
        }
        // A directed dismissal keeps the menu, dimming and extracted message
        // on the same curve. The track is already in scaled timeline seconds.
        let track = self.dismissal ?? OfflineDemoMotion.Track(duration: basic.duration * self.scale, peak: self.peak)
        let length = self.dismissal == nil ? track.duration : track.duration * Double(basic.speed)
        let result = CAKeyframeAnimation(keyPath: key)
        switch key {
        case "opacity", "cornerRadius", "transform.scale", "transform.scale.x", "transform.scale.y",
             "position.x", "position.y", "bounds.origin.x", "bounds.origin.y", "bounds.size.height", "bounds.size.width",
             "transform.translation.x", "transform.translation.y":
            let from: Any? = basic.fromValue ?? (key == "opacity" && !basic.isAdditive ? layer.presentation()?.opacity : nil)
            let to: Any? = basic.toValue ?? (key == "opacity" && !basic.isAdditive ? layer.opacity : nil)
            guard let a = (from as? NSNumber)?.doubleValue, let b = (to as? NSNumber)?.doubleValue, abs(a-b) > 0.001 else { return nil }
            result.values = track.values.map { a + (b-a) * $0 }
        case "position", "bounds.origin":
            guard let a = basic.fromValue as? CGPoint, let b = basic.toValue as? CGPoint, a != b else { return nil }
            result.values = track.values.map { NSValue(cgPoint: CGPoint(x: a.x + (b.x-a.x) * CGFloat($0), y: a.y + (b.y-a.y) * CGFloat($0))) }
        case "bounds":
            guard let a = basic.fromValue as? CGRect, let b = basic.toValue as? CGRect, a != b else { return nil }
            result.values = track.values.map { value -> NSValue in
                let t = CGFloat(value)
                let origin = CGPoint(x: a.origin.x + (b.origin.x - a.origin.x) * t, y: a.origin.y + (b.origin.y - a.origin.y) * t)
                let size = CGSize(width: a.width + (b.width - a.width) * t, height: a.height + (b.height - a.height) * t)
                return NSValue(cgRect: CGRect(origin: origin, size: size))
            }
        default: return nil
        }
        result.duration = length
        result.beginTime = basic.beginTime
        result.speed = basic.speed
        result.isAdditive = basic.isAdditive
        result.isRemovedOnCompletion = basic.isRemovedOnCompletion
        result.fillMode = basic.fillMode
        result.delegate = basic.delegate
        result.timingFunction = CAMediaTimingFunction(name: .linear)
        self.register(key, length / Double(result.speed))
        return result
    }
}
