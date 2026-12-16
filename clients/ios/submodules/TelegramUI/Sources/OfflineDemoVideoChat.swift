// NEW FILE -> telegram-ios-master/submodules/TelegramUI/Sources/OfflineDemoVideoChat.swift
// (TelegramUI's BUILD globs Sources; TelegramCallsUI is already a TelegramUI dependency. -warnings-as-errors clean.)

import Foundation
import UIKit
import Display
import TelegramCore
import AccountContext
import TelegramCallsUI

/// emoji_status, DECISIONS 60 (iOS): the old clip's video chat scene, offline (OfflineDemoGroupCall.swift in
/// TelegramCallsUI holds the call itself).
///
/// - `videoChatSetup {group, participants: [{peer, about?, speaking?}], title?}`: the group's staged call. The chat's bar
///   reads "Video Chat · N participants · JOIN" with the first three avatars (the speaking one marked); JOIN (a real tap
///   on `chat.callPanel`) opens the regular video chat sheet with the participants in this order and the account as
///   "You" (13.2 lists the account first). Schedule it before the chat opens (its bar is then there from the chat's first
///   layout); a second call re-stages (the warm-up and the take both run it).
/// - `videoChatEnd {step: "under", tab}`: under the open sheet, `tab` (default "settings") becomes the root's tab and every
///   screen pushed between the root and the sheet (the chat) goes without animation, so the sheet's slide down lands on
///   the start screen. Also arms `PeerInfoScreenImpl.demoImmediateOffWindowUpdates` (see `selectRootTab`), so the own
///   status reset that follows lays Settings out at once.
/// - `videoChatEnd {step: "dismiss"}`: the account leaves the call; the call manager drops it and the sheet slides down
///   (`VideoChatScreenV2Impl.animateOut`, a 0.5 s spring). No in-call status bar: the call is gone, not minimised.
/// - `videoChatEnd {step: "reset"}`: the staging dropped (the chat's bar goes).
extension OfflineDemoScriptRunner {
    func demoVideoChatSetup(_ params: [String: OfflineDemoScript.JSONValue]) {
        let groupName = params["group"]?.stringValue ?? ""
        guard let groupPeerId = TelegramOfflineDemo.peerIdsByName[groupName] else {
            self.log("command videoChatSetup: no group named \"\(groupName)\"")
            return
        }
        var specs: [OfflineDemoGroupCallParticipantSpec] = []
        var names: [String] = []
        for entry in params["participants"]?.arrayValue ?? [] {
            guard case let .object(object) = entry, let name = object["peer"]?.stringValue else {
                continue
            }
            guard let peerId = TelegramOfflineDemo.peerIdsByName[name] else {
                self.log("command videoChatSetup: no peer named \"\(name)\"")
                continue
            }
            let isSpeaking = object["speaking"]?.boolValue ?? false
            specs.append(OfflineDemoGroupCallParticipantSpec(peerId: peerId, about: object["about"]?.stringValue, isSpeaking: isSpeaking))
            names.append(isSpeaking ? "\(name) (speaking)" : name)
        }
        OfflineDemoGroupCalls.stage(context: self.context, groupPeerId: groupPeerId, participants: specs, title: params["title"]?.stringValue)
        self.log("command videoChatSetup \(groupName): \(names.joined(separator: ", "))")
    }

    func demoVideoChatEnd(_ params: [String: OfflineDemoScript.JSONValue]) {
        let step = params["step"]?.stringValue ?? "dismiss"
        switch step {
        case "under":
            self.demoSelectRootTab(["tab": .string(params["tab"]?.stringValue ?? "settings")])
            guard let navigationController = self.targets.topController?.navigationController as? NavigationController else {
                self.log("command videoChatEnd under: no navigation controller")
                return
            }
            // [root tab bar, chat, (sheet: .flatModal, its own modal container)] -> [root tab bar, sheet]
            var removed: [String] = []
            for controller in navigationController.viewControllers.compactMap({ $0 as? ViewController }).dropFirst() {
                if case .flatModal = controller.navigationPresentation {
                    continue
                }
                navigationController.filterController(controller, animated: false)
                removed.append("\(type(of: controller))")
            }
            self.log("command videoChatEnd under: removed \(removed), top \(self.targets.topController.map { "\(type(of: $0))" } ?? "none")")
        case "dismiss":
            let ended = OfflineDemoGroupCalls.endCurrent()
            self.log("command videoChatEnd dismiss at \(String(format: "%.3f", self.now)): \(ended ? "left the call" : "no demo call open")")
        case "reset":
            OfflineDemoGroupCalls.unstage(groupPeerId: nil)
            self.log("command videoChatEnd reset")
        default:
            self.log("command videoChatEnd: unknown step \(step)")
        }
    }

    /// `resetAfterWarmUp`: a demo call the warm-up left open is left (else the take would start under an in-call bar).
    func demoVideoChatWarmUpReset() {
        if OfflineDemoGroupCalls.endCurrent() {
            self.log("warm-up reset: left the demo video chat")
        }
    }
}
