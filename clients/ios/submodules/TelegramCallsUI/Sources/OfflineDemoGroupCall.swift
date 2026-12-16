// NEW FILE -> telegram-ios-master/submodules/TelegramCallsUI/Sources/OfflineDemoGroupCall.swift
// (TelegramCallsUI's BUILD globs Sources/**/*.swift: no BUILD change. No `import Postbox`, no `.postbox`: the
// PostboxImportCheck allow lists stay as they are. Compiles under -warnings-as-errors.)

import Foundation
import SwiftSignalKit
import TelegramCore
import TelegramAudio
import AccountContext

/// Promo demo (`--wallet-demo` only), emoji_status DECISIONS 60: an offline video chat.
///
/// A group gets a staged call with `OfflineDemoGroupCalls.stage` (the runner's `videoChatSetup`):
/// - the chat's "Video Chat · N participants · JOIN" bar: `GlobalControlPanelsContext` asks `panelData(peerId:)` before
///   it looks at the cached `activeCall` (offline there is none, and `getGroupCallParticipants` never answers);
/// - JOIN: `PresentationCallManagerImpl.joinGroupCall` asks `join(context:peerId:completion:)` first, which skips the
///   join-as lookup (`phone.getGroupCallJoinAs` never answers offline) and publishes an
///   `OfflineDemoPresentationGroupCall` through the same `currentGroupCallSignal` a real call uses, so
///   `SharedAccountContextImpl` pushes the regular `VideoChatScreenV2Impl` for it.
///
/// Nothing here touches the network, CallKit, the audio session or tgcalls. The call's members are the staged peers
/// read once at JOIN (later status changes, e.g. the loop's reset of the own status under the sheet, do not reach the
/// open sheet), the account joins last and muted ("You"), the staged speaker is in `speakingParticipants` (green
/// "speaking", the mic icon) and gets audio levels at 15 Hz (the avatar's blob). `leave` (the sheet's leave button, or
/// `endCurrent()`) sets `canBeRemoved`: the manager drops the call and `SharedAccountContextImpl.updateCurrentCall(nil)`
/// dismisses the sheet (its 0.5 s slide down), with no in-call status bar.
public final class OfflineDemoGroupCallParticipantSpec {
    public let peerId: EnginePeer.Id
    public let about: String?
    public let isSpeaking: Bool

    public init(peerId: EnginePeer.Id, about: String?, isSpeaking: Bool) {
        self.peerId = peerId
        self.about = about
        self.isSpeaking = isSpeaking
    }
}

private final class OfflineDemoStagedGroupCall {
    let groupPeerId: EnginePeer.Id
    let callId: Int64
    let accessHash: Int64
    var participants: [OfflineDemoGroupCallParticipantSpec]
    var title: String?
    var joinTimestamp: Int32
    /// What the chat's bar shows; one promise per group for the process, so a chat open while the call is re-staged
    /// keeps its subscription.
    let panelData = Promise<AccountGroupCallContextImpl.GroupCallPanelData?>()

    init(groupPeerId: EnginePeer.Id, participants: [OfflineDemoGroupCallParticipantSpec], title: String?) {
        self.groupPeerId = groupPeerId
        let base = groupPeerId.id._internalGetInt64Value()
        self.callId = 0x5eedca11 &+ base
        self.accessHash = 0x5eed &+ base
        self.participants = participants
        self.title = title
        self.joinTimestamp = Int32(Date().timeIntervalSince1970) - 600
    }

    var speakerIds: Set<EnginePeer.Id> {
        return Set(self.participants.filter { $0.isSpeaking }.map { $0.peerId })
    }

    func info(participantCount: Int) -> GroupCallInfo {
        return GroupCallInfo(
            id: self.callId,
            accessHash: self.accessHash,
            participantCount: participantCount,
            streamDcId: nil,
            title: self.title,
            scheduleTimestamp: nil,
            subscribedToScheduled: false,
            recordingStartTimestamp: nil,
            sortAscending: true,
            defaultParticipantsAreMuted: nil,
            messagesAreEnabled: nil,
            isVideoEnabled: true,
            unmutedVideoLimit: 0,
            isStream: false,
            isCreator: false,
            defaultSendAs: nil
        )
    }
}

public enum OfflineDemoGroupCalls {
    private static var staged: [EnginePeer.Id: OfflineDemoStagedGroupCall] = [:]
    private static weak var current: OfflineDemoPresentationGroupCall?
    private static let stageDisposable = MetaDisposable()

    /// Stages (or re-stages) the group's video chat: `participants` in the order the sheet lists them (the account is
    /// added last at JOIN), `title` = the sheet's title (nil: the group's name, as 13.2 shows a call without a title).
    /// Main thread; schedule it before the chat opens, so its bar is there with the chat's first layout.
    public static func stage(context: AccountContext, groupPeerId: EnginePeer.Id, participants: [OfflineDemoGroupCallParticipantSpec], title: String?) {
        guard TelegramOfflineDemo.isEnabled else {
            return
        }
        let item: OfflineDemoStagedGroupCall
        if let existing = self.staged[groupPeerId] {
            item = existing
            item.participants = participants
            item.title = title
        } else {
            item = OfflineDemoStagedGroupCall(groupPeerId: groupPeerId, participants: participants, title: title)
            self.staged[groupPeerId] = item
        }
        let ids = participants.map { $0.peerId }
        self.stageDisposable.set((context.engine.data.get(EngineDataMap(ids.map { TelegramEngine.EngineData.Item.Peer.Peer(id: $0) }))
        |> deliverOnMainQueue).startStrict(next: { peers in
            let listed = OfflineDemoGroupCalls.participants(item: item, peers: peers)
            item.panelData.set(.single(AccountGroupCallContextImpl.GroupCallPanelData(
                peerId: item.groupPeerId,
                isChannel: false,
                info: item.info(participantCount: listed.count),
                topParticipants: Array(listed.prefix(3)),
                participantCount: listed.count,
                activeSpeakers: item.speakerIds,
                groupCall: nil
            )))
        }))
    }

    /// Drops the staging of one group (nil: every group); an open chat's bar goes.
    public static func unstage(groupPeerId: EnginePeer.Id?) {
        for (peerId, item) in self.staged where groupPeerId == nil || peerId == groupPeerId {
            item.panelData.set(.single(nil))
            self.staged.removeValue(forKey: peerId)
        }
    }

    /// `GlobalControlPanelsContext`: the staged call's bar, or nil when nothing is staged for the peer (the app's own
    /// path then).
    public static func panelData(peerId: EnginePeer.Id) -> Signal<AccountGroupCallContextImpl.GroupCallPanelData?, NoError>? {
        guard TelegramOfflineDemo.isEnabled, let item = self.staged[peerId] else {
            return nil
        }
        return item.panelData.get()
    }

    /// `PresentationCallManagerImpl.joinGroupCall`: true when a call is staged for the peer; the call goes to
    /// `completion` once the participants' peers are read (one Postbox read, then the main queue).
    public static func join(context: AccountContext, peerId: EnginePeer.Id, completion: @escaping (PresentationGroupCall) -> Void) -> Bool {
        guard TelegramOfflineDemo.isEnabled, let item = self.staged[peerId] else {
            return false
        }
        let ids = item.participants.map { $0.peerId } + [context.account.peerId]
        let _ = (context.engine.data.get(EngineDataMap(ids.map { TelegramEngine.EngineData.Item.Peer.Peer(id: $0) }))
        |> deliverOnMainQueue).startStandalone(next: { peers in
            let call = OfflineDemoPresentationGroupCall(context: context, item: item, peers: peers)
            OfflineDemoGroupCalls.current = call
            completion(call)
        })
        return true
    }

    /// The runner's `videoChatEnd {step: dismiss}` and the warm-up reset: the account leaves the demo call (the sheet
    /// slides down). False when no demo call is open.
    @discardableResult
    public static func endCurrent() -> Bool {
        guard let call = self.current else {
            return false
        }
        let _ = call.leave(terminateIfPossible: false)
        return true
    }

    fileprivate static func participants(item: OfflineDemoStagedGroupCall, peers: [EnginePeer.Id: EnginePeer?]) -> [GroupCallParticipantsContext.Participant] {
        var result: [GroupCallParticipantsContext.Participant] = []
        for (index, spec) in item.participants.enumerated() {
            guard let maybePeer = peers[spec.peerId], let peer = maybePeer else {
                continue
            }
            result.append(GroupCallParticipantsContext.Participant(
                id: .peer(peer.id),
                peer: peer,
                ssrc: UInt32(1000 + index),
                videoDescription: nil,
                presentationDescription: nil,
                joinTimestamp: item.joinTimestamp + Int32(index),
                raiseHandRating: nil,
                hasRaiseHand: false,
                activityTimestamp: spec.isSpeaking ? Double(item.joinTimestamp + 300) : nil,
                activityRank: nil,
                // the speaker unmuted (its mic icon animates), the others muted but free to unmute (grey mic)
                muteState: spec.isSpeaking ? nil : GroupCallParticipantsContext.Participant.MuteState(canUnmute: true, mutedByYou: false),
                volume: nil,
                about: spec.about,
                joinedVideo: false,
                paidStarsTotal: nil
            ))
        }
        return result
    }
}

/// The demo call (see `OfflineDemoGroupCalls`). Every member of `PresentationGroupCall`
/// (AccountContext/Sources/PresentationCallManager.swift:456-538, 61 members) is here; the ones VideoChatScreen, the
/// call manager and SharedAccountContextImpl read carry the scripted state, the rest are inert.
public final class OfflineDemoPresentationGroupCall: PresentationGroupCall {
    // read: accountContext (VideoChatScreen, everywhere), account (GlobalControlPanelsContext's filter), peerId (the
    // title, the bar's filter), internalId (AppDelegate's CallKit check), currentReference (conference share only)
    public let account: Account
    public let accountContext: AccountContext
    public let internalId: CallSessionInternalId = CallSessionInternalId()
    public let peerId: EnginePeer.Id?
    public let callId: Int64?
    public let currentReference: InternalGroupCallReference?

    // read: hasVideo / hasScreencast (the camera button), isStream (SharedAccountContextImpl: the V2 sheet, not the
    // stream screen), isConference (5 places), conferenceSource (PresentationCallManagerImpl.updateCurrentGroupCall
    // force-casts to PresentationGroupCallImpl only when it is non-nil: it must stay nil), isMicrophoneAccessGranted
    // (the mic button)
    public let hasVideo: Bool = false
    public func setPictureInPictureVideoRequest(_ item: PresentationGroupCallRequestedVideo?) {}
    public let hasScreencast: Bool = false
    public let schedulePending: Bool = false
    public let isStream: Bool = false
    public let isConference: Bool = false
    public let conferenceSource: CallSessionInternalId? = nil
    public let isMicrophoneAccessGranted: Bool = true
    public var onMutedSpeechActivityDetected: ((Bool) -> Void)?

    private let callState: PresentationGroupCallState
    private let membersValue: PresentationGroupCallMembers
    private let summary: PresentationGroupCallSummaryState
    private let speakers: [(EnginePeer.Id, UInt32)]
    private let startTime: Double = CFAbsoluteTimeGetCurrent()
    private let canBeRemovedPromise = ValuePromise<Bool>(false, ignoreRepeated: true)

    fileprivate init(context: AccountContext, item: OfflineDemoStagedGroupCall, peers: [EnginePeer.Id: EnginePeer?]) {
        self.account = context.account
        self.accountContext = context
        self.peerId = item.groupPeerId
        self.callId = item.callId
        self.currentReference = .id(id: item.callId, accessHash: item.accessHash)

        let listed = OfflineDemoGroupCalls.participants(item: item, peers: peers)
        var participants = listed
        if let maybeSelf = peers[context.account.peerId], let selfPeer = maybeSelf {
            // VideoChatParticipantsComponent lists the account first unless it is fully muted (13.2's order)
            participants.append(GroupCallParticipantsContext.Participant(
                id: .peer(selfPeer.id),
                peer: selfPeer,
                ssrc: 999,
                videoDescription: nil,
                presentationDescription: nil,
                joinTimestamp: Int32(Date().timeIntervalSince1970),
                raiseHandRating: nil,
                hasRaiseHand: false,
                activityTimestamp: nil,
                activityRank: nil,
                muteState: GroupCallParticipantsContext.Participant.MuteState(canUnmute: true, mutedByYou: false),
                volume: nil,
                about: nil,
                joinedVideo: false,
                paidStarsTotal: nil
            ))
        }
        let speaking = item.speakerIds
        self.membersValue = PresentationGroupCallMembers(
            participants: participants,
            speakingParticipants: speaking,
            totalCount: participants.count,
            loadMoreToken: nil
        )
        self.speakers = listed.compactMap { participant -> (EnginePeer.Id, UInt32)? in
            guard case let .peer(id) = participant.id, speaking.contains(id), let ssrc = participant.ssrc else {
                return nil
            }
            return (id, ssrc)
        }
        // connected (no "Connecting..."), muted with the right to unmute (the big button reads "Unmute"), no admin
        // rights (no admin menu), messages off (no input field), video allowed (the camera button)
        self.callState = PresentationGroupCallState(
            myPeerId: context.account.peerId,
            networkState: .connected,
            connectionMode: .rtc,
            canManageCall: false,
            adminIds: Set(),
            muteState: GroupCallParticipantsContext.Participant.MuteState(canUnmute: true, mutedByYou: false),
            defaultParticipantMuteState: nil,
            messagesAreEnabled: false,
            canEnableMessages: false,
            sendPaidMessageStars: nil,
            recordingStartTimestamp: nil,
            title: item.title,
            raisedHand: false,
            scheduleTimestamp: nil,
            subscribedToScheduled: false,
            isVideoEnabled: true,
            isVideoWatchersLimitReached: false,
            isMyVideoActive: false,
            isUnifiedStream: false,
            defaultSendAs: nil
        )
        self.summary = PresentationGroupCallSummaryState(
            info: item.info(participantCount: participants.count),
            participantCount: participants.count,
            callState: self.callState,
            topParticipants: Array(listed.prefix(3)),
            activeSpeakers: speaking
        )
    }

    // MARK: - Signals the sheet and the manager read

    public var state: Signal<PresentationGroupCallState, NoError> {
        return .single(self.callState)
    }

    public var members: Signal<PresentationGroupCallMembers?, NoError> {
        return .single(self.membersValue)
    }

    public var summaryState: Signal<PresentationGroupCallSummaryState?, NoError> {
        return .single(self.summary)
    }

    /// The speaker's level at 15 Hz on the main queue (VideoChatParticipantAvatarComponent's blob needs a stream of
    /// non-nil levels >= 0.1; its distinctUntilChanged passes every non-nil value).
    public var audioLevels: Signal<[(EnginePeer.Id, UInt32, Float, Bool)], NoError> {
        let speakers = self.speakers
        let startTime = self.startTime
        return Signal { subscriber in
            let timer = SwiftSignalKit.Timer(timeout: 1.0 / 15.0, repeat: true, completion: {
                let t = CFAbsoluteTimeGetCurrent() - startTime
                var levels: [(EnginePeer.Id, UInt32, Float, Bool)] = []
                for (index, speaker) in speakers.enumerated() {
                    let phase = t * 5.3 + Double(index)
                    let level = Float(0.4 + 0.35 * abs(sin(phase) * sin(phase * 0.37 + 1.0)))
                    levels.append((speaker.0, speaker.1, level, true))
                }
                subscriber.putNext(levels)
            }, queue: Queue.mainQueue())
            timer.start()
            return ActionDisposable {
                timer.invalidate()
            }
        }
    }

    public var canBeRemoved: Signal<Bool, NoError> {
        return self.canBeRemovedPromise.get()
    }

    public var invitedPeers: Signal<[PresentationGroupCallInvitedPeer], NoError> {
        return .single([])
    }

    public var e2eEncryptionKeyHash: Signal<Data?, NoError> {
        return .single(nil)
    }

    public var audioOutputState: Signal<([AudioSessionOutput], AudioSessionOutput?), NoError> {
        return .single(([], nil))
    }

    public var inviteLinks: Signal<GroupCallInviteLinks?, NoError> {
        return .single(nil)
    }

    public var memberEvents: Signal<PresentationGroupCallMemberEvent, NoError> {
        return .never()
    }

    public var reconnectedAsEvents: Signal<EnginePeer, NoError> {
        return .never()
    }

    public var myAudioLevel: Signal<Float, NoError> {
        return .single(0.0)
    }

    public var myAudioLevelAndSpeaking: Signal<(Float, Bool), NoError> {
        return .single((0.0, false))
    }

    // MARK: - Inert (nothing in the clip asks for them)

    public var isSpeaking: Signal<Bool, NoError> {
        return .single(false)
    }

    public var stateVersion: Signal<Int, NoError> {
        return .single(1)
    }

    public var isMuted: Signal<Bool, NoError> {
        return .single(true)
    }

    public var isNoiseSuppressionEnabled: Signal<Bool, NoError> {
        return .single(true)
    }

    public func leave(terminateIfPossible: Bool) -> Signal<Bool, NoError> {
        self.canBeRemovedPromise.set(true)
        return .single(true)
    }

    public func toggleScheduledSubscription(_ subscribe: Bool) {
    }

    public func schedule(timestamp: Int32) {
    }

    public func startScheduled() {
    }

    public func reconnect(with invite: String) {
    }

    public func reconnect(as peerId: EnginePeer.Id) {
    }

    public func toggleIsMuted() {
    }

    public func setIsMuted(action: PresentationGroupCallMuteAction) {
    }

    public func setIsNoiseSuppressionEnabled(_ isNoiseSuppressionEnabled: Bool) {
    }

    public func raiseHand() {
    }

    public func lowerHand() {
    }

    public func requestVideo() {
    }

    public func disableVideo() {
    }

    public func disableScreencast() {
    }

    public func switchVideoCamera() {
    }

    public func updateDefaultParticipantsAreMuted(isMuted: Bool) {
    }

    public func updateMessagesEnabled(isEnabled: Bool, sendPaidMessageStars: Int64?) {
    }

    public func setVolume(peerId: EnginePeer.Id, volume: Int32, sync: Bool) {
    }

    public func setRequestedVideoList(items: [PresentationGroupCallRequestedVideo]) {
    }

    public func setSuspendVideoChannelRequests(_ value: Bool) {
    }

    public func setCurrentAudioOutput(_ output: AudioSessionOutput) {
    }

    public func playTone(_ tone: PresentationGroupCallTone) {
    }

    public func updateMuteState(peerId: EnginePeer.Id, isMuted: Bool) -> GroupCallParticipantsContext.Participant.MuteState? {
        return nil
    }

    public func setShouldBeRecording(_ shouldBeRecording: Bool, title: String?, videoOrientation: Bool?) {
    }

    public func updateTitle(_ title: String) {
    }

    public func invitePeer(_ peerId: EnginePeer.Id, isVideo: Bool) -> Bool {
        return false
    }

    public func kickPeer(id: EnginePeer.Id) {
    }

    public func removedPeer(_ peerId: EnginePeer.Id) {
    }

    public func makeOutgoingVideoView(requestClone: Bool, completion: @escaping (PresentationCallVideoView?, PresentationCallVideoView?) -> Void) {
        completion(nil, nil)
    }

    public func loadMoreMembers(token: String) {
    }
}
