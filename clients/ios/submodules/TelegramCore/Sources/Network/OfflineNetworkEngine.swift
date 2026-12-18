import Foundation
import SwiftSignalKit
import MtProtoKit
import Postbox

/// Fully offline demo mode, enabled by launching the app with `--wallet-demo` (the name is historical;
/// it is the general offline demo switch used for promo clips, see docs/promo-demos.md).
///
/// In this mode no MTProto session is ever created: `resolveNetworkEngine` hands every account an
/// `OfflineNetworkEngine`, whose sessions report themselves connected and silently drop every
/// request, and `Account.networkState` is pinned to `.online`. Everything the demo shows is seeded
/// locally into the account's Postbox. Nothing here is reachable in a normal launch.
public enum TelegramOfflineDemo {
    /// Main-queue hooks installed only during an offline timeline pass.
    /// Capture the action before asynchronous media preparation begins.
    public static var captureEnqueue: ((PeerId) -> (([MessageId?]) -> Void)?)?
    public static var captureGeneratedMessages: (([MessageId]) -> Void)?

    /// wallpapers: how long applying a chat wallpaper takes offline ("Setting new wallpaper… N%"), seconds.
    public static var wallpaperUploadDuration: Double = 0.6
    /// infinite_reactions: the menu's "N Reactions" row per message (total, the reactors shown).
    public static var reactionListStats: [MessageId: (count: Int32, peerIds: [PeerId])] = [:]
    /// infinite_reactions: how many reactions a Premium account may put on one message (the app config is unset offline,
    /// which means 1).
    public static var premiumReactionsPerMessage: Int32?
    /// infinite_reactions: only the first N reactions of `reportDemo.reactions` are top reactions (the rest show under
    /// POPULAR in the reaction panel).
    public static var topReactionCount: Int?
    /// infinite_reactions: message menus show no "contains emoji from N packs" row.
    public static var hideEmojiPackTip = false
    /// gifts: the upgrade preview (`payments.getStarGiftUpgradePreview`) and the upgrade's result, answered offline.
    public static var giftUpgradePreview: StarGiftUpgradePreview?
    public static var giftUpgradeResult: ((StarGiftReference) -> ProfileGiftsContext.State.StarGift)?
    /// gifts: a resale listing answered offline (the store screen's gift, its listings, the listed total).
    public static var resaleGift: StarGift.Gift?
    public static var resaleListings: [Int64: [StarGift.UniqueGift]] = [:]
    public static var resaleCount: Int32 = 0
    /// emoji_status: Settings shows the "Set Emoji Status" row (only that one of the hidden block under the header).
    public static var showSetStatusRow = false
    public static let isEnabled: Bool = ProcessInfo.processInfo.arguments.contains("--wallet-demo")

    /// Seeded answers for the few lookups that the UI makes outside the Postbox and that would
    /// otherwise need a server or Apple Maps (set by `bootstrapOfflineDemoAccount`).
    /// Per-chat online member counts (`messages.getOnlines` never answers offline).
    public static var onlineMemberCounts: [PeerId: Int32] = [:]
    /// The image drawn as every map snapshot (`MKMapSnapshotter` has no tiles offline).
    public static var mapSnapshotData: Data?
    /// The account's collectible gifts, also listed as the Money wallet's collectibles (set while the QR
    /// generator's gifts are seeded; `walletGiftsSignal` delivers them to a wallet created earlier).
    public static var walletGifts: [StarGift.UniqueGift] = []
    public static let walletGiftsSignal = Promise<[StarGift.UniqueGift]>([])
    /// The Money wallet's balance in nanograms (`"walletBalance"` in the demo profile, in Grams).
    public static var walletBalance: Int64 = 420_690_000_000
    /// Whether the Money wallet is enabled in Settings (set from `"walletDemo"` in the demo profile; false hides Money NEW).
    public static var walletEnabled: Bool = true
    /// Whether the AI compose / expand buttons are shown in the chat composer (enabled only for profiles with `aiEditor`).
    public static var aiComposeEnabled: Bool = false
    /// Whether floating sticky date headers ("Today", "March 1") are suppressed while scrolling in demo takes.
    public static var hideFloatingDateHeader: Bool = false
    /// The quote-replies clip (`--demo-quote-script`): a message's context menu keeps a message taller than the
    /// screen where it was held, instead of scrolling to the message's end above the actions, so the text under
    /// the finger stays in view for the selection. Set by the clip's autopilot.
    public static var contextMenuKeepsTallMessageInPlace = false
    /// more_upload: file rows of a list (the attachment menu's "Recently Sent Files") show the size without the date,
    /// as the 2022 rows did (script `fileRowsSizeOnly`; read in `ListMessageFileItemNode`).
    public static var fileRowsSizeOnly = false
    /// message_privacy: the account's Stars balance (profile `starsBalance`; `StarsContext` starts with it).
    public static var starsBalance: Int64?
    /// message_privacy: Privacy ▸ Messages offers "Charge for Messages" (the app config's `stars_paid_messages_available`,
    /// off by default and never fetched offline); `paidMessagesDefaultStars` replaces the 400 Stars a tap on it sets.
    public static var paidMessagesAvailable = false
    public static var paidMessagesDefaultStars: Int64?
    /// The app config's `stars_paid_message_amount_max` default (the slider's top step).
    public static var paidMessagesMaxStars: Int64 = 10_000
    /// message_privacy: the names handed to Privacy ▸ Messages as its "Remove Fee" exceptions.
    public static var removeFeeExceptions: [String] = []
    /// translations: the chat translation feature on (the default app config has it disabled), the profile's
    /// markdown-lite in plain texts, the canned translations by message (`[lang: markdown-lite text]`, answered after
    /// `translationLatency` s instead of `messages.translateText`), and the demo's own in-app notifications.
    public static var translationsEnabled = false
    public static var markdownText = false
    public static var translationLatency: Double = 0.35
    /// translations: the delay when the messages already carry a translation (another language picked).
    public static var retranslationLatency: Double = 0.35
    public static var translations: [MessageId: [String: String]] = [:]
    public static let demoNotificationMessagesPipe = ValuePipe<[([Message], PeerGroupId, Bool, MessageHistoryThreadData?)]>()
    /// The pinned network state: online, or "Connecting…" while false (the script autopilot's `setNetworkOnline`
    /// command, `OfflineDemoScriptRunner`).
    public static let networkOnline = ValuePromise<Bool>(true, ignoreRepeated: true)
    /// The folder_tags clip: the folder tab strip draws no per-folder unread counters (profile
    /// `"folderTabCounters": false`, `OfflineDemoProfile.swift`), so seven folders keep "Feedback" inside the capsule
    /// as the old clip framed it. Read where `ChatListController` builds the tab entries.
    public static var hideFolderTabUnreadCounters = false
    /// away_message (stage 2, script `"plainGreetingCard": true`): the empty chat's card draws a plain fill (the
    /// product's own no-blur colour) instead of the wallpaper portal / blur. A portal or a blur does not take part in
    /// its parent's fade: the card "blinked" to another tint while the empty node faded out on the first message.
    public static var plainEmptyChatCard = false
    /// The folder_tags clip: the side inset of every folder tab item (profile `"folderTabInset"`, pt; the design's
    /// 16 when nil), so that seven folders frame as the old clip did: "Feedback" well inside the capsule with room to
    /// grow, and the sixth folder peeking at the right edge. Read by `HorizontalTabsComponent`.
    public static var folderTabItemSideInset: CGFloat?
    /// The business_hours clip: a pinned "now" for the business-hours row of a profile (profile `"demoNow":
    /// "yyyy-MM-dd HH:mm"`, in the device's time zone; `OfflineDemoProfile.swift`), so "today", the "Open" status and
    /// today's hours read the same in every take whatever the Mac clock says. Read by `PeerInfoScreenBusinessHoursItem`.
    public static var referenceDate: Date?
    /// The business_location clip (profile `"mapImagePath"`, `OfflineDemoProfile.swift`): the picture `LocationMapNode` draws
    /// over the full-screen map (`MKMapView` has no tiles offline), under the pin, centred on the map's centre at one
    /// image pixel per screen pixel. Nil = the map as the system draws it.
    public static var mapImageData: Data?
    /// The business_location clip (profile `location.user`): the viewer's position for the Location screen's
    /// "N km away" (CoreLocation has no fix in the simulator). Read by `LocationViewControllerNode`.
    public static var userLocation: (latitude: Double, longitude: Double)?
    /// The business_location clip (profile `location.etaSeconds`): the driving and walking times of the Location
    /// screen's directions buttons, in seconds (`MKDirections` needs Apple's servers). Read by `getExpectedTravelTime`
    /// and `LocationViewControllerNode`, which then shows the buttons at once, without the shimmer.
    public static var expectedTravelTimes: (driving: Double, walking: Double)?
    /// The business_location clip (profile `location.sheetTop`, pt from the top of the screen): where the Location
    /// screen's bottom sheet rests, so that the panel is inside the clip's top window (the design rests it at the
    /// bottom of the card). Nil = the design's position.
    public static var locationSheetTop: CGFloat?
    /// The business_location clip (profile `location.distanceLocale`, e.g. "en_GB"): the locale of the distance
    /// formatter (`stringForDistance`), so the units and spelling do not follow the simulator's region ("en_US" gives
    /// miles). Nil = the app's own locale.
    public static var distanceLocaleIdentifier: String?
    /// The business_location clip (profile `location.panelShowsAddress: false`): the Location screen's panel subtitle
    /// is the distance alone (the design's one-line "address • distance" cuts the distance after a long address).
    public static var locationPanelHidesAddress = false
    /// The todo clip (script `"sheetInCrop"`): the attachment sheet (gallery, checklist composer) is laid out inside this
    /// many pt from the screen's top — the clip's top window — instead of the whole screen, so its tab bar and the
    /// composer's fields are inside the delivered frame (the old clips were rendered at that short height). Nil = the screen.
    public static var attachmentSheetHeight: CGFloat?
    /// effects: the send-options screen's lowest edge (the script's crop line, pt from the top); nil = the screen's.
    public static var contextMenuBottom: CGFloat?
    /// saved_tags (script `"menuBottom"`, pt from the top): a message's context menu ends above this line, the message and
    /// the reaction bar moving up as for a keyboard, so the menu stays inside the clip's window. Nil = the screen's.
    public static var extractedMenuBottom: CGFloat?
    /// pm_noforwards: the Disable Sharing sheet shows (the suppressed tips would skip it), the demo-forced Send Money row
    /// stays out of the profile's more menu, and a copy-protected chat stays recordable.
    public static var keepCopyProtectionSheet = false
    /// no_ads: the channel's sponsored message stands after its message `index` (0 = the oldest) instead of after the last one;
    /// the Premium hide shows no "You will no longer see ads" toast.
    public static var adAfterMessage: (peerId: PeerId, index: Int)?
    /// last_seen: privacy settings answered locally (everybody, phone number nobody); outbox read dates per message.
    public static var privacySettingsStub = false
    public static var outboxReadDates: [MessageId: Int32] = [:]
    public static var hideSendMoney = false
    /// message_privacy_legacy: Settings shows a Premium account's name without the star (profile `hidePremiumBadge`).
    public static var hidePremiumBadge = false
    /// no_ads: a channel's stickers have no side share button (profile `hideStickerShare`).
    public static var hideStickerShare = false
    /// no_ads: the channel's search button keeps this distance, pt, from the side of the screen, as it does from its
    /// bottom, clear of the display's round corner (profile `subscriberSearchInset`). Nil = the app's own layout.
    public static var subscriberSearchInset: Double?
    /// no_ads: the removed ad flies to the sticker as a lifted card. The script turns it off with
    /// `openNoAdsDemo {"card": false}` when the bite is drawn over the recording.
    public static var liftsRemovedAd = true
    public static var recordProtectedChats = false
    /// The todo clip (script `"sheetTopInset"`, pt): the attachment card's resting top inset (the app's: a quarter of the
    /// screen height), so the checklist composer shows all its rows above the tab bar. Nil = the app's.
    public static var attachmentSheetTopInset: CGFloat?
    /// The todo clip (script `"dustServiceMessages"`): a deletion's dust effect takes service messages too (the five
    /// "… marked … as done" pills dissolve with the checklist); the app leaves them to the plain list removal.
    public static var dustServiceMessages = false
    /// The todo clip: a seeded group's member count (the chat header's "8 members" for a small group, whose count the
    /// app takes from the member list; set by `seedGroups`). Read by `recentOnlineSmall`.
    public static var groupMemberCounts: [PeerId: Int32] = [:]
    /// emoji_status: a group's members as its profile lists them (answered offline for the recent-members list).
    public static var groupMembers: [PeerId: [PeerId]] = [:]
    /// The todo clip: how long the last deletion dust's snapshots took (diagnostics, logged by the script runner).
    public static var lastDustTiming: String?
    /// The away_message clip (profile `"sendTime": "9:41:30 PM"`, `OfflineDemoProfile.swift`): the timestamp every
    /// message sent in the session gets at enqueue (`EnqueueMessage.swift`), so the bubble reads the storyboard's time
    /// from its first (pending) frame instead of the Mac clock. Nil = the clock.
    public static var fixedSendTimestamp: Int32?
    /// The message_privacy clip (profile `"sendTimeAdvances": true`): every new message of the session — a send at
    /// enqueue, a scripted arrival (`deliver {now: true}`) — takes `fixedSendTimestamp` plus one second more than the
    /// one before, so the bubbles read the storyboard's minute and keep their order (an arrival between two sends).
    public static var fixedSendTimestampAdvances = false
    private static var fixedSendTimestampTicks: Int32 = 0
    /// The next timestamp of the advancing demo clock, or nil when it is off.
    public static func nextFixedSendTimestamp() -> Int32? {
        guard self.fixedSendTimestampAdvances, let base = self.fixedSendTimestamp else {
            return nil
        }
        let value = base + self.fixedSendTimestampTicks
        self.fixedSendTimestampTicks += 1
        return value
    }
    /// The profile_badge clip: profile `"loopStickers": false` — chat stickers play once per appearance (the app's own
    /// Power Saving switch, set by `offlineDemoSuppressTips`), so a sticker rests on its last frame at both loop ends.
    public static var loopStickers: Bool = true
    /// The business_intro clip: profile `"businessIntroFooter": false` — an empty business chat shows its intro card
    /// without the "… added the message above for all empty chats" footer.
    public static var businessIntroFooter: Bool = true
    /// The business_links clip: the slug `createBusinessChatLink` answers with (the link is never committed to the
    /// list), the `t.me/m/<slug>` resolutions (the peer's name and the preset message), the seeded peers by name, and
    /// the offline website the in-app browser shows (an address prefix and its HTML).
    public static var businessLinkNewSlug: String?
    public static var businessLinkResolutions: [String: (peer: String, message: String)] = [:]
    public static var peerIdsByName: [String: PeerId] = [:]
    public static var website: (url: String, html: String)?
    /// business_bots: the script's scripted arrivals (`deliver {"message": n}`) and the profile's custom emoji ids by name.
    public static var arrivals: [OfflineDemoArrival] = []
    /// business_bots: a fresh Chatbots screen's header animation rests on its first frame (the script's parkHeaderLottie).
    public static var holdHeaderAnimation = false
    /// business_bots: the chats a bot manages as seeded (the warm-up reset restores a paused bot).
    public static var managedByBot: [PeerId: (botId: PeerId, isPaused: Bool)] = [:]
    public static var customEmojiFileIds: [String: Int64] = [:]
    /// voice_to_text: scripted speech-to-text results — `messages.transcribeAudio` is answered locally after `delay`
    /// seconds (`_internal_transcribeAudio`). Arrivals register theirs by message id at delivery; any other outgoing
    /// voice gets `outgoingTranscription`.
    public static var transcriptions: [MessageId: (text: String, delay: Double)] = [:]
    public static var outgoingTranscription: (text: String, delay: Double)?
    /// voice_to_text: a recorded voice message is sent with this duration (seconds) and a full scripted waveform,
    /// whatever the simulator's microphone captured (`ChatControllerMediaRecording`).
    public static var recordedVoiceDuration: Int?
    /// animated_emoji: the installed emoji packs' items (file id, alt) in pack order and their collection ids, by the
    /// lowercased short name (the script's emoji.tile / emoji.tab targets).
    public static var emojiPackItems: [String: [(fileId: Int64, alt: String)]] = [:]
    /// infinite_reactions: installed emoji pack items by their manifest name → file id.
    public static var emojiPackItemNames: [String: Int64] = [:]
    public static var emojiPackCollectionIds: [String: ItemCollectionId] = [:]
    public static var expandInputEnabled: Bool = false
}

final class OfflineNetworkEngine: NetworkEngine {
    var kind: NetworkEngineKind {
        return .mtProtoKit
    }

    func makeSession(datacenterId: Int, role: NetworkEngineSessionRole, usageCalculationInfo: MTNetworkUsageCalculationInfo?, delegate: NetworkEngineSessionDelegate?) -> NetworkEngineSession {
        return OfflineNetworkSession(datacenterId: datacenterId, delegate: delegate)
    }
}

/// Accepts every request and never completes it (a request that fails would only be retried forever).
private final class OfflineRequestService: NetworkEngineRequestService {
    func add(_ request: NetworkEngineRequest) -> Disposable {
        return ActionDisposable {
        }
    }
}

private final class OfflineNetworkSession: NetworkEngineSession {
    let datacenterId: Int
    let requestService: NetworkEngineRequestService = OfflineRequestService()
    private weak var delegate: NetworkEngineSessionDelegate?

    init(datacenterId: Int, delegate: NetworkEngineSessionDelegate?) {
        self.datacenterId = datacenterId
        self.delegate = delegate
        self.reportConnected()
    }

    private func reportConnected() {
        self.delegate?.networkSessionConnectionStateChanged(NetworkEngineConnectionState(
            isNetworkAvailable: true,
            isConnected: true,
            isUpdatingConnectionContext: false,
            isPerformingServiceTasks: false,
            proxyAddress: nil,
            proxyHasConnectionIssues: false
        ))
    }

    func setPaused(_ paused: Bool) {
        if !paused {
            self.reportConnected()
        }
    }

    func setOnline(_ online: Bool) {
    }

    // The offline session has no launch request to wait for.
    func awaitLaunchLead() {
    }

    func addUpdateSink(_ sink: NetworkEngineUpdateSink) {
    }

    func stop() {
    }

    func movePendingRequests(to service: NetworkEngineRequestService, deadline: Double, completion: @escaping () -> Void) {
        completion()
    }
}
