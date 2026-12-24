import Foundation
import UIKit
import SwiftSignalKit
import TelegramCore
import TelegramNotices
import ChatMessageInteractiveInstantVideoNode
import AppBundle
import ImageCompression
import BrowserUI
import TextFormat
import TelegramUIPreferences
import TelegramPresentationData
import TextProcessingScreen

/// Avatar for the offline demo profile: an emoji on a diagonal gradient, rendered locally.
private func offlineDemoAvatar(emoji: String, from: UIColor, to: UIColor) -> Data? {
    let size = CGSize(width: 640.0, height: 640.0)
    let renderer = UIGraphicsImageRenderer(size: size)
    let image = renderer.image { context in
        let cgContext = context.cgContext
        if let gradient = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(), colors: [from.cgColor, to.cgColor] as CFArray, locations: [0.0, 1.0]) {
            cgContext.drawLinearGradient(gradient, start: CGPoint(), end: CGPoint(x: size.width, y: size.height), options: [])
        }
        let string = NSAttributedString(string: emoji, attributes: [.font: UIFont.systemFont(ofSize: 380.0)])
        let bounds = string.boundingRect(with: size, options: [.usesLineFragmentOrigin], context: nil)
        string.draw(at: CGPoint(x: floor((size.width - bounds.width) / 2.0), y: floor((size.height - bounds.height) / 2.0) + 6.0))
    }
    return image.jpegData(compressionQuality: 0.92)
}

private func color(_ rgb: UInt32) -> UIColor {
    return UIColor(red: CGFloat((rgb >> 16) & 0xff) / 255.0, green: CGFloat((rgb >> 8) & 0xff) / 255.0, blue: CGFloat(rgb & 0xff) / 255.0, alpha: 1.0)
}

/// One-time tips and warnings that would otherwise pop up in a fresh demo session.
func offlineDemoSuppressTips(accountManager: AccountManager<TelegramAccountManagerTypes>) -> Signal<Void, NoError> {
    ApplicationSpecificNotice.setPermissionWarning(accountManager: accountManager, permission: .notifications, value: Int32(Date().timeIntervalSince1970))
    // App Store screenshot screens (chat list, chats, profile, stories, Instant View): every one-time
    // tip they consult is pre-set here so that no tooltip appears in a screenshot.
    func done<T>(_ signal: Signal<T, NoError>) -> Signal<Void, NoError> {
        return signal |> ignoreValues |> map { _ -> Void in } |> then(.single(Void()))
    }
    let appStoreScreenTips: [Signal<Void, NoError>] = [
        done(ApplicationSpecificNotice.incrementChatMediaMediaRecordingTips(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementChatFolderTips(accountManager: accountManager, count: 10)),
        // business_bots: "Only you can see that this message was sent by the bot." at the first bot-sent bubble
        done(ApplicationSpecificNotice.incrementBusinessBotMessageTooltip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementArchiveChatTips(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.setDisplayChatListStoriesTooltip(accountManager: accountManager)),
        done(ApplicationSpecificNotice.setDisplayChatListArchiveTooltip(accountManager: accountManager)),
        done(ApplicationSpecificNotice.setDisplayChatListContacts(accountManager: accountManager)),
        done(ApplicationSpecificNotice.incrementMultipleStoriesTooltip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.setDisplayStoryInteractionGuide(accountManager: accountManager)),
        done(ApplicationSpecificNotice.setDisplayStoryReactionTooltip(accountManager: accountManager)),
        done(ApplicationSpecificNotice.setDisplayStoryUnmuteTooltip(accountManager: accountManager)),
        done(ApplicationSpecificNotice.incrementStoriesCameraTip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementChatMessageOptionsTip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementChatTextSelectionTips(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementReplyQuoteTextSelectionTips(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementChatReplyOptionsTip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementChatForwardOptionsTip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementEmojiTooltip(accountManager: accountManager, count: 10)),
        // ai_compose: the AI Editor's "Select Style" tooltip (shown while the count is below 3)
        done(ApplicationSpecificNotice.incrementAITextProcessingStyleSelection(accountManager: accountManager, count: 3)),
        done(ApplicationSpecificNotice.incrementNextChatSuggestionTip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementSendWhenOnlineTip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementMessageViewsPrivacyTips(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementMultipleReactionsSuggestion(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementAudioTranscriptionSuggestion(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementTranslationSuggestion(accountManager: accountManager, count: 10, timestamp: Int32(Date().timeIntervalSince1970))),
        done(ApplicationSpecificNotice.incrementVoiceMessagesPlayOnceSuggestion(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementIncomingVoiceMessagePlayOnceTip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementOutgoingVoiceMessagePlayOnceTip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementVideoMessagesPlayOnceSuggestion(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementIncomingVideoMessagePlayOnceTip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementOutgoingVideoMessagePlayOnceTip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementVoiceMessagesPauseSuggestion(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementVideoMessagesPauseSuggestion(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementVoiceMessagesResumeTrimWarning(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementLocationProximityAlertTip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementInteractiveEmojiSyncTip(accountManager: accountManager, count: 10, timestamp: Int32(Date().timeIntervalSince1970))),
        done(ApplicationSpecificNotice.incrementCopyProtectionTips(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementCaptionAboveMediaTooltip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementChannelSuggestTooltip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementChannelSendGiftTooltip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementChatSpecificThemeLightPreviewTip(accountManager: accountManager, count: 10, timestamp: Int32(Date().timeIntervalSince1970))),
        done(ApplicationSpecificNotice.incrementChatWallpaperLightPreviewTip(accountManager: accountManager, count: 10, timestamp: Int32(Date().timeIntervalSince1970))),
        done(ApplicationSpecificNotice.incrementChatSpecificThemeDarkPreviewTip(accountManager: accountManager, count: 10, timestamp: Int32(Date().timeIntervalSince1970))),
        done(ApplicationSpecificNotice.incrementChatWallpaperDarkPreviewTip(accountManager: accountManager, count: 10, timestamp: Int32(Date().timeIntervalSince1970))),
        done(ApplicationSpecificNotice.incrementProfileCallTips(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementSharedMediaScrollingTooltip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementSharedMediaFastScrollingTooltip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementStarGiftWearTips(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementSavedMessagesChatsSuggestion(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementSavedMessageTagLabelSuggestion(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementSavedMessagesChatListView(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.incrementAudioRateOptionsTip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.setCallsTabTip(accountManager: accountManager)),
        done(ApplicationSpecificNotice.incrementViewOnceTooltip(accountManager: accountManager, count: 10)),
        // Money: the "Gram" tooltip under the balance and the card-stickers tutorial.
        done(ApplicationSpecificNotice.incrementWalletGramTooltip(accountManager: accountManager, count: 10)),
        done(ApplicationSpecificNotice.setWalletCardStickersTutorial(accountManager: accountManager)),
        // profile "loopStickers": false — Power Saving's "Animated stickers: loop" off (a chat's stickers play once)
        done(updateMediaDownloadSettingsInteractively(accountManager: accountManager, { settings in
            var settings = settings
            if !TelegramOfflineDemo.loopStickers {
                settings.energyUsageSettings.loopStickers = false
            }
            // The picker can run dozens of thumbnail loops while the selected
            // full-size preview is playing. Use Telegram's own idle posters.
            if !TelegramOfflineDemo.messageEffects.isEmpty {
                settings.energyUsageSettings.loopEmoji = false
                settings.energyUsageSettings.loopStickers = false
            }
            return settings
        })),
    ]
    return combineLatest(appStoreScreenTips) |> map { _ -> Void in }
}

/// A demo profile described in JSON (`--demo-profile <file.json>`), so a new demo needs no rebuild.
/// The full schema is documented in `docs/promo-demos.md` ("Profile JSON"); in short:
///
/// {"firstName","lastName","phone","username","premium","emoji"/"avatarPath","colors",
///  "walletDemo": false, "paidMessages": 400 (Stars charged per message from non-contacts), "walletBalance": 420.69 (Money, in Grams), "mapSnapshotPath", "dicePack": [7 tgs], "customEmoji": {"name": "file.webp|tgs"},
///  "storyOrder": ["name", …],
///  "contacts": [{"firstName","lastName","phone","username","emoji","colors","avatarPath","contact": false,
///                "isOnline","lastSeen": "recently|justNow|online|8h" ("8h" = "last seen 8 hours ago"),"verified","premium","emojiStatus","bio",
///                "wallpaperPath","pinned","archived","muted","unread","stories": [{"path"}],"profileColor" (0 red … 6 pink),
///                "profileBackgroundEmoji","profileGifts": 5 (collectibles pinned around the avatar: the --demo-qr-assets
///                manifest's or the built-in ones),"statusGift": "PlushPepe-831" (one of them as the status; its backdrop colours the header),
///                "businessHours": {"timezone": "device"|"<IANA id>", "weekly": [{"day": "Mon".."Sun", "open": "09:00", "close": "18:00"}, …]}
///                (Telegram Business opening hours: a day without an entry is closed, "00:00"–"24:00" is open 24 hours,
///                "device" = the simulator's own zone, so the row shows no "my time / business time" switch),
///                "businessLocation": {"address", "latitude", "longitude"} (the map thumbnail is `mapSnapshotPath`),
///                "messages": [MESSAGE]}],   ("phone": "" hides the number)
///  "demoNow": "2026-11-03 09:41" (the business_hours clip: the "now" of the business-hours row, device time zone;
///                `TelegramOfflineDemo.referenceDate`, so "today" / "Open" never depend on the Mac clock),
///  "greetingStickerPath": "assets/greeting.tgs" (the away_message clip: the one greeting sticker of every empty private
///                chat, seeded into the CloudGreetingStickers list the greeting card reads), "sendTime": "9:41:30 PM" (the
///                time, today, every message sent in the session gets at enqueue: `TelegramOfflineDemo.fixedSendTimestamp`),
///  "mapImagePath": "assets/map-full.jpg" (the business_location clip: the picture drawn as the full-screen map of the
///                Location screen, under the pin, centred on the map's centre at 1 image px per screen px; the thumbnail
///                stays `mapSnapshotPath`),
///  "location": {"sheetTop": 448 (pt from the screen's top where the Location screen's panel rests; the design: the card's
///                bottom), "etaSeconds": {"driving": 660, "walking": 3480} (the directions buttons, shown at once),
///                "user": {"latitude", "longitude"} (the viewer's position for "N km away"), "distanceLocale": "en_GB"
///                (the distance formatter's locale: units and spelling), "panelShowsAddress": false (the panel subtitle
///                is the distance alone)} — all demo-only tweaks of `LocationViewController`, `TelegramOfflineDemo.*`,
///  "savedMessages": {"pinned", "messages": [MESSAGE]},
///  "secretChats": [{"contact","timer","unread","messages": [MESSAGE]}],
///  "groups": [{"title","avatarPath"/"emoji","memberCount","onlineCount","muted","pinned","unread","wallpaperPath","members","messages"}],
///  "channels": [{"title","username","verified","avatarPath","subscriberCount","muted","pinned","unread","live","stories","wallpaperPath","messages"}],
///  "folders": [{"title","titleEmoji": [names],"chats": [names],"groups","channels","bots","contacts","color": 0 red … 6 pink}],
///  "folderTags": true (Settings ▸ Folders ▸ Show Folder Tags), "emojiStatus": "<customEmoji name>" (the account's status),
///  "folderTabCounters": false (demo tweak: the folder tab strip draws no per-folder unread counters),
///  "folderTabInset": 12 (demo tweak: the folder tab items' side inset in pt, the design's 16 by default)}
///
/// MESSAGE: {"incoming","from","text","age" | "time": "9:41 PM"|"21:41[:SS]" (today),"replyTo": index,"views",
///           "markdown" | "markdownPath": a rich ("article") message made from markdown by the app's own converter
///           (headings, lists, tables, formulas, code; custom emoji as `[🐶](tg://emoji?name=<customEmoji name>)`),
///           "reactions": [{"emoji","count"}],"media": {"type": …}} with media types photo (path, ttl), album (paths),
/// video / round (path, thumbnailPath, duration, width, height), voice (path, duration), audio (path, title,
/// performer, duration), file (path, name), sticker (path, emoji), poll (question, options, votes, chosen,
/// anonymous), dice (value), liveLocation (latitude, longitude, remaining), call (incoming, duration, video),
/// webpage (url, displayUrl, siteName, title, description, imagePath, instantView: {author, paragraphs}),
/// service (action: joined | screenshot | timer (period) | liveStream (text)).
/// `age` is seconds before launch. Colors are the avatar gradient; `avatarPath` (JPEG or PNG, relative to the
/// JSON file) is a photo used instead of the emoji. Everything is read relative to the profile's directory.
private struct OfflineDemoProfileFile: Decodable {
    struct Reaction: Decodable {
        var emoji: String?
        var count: Int32
        /// infinite_reactions: a custom-emoji reaction by `customEmoji` name; `chosen` = the account's own; `reactors`.
        var customEmoji: String?
        var chosen: Bool?
        var reactors: [String]?
    }
    struct InstantView: Decodable {
        var author: String?
        var paragraphs: [String]
    }
    struct Media: Decodable {
        /// faster_download: `{"curve": [[s since the tap, fraction], …]}` — a scripted download (with `size`, the
        /// declared size the bubble shows; the data stays the small local file).
        struct Download: Decodable {
            var curve: [[Double]]?
        }
        var type: String
        var size: Int64?
        var download: Download?
        var path: String?
        var paths: [String]?
        var thumbnailPath: String?
        var ttl: Int32?
        var duration: Double?
        var width: Int32?
        var height: Int32?
        var title: String?
        var performer: String?
        var name: String?
        var emoji: String?
        var transcription: String?
        /// voice_to_text: an arrival's transcript comes this many seconds after the tap on →A.
        var transcriptionDelay: Double?
        var question: String?
        var options: [String]?
        var votes: [Int32]?
        var chosen: Int?
        var anonymous: Bool?
        var value: Int32?
        var latitude: Double?
        var longitude: Double?
        var remaining: Int32?
        var incoming: Bool?
        var video: Bool?
        var url: String?
        var displayUrl: String?
        var siteName: String?
        var description: String?
        var imagePath: String?
        var instantView: InstantView?
        var action: String?
        var period: Int32?
        var text: String?
    }
    struct Message: Decodable {
        /// last_seen: an outgoing message's read time ("9:30" / "9:30:20", today) for the menu's "read today at".
        var readTime: String?
        /// infinite_reactions: the menu's "N Reactions" row: {reactionCount, peers [names]}.
        struct ReadStats: Decodable {
            var reactionCount: Int32
            var peers: [String]?
        }
        var readStats: ReadStats?
        var incoming: Bool?
        var from: String?
        var text: String?
        var age: Int32?
        var time: String?
        /// Days before today for `time` (1 = yesterday), or a weekday name ("Fri") for the latest such day before today.
        var daysAgo: Int?
        var weekday: String?
        var replyTo: Int?
        var views: Int32?
        var reactions: [Reaction]?
        var media: Media?
        /// A rich message: markdown inline, or a file next to the profile (one per language is easier to translate).
        var markdown: String?
        var markdownPath: String?
        /// translations: `{"en": "<markdown-lite>", "ar": …}`.
        var translations: [String: String]?
        /// saved_tags: the message's tags (customEmoji names).
        var tags: [String]?
        /// saved_tags: a saved forward: the original sender's name.
        var forwardedFrom: String?
        /// saved_tags: `{"author", "text"}`, a quote from another chat.
        var replyQuote: ReplyQuote?
    }
    struct ReplyQuote: Decodable {
        var author: String
        var text: String
    }
    struct Story: Decodable {
        var path: String
    }
    struct BusinessHours: Decodable {
        struct Range: Decodable {
            var day: String
            var open: String
            var close: String
        }
        var timezone: String?
        var weekly: [Range]
    }
    struct BusinessLocation: Decodable {
        var address: String
        var latitude: Double?
        var longitude: Double?
    }
    struct Contact: Decodable {
        var firstName: String
        var lastName: String?
        var phone: String?
        var username: String?
        var emoji: String?
        var colors: [String]?
        var avatarPath: String?
        /// stage 2 (DECISIONS 11): no photo at all — the app draws its own initials avatar (its peer colour), where the
        /// profile has no file for a named person (otherwise a contact without `avatarPath` gets a generated emoji
        /// picture, 🙂 by default)
        var initials: Bool?
        var contact: Bool?
        var isOnline: Bool?
        var lastSeen: String?
        var verified: Bool?
        var premium: Bool?
        var emojiStatus: String?
        var bio: String?
        /// message_privacy: only Premium users may message this contact / each message costs this many Stars.
        var requiresPremium: Bool?
        var chargesStars: Int64?
        /// Profile header music: `{"path", "title", "performer", "duration"}` (same shape as an `audio` media).
        var music: Media?
        var wallpaperPath: String?
        var pinned: Bool?
        /// The chat is in the Archive (advanced_chat_management).
        var archived: Bool?
        /// business_bots: a bot (`businessBot`: it can be connected to a business account).
        var bot: Bool?
        var businessBot: Bool?
        /// business_bots: the bot (by name) that manages this chat, and whether it is paused.
        var managedByBot: String?
        var botPaused: Bool?
        /// business_intro: `{"title", "text", "stickerPath", "emoji"}`, the empty chat's intro card.
        var businessIntro: BusinessIntro?
        /// business_intro: `{"colors": ["#rrggbb" ×1–4], "intensity", "rotation"}` — the chat's own wallpaper, the app's
        /// default doodle pattern over that gradient (Android's `patternPath` is ignored: the pattern is in the bundle).
        var wallpaper: PatternWallpaper?
        var muted: Bool?
        var unread: Int32?
        var stories: [Story]?
        var profileColor: Int32?
        var profileBackgroundEmoji: String?
        /// wallpapers: the chat's theme, an emoticon of `chatThemes` ("🏠").
        var chatTheme: String?
        /// peer_colors: the name colour (0…20) and its pattern (a customEmoji name).
        var nameColor: Int32?
        var backgroundEmoji: String?
        /// How many of the built-in collectibles (Blue Crystal, Sweet Cake, Lucky Gift, Paper Plane, Fire Opal) the
        /// contact owns, all pinned, so the header floats them around the avatar.
        var profileGifts: Int?
        var profileGiftsOffset: Int?
        /// pm_noforwards: collectibles pinned around the avatar (default: all of `profileGifts`); "MM-dd" birthday; stories read.
        var pinnedGifts: Int?
        var birthday: String?
        var storiesSeen: Bool?
        /// Slug of one of those collectibles worn as the emoji status (its backdrop then colours the header).
        var statusGift: String?
        /// Telegram Business: the profile's opening hours row and location row (see the schema above).
        var businessHours: BusinessHours?
        var businessLocation: BusinessLocation?
        var messages: [Message]?
    }
    struct BusinessLink: Decodable {
        var title: String?
        var slug: String
        var message: String?
        var clicks: Int32?
    }
    struct BusinessLinkResolution: Decodable {
        var peer: String
        var message: String?
    }
    struct Website: Decodable {
        var url: String
        var htmlPath: String
    }
    struct BusinessLinksDemo: Decodable {
        var newLinkSlug: String?
        var resolve: [String: BusinessLinkResolution]?
        var website: Website?
    }
    struct BusinessIntro: Decodable {
        var title: String?
        var text: String?
        var stickerPath: String?
        var emoji: String?
    }
    struct PatternWallpaper: Decodable {
        var colors: [String]?
        var intensity: Int32?
        var rotation: Int32?
    }
    struct SavedMessages: Decodable {
        var pinned: Bool?
        var messages: [Message]?
        /// saved_tags: the chat's own wallpaper (an image).
        var wallpaperPath: String?
    }
    struct SecretChat: Decodable {
        var contact: String
        var timer: Int32?
        var unread: Int32?
        var messages: [Message]?
    }
    struct Group: Decodable {
        var title: String
        /// infinite_reactions: the account created the group.
        var creator: Bool?
        var avatarPath: String?
        var emoji: String?
        var colors: [String]?
        var memberCount: Int32?
        var onlineCount: Int32?
        var muted: Bool?
        var pinned: Bool?
        var unread: Int32?
        var wallpaperPath: String?
        var wallpaper: PatternWallpaper?
        var members: [String]?
        var messages: [Message]?
    }
    struct Channel: Decodable {
        /// no_ads: {title, text, buttonText, url, canReport, afterMessage}
        struct Sponsored: Decodable {
            var title: String
            var text: String
            var buttonText: String?
            var url: String?
            var canReport: Bool?
            var afterMessage: Int?
        }
        var sponsored: Sponsored?
        var title: String
        var username: String?
        var verified: Bool?
        /// rich_formatting: the account owns the channel ("Broadcast" composer).
        var admin: Bool?
        var avatarPath: String?
        var emoji: String?
        var colors: [String]?
        var subscriberCount: Int32?
        var muted: Bool?
        var pinned: Bool?
        var unread: Int32?
        var live: Bool?
        var stories: [Story]?
        var wallpaperPath: String?
        var messages: [Message]?
    }
    struct Folder: Decodable {
        var title: String
        var titleEmoji: [String]?
        var chats: [String]?
        var groups: Bool?
        var channels: Bool?
        var bots: Bool?
        var contacts: Bool?
        /// The folder's tag colour: 0 red, 1 orange, 2 violet, 3 green, 4 cyan, 5 blue, 6 pink (nil: no pills).
        var color: Int32?
    }
    var firstName: String
    var lastName: String?
    var phone: String?
    var username: String?
    var premium: Bool?
    var emoji: String?
    var colors: [String]?
    var avatarPath: String?
    var walletDemo: Bool?
    var paidMessages: Int64?
    /// The Money wallet's balance in Grams (e.g. 420.69).
    var walletBalance: Double?
    /// translations: `**bold**`, `_italic_`, `[text](url)` and custom emoji links in plain message texts
    /// (`TelegramOfflineDemo.markdownText`); with `translationLatency` (s) the chat translation feature is on and a
    /// message's `translations` answer the translate requests after that delay.
    var markdownText: Bool?
    var translationLatency: Double?
    /// translations: the delay when another language is picked over existing translations (default translationLatency).
    var retranslationLatency: Double?
    /// message_privacy: the account's Stars balance (`StarsContext` starts with it); "Charge for Messages" offered,
    /// its first amount (instead of 400); the "Remove Fee" exceptions (contact names).
    var starsBalance: Int64?
    var paidMessagesAvailable: Bool?
    var paidMessagesDefaultStars: Int64?
    var removeFeeExceptions: [String]?
    var mapSnapshotPath: String?
    /// The business_location clip: the full-screen map's picture (`TelegramOfflineDemo.mapImageData`).
    var mapImagePath: String?
    var dicePack: [String]?
    var customEmoji: [String: String]?
    var storyOrder: [String]?
    var contacts: [Contact]
    var savedMessages: SavedMessages?
    /// saved_tags: customEmoji name -> title of a Saved Messages tag.
    var tagTitles: [String: String]?
    var secretChats: [SecretChat]?
    var groups: [Group]?
    var channels: [Channel]?
    var folders: [Folder]?
    /// Settings ▸ Folders ▸ "Show Folder Tags": the rows draw their folders' coloured pills (Premium).
    var folderTags: Bool?
    /// The account's emoji status next to the "Chats" title: the name of a `customEmoji` entry.
    var emojiStatus: String?
    /// `false` hides the per-folder unread counters of the folder tab strip (`TelegramOfflineDemo.hideFolderTabUnreadCounters`).
    var folderTabCounters: Bool?
    /// The folder tab items' side inset in pt (`TelegramOfflineDemo.folderTabItemSideInset`; the design's 16 when absent).
    var folderTabInset: Double?
    /// `false` leaves out the QR generator's emoji packs, gifts and backdrops (they fill the emoji keyboard).
    var qrStudio: Bool?
    /// The quote-replies clip's autopilot (`--demo-quote-script`), see `OfflineDemoQuoteScript`.
    var quoteReplies: OfflineDemoQuoteScript?
    /// `"yyyy-MM-dd HH:mm"` in the device's time zone: the pinned "now" of a profile's business-hours row
    /// (`TelegramOfflineDemo.referenceDate`).
    var demoNow: String?
    /// The away_message clip: a TGS seeded as the greeting sticker of every empty private chat (`CloudGreetingStickers`).
    var greetingStickerPath: String?
    /// The away_message clip: "9:41:30 PM" — the time (today) every message sent in the session gets at enqueue
    /// (`TelegramOfflineDemo.fixedSendTimestamp`), so a bubble never reads the Mac clock.
    var sendTime: String?
    /// The message_privacy clip: true = each new message one second after the one before, from `sendTime`
    /// (`TelegramOfflineDemo.fixedSendTimestampAdvances`).
    var sendTimeAdvances: Bool?
    /// The profile_badge clip: false = chat stickers play once per appearance (`TelegramOfflineDemo.loopStickers`).
    var loopStickers: Bool?
    /// last_seen: the privacy settings answered locally (`TelegramOfflineDemo.privacySettingsStub`).
    var privacyStub: Bool?
    /// pm_noforwards: see `TelegramOfflineDemo.keepCopyProtectionSheet`, `hideSendMoney`, `recordProtectedChats`.
    var keepCopyProtectionSheet: Bool?
    var hideSendMoney: Bool?
    /// See `TelegramOfflineDemo.hidePremiumBadge`, `hideStickerShare`, `subscriberSearchInset`.
    var hidePremiumBadge: Bool?
    var hideStickerShare: Bool?
    var subscriberSearchInset: Double?
    /// wallpapers: the server's chat themes (`SharedDataKeys.chatThemes`), in carousel order: {emoticon, title, accent,
    /// messageColors [hex], colors [hex] (the pattern wallpaper's gradient), intensity, rotation, night {…same…}}.
    struct ChatTheme: Decodable {
        var wallpaperPath: String?
        struct Variant: Decodable {
            var wallpaperPath: String?
            var accent: String?
            var messageColors: [String]?
            var colors: [String]?
            var intensity: Int32?
            var rotation: Int32?
        }
        var emoticon: String
        var title: String?
        var accent: String?
        var messageColors: [String]?
        var colors: [String]?
        var intensity: Int32?
        var rotation: Int32?
        var night: Variant?
    }
    var chatThemes: [ChatTheme]?
    /// peer_colors: the server's full colour palettes (21 name colours, 16 profile colours).
    var fullPeerColors: Bool?
    /// infinite_reactions: reactions a Premium account may put on one message (offline the app config means 1).
    var premiumReactionsPerMessage: Int32?
    /// infinite_reactions: only the first N `reportDemo.reactions` are top reactions (the rest: the panel's POPULAR).
    var topReactionCount: Int?
    /// infinite_reactions: no "This message contains emoji from N packs" row in message menus.
    var hideEmojiPackTip: Bool?
    /// emoji_status: Settings shows the "Set Emoji Status" row; the status picker's default statuses (customEmoji names).
    var showSetStatusRow: Bool?
    var defaultStatusEmoji: [String]?
    /// wallpapers: an emoji's full-screen effect TGS (emoji → path).
    var emojiEffects: [String: String]?
    var recordProtectedChats: Bool?
    /// The business_intro clip: false = no footer under an empty business chat's intro card.
    var businessIntroFooter: Bool?
    /// The business_links clip: the Links to Chat list and the demo's own link, resolutions and website.
    var businessLinks: [BusinessLink]?
    var businessLinksDemo: BusinessLinksDemo?
    /// The business_bots clip: the script's `deliver` arrivals — `{"peer", "incoming", "text" (custom emoji as
    /// `[🧨](tg://emoji?name=…)`), "photos": [paths] (one album), "viaBusinessBot": "<bot name>"}`.
    struct Arrival: Decodable {
        var peer: String
        var incoming: Bool?
        var text: String?
        var photos: [String]?
        var viaBusinessBot: String?
        /// voice_to_text: `{"type": "voice" | "round", "path", "duration", "thumbnailPath", "transcription",
        /// "transcriptionDelay"}` — the transcript `messages.transcribeAudio` answers with after the delay.
        var media: Media?
        var transcriptionDelay: Double?
        /// effects: the message effect it arrives with — "🦄" (the first emoji effect with it), "sticker:<n>" or an id.
        var effect: String?
    }
    var arrivals: [Arrival]?
    /// The effects clip: `{"manifest": "assets/effects.json"}` — the message effects (shared with Android's profile;
    /// the manifest lists `emoji: [{id, emoticon, icon, effect}]` and `stickers: [{id, emoticon, sticker, effect,
    /// premium}]`, TGS paths relative to the profile).
    struct MessageEffects: Decodable {
        var manifest: String?
    }
    var messageEffects: MessageEffects?
    /// The voice_to_text clip: `{"outgoingTranscription", "outgoingDelay", "recordedDuration"}` — the transcript of a
    /// voice the account records, and the duration (s) it is sent with.
    struct VoiceToText: Decodable {
        var outgoingTranscription: String?
        var outgoingDelay: Double?
        var previewRate: Double?
        var recordedDuration: Int?
    }
    var voiceToText: VoiceToText?
    /// The ai_compose clip: `{"aiStyles": [{"title", "emoji": <customEmoji name>, "tone": <type>}], "aiResponses":
    /// [{"mode": "stylize" | "fix", "tone", "emojify", "latencyMs", "text", "entities": [{"type": "customEmoji", "name",
    /// "offset", "length"}], "diff": [{"offset", "length"}]}]}` — the styles cache and the scripted results (shared with
    /// Android's profile).
    struct AIEditor: Decodable {
        struct Style: Decodable {
            var title: String
            var emoji: String?
            var tone: String?
        }
        struct Entity: Decodable {
            var type: String?
            var name: String?
            var offset: Int
            var length: Int
            /// fix `diff`: the text the range replaced (stage 2: the Fix shown correction by correction)
            var old: String?
        }
        struct Response: Decodable {
            var mode: String?
            var tone: String?
            var emojify: Bool?
            var latencyMs: Double?
            var text: String
            var entities: [Entity]?
            var diff: [Entity]?
            /// stage 2 (DECISIONS 43): the Result text streams word by word (TextProcessingOfflineDemo.Reveal)
            var reveal: Reveal?
            /// stage 2 (DECISIONS 43): a fix result's corrections one at a time (ms after its arrival)
            var steps: Steps?
        }
        struct Reveal: Decodable {
            var delayMs: Double?
            var durationMs: Double?
            var exponent: Double?
        }
        struct Steps: Decodable {
            var timesMs: [Double]?
            var crossfadeMs: Double?
        }
        var aiStyles: [Style]?
        var aiResponses: [Response]?
    }
    var aiEditor: AIEditor?
    /// The quick_replies clip: `[{"shortcut", "messages": [<message>]}]` — the account's quick reply shortcuts.
    struct QuickReply: Decodable {
        var shortcut: String
        var messages: [Message]?
    }
    var quickReplies: [QuickReply]?
    /// The business_location clip: the Location screen's demo-only tweaks (see the schema above).
    struct Location: Decodable {
        struct Eta: Decodable {
            var driving: Double
            var walking: Double
        }
        struct Point: Decodable {
            var latitude: Double
            var longitude: Double
        }
        var sheetTop: Double?
        var etaSeconds: Eta?
        var user: Point?
        var distanceLocale: String?
        var panelShowsAddress: Bool?
    }
    var location: Location?
}

/// `businessHours` of a contact → `TelegramBusinessHours` (week minutes from Monday 00:00; `close` "24:00" = 1440).
private func offlineDemoBusinessHours(_ hours: OfflineDemoProfileFile.BusinessHours) -> TelegramBusinessHours {
    let days = ["mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6]
    func minutes(_ text: String) -> Int? {
        let parts = text.split(separator: ":")
        guard parts.count == 2, let hours = Int(parts[0]), let minutes = Int(parts[1]), (0 ... 24).contains(hours), (0 ..< 60).contains(minutes) else {
            return nil
        }
        return hours * 60 + minutes
    }
    var intervals: [TelegramBusinessHours.WorkingTimeInterval] = []
    for range in hours.weekly {
        guard let day = days[String(range.day.lowercased().prefix(3))], let open = minutes(range.open), let close = minutes(range.close), close > open else {
            Logger.shared.log("OfflineDemo", "businessHours: skipped \(range.day) \(range.open)-\(range.close)")
            continue
        }
        intervals.append(TelegramBusinessHours.WorkingTimeInterval(startMinute: day * 24 * 60 + open, endMinute: day * 24 * 60 + close))
    }
    intervals.sort { $0.startMinute < $1.startMinute }
    var timezoneId = TimeZone.current.identifier
    if let timezone = hours.timezone, timezone != "device", TimeZone(identifier: timezone) != nil {
        timezoneId = timezone
    }
    return TelegramBusinessHours(timezoneId: timezoneId, weeklyTimeIntervals: intervals)
}

private func offlineDemoAvatar(emoji: String?, colors: [String]?) -> Data? {
    let hexes = (colors ?? []).compactMap { UInt32($0.trimmingCharacters(in: CharacterSet(charactersIn: "#")), radix: 16) }
    let from = color(hexes.first ?? 0xa1c4fd), to = color(hexes.count > 1 ? hexes[1] : 0xc2e9fb)
    return offlineDemoAvatar(emoji: emoji ?? "🙂", from: from, to: to)
}

/// Resolves the files a profile refers to, relative to the profile itself.
/// effects: the manifest's effects with their files read (a missing file drops the effect, logged).
private func offlineDemoMessageEffects(_ config: OfflineDemoProfileFile.MessageEffects?, assets: OfflineDemoAssets) -> [OfflineDemoMessageEffect] {
    struct Manifest: Decodable {
        struct Item: Decodable {
            var id: Int64
            var emoticon: String
            var icon: String?
            var sticker: String?
            var effect: String
            var premium: Bool?
        }
        var emoji: [Item]?
        var stickers: [Item]?
    }
    guard let config, let data = assets.data(config.manifest ?? "assets/effects.json"), let manifest = try? JSONDecoder().decode(Manifest.self, from: data) else {
        if config != nil {
            print("[OfflineDemo] messageEffects: the manifest is missing or unreadable")
        }
        return []
    }
    var result: [OfflineDemoMessageEffect] = []
    for (isSticker, items) in [(false, manifest.emoji ?? []), (true, manifest.stickers ?? [])] {
        for item in items {
            guard let stickerData = assets.data(isSticker ? item.sticker : item.icon), let effectData = assets.data(item.effect) else {
                print("[OfflineDemo] messageEffects: \(item.emoticon) has a missing file")
                continue
            }
            result.append(OfflineDemoMessageEffect(id: item.id, emoticon: item.emoticon, isPremium: item.premium ?? false, isSticker: isSticker, stickerData: stickerData, effectData: effectData))
        }
    }
    return result
}

/// effects: an arrival's effect — "🦄" (the first emoji effect with that emoticon, U+FE0F ignored), "sticker:<n>"
/// (0-based) or a numeric id.
func offlineDemoMessageEffectId(_ spec: String?) -> Int64? {
    guard let spec, !spec.isEmpty else {
        return nil
    }
    let effects = TelegramOfflineDemo.messageEffects
    if spec.hasPrefix("sticker:"), let n = Int(spec.dropFirst(8).trimmingCharacters(in: .whitespaces)) {
        let stickers = effects.filter { $0.isSticker }
        return n >= 0 && n < stickers.count ? stickers[n].id : nil
    }
    if let id = Int64(spec) {
        return id
    }
    let plain = spec.replacingOccurrences(of: "\u{FE0F}", with: "")
    return effects.first(where: { !$0.isSticker && $0.emoticon.replacingOccurrences(of: "\u{FE0F}", with: "") == plain })?.id
}

private struct OfflineDemoAssets {
    let profilePath: String
    /// The seeded ids of the profile's custom emoji, for `tg://emoji?name=…` in a rich message's markdown.
    var customEmojiIds: [String: Int64] = [:]

    init(profilePath: String) {
        self.profilePath = profilePath
    }

    func resolve(_ path: String) -> String {
        if path.hasPrefix("/") {
            return path
        }
        return ((self.profilePath as NSString).deletingLastPathComponent as NSString).appendingPathComponent(path)
    }

    func data(_ path: String?) -> Data? {
        guard let path else {
            return nil
        }
        guard let data = FileManager.default.contents(atPath: self.resolve(path)) else {
            Logger.shared.log("OfflineDemo", "could not read \(self.resolve(path))")
            return nil
        }
        return data
    }

    /// A photo avatar from a file next to the profile, re-encoded to the 640×640 JPEG the seed stores.
    func avatar(_ path: String) -> Data? {
        guard let image = UIImage(contentsOfFile: self.resolve(path)) else {
            Logger.shared.log("OfflineDemo", "could not load avatar from \(self.resolve(path))")
            return nil
        }
        let size = CGSize(width: 640.0, height: 640.0)
        let renderer = UIGraphicsImageRenderer(size: size)
        let scale = max(size.width / image.size.width, size.height / image.size.height)
        let drawSize = CGSize(width: image.size.width * scale, height: image.size.height * scale)
        let rendered = renderer.image { _ in
            image.draw(in: CGRect(origin: CGPoint(x: (size.width - drawSize.width) * 0.5, y: (size.height - drawSize.height) * 0.5), size: drawSize))
        }
        return rendered.jpegData(compressionQuality: 0.92)
    }

    /// A photo for a message, story or wallpaper: JPEG no larger than `maxSide`, with the tiny thumbnail.
    func image(_ path: String?, maxSide: CGFloat = 1280.0) -> OfflineDemoImage? {
        guard let path, let image = UIImage(contentsOfFile: self.resolve(path)) else {
            if let path {
                Logger.shared.log("OfflineDemo", "could not load image \(self.resolve(path))")
            }
            return nil
        }
        var size = CGSize(width: image.size.width * image.scale, height: image.size.height * image.scale)
        var rendered = image
        if max(size.width, size.height) > maxSide {
            let factor = maxSide / max(size.width, size.height)
            size = CGSize(width: floor(size.width * factor), height: floor(size.height * factor))
            let format = UIGraphicsImageRendererFormat()
            format.scale = 1.0
            rendered = UIGraphicsImageRenderer(size: size, format: format).image { _ in
                image.draw(in: CGRect(origin: .zero, size: size))
            }
        }
        guard let data = rendered.jpegData(compressionQuality: 0.9) else {
            return nil
        }
        return OfflineDemoImage(data: data, width: Int32(size.width), height: Int32(size.height), thumbnailData: compressImageMiniThumbnail(rendered))
    }

    /// Keep the original gradient precision, image size and pattern detail.
    /// Recompressing a supplied PNG as a 1600 px JPEG introduces banding.
    func wallpaperImage(_ path: String?) -> OfflineDemoImage? {
        guard let path else { return nil }
        if path.lowercased().hasSuffix(".png"), let bytes = self.data(path), let image = UIImage(data: bytes) {
            return OfflineDemoImage(data: bytes, width: Int32(image.size.width * image.scale), height: Int32(image.size.height * image.scale), thumbnailData: nil)
        }
        return self.image(path, maxSide: 2622.0)
    }

    func customEmoji(_ path: String) -> OfflineDemoCustomEmoji? {
        guard let data = self.data(path) else {
            return nil
        }
        return OfflineDemoCustomEmoji(data: data, isAnimated: path.lowercased().hasSuffix(".tgs"), alt: "😀")
    }

    /// A rich message made from markdown by the app's own converter (the path a typed markdown message takes),
    /// with `tg://emoji?name=<name>` pointed at the seeded custom emoji of that name.
    func richText(markdown: String, chatTitle: String) -> RichTextMessageAttribute? {
        var source = markdown
        if let regex = try? NSRegularExpression(pattern: "tg://emoji\\?name=([A-Za-z0-9_.-]+)") {
            let nsSource = source as NSString
            var result = ""
            var location = 0
            for match in regex.matches(in: source, range: NSRange(location: 0, length: nsSource.length)) {
                result += nsSource.substring(with: NSRange(location: location, length: match.range.location - location))
                let name = nsSource.substring(with: match.range(at: 1))
                if let fileId = self.customEmojiIds[name] {
                    result += customEmojiMarkdownURL(fileId: fileId)
                } else {
                    Logger.shared.log("OfflineDemo", "\(chatTitle): unknown custom emoji \(name) in markdown")
                    result += nsSource.substring(with: match.range)
                }
                location = match.range.location + match.range.length
            }
            result += nsSource.substring(from: location)
            source = result
        }
        guard let attribute = richTextMessageAttributeFromMarkdown(source) else {
            Logger.shared.log("OfflineDemo", "\(chatTitle): the markdown did not convert into a rich message")
            return nil
        }
        return attribute
    }
}

/// `"8h"`, `"8 hours"`, `"8 hours ago"` → 8: a contact's `lastSeen` as hours before launch.
private func offlineDemoHoursAgo(_ value: String) -> Int32? {
    let trimmed = value.trimmingCharacters(in: .whitespaces).lowercased()
    guard let regex = try? NSRegularExpression(pattern: "^([0-9]+)\\s*h(ours?)?(\\s*ago)?$"), let match = regex.firstMatch(in: trimmed, options: [], range: NSRange(location: 0, length: (trimmed as NSString).length)), let range = Range(match.range(at: 1), in: trimmed) else {
        return nil
    }
    return Int32(trimmed[range])
}

/// "9:41 PM", "9:41:30 PM", "21:41" or "21:41:30" → that time today, local.
private func offlineDemoTimestamp(time: String, now: Date) -> Date? {
    let formats = ["h:mm:ss a", "h:mm a", "HH:mm:ss", "HH:mm", "H:mm"]
    let formatter = DateFormatter()
    formatter.locale = Locale(identifier: "en_US_POSIX")
    formatter.timeZone = TimeZone.current
    for format in formats {
        formatter.dateFormat = format
        if let parsed = formatter.date(from: time) {
            let calendar = Calendar.current
            let components = calendar.dateComponents([.hour, .minute, .second], from: parsed)
            var dayComponents = calendar.dateComponents([.year, .month, .day], from: now)
            dayComponents.hour = components.hour
            dayComponents.minute = components.minute
            dayComponents.second = components.second
            return calendar.date(from: dayComponents)
        }
    }
    return nil
}

private func offlineDemoMedia(_ media: OfflineDemoProfileFile.Media, assets: OfflineDemoAssets) -> OfflineDemoMedia? {
    if let download = media.download, media.type == "file" || media.type == "video" {
        // faster_download: the file / video with a scripted download and its declared size
        var plain = media
        plain.download = nil
        guard let inner = offlineDemoMedia(plain, assets: assets) else {
            return nil
        }
        let curve = (download.curve ?? []).compactMap { $0.count >= 2 ? ($0[0], $0[1]) : nil }
        let size = media.size ?? Int64(assets.data(media.path)?.count ?? 0)
        return .scripted(inner, size: size, curve: curve)
    }
    if let size = media.size, media.type == "file" {
        // more_upload: a file with a declared size and no scripted download (the "Recently Sent Files" pool)
        var plain = media
        plain.size = nil
        guard let inner = offlineDemoMedia(plain, assets: assets) else {
            return nil
        }
        return .scripted(inner, size: size, curve: [])
    }
    switch media.type {
    case "photo":
        guard let image = assets.image(media.path) else {
            return nil
        }
        return .photo(image, ttl: media.ttl)
    case "album":
        let images = (media.paths ?? []).compactMap { assets.image($0) }
        return images.isEmpty ? nil : .album(images)
    case "video", "round":
        guard let data = assets.data(media.path) else {
            return nil
        }
        let thumbnail = assets.image(media.thumbnailPath)
        let isRound = media.type == "round"
        return .video(data: data, thumbnail: thumbnail, duration: media.duration ?? 10.0, width: media.width ?? thumbnail?.width ?? (isRound ? 480 : 1280), height: media.height ?? thumbnail?.height ?? (isRound ? 480 : 720), isRound: isRound)
    case "voice":
        guard let data = assets.data(media.path) else {
            return nil
        }
        return .voice(data: data, duration: Int32(media.duration ?? 10.0), transcription: media.transcription)
    case "audio":
        guard let path = media.path, let data = assets.data(path) else {
            return nil
        }
        return .audio(data: data, title: media.title ?? "Untitled", performer: media.performer ?? "", duration: Int32(media.duration ?? 180.0), fileName: media.name ?? (path as NSString).lastPathComponent)
    case "file":
        guard let path = media.path, let data = assets.data(path) else {
            return nil
        }
        let name = media.name ?? (path as NSString).lastPathComponent
        let ext = (name as NSString).pathExtension.lowercased()
        let mimeTypes = ["png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "pdf": "application/pdf", "zip": "application/zip", "txt": "text/plain"]
        let isImage = ["png", "jpg", "jpeg"].contains(ext)
        return .file(data: data, fileName: name, mimeType: mimeTypes[ext] ?? "application/octet-stream", thumbnail: isImage ? assets.image(path, maxSide: 320.0) : assets.image(media.thumbnailPath, maxSide: 320.0))
    case "sticker":
        guard let path = media.path, let data = assets.data(path) else {
            return nil
        }
        return .sticker(data: data, emoji: media.emoji ?? "😀", isAnimated: path.lowercased().hasSuffix(".tgs"))
    case "poll":
        return .poll(question: media.question ?? "", options: media.options ?? [], votes: media.votes ?? [], chosen: media.chosen, isAnonymous: media.anonymous ?? true)
    case "dice":
        return .dice(emoji: media.emoji ?? "🎲", value: media.value ?? 6)
    case "liveLocation":
        return .liveLocation(latitude: media.latitude ?? 48.8584, longitude: media.longitude ?? 2.2945, remaining: media.remaining ?? 300)
    case "call":
        return .call(incoming: media.incoming ?? true, duration: media.duration.map { Int32($0) }, isVideo: media.video ?? false)
    case "webpage":
        let url = media.url ?? "https://telegram.org"
        let instantView = media.instantView.map { OfflineDemoInstantView(author: $0.author ?? media.siteName ?? "", paragraphs: $0.paragraphs) }
        return .webpage(url: url, displayUrl: media.displayUrl ?? url, siteName: media.siteName, title: media.title, text: media.description, image: assets.image(media.imagePath), instantView: instantView)
    case "service":
        switch media.action ?? "" {
        case "joined":
            return .service(.joined)
        case "screenshot":
            return .service(.screenshot)
        case "timer":
            return .service(.timer(period: media.period ?? 60))
        case "liveStream":
            return .service(.customText(media.text ?? "Live stream started"))
        default:
            return .service(.customText(media.text ?? ""))
        }
    default:
        Logger.shared.log("OfflineDemo", "unknown media type \(media.type)")
        return nil
    }
}

private func offlineDemoMessages(_ messages: [OfflineDemoProfileFile.Message]?, assets: OfflineDemoAssets, now: Date, chatTitle: String) -> [OfflineDemoContact.Message] {
    return (messages ?? []).map { message in
        var age = message.age ?? 0
        var dayOffset = message.daysAgo ?? 0
        if let weekday = message.weekday {
            let names = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"]
            if let target = names.firstIndex(where: { weekday.lowercased().hasPrefix($0) }) {
                let today = Calendar.current.component(.weekday, from: now) - 1
                dayOffset = (today - target + 7) % 7
                if dayOffset == 0 {
                    dayOffset = 7
                }
            } else {
                Logger.shared.log("OfflineDemo", "\(chatTitle): unknown weekday \(weekday)")
            }
        }
        if let time = message.time {
            if let timestamp = offlineDemoTimestamp(time: time, now: now) {
                age = Int32(now.timeIntervalSince(timestamp)) + Int32(dayOffset) * 86_400
            } else {
                Logger.shared.log("OfflineDemo", "\(chatTitle): could not parse time \(time)")
            }
        } else if dayOffset > 0 {
            age += Int32(dayOffset) * 86_400
        }
        var text = message.text ?? ""
        var media = message.media.flatMap { offlineDemoMedia($0, assets: assets) }
        if case let .service(.customText(serviceText))? = media, serviceText.isEmpty {
            media = .service(.customText(text))
            text = ""
        }
        var richText: RichTextMessageAttribute?
        var richTextImages: [OfflineDemoImage] = []
        if var markdown = message.markdown ?? message.markdownPath.flatMap({ assets.data($0) }).flatMap({ String(data: $0, encoding: .utf8) }) {
            // rich_formatting: a `![](path)` line is a photo block (the converter drops local images): the line becomes
            // a `TGDEMOIMAGE<n>` paragraph that the seeder swaps for photo n
            if let regex = try? NSRegularExpression(pattern: "^!\\[[^\\]]*\\]\\(([^)]+)\\)[ \\t]*$", options: [.anchorsMatchLines]) {
                let source = markdown as NSString
                var result = ""
                var location = 0
                for match in regex.matches(in: markdown, range: NSRange(location: 0, length: source.length)) {
                    result += source.substring(with: NSRange(location: location, length: match.range.location - location))
                    let path = source.substring(with: match.range(at: 1))
                    if let image = assets.image(path, maxSide: 1280.0) {
                        result += "TGDEMOIMAGE\(richTextImages.count)"
                        richTextImages.append(image)
                    } else {
                        Logger.shared.log("OfflineDemo", "\(chatTitle): no photo at \(path)")
                    }
                    location = match.range.location + match.range.length
                }
                result += source.substring(from: location)
                markdown = result
            }
            richText = assets.richText(markdown: markdown, chatTitle: chatTitle)
            if richText != nil {
                text = ""
            }
        }
        var result = OfflineDemoContact.Message(
            incoming: message.incoming ?? (message.from != nil),
            author: message.from,
            text: text,
            age: age,
            media: media,
            reactions: (message.reactions ?? []).map { reaction in
                var result = OfflineDemoReaction(emoji: reaction.emoji ?? "👍", count: reaction.count)
                result.customEmoji = reaction.customEmoji
                result.chosen = reaction.chosen ?? false
                result.reactors = reaction.reactors ?? []
                return result
            },
            replyTo: message.replyTo,
            views: message.views,
            richText: richText
        )
        result.richTextImages = richTextImages
        result.translations = message.translations ?? [:]
        result.tags = message.tags ?? []
        result.forwardedFrom = message.forwardedFrom
        if let readTime = message.readTime, let readStamp = offlineDemoTimestamp(time: readTime, now: now) {
            result.readAge = Int32(now.timeIntervalSince(readStamp))
        }
        result.replyQuoteAuthor = message.replyQuote?.author
        result.replyQuoteText = message.replyQuote?.text
        result.reactionListCount = message.readStats?.reactionCount
        result.reactionListPeers = message.readStats?.peers ?? []
        return result
    }
}

private func offlineDemoProfile(fromFile path: String) -> OfflineDemoProfile? {
    guard let data = FileManager.default.contents(atPath: path) else {
        Logger.shared.log("OfflineDemo", "could not load profile from \(path)")
        return nil
    }
    let file: OfflineDemoProfileFile
    do {
        file = try JSONDecoder().decode(OfflineDemoProfileFile.self, from: data)
    } catch {
        Logger.shared.log("OfflineDemo", "could not decode profile \(path): \(error)")
        return nil
    }
    var assets = OfflineDemoAssets(profilePath: path)
    let now = Date()
    // Custom emoji first: a rich message's markdown refers to them by name, i.e. by the id the seed will give them.
    var customEmoji: [String: OfflineDemoCustomEmoji] = [:]
    for (name, emojiPath) in file.customEmoji ?? [:] {
        if let emoji = assets.customEmoji(emojiPath) {
            customEmoji[name] = emoji
        }
    }
    assets.customEmojiIds = offlineDemoCustomEmojiFileIds(names: customEmoji.keys)
    TelegramOfflineDemo.customEmojiFileIds = assets.customEmojiIds
    OfflineDemoQuoteScript.current = file.quoteReplies

    var profile = OfflineDemoProfile(
        firstName: file.firstName,
        lastName: file.lastName ?? "",
        phone: file.phone ?? "14155550100",
        username: file.username ?? "telegram",
        isPremium: file.premium ?? true,
        avatar: file.avatarPath.flatMap { assets.avatar($0) } ?? offlineDemoAvatar(emoji: file.emoji, colors: file.colors),
        contacts: file.contacts.enumerated().map { index, contact in
            var result = OfflineDemoContact(
                firstName: contact.firstName,
                lastName: contact.lastName ?? "",
                phone: contact.phone ?? "1415555\(String(format: "%04d", 101 + index))",
                avatar: (contact.initials ?? false) ? nil : (contact.avatarPath.flatMap { assets.avatar($0) } ?? offlineDemoAvatar(emoji: contact.emoji, colors: contact.colors)),
                isOnline: contact.isOnline ?? false,
                messages: offlineDemoMessages(contact.messages, assets: assets, now: now, chatTitle: contact.firstName),
                username: contact.username
            )
            result.isContact = contact.contact ?? true
            result.isVerified = contact.verified ?? false
            result.isPremium = contact.premium ?? false
            result.requiresPremium = contact.requiresPremium ?? false
            result.chargesStars = contact.chargesStars ?? 0
            result.emojiStatus = contact.emojiStatus
            result.bio = contact.bio
            if let parts = contact.birthday?.split(separator: "-").compactMap({ Int32($0) }), parts.count == 2 {
                result.birthday = TelegramBirthday(day: parts[1], month: parts[0], year: nil)
            }
            result.storiesSeen = contact.storiesSeen ?? false
            result.businessHours = contact.businessHours.map { offlineDemoBusinessHours($0) }
            if let location = contact.businessLocation {
                var coordinates: TelegramBusinessLocation.Coordinates?
                if let latitude = location.latitude, let longitude = location.longitude {
                    coordinates = TelegramBusinessLocation.Coordinates(latitude: latitude, longitude: longitude)
                }
                result.businessLocation = TelegramBusinessLocation(address: location.address, coordinates: coordinates)
            }
            if var music = contact.music {
                music.type = "audio"
                result.profileMusic = offlineDemoMedia(music, assets: assets)
            }
            result.wallpaper = assets.wallpaperImage(contact.wallpaperPath)
            result.isPinned = contact.pinned ?? false
            result.isArchived = contact.archived ?? false
            result.isBot = contact.bot ?? false
            result.isBusinessBot = contact.businessBot ?? false
            result.managedByBot = contact.managedByBot
            result.botPaused = contact.botPaused ?? false
            if let intro = contact.businessIntro {
                result.businessIntro = OfflineDemoBusinessIntro(title: intro.title ?? "", text: intro.text ?? "", sticker: assets.data(intro.stickerPath), emoji: intro.emoji ?? "🦆")
            }
            if result.wallpaper == nil, let pattern = contact.wallpaper {
                let colors = (pattern.colors ?? []).compactMap { UInt32(($0.hasPrefix("#") ? String($0.dropFirst()) : $0), radix: 16) }
                result.chatWallpaper = defaultBuiltinWallpaper(data: .default, colors: colors.isEmpty ? [0x7ec3c8] : colors, intensity: pattern.intensity ?? 50, rotation: pattern.rotation)
            }
            result.chatTheme = contact.chatTheme
            result.nameColor = contact.nameColor
            result.backgroundEmoji = contact.backgroundEmoji
            result.isMuted = contact.muted ?? false
            result.unreadCount = contact.unread ?? 0
            result.stories = (contact.stories ?? []).compactMap { assets.image($0.path) }
            switch contact.lastSeen ?? "recently" {
            case "online":
                result.lastSeen = .online
            case "justNow":
                result.lastSeen = .justNow
            case "recentlyHidden":
                result.lastSeen = .recentlyHidden
            case let value where offlineDemoHoursAgo(value) != nil:
                // "8h" / "8 hours ago": "last seen 8 hours ago" (the away_message clip).
                result.lastSeen = .hoursAgo(offlineDemoHoursAgo(value) ?? 1)
            default:
                result.lastSeen = .recently
            }
            result.profileColor = contact.profileColor
            result.profileBackgroundEmoji = contact.profileBackgroundEmoji
            if let count = contact.profileGifts, count > 0 {
                result.profileGifts = Array(offlineDemoQrStudioData().gifts.dropFirst(max(0, contact.profileGiftsOffset ?? 0)).prefix(count))
                result.pinnedGiftCount = min(contact.pinnedGifts ?? result.profileGifts.count, result.profileGifts.count)
                result.statusGift = contact.statusGift
            }
            return result
        },
        qrStudio: (file.qrStudio ?? true) ? offlineDemoQrStudioData() : nil
    )
    profile.mapSnapshot = assets.data(file.mapSnapshotPath)
    profile.paidMessageStars = file.paidMessages
    TelegramOfflineDemo.walletEnabled = file.walletDemo ?? true
    TelegramOfflineDemo.aiComposeEnabled = (file.aiEditor != nil)
    TelegramOfflineDemo.hideFloatingDateHeader = true
    if let balance = file.walletBalance, balance.isFinite, balance >= 0 {
        TelegramOfflineDemo.walletBalance = Int64((balance * 1_000_000_000).rounded())
    }
    TelegramOfflineDemo.markdownText = file.markdownText ?? false
    TelegramOfflineDemo.starsBalance = file.starsBalance
    TelegramOfflineDemo.paidMessagesAvailable = file.paidMessagesAvailable ?? (file.paidMessagesDefaultStars != nil || file.starsBalance != nil)
    TelegramOfflineDemo.paidMessagesDefaultStars = file.paidMessagesDefaultStars
    TelegramOfflineDemo.removeFeeExceptions = file.removeFeeExceptions ?? []
    if let latency = file.translationLatency {
        TelegramOfflineDemo.translationsEnabled = true
        TelegramOfflineDemo.translationLatency = latency
        TelegramOfflineDemo.retranslationLatency = file.retranslationLatency ?? latency
    }
    profile.dicePack = (file.dicePack ?? []).compactMap { assets.data($0) }
    profile.storyOrder = file.storyOrder ?? []
    profile.customEmoji = customEmoji
    if let saved = file.savedMessages {
        profile.savedMessages = OfflineDemoSavedMessages(isPinned: saved.pinned ?? false, messages: offlineDemoMessages(saved.messages, assets: assets, now: now, chatTitle: "Saved Messages"))
        profile.savedMessages?.wallpaper = assets.wallpaperImage(saved.wallpaperPath)
        profile.savedMessages?.tagTitles = file.tagTitles ?? [:]
    }
    profile.secretChats = (file.secretChats ?? []).map { chat in
        var result = OfflineDemoSecretChat(contact: chat.contact, timer: chat.timer, messages: offlineDemoMessages(chat.messages, assets: assets, now: now, chatTitle: chat.contact))
        result.unreadCount = chat.unread ?? 0
        return result
    }
    profile.groups = (file.groups ?? []).map { group in
        var result = OfflineDemoGroup(
            title: group.title,
            avatar: group.avatarPath.flatMap { assets.avatar($0) } ?? offlineDemoAvatar(emoji: group.emoji, colors: group.colors),
            memberCount: group.memberCount ?? Int32((group.members ?? []).count + 1),
            onlineCount: group.onlineCount ?? 0,
            members: group.members ?? [],
            messages: offlineDemoMessages(group.messages, assets: assets, now: now, chatTitle: group.title)
        )
        result.isCreator = group.creator ?? false
        result.isMuted = group.muted ?? false
        result.isPinned = group.pinned ?? false
        result.unreadCount = group.unread ?? 0
        if group.wallpaperPath == nil, let pattern = group.wallpaper {
            let colors = (pattern.colors ?? []).compactMap { UInt32(($0.hasPrefix("#") ? String($0.dropFirst()) : $0), radix: 16) }
            result.chatWallpaper = defaultBuiltinWallpaper(data: .default, colors: colors.isEmpty ? [0x7ec3c8] : colors, intensity: pattern.intensity ?? 50, rotation: pattern.rotation)
        } else {
            result.wallpaper = assets.wallpaperImage(group.wallpaperPath)
        }
        return result
    }
    profile.channels = (file.channels ?? []).map { channel in
        var result = OfflineDemoChannel(
            title: channel.title,
            username: channel.username,
            avatar: channel.avatarPath.flatMap { assets.avatar($0) } ?? offlineDemoAvatar(emoji: channel.emoji, colors: channel.colors),
            subscriberCount: channel.subscriberCount ?? 1000,
            messages: offlineDemoMessages(channel.messages, assets: assets, now: now, chatTitle: channel.title)
        )
        result.isVerified = channel.verified ?? false
        result.isAdmin = channel.admin ?? false
        result.isMuted = channel.muted ?? false
        result.isPinned = channel.pinned ?? false
        result.unreadCount = channel.unread ?? 0
        result.isLive = channel.live ?? false
        result.stories = (channel.stories ?? []).compactMap { assets.image($0.path) }
        result.wallpaper = assets.wallpaperImage(channel.wallpaperPath)
        if let ad = channel.sponsored {
            result.sponsored = (ad.title, ad.text, ad.buttonText ?? "View Channel", ad.url ?? "https://t.me/telegram", ad.canReport ?? false, ad.afterMessage)
        }
        return result
    }
    profile.folders = (file.folders ?? []).map { folder in
        var result = OfflineDemoFolder(title: folder.title)
        result.titleEmoji = folder.titleEmoji ?? []
        result.chats = folder.chats ?? []
        result.includeGroups = folder.groups ?? false
        result.includeChannels = folder.channels ?? false
        result.includeBots = folder.bots ?? false
        result.includeContacts = folder.contacts ?? false
        result.color = folder.color
        return result
    }
    profile.displayFolderTags = file.folderTags ?? false
    profile.emojiStatus = file.emojiStatus
    profile.greetingSticker = assets.data(file.greetingStickerPath)
    TelegramOfflineDemo.loopStickers = file.loopStickers ?? true
    TelegramOfflineDemo.privacySettingsStub = file.privacyStub ?? false
    TelegramOfflineDemo.keepCopyProtectionSheet = file.keepCopyProtectionSheet ?? false
    TelegramOfflineDemo.hideSendMoney = file.hideSendMoney ?? false
    TelegramOfflineDemo.hidePremiumBadge = file.hidePremiumBadge ?? false
    TelegramOfflineDemo.hideStickerShare = file.hideStickerShare ?? false
    TelegramOfflineDemo.subscriberSearchInset = file.subscriberSearchInset
    profile.fullPeerColors = file.fullPeerColors ?? false
    TelegramOfflineDemo.premiumReactionsPerMessage = file.premiumReactionsPerMessage
    TelegramOfflineDemo.topReactionCount = file.topReactionCount
    TelegramOfflineDemo.hideEmojiPackTip = file.hideEmojiPackTip ?? false
    TelegramOfflineDemo.showSetStatusRow = file.showSetStatusRow ?? false
    profile.defaultStatusEmoji = file.defaultStatusEmoji ?? []
    offlineDemoPendingChatThemes = (file.chatThemes ?? []).enumerated().map { index, theme in
        offlineDemoTelegramTheme(theme, index: index, assets: assets)
    }
    for (emoji, path) in file.emojiEffects ?? [:] {
        if let data = assets.data(path) {
            profile.emojiEffects[emoji] = data
        }
    }
    TelegramOfflineDemo.recordProtectedChats = file.recordProtectedChats ?? false
    TelegramOfflineDemo.businessIntroFooter = file.businessIntroFooter ?? true
    TelegramOfflineDemo.messageEffects = offlineDemoMessageEffects(file.messageEffects, assets: assets)
    TelegramOfflineDemo.arrivals = (file.arrivals ?? []).map { arrival in
        OfflineDemoArrival(peer: arrival.peer, incoming: arrival.incoming ?? true, text: arrival.text ?? "", images: (arrival.photos ?? []).compactMap { assets.image($0) }, viaBusinessBot: arrival.viaBusinessBot, media: arrival.media.flatMap { offlineDemoMedia($0, assets: assets) }, transcription: arrival.media?.transcription, transcriptionDelay: arrival.media?.transcriptionDelay ?? arrival.transcriptionDelay ?? 0.0, effectId: offlineDemoMessageEffectId(arrival.effect))
    }
    if let aiEditor = file.aiEditor {
        OfflineDemoAICompose.styles = (aiEditor.aiStyles ?? []).map { style in
            OfflineDemoAIStyle(type: style.tone ?? style.title.lowercased(), title: style.title, emoji: style.emoji)
        }
        OfflineDemoAICompose.responses = (aiEditor.aiResponses ?? []).map { response in
            OfflineDemoAIResponse(
                mode: response.mode ?? "stylize",
                style: response.tone,
                emojify: response.emojify ?? false,
                latency: (response.latencyMs ?? 500.0) / 1000.0,
                text: response.text,
                emoji: (response.entities ?? []).filter { ($0.type ?? "customEmoji") == "customEmoji" && $0.name != nil }.map { (name: $0.name!, offset: $0.offset, length: $0.length) },
                diff: (response.diff ?? []).map { (offset: $0.offset, length: $0.length) }
            )
        }
        // stage 2 (DECISIONS 43): how the scripted results reach the AI Editor's Result text (TextProcessingScreen)
        var reveals: [String: TextProcessingOfflineDemo.Reveal] = [:]
        var steps: [String: TextProcessingOfflineDemo.Steps] = [:]
        for response in aiEditor.aiResponses ?? [] {
            if let reveal = response.reveal {
                reveals[response.text] = TextProcessingOfflineDemo.Reveal(delay: (reveal.delayMs ?? 0.0) / 1000.0, duration: (reveal.durationMs ?? 1000.0) / 1000.0, exponent: reveal.exponent ?? 2.5)
            }
            if let value = response.steps, let diff = response.diff, !diff.isEmpty {
                steps[response.text] = TextProcessingOfflineDemo.Steps(oldTexts: diff.map { $0.old ?? "" }, times: (value.timesMs ?? []).map { $0 / 1000.0 }, crossfade: (value.crossfadeMs ?? 300.0) / 1000.0)
            }
        }
        TextProcessingOfflineDemo.reveals = reveals
        TextProcessingOfflineDemo.steps = steps
    }
    ChatMessageInteractiveInstantVideoNode.offlineTranscriptionPreviewRate = min(1.0, max(0.25, file.voiceToText?.previewRate ?? 1.0))
    if let voiceToText = file.voiceToText {
        if let text = voiceToText.outgoingTranscription, !text.isEmpty {
            TelegramOfflineDemo.outgoingTranscription = (text, voiceToText.outgoingDelay ?? 1.0)
        }
        TelegramOfflineDemo.recordedVoiceDuration = voiceToText.recordedDuration
    }
    profile.quickReplies = (file.quickReplies ?? []).map { reply in
        OfflineDemoQuickReply(shortcut: reply.shortcut, messages: offlineDemoMessages(reply.messages, assets: assets, now: now, chatTitle: "/" + reply.shortcut))
    }
    profile.businessLinks = (file.businessLinks ?? []).map { link in
        TelegramBusinessChatLinks.Link(url: "https://t.me/m/\(link.slug)", message: link.message ?? "", entities: [], title: link.title, viewCount: link.clicks ?? 0)
    }
    if let demo = file.businessLinksDemo {
        TelegramOfflineDemo.businessLinkNewSlug = demo.newLinkSlug
        TelegramOfflineDemo.businessLinkResolutions = (demo.resolve ?? [:]).mapValues { (peer: $0.peer, message: $0.message ?? "") }
        if let website = demo.website, let data = assets.data(website.htmlPath), let html = String(data: data, encoding: .utf8) {
            // the page's own timeline runs in real time on iOS (Android records in slow motion)
            TelegramOfflineDemo.website = (url: website.url, html: html.replacingOccurrences(of: "__PROMO_TIME_SCALE__", with: "1"))
        }
    }
    if let sendTime = file.sendTime {
        if let date = offlineDemoTimestamp(time: sendTime, now: now) {
            TelegramOfflineDemo.fixedSendTimestamp = Int32(date.timeIntervalSince1970)
            TelegramOfflineDemo.fixedSendTimestampAdvances = file.sendTimeAdvances ?? false
        } else {
            Logger.shared.log("OfflineDemo", "sendTime \"\(sendTime)\" is not a time of day; the clock is used")
        }
    }
    TelegramOfflineDemo.hideFolderTabUnreadCounters = !(file.folderTabCounters ?? true)
    TelegramOfflineDemo.folderTabItemSideInset = file.folderTabInset.map { CGFloat($0) }
    if let demoNow = file.demoNow {
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.timeZone = TimeZone.current
        formatter.dateFormat = "yyyy-MM-dd HH:mm"
        // last_seen (stage 3): "today HH:mm" pins the clock to the take's own day (the presence strings' "now")
        let todayPrefix = "today "
        var text = demoNow
        if demoNow.hasPrefix(todayPrefix) {
            let day = DateFormatter()
            day.locale = Locale(identifier: "en_US_POSIX")
            day.timeZone = TimeZone.current
            day.dateFormat = "yyyy-MM-dd"
            text = day.string(from: Date()) + " " + String(demoNow.dropFirst(todayPrefix.count))
        }
        if let date = formatter.date(from: text) {
            TelegramOfflineDemo.referenceDate = date
        } else {
            Logger.shared.log("OfflineDemo", "demoNow \"\(demoNow)\" is not yyyy-MM-dd HH:mm; the clock is used")
        }
    }
    // The business_location clip: the Location screen's picture, position, distance and directions.
    TelegramOfflineDemo.mapImageData = assets.data(file.mapImagePath)
    if let location = file.location {
        TelegramOfflineDemo.locationSheetTop = location.sheetTop.map { CGFloat($0) }
        TelegramOfflineDemo.expectedTravelTimes = location.etaSeconds.map { (driving: $0.driving, walking: $0.walking) }
        TelegramOfflineDemo.userLocation = location.user.map { (latitude: $0.latitude, longitude: $0.longitude) }
        TelegramOfflineDemo.distanceLocaleIdentifier = location.distanceLocale
        TelegramOfflineDemo.locationPanelHidesAddress = !(location.panelShowsAddress ?? true)
    }
    return profile
}

/// The account, contacts and chats seeded for `--wallet-demo` (see `bootstrapOfflineDemoAccount`).
/// `--demo-profile <file.json>` replaces the built-in profile below.
func offlineDemoProfile() -> OfflineDemoProfile {
    offlineDemoLoadReportDemo()
    if let index = CommandLine.arguments.firstIndex(of: "--demo-profile"), index + 1 < CommandLine.arguments.count,
       let profile = offlineDemoProfile(fromFile: CommandLine.arguments[index + 1]) {
        return profile
    }
    let minute: Int32 = 60
    let hour: Int32 = 3600
    return OfflineDemoProfile(
        firstName: "Alex",
        lastName: "Mercer",
        phone: "14155550199",
        username: "telegram",
        avatar: offlineDemoAvatar(emoji: "🦉", from: color(0xd4fc79), to: color(0x96e6a1)),
        contacts: [
            OfflineDemoContact(
                firstName: "Alicia",
                lastName: "Torres",
                phone: "14155550123",
                avatar: offlineDemoAvatar(emoji: "🦊", from: color(0xff9a9e), to: color(0xfad0c4)),
                isOnline: true,
                messages: [
                    .init(incoming: true, text: "Hey Alex! Got two tickets for the Saturday show 🎟️", age: 26 * minute),
                    .init(incoming: false, text: "Amazing, you're the best 🙌", age: 24 * minute),
                    .init(incoming: true, text: "Send me your QR code so I can add you 😊", age: 3 * minute),
                ]
            ),
            OfflineDemoContact(
                firstName: "Ben",
                lastName: "Carter",
                phone: "14155550177",
                avatar: offlineDemoAvatar(emoji: "🐻", from: color(0xa1c4fd), to: color(0xc2e9fb)),
                isOnline: false,
                messages: [
                    .init(incoming: true, text: "Lunch tomorrow?", age: 2 * hour + 10 * minute),
                    .init(incoming: false, text: "Sure, 1 pm at the usual place?", age: 2 * hour),
                    .init(incoming: true, text: "Perfect 👍", age: 2 * hour - 3 * minute),
                ]
            ),
            OfflineDemoContact(
                firstName: "Nina",
                lastName: "Park",
                phone: "14155550144",
                avatar: offlineDemoAvatar(emoji: "🐼", from: color(0xfbc2eb), to: color(0xa6c1ee)),
                isOnline: false,
                messages: [
                    .init(incoming: false, text: "Thanks for the ride yesterday! 🚕", age: 26 * hour),
                    .init(incoming: true, text: "Anytime! Send me the photos when you can 📸", age: 25 * hour),
                ]
            ),
            OfflineDemoContact(
                firstName: "Leo",
                lastName: "Martins",
                phone: "14155550188",
                avatar: offlineDemoAvatar(emoji: "🦁", from: color(0xfddb92), to: color(0xd1fdff)),
                isOnline: false,
                messages: [
                    .init(incoming: true, text: "Did you see the new update?", age: 2 * 24 * hour),
                    .init(incoming: false, text: "Yes! It looks great 💎", age: 2 * 24 * hour - 5 * minute),
                ]
            ),
        ],
        qrStudio: offlineDemoQrStudioData()
    )
}

// MARK: - QR code generator data

/// A bundled TGS animation of the app, as an animated emoji / sticker of the demo.
private func demoAnimation(_ emoji: String, _ name: String, resource: String) -> OfflineDemoQrStudioData.Animation? {
    guard let url = getAppBundle().url(forResource: resource, withExtension: "tgs"), let data = try? Data(contentsOf: url) else {
        Logger.shared.log("OfflineDemo", "missing bundled animation \(resource).tgs")
        return nil
    }
    return OfflineDemoQrStudioData.Animation(emoji: emoji, name: name, data: data)
}

// MARK: Real assets from a folder (`--demo-qr-assets <dir>`)

/// Describes real QR generator assets in `qr-studio.json` inside the folder given by `--demo-qr-assets`
/// (or the path of the JSON itself). File names are relative to the JSON. Only TGS files work: the
/// screen filters out static (webp) and video (webm) emoji. Colours are "#rrggbb". Every section is
/// optional and replaces the built-in one; a section that is missing keeps the built-in data.
///
/// {
///   "emoji":     [{"emoji": "❤️", "name": "Red Heart", "file": "heart.tgs"}, …],          // animated emoji pack (Unicode section)
///   "packs":     [{"title": "My Pack", "shortName": "MyPack",
///                  "emoji": [{"emoji": "❤️", "name": "Red Heart", "file": "heart.tgs"}]}], // custom emoji packs
///   "gifts":     [{"title": "Plush Pepe", "number": 1234, "slug": "PlushPepe-1234", "issued": 1500, "total": 3000,
///                  "model":   {"name": "Classic", "file": "pepe_model.tgs"},
///                  "pattern": {"name": "Stars",   "file": "pepe_pattern.tgs"},
///                  "backdrop": {"id": 7, "name": "Deep Sea", "center": "#2b6cb0", "edge": "#0b1f3a", "pattern": "#6fa8ff", "text": "#bfd8ff"}}],
///   "backdrops": [{"id": 0, "name": "Black", "center": "#363738", "edge": "#0e0f0f", "pattern": "#6c6868", "text": "#8c8f91"}, …],
///   "statusGift": "PlushPepe-831",                                                                 // optional: the account's gift status
///   "plainGifts": [{"title": "Teddy Bear", "file": "teddy.tgs", "stars": 15}]                        // regular gifts, deletable
/// }
private struct OfflineDemoQrStudioFile: Decodable {
    struct Emoji: Decodable {
        var emoji: String
        var name: String?
        var file: String
    }
    struct Pack: Decodable {
        var title: String
        var shortName: String?
        var emoji: [Emoji]
    }
    struct Part: Decodable {
        var name: String?
        var file: String
    }
    struct Backdrop: Decodable {
        var id: Int32?
        var name: String
        var center: String
        var edge: String
        var pattern: String
        var text: String
    }
    struct Gift: Decodable {
        var title: String
        var number: Int32
        var slug: String?
        var issued: Int32?
        var total: Int32?
        var model: Part
        var pattern: Part
        var backdrop: Backdrop
    }
    struct PlainGift: Decodable {
        var title: String
        var file: String
        var stars: Int64
    }
    var emoji: [Emoji]?
    var packs: [Pack]?
    var gifts: [Gift]?
    var backdrops: [Backdrop]?
    /// Slug of the gift to show as the account's emoji status (header backdrop + pattern), optional.
    var statusGift: String?
    /// Regular (non-collectible) gifts after the collectibles: a sticker TGS and a Stars price each.
    var plainGifts: [PlainGift]?
    /// gifts: the first N own collectibles pinned; the upgradable plain gift (title); the upgrade's collectible; the
    /// profile on its Gifts tab with the collectibles as the appearance screen's "My Gifts".
    var pinnedGiftCount: Int?
    var upgradablePlain: String?
    var upgradeResult: Gift?
    var giftsTabFirst: Bool?
    /// gifts: a resale listing: {title, count, items: [{number, stars, gift (a gifts[] slug: its model/pattern/backdrop)}]}.
    struct Resale: Decodable {
        struct Item: Decodable {
            var number: Int32
            var stars: Int64
            var gift: String
        }
        var title: String
        var count: Int32?
        var items: [Item]
    }
    var resale: Resale?
}

private func demoHexColor(_ string: String) -> UInt32 {
    return UInt32(string.trimmingCharacters(in: CharacterSet(charactersIn: "# ")), radix: 16) ?? 0
}

/// Loads `qr-studio.json` (see `OfflineDemoQrStudioFile`); sections it does not define come from `builtIn`.
private func offlineDemoQrStudioData(fromAssets path: String, builtIn: OfflineDemoQrStudioData) -> OfflineDemoQrStudioData? {
    var isDirectory: ObjCBool = false
    guard FileManager.default.fileExists(atPath: path, isDirectory: &isDirectory) else {
        Logger.shared.log("OfflineDemo", "QR assets not found at \(path)")
        return nil
    }
    let jsonPath = isDirectory.boolValue ? (path as NSString).appendingPathComponent("qr-studio.json") : path
    let directory = (jsonPath as NSString).deletingLastPathComponent
    guard let data = FileManager.default.contents(atPath: jsonPath) else {
        Logger.shared.log("OfflineDemo", "QR assets: could not read \(jsonPath)")
        return nil
    }
    let file: OfflineDemoQrStudioFile
    do {
        file = try JSONDecoder().decode(OfflineDemoQrStudioFile.self, from: data)
    } catch {
        Logger.shared.log("OfflineDemo", "QR assets: invalid \(jsonPath): \(error)")
        return nil
    }
    func animation(_ emoji: String, _ name: String?, _ fileName: String) -> OfflineDemoQrStudioData.Animation? {
        let resolved = fileName.hasPrefix("/") ? fileName : (directory as NSString).appendingPathComponent(fileName)
        guard let data = FileManager.default.contents(atPath: resolved), !data.isEmpty else {
            Logger.shared.log("OfflineDemo", "QR assets: missing file \(resolved)")
            return nil
        }
        return OfflineDemoQrStudioData.Animation(emoji: emoji, name: name ?? fileName, data: data)
    }
    let emoji = file.emoji.map { $0.compactMap { animation($0.emoji, $0.name, $0.file) } } ?? builtIn.animatedEmoji
    let packs = file.packs.map { packs in
        packs.map { pack in
            OfflineDemoQrStudioData.Pack(title: pack.title, shortName: pack.shortName ?? pack.title.replacingOccurrences(of: " ", with: ""), emoji: pack.emoji.compactMap { animation($0.emoji, $0.name, $0.file) })
        }
    } ?? builtIn.packs
    func makeGift(_ index: Int, _ gift: OfflineDemoQrStudioFile.Gift) -> OfflineDemoQrStudioData.Gift? {
            guard let model = animation("", gift.model.name, gift.model.file), let pattern = animation("", gift.pattern.name, gift.pattern.file) else {
                return nil
            }
            return OfflineDemoQrStudioData.Gift(
                title: gift.title,
                number: gift.number,
                slug: gift.slug ?? "\(gift.title.replacingOccurrences(of: " ", with: ""))-\(gift.number)",
                issued: gift.issued ?? 1_000,
                total: gift.total ?? 5_000,
                model: model,
                pattern: pattern,
                backdropName: gift.backdrop.name,
                backdropId: gift.backdrop.id ?? Int32(200 + index),
                innerColor: demoHexColor(gift.backdrop.center),
                outerColor: demoHexColor(gift.backdrop.edge),
                patternColor: demoHexColor(gift.backdrop.pattern),
                textColor: demoHexColor(gift.backdrop.text)
            )
    }
    let gifts = file.gifts.map { gifts in
        gifts.enumerated().compactMap { index, gift in makeGift(index, gift) }
    } ?? builtIn.gifts
    let backdrops = file.backdrops.map { backdrops in
        backdrops.enumerated().map { index, backdrop in
            OfflineDemoQrStudioData.Backdrop(id: backdrop.id ?? Int32(index), name: backdrop.name, centerColor: demoHexColor(backdrop.center), edgeColor: demoHexColor(backdrop.edge), patternColor: demoHexColor(backdrop.pattern), textColor: demoHexColor(backdrop.text))
        }
    } ?? builtIn.backdrops
    let statusGiftIndex = file.statusGift.flatMap { slug in gifts.firstIndex(where: { $0.slug == slug }) }
    var result = OfflineDemoQrStudioData(animatedEmoji: emoji, packs: packs, gifts: gifts, backdrops: backdrops, statusGiftIndex: statusGiftIndex)
    result.plainGifts = (file.plainGifts ?? []).compactMap { gift in
        animation("", gift.title, gift.file).map { OfflineDemoQrStudioData.PlainGift(title: gift.title, sticker: $0, stars: gift.stars) }
    }
    result.pinnedOwnGiftCount = file.pinnedGiftCount ?? 0
    result.upgradablePlainIndex = file.upgradablePlain.flatMap { title in result.plainGifts.firstIndex(where: { $0.title == title }) }
    result.upgradeResult = file.upgradeResult.flatMap { makeGift(90, $0) }
    result.giftsTabFirst = file.giftsTabFirst ?? false
    if let resale = file.resale {
        result.resaleTitle = resale.title
        result.resaleCount = resale.count ?? Int32(resale.items.count)
        result.resaleItems = resale.items.compactMap { item in
            gifts.firstIndex(where: { $0.slug == item.gift }).map { OfflineDemoQrStudioData.ResaleItem(number: item.number, stars: item.stars, giftIndex: $0) }
        }
    }
    return result
}

/// The QR generator's data: `--demo-qr-assets <dir>` (real TGS files + `qr-studio.json`) over the built-in set.
private func offlineDemoQrStudioData() -> OfflineDemoQrStudioData {
    let builtIn = offlineDemoBuiltInQrStudioData()
    if let index = CommandLine.arguments.firstIndex(of: "--demo-qr-assets"), index + 1 < CommandLine.arguments.count,
       let loaded = offlineDemoQrStudioData(fromAssets: CommandLine.arguments[index + 1], builtIn: builtIn) {
        return loaded
    }
    return builtIn
}

/// The QR code generator's server data, built from animated emoji the app bundles for its own UI
/// (business settings, giveaways, the wallet) plus three vector animations authored for the demo
/// (`Demo*Emoji.tgs` in Telegram-iOS/Resources, generated by tools/promo-demo/qr-studio/make_demo_tgs.py).
private func offlineDemoBuiltInQrStudioData() -> OfflineDemoQrStudioData {
    let heart = demoAnimation("❤️", "Red Heart", resource: "DemoHeartEmoji")
    let fire = demoAnimation("🔥", "Fire", resource: "DemoFireEmoji")
    let party = demoAnimation("🎉", "Party Popper", resource: "Celebrate")
    let cake = demoAnimation("🎂", "Birthday Cake", resource: "Cake")
    let gem = demoAnimation("💎", "Gem Stone", resource: "Diamond")
    let star = demoAnimation("⭐", "Star", resource: "DemoStarEmoji")
    let gift = demoAnimation("🎁", "Wrapped Gift", resource: "DemoGiftEmoji")
    let wave = demoAnimation("👋", "Waving Hand", resource: "HandWaveEmoji")
    let sparkles = demoAnimation("✨", "Sparkles", resource: "SparklesEmoji")
    let zzz = demoAnimation("💤", "Zzz", resource: "ZzzEmoji")
    let memo = demoAnimation("✍️", "Writing Hand", resource: "WriteEmoji")
    let map = demoAnimation("🗺️", "World Map", resource: "MapEmoji")
    let briefcase = demoAnimation("💼", "Briefcase", resource: "BusinessHoursEmoji")
    let link = demoAnimation("🔗", "Link", resource: "MessageLinkEmoji")
    let plane = demoAnimation("✈️", "Airplane", resource: "PlaneLogo")
    let planePlain = demoAnimation("✈️", "Paper Plane", resource: "PlaneLogoPlain")

    let animatedEmoji = [heart, fire, party, cake, gem, star, gift, wave, sparkles, zzz, memo, map, briefcase, link, plane].compactMap { $0 }
    let packs: [OfflineDemoQrStudioData.Pack] = [
        OfflineDemoQrStudioData.Pack(title: "Telegram Favorites", shortName: "TelegramFavorites", emoji: [heart, fire, party, gem, star, gift, sparkles, wave].compactMap { $0 }),
        OfflineDemoQrStudioData.Pack(title: "Office Hours", shortName: "OfficeHours", emoji: [briefcase, memo, map, link, zzz, cake, plane].compactMap { $0 }),
    ]

    var gifts: [OfflineDemoQrStudioData.Gift] = []
    if let gem, let star {
        gifts.append(.init(title: "Blue Crystal", number: 1_247, slug: "BlueCrystal-1247", issued: 2_480, total: 5_000, model: gem, pattern: star, backdropName: "Deep Sea", backdropId: 101, innerColor: 0x2b6cb0, outerColor: 0x0b1f3a, patternColor: 0x6fa8ff, textColor: 0xbfd8ff))
    }
    if let cake, let sparkles {
        gifts.append(.init(title: "Sweet Cake", number: 512, slug: "SweetCake-512", issued: 980, total: 2_000, model: cake, pattern: sparkles, backdropName: "Candy Pink", backdropId: 102, innerColor: 0xe86a9b, outerColor: 0x6e1b3f, patternColor: 0xffa8cc, textColor: 0xffe0ee))
    }
    if let gift, let party {
        gifts.append(.init(title: "Lucky Gift", number: 88, slug: "LuckyGift-88", issued: 1_120, total: 3_000, model: gift, pattern: party, backdropName: "Emerald", backdropId: 103, innerColor: 0x2fa866, outerColor: 0x0f3d25, patternColor: 0x7edca7, textColor: 0xd5f5e3))
    }
    if let plane, let planePlain {
        gifts.append(.init(title: "Paper Plane", number: 3_011, slug: "PaperPlane-3011", issued: 4_200, total: 10_000, model: plane, pattern: planePlain, backdropName: "Sky Blue", backdropId: 104, innerColor: 0x4fa3e3, outerColor: 0x113b5e, patternColor: 0x9fd2ff, textColor: 0xdcefff))
    }
    if let fire, let sparkles {
        gifts.append(.init(title: "Fire Opal", number: 777, slug: "FireOpal-777", issued: 1_900, total: 4_000, model: fire, pattern: sparkles, backdropName: "Lava", backdropId: 105, innerColor: 0xf2742b, outerColor: 0x5a1a05, patternColor: 0xffb37a, textColor: 0xffe2c8))
    }

    // The 80 collectible-gift backdrops, in the order of the gift upgrade list. Colours are the real ones from
    // t.me/nft gift pages (centre/edge also cross-checked against fragment.com); see tools/promo-demo/qr-studio/.
    let backdrops: [OfflineDemoQrStudioData.Backdrop] = [
        .init(id: 0, name: "Black", centerColor: 0x363738, edgeColor: 0x0e0f0f, patternColor: 0x6c6868, textColor: 0x8c8f91),
        .init(id: 1, name: "Onyx Black", centerColor: 0x4d5254, edgeColor: 0x313638, patternColor: 0x000000, textColor: 0xa9abad),
        .init(id: 2, name: "Gunmetal", centerColor: 0x4c5d63, edgeColor: 0x2f3b42, patternColor: 0x04080a, textColor: 0xb6c5cc),
        .init(id: 3, name: "Midnight Blue", centerColor: 0x5c6985, edgeColor: 0x354057, patternColor: 0x030a18, textColor: 0xbfcce0),
        .init(id: 4, name: "Steel Grey", centerColor: 0x97a2ac, edgeColor: 0x63727c, patternColor: 0x334552, textColor: 0xdfe4e8),
        .init(id: 5, name: "Roman Silver", centerColor: 0xa3a8b5, edgeColor: 0x7c808a, patternColor: 0x3f4550, textColor: 0xdadfe2),
        .init(id: 6, name: "Raspberry", centerColor: 0xe07b85, edgeColor: 0xb65980, patternColor: 0x890638, textColor: 0xffd6e6),
        .init(id: 7, name: "Carmine", centerColor: 0xe0574a, edgeColor: 0xa8383b, patternColor: 0x4f0100, textColor: 0xffb7ad),
        .init(id: 8, name: "Fire Engine", centerColor: 0xf05f4f, edgeColor: 0xc43949, patternColor: 0x690009, textColor: 0xffb7a6),
        .init(id: 9, name: "Burnt Sienna", centerColor: 0xd66f3c, edgeColor: 0xb54b2d, patternColor: 0x6b0902, textColor: 0xffccb0),
        .init(id: 10, name: "Tomato", centerColor: 0xe6793e, edgeColor: 0xd44e3f, patternColor: 0x800b00, textColor: 0xffccbd),
        .init(id: 11, name: "Copper", centerColor: 0xd08656, edgeColor: 0x9d6531, patternColor: 0x602901, textColor: 0xf4d8be),
        .init(id: 12, name: "Persimmon", centerColor: 0xe7a75a, edgeColor: 0xc5675f, patternColor: 0xad0e00, textColor: 0xffe4d7),
        .init(id: 13, name: "Orange", centerColor: 0xd19a3a, edgeColor: 0xc06f47, patternColor: 0x9d3907, textColor: 0xffe1c3),
        .init(id: 14, name: "Caramel", centerColor: 0xd09932, edgeColor: 0xb77431, patternColor: 0x7d3600, textColor: 0xffd9b3),
        .init(id: 15, name: "Mustard", centerColor: 0xd4980d, edgeColor: 0xc47712, patternColor: 0x7a2500, textColor: 0xffde9c),
        .init(id: 16, name: "Old Gold", centerColor: 0xb58d38, edgeColor: 0x946925, patternColor: 0x4f3302, textColor: 0xffdd8c),
        .init(id: 17, name: "Satin Gold", centerColor: 0xbf9b47, edgeColor: 0x8d7739, patternColor: 0x5d3b00, textColor: 0xfee4a9),
        .init(id: 18, name: "Amber", centerColor: 0xdab345, edgeColor: 0xb1802a, patternColor: 0x7a3100, textColor: 0xffedc7),
        .init(id: 19, name: "Pure Gold", centerColor: 0xccab41, edgeColor: 0x987b32, patternColor: 0x703c00, textColor: 0xffe5ab),
        .init(id: 20, name: "Lemongrass", centerColor: 0xaeb85a, edgeColor: 0x559345, patternColor: 0x466a07, textColor: 0xd8f2c2),
        .init(id: 21, name: "Malachite", centerColor: 0x95b457, edgeColor: 0x3d9755, patternColor: 0x046b06, textColor: 0xc2efbe),
        .init(id: 22, name: "Shamrock Green", centerColor: 0x8ab163, edgeColor: 0x559345, patternColor: 0x126b00, textColor: 0xd5fbc8),
        .init(id: 23, name: "Mint Green", centerColor: 0x7ecb82, edgeColor: 0x459e5a, patternColor: 0x026b22, textColor: 0xbdffcc),
        .init(id: 24, name: "Emerald", centerColor: 0x78c585, edgeColor: 0x42a171, patternColor: 0x006532, textColor: 0xb9f9d9),
        .init(id: 25, name: "Pacific Green", centerColor: 0x6fc793, edgeColor: 0x3b9c84, patternColor: 0x006149, textColor: 0xc6fff0),
        .init(id: 26, name: "Jade Green", centerColor: 0x55c49c, edgeColor: 0x3b9977, patternColor: 0x044931, textColor: 0xbefee7),
        .init(id: 27, name: "Deep Cyan", centerColor: 0x31b5aa, edgeColor: 0x189599, patternColor: 0x004f4f, textColor: 0xd1fffd),
        .init(id: 28, name: "Celtic Blue", centerColor: 0x45b8ed, edgeColor: 0x3886d9, patternColor: 0x003e85, textColor: 0xc2e7ff),
        .init(id: 29, name: "Cobalt Blue", centerColor: 0x6088cf, edgeColor: 0x5162b8, patternColor: 0x13247c, textColor: 0xc2d3f5),
        .init(id: 30, name: "Neon Blue", centerColor: 0x7596f9, edgeColor: 0x6862e4, patternColor: 0x2828bc, textColor: 0xcfddff),
        .init(id: 31, name: "Cyberpunk", centerColor: 0x858ff3, edgeColor: 0x865fd3, patternColor: 0x4318a6, textColor: 0xe0d9ff),
        .init(id: 32, name: "Electric Indigo", centerColor: 0xa980f3, edgeColor: 0x5b62d8, patternColor: 0x3722ab, textColor: 0xd8d8ff),
        .init(id: 33, name: "Lavender", centerColor: 0xb789e4, edgeColor: 0x8a5abc, patternColor: 0x5b10ab, textColor: 0xe8d1ff),
        .init(id: 34, name: "Grape", centerColor: 0x9d74c1, edgeColor: 0x794da0, patternColor: 0x3e0a6b, textColor: 0xe0bdfe),
        .init(id: 35, name: "French Violet", centerColor: 0xc260e6, edgeColor: 0x914ed9, patternColor: 0x4a018a, textColor: 0xebc7ff),
        .init(id: 36, name: "Purple", centerColor: 0xae6cae, edgeColor: 0x844784, patternColor: 0x470c47, textColor: 0xf3cbf3),
        .init(id: 37, name: "Electric Purple", centerColor: 0xca70c6, edgeColor: 0x9662d4, patternColor: 0x620fb4, textColor: 0xebceff),
        .init(id: 38, name: "Fandango", centerColor: 0xe28ab6, edgeColor: 0xa4588b, patternColor: 0x8e054e, textColor: 0xffc7eb),
        .init(id: 39, name: "Mexican Pink", centerColor: 0xe36692, edgeColor: 0xc9497c, patternColor: 0x750230, textColor: 0xffd6e6),
        .init(id: 40, name: "Burgundy", centerColor: 0xa35e66, edgeColor: 0x6d414a, patternColor: 0x340307, textColor: 0xe7bcc0),
        .init(id: 41, name: "Rosewood", centerColor: 0xb77a77, edgeColor: 0x814c52, patternColor: 0x551c22, textColor: 0xedcacd),
        .init(id: 42, name: "Chestnut", centerColor: 0xbe6f54, edgeColor: 0x994838, patternColor: 0x601508, textColor: 0xfec6b9),
        .init(id: 43, name: "Coral Red", centerColor: 0xda896b, edgeColor: 0xc4654f, patternColor: 0x891200, textColor: 0xffd9d2),
        .init(id: 44, name: "Strawberry", centerColor: 0xdd8e6f, edgeColor: 0xb75a60, patternColor: 0xa90c0c, textColor: 0xffd3d3),
        .init(id: 45, name: "Mystic Pearl", centerColor: 0xd08b6d, edgeColor: 0xb05770, patternColor: 0x9b0526, textColor: 0xfedde0),
        .init(id: 46, name: "Carrot Juice", centerColor: 0xdb9867, edgeColor: 0xc76f4f, patternColor: 0x8e2100, textColor: 0xffd7ca),
        .init(id: 47, name: "Light Olive", centerColor: 0xc2af64, edgeColor: 0x887e45, patternColor: 0x594c04, textColor: 0xf5ebbc),
        .init(id: 48, name: "Khaki Green", centerColor: 0xadb070, edgeColor: 0x6b7d54, patternColor: 0x39501b, textColor: 0xd3e6bb),
        .init(id: 49, name: "Camo Green", centerColor: 0x75944d, edgeColor: 0x547341, patternColor: 0x163701, textColor: 0xcfe8b9),
        .init(id: 50, name: "Pistachio", centerColor: 0x97b07c, edgeColor: 0x5c814c, patternColor: 0x28471b, textColor: 0xd9f2c9),
        .init(id: 51, name: "Hunter Green", centerColor: 0x8fae78, edgeColor: 0x4b825b, patternColor: 0x1c491f, textColor: 0xd8f5de),
        .init(id: 52, name: "Pine Green", centerColor: 0x6ba97c, edgeColor: 0x3e7970, patternColor: 0x0b4833, textColor: 0xd8f5e5),
        .init(id: 53, name: "Gunship Green", centerColor: 0x558a65, edgeColor: 0x3d6657, patternColor: 0x07261d, textColor: 0xb5e0d4),
        .init(id: 54, name: "Tactical Pine", centerColor: 0x44826b, edgeColor: 0x2f6369, patternColor: 0x002624, textColor: 0xb7e6d3),
        .init(id: 55, name: "Aquamarine", centerColor: 0x60b195, edgeColor: 0x46abb4, patternColor: 0x035f67, textColor: 0xc7fdfe),
        .init(id: 56, name: "Pacific Cyan", centerColor: 0x5abea6, edgeColor: 0x3d95ba, patternColor: 0x02648d, textColor: 0xb6efff),
        .init(id: 57, name: "Turquoise", centerColor: 0x5ec0b8, edgeColor: 0x3d928e, patternColor: 0x11534c, textColor: 0xbdf8f2),
        .init(id: 58, name: "Moonstone", centerColor: 0x7eb1b4, edgeColor: 0x588390, patternColor: 0x164552, textColor: 0xdaf5fd),
        .init(id: 59, name: "Sky Blue", centerColor: 0x58b4c8, edgeColor: 0x538bc2, patternColor: 0x07609b, textColor: 0xcde8fd),
        .init(id: 60, name: "Azure Blue", centerColor: 0x5db1cb, edgeColor: 0x448bab, patternColor: 0x025074, textColor: 0xb5ecff),
        .init(id: 61, name: "Sapphire", centerColor: 0x58a3c8, edgeColor: 0x5379c2, patternColor: 0x0d45b6, textColor: 0xc1deff),
        .init(id: 62, name: "Silver Blue", centerColor: 0x80a4b8, edgeColor: 0x607c91, patternColor: 0x15374b, textColor: 0xc9e4f4),
        .init(id: 63, name: "Indigo Dye", centerColor: 0x537991, edgeColor: 0x416479, patternColor: 0x031b29, textColor: 0xc2dcee),
        .init(id: 64, name: "French Blue", centerColor: 0x5c9bc4, edgeColor: 0x37739a, patternColor: 0x073b5c, textColor: 0xc1e3f9),
        .init(id: 65, name: "Navy Blue", centerColor: 0x6c9edd, edgeColor: 0x5c6ec9, patternColor: 0x1239a2, textColor: 0xd3e1ff),
        .init(id: 66, name: "English Violet", centerColor: 0xb186bb, edgeColor: 0x875a91, patternColor: 0x54225f, textColor: 0xe6c7ed),
        .init(id: 67, name: "Dark Lilac", centerColor: 0xb17da5, edgeColor: 0x8c577a, patternColor: 0x652852, textColor: 0xf0c4e2),
        .init(id: 68, name: "Seal Brown", centerColor: 0x664d45, edgeColor: 0x47362e, patternColor: 0x0a0605, textColor: 0xd4bcb5),
        .init(id: 69, name: "Chocolate", centerColor: 0xa46e58, edgeColor: 0x74443b, patternColor: 0x3e0a02, textColor: 0xe4b6ac),
        .init(id: 70, name: "Cappuccino", centerColor: 0xb1907e, edgeColor: 0x7c6356, patternColor: 0x4a3226, textColor: 0xebd4c8),
        .init(id: 71, name: "Desert Sand", centerColor: 0xb39f82, edgeColor: 0x7e735b, patternColor: 0x504429, textColor: 0xf2e5cd),
        .init(id: 72, name: "Dark Green", centerColor: 0x516341, edgeColor: 0x2b452f, patternColor: 0x000501, textColor: 0xbfd1a9),
        .init(id: 73, name: "Ranger Green", centerColor: 0x5f7849, edgeColor: 0x3c4f3b, patternColor: 0x102209, textColor: 0xb7c4b5),
        .init(id: 74, name: "Marine Blue", centerColor: 0x4e689c, edgeColor: 0x3b4b7a, patternColor: 0x010821, textColor: 0xbbcbf2),
        .init(id: 75, name: "Ivory White", centerColor: 0xbab6b1, edgeColor: 0xa19d97, patternColor: 0x665f52, textColor: 0xf5f4f2),
        .init(id: 76, name: "Platinum", centerColor: 0xb2aea7, edgeColor: 0x88847e, patternColor: 0x3d382d, textColor: 0xe9e7e2),
        .init(id: 77, name: "Battleship Grey", centerColor: 0x8c8c85, edgeColor: 0x6c6c66, patternColor: 0x2b2a20, textColor: 0xcfcec4),
        .init(id: 78, name: "Rifle Green", centerColor: 0x64695c, edgeColor: 0x4b5241, patternColor: 0x0f120b, textColor: 0xc3c7bd),
        .init(id: 79, name: "Feldgrau", centerColor: 0x899288, edgeColor: 0x5e6b63, patternColor: 0x1c261f, textColor: 0xdee9e1),
    ]
    return OfflineDemoQrStudioData(animatedEmoji: animatedEmoji, packs: packs, gifts: gifts, backdrops: backdrops)
}


// MARK: - wallpapers: chat themes

/// The profile's chat themes, written into the account manager after the bootstrap (`offlineDemoSeedChatThemes`).
private var offlineDemoPendingChatThemes: [TelegramTheme] = []

private func offlineDemoHexColors(_ values: [String]?) -> [UInt32] {
    return (values ?? []).compactMap { UInt32(($0.hasPrefix("#") ? String($0.dropFirst()) : $0), radix: 16) }
}

/// A chat theme as the server sends it: a day (classic) and a night variant, each with its accent, the outgoing bubble
/// colours and the app's pattern over the theme's gradient.
private func offlineDemoTelegramTheme(_ theme: OfflineDemoProfileFile.ChatTheme, index: Int, assets: OfflineDemoAssets) -> TelegramTheme {
    let dayImage = theme.wallpaperPath.flatMap { offlineDemoThemeImage(assets.resolve($0)) }
    let nightImage = (theme.night?.wallpaperPath).flatMap { offlineDemoThemeImage(assets.resolve($0)) } ?? dayImage
    func settings(base: TelegramBaseTheme, accent: String?, messageColors: [String]?, colors: [String]?, intensity: Int32?, rotation: Int32?) -> TelegramThemeSettings {
        let colorValues = offlineDemoHexColors(colors)
        let wallpaper = (base == .night ? nightImage : dayImage) ?? defaultBuiltinWallpaper(data: .default, colors: colorValues.isEmpty ? [0xdbddbb, 0x6ba587, 0xd5d88d, 0x88b884] : colorValues, intensity: intensity ?? (base == .night ? -50 : 50), rotation: rotation)
        // the accent is ARGB, as the server sends it (MakePresentationTheme reads it with UIColor(argb:)): a profile's
        // "7d5ce0" without the alpha byte made every accent-coloured control transparent (profile_badge: the header's
        // Premium star, the voice note's play button; 2026-11-14)
        let accentColor = (offlineDemoHexColors(accent.map { [$0] }).first ?? 0x007aff) | 0xff000000
        return TelegramThemeSettings(baseTheme: base, accentColor: accentColor, outgoingAccentColor: nil, messageColors: offlineDemoHexColors(messageColors), animateMessageColors: false, wallpaper: wallpaper)
    }
    var variants = [settings(base: .classic, accent: theme.accent, messageColors: theme.messageColors, colors: theme.colors, intensity: theme.intensity, rotation: theme.rotation)]
    if let night = theme.night {
        variants.append(settings(base: .night, accent: night.accent, messageColors: night.messageColors, colors: night.colors, intensity: night.intensity, rotation: night.rotation))
    }
    return TelegramTheme(id: 8_800_000 + Int64(index), accessHash: 0, slug: "demo-theme-\(index)", emoticon: theme.emoticon, title: theme.title ?? theme.emoticon, file: nil, settings: variants, isCreator: false, isDefault: false, installCount: nil)
}

func offlineDemoSeedChatThemes(accountManager: AccountManager<TelegramAccountManagerTypes>) -> Signal<Void, NoError> {
    offlineDemoStoreThemeImages(accountManager)
    let themes = offlineDemoPendingChatThemes
    guard !themes.isEmpty else {
        return .single(Void())
    }
    return accountManager.transaction { transaction -> Void in
        transaction.updateSharedData(SharedDataKeys.chatThemes, { _ in
            return EnginePreferencesEntry(ChatThemes(chatThemes: themes, hash: 1))
        })
    }
}
