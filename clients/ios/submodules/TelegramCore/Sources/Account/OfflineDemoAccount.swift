import Foundation
import Postbox
import SwiftSignalKit
import MurMurHash32

// MARK: - Profile model

/// A decoded raster image for the seed: the encoded bytes (JPEG or PNG) plus its pixel size and,
/// optionally, the app's tiny-thumbnail bytes (`compressImageMiniThumbnail`) shown while loading.
public struct OfflineDemoImage {
    public let data: Data
    public let width: Int32
    public let height: Int32
    public let thumbnailData: Data?

    public init(data: Data, width: Int32, height: Int32, thumbnailData: Data?) {
        self.data = data
        self.width = width
        self.height = height
        self.thumbnailData = thumbnailData
    }
}

/// A custom emoji file (static WebP or animated TGS) referenced by name from emoji statuses,
/// folder titles and profile backgrounds.
public struct OfflineDemoCustomEmoji {
    public let data: Data
    public let isAnimated: Bool
    public let alt: String

    public init(data: Data, isAnimated: Bool, alt: String) {
        self.data = data
        self.isAnimated = isAnimated
        self.alt = alt
    }
}

public enum OfflineDemoLastSeen {
    case online
    /// "last seen just now" — true for 60 s after launch, then "N minutes ago".
    case justNow
    case recently
    /// last_seen: "last seen recently" with the "when?" pill (the user hides her time).
    case recentlyHidden
    /// "last seen N hours ago": the status N hours before launch (the same calendar day, or the string says
    /// "yesterday at …" instead; `stringForUserPresence`).
    case hoursAgo(Int32)
}

public enum OfflineDemoServiceAction {
    /// The author joined the group.
    case joined
    /// The other party of a secret chat took a screenshot.
    case screenshot
    /// The self-destruct timer was set to `period` seconds.
    case timer(period: Int32)
    /// A free-form service line, e.g. "8Bit Times started a Live Stream".
    case customText(String)
}

public struct OfflineDemoInstantView {
    public let author: String
    public let paragraphs: [String]

    public init(author: String, paragraphs: [String]) {
        self.author = author
        self.paragraphs = paragraphs
    }
}

public enum OfflineDemoMedia {
    /// `ttl` makes it a self-destructing photo (secret chats): blurred with a static timer.
    case photo(OfflineDemoImage, ttl: Int32?)
    case album([OfflineDemoImage])
    case video(data: Data, thumbnail: OfflineDemoImage?, duration: Double, width: Int32, height: Int32, isRound: Bool)
    /// `transcription`: a finished speech-to-text result stored with the message (the profile_badge clip).
    case voice(data: Data, duration: Int32, transcription: String?)
    case audio(data: Data, title: String, performer: String, duration: Int32, fileName: String)
    case file(data: Data, fileName: String, mimeType: String, thumbnail: OfflineDemoImage?)
    case sticker(data: Data, emoji: String, isAnimated: Bool)
    case poll(question: String, options: [String], votes: [Int32], chosen: Int?, isAnonymous: Bool)
    case dice(emoji: String, value: Int32)
    /// A live location that still has `remaining` seconds to run at launch and was "updated just now".
    case liveLocation(latitude: Double, longitude: Double, remaining: Int32)
    case call(incoming: Bool, duration: Int32?, isVideo: Bool)
    case webpage(url: String, displayUrl: String, siteName: String?, title: String?, text: String?, image: OfflineDemoImage?, instantView: OfflineDemoInstantView?)
    case service(OfflineDemoServiceAction)
    /// faster_download: a file / video whose download is scripted — shown with the declared `size`, downloaded along
    /// `curve` ([seconds since the tap, fraction]) after a tap (`OfflineDemoScriptedDownloads.swift`).
    indirect case scripted(OfflineDemoMedia, size: Int64, curve: [(Double, Double)])
}

public struct OfflineDemoReaction {
    public let emoji: String
    public let count: Int32
    /// infinite_reactions: a custom-emoji reaction (a `customEmoji` name) instead of `emoji`.
    public var customEmoji: String?
    /// infinite_reactions: the account's own reaction (selected pill).
    public var chosen: Bool = false
    /// infinite_reactions: who reacted (names; their avatars show in the pill when every reaction is listed).
    public var reactors: [String] = []

    public init(emoji: String, count: Int32) {
        self.emoji = emoji
        self.count = count
    }
}

/// A user of the offline demo account (see `TelegramOfflineDemo`).
/// A business's empty-chat intro card (business_intro): title, text and an animated sticker (TGS data).
public struct OfflineDemoBusinessIntro {
    public var title: String
    public var text: String
    public var sticker: Data?
    public var emoji: String

    public init(title: String, text: String, sticker: Data?, emoji: String) {
        self.title = title
        self.text = text
        self.sticker = sticker
        self.emoji = emoji
    }
}

public struct OfflineDemoContact {
    public struct Message {
        /// last_seen: seconds before "now" the peer read this outgoing message (`TelegramOfflineDemo.outboxReadDates`).
        public var readAge: Int32?
        public var incoming: Bool
        /// In groups: the member (by name) who sent it; nil means the chat's peer (or the account for outgoing).
        public var author: String?
        public var text: String
        /// Seconds before "now".
        public var age: Int32
        public var media: OfflineDemoMedia?
        public var reactions: [OfflineDemoReaction]
        /// Index (in the chat's message list) of the message this one replies to.
        public var replyTo: Int?
        public var views: Int32?
        /// A rich ("article") message: the page made from the profile's markdown. The message is stored with
        /// an empty text, as a rich send stores it.
        public var richText: RichTextMessageAttribute?
        /// rich_formatting: the article's photos; a paragraph reading `TGDEMOIMAGE<n>` in `richText` becomes an
        /// image block showing photo n (the markdown converter drops local images).
        public var richTextImages: [OfflineDemoImage] = []
        /// infinite_reactions: the menu's "N Reactions" row (`messageReadStats`): the total and the reactors shown.
        public var reactionListCount: Int32?
        public var reactionListPeers: [String] = []
        /// translations: canned translations of the text, `[lang: markdown-lite text]`.
        public var translations: [String: String] = [:]
        /// saved_tags: the message's tags (customEmoji names), as `ReactionsMessageAttribute(isTags: true)`.
        public var tags: [String] = []
        /// saved_tags: a saved forward: the original sender (avatar, name, the "go to original" button).
        public var forwardedFrom: String?
        /// saved_tags: a quote from another chat (the author's name in his colour, the text).
        public var replyQuoteAuthor: String?
        public var replyQuoteText: String?

        public init(incoming: Bool, text: String, age: Int32) {
            self.incoming = incoming
            self.author = nil
            self.text = text
            self.age = age
            self.media = nil
            self.reactions = []
            self.replyTo = nil
            self.views = nil
            self.richText = nil
        }

        public init(incoming: Bool, author: String?, text: String, age: Int32, media: OfflineDemoMedia?, reactions: [OfflineDemoReaction], replyTo: Int?, views: Int32?, richText: RichTextMessageAttribute? = nil) {
            self.incoming = incoming
            self.author = author
            self.text = text
            self.age = age
            self.media = media
            self.reactions = reactions
            self.replyTo = replyTo
            self.views = views
            self.richText = richText
        }
    }

    public var firstName: String
    public var lastName: String
    public var phone: String
    public var avatar: Data?
    public var isOnline: Bool
    public var messages: [Message]
    public var username: String?
    public var isContact: Bool = true
    public var isVerified: Bool = false
    public var isPremium: Bool = false
    /// Name of an entry of `OfflineDemoProfile.customEmoji`.
    public var emojiStatus: String?
    public var bio: String?
    /// pm_noforwards: the profile's "date of birth" row.
    public var birthday: TelegramBirthday?
    /// pm_noforwards: the contact's stories count as read (no ring around the avatar).
    public var storiesSeen: Bool = false
    /// The track shown in the profile header ("now playing" strip); an `.audio` media.
    public var profileMusic: OfflineDemoMedia?
    public var wallpaper: OfflineDemoImage?
    public var isPinned: Bool = false
    /// The business_intro clip: the card an empty chat with this business shows (`CachedUserData.businessIntro`).
    public var businessIntro: OfflineDemoBusinessIntro?
    /// The chat's own wallpaper (`CachedUserData.wallpaper`), built by the profile (e.g. the app's pattern over a
    /// gradient); wins over `wallpaper`.
    public var chatWallpaper: TelegramWallpaper?
    /// wallpapers: the chat's theme (`CachedUserData.chatTheme`, an emoticon of `SharedDataKeys.chatThemes`).
    public var chatTheme: String?
    /// The chat sits in the Archive (`Namespaces.PeerGroup.archive`) instead of the main list.
    public var isArchived: Bool = false
    public var isMuted: Bool = false
    /// The last N incoming messages are left unread.
    public var unreadCount: Int32 = 0
    public var stories: [OfflineDemoImage] = []
    public var lastSeen: OfflineDemoLastSeen = .recently
    /// `PeerNameColor` raw value of the profile header color (the demo seeds a palette for 5 = blue).
    public var profileColor: Int32?
    /// peer_colors: the name colour (0…20 of the full palette) and its reply/link-preview pattern (a customEmoji name).
    public var nameColor: Int32?
    public var backgroundEmoji: String?
    /// Name of an entry of `OfflineDemoProfile.customEmoji` drawn as the profile header pattern.
    public var profileBackgroundEmoji: String?
    /// Collectibles on the contact's profile; the first `pinnedGiftCount` float around the avatar in the header.
    public var profileGifts: [OfflineDemoQrStudioData.Gift] = []
    public var pinnedGiftCount: Int = 0
    /// Slug of one of `profileGifts` worn as the emoji status: its backdrop colours and pattern then dress the header.
    public var statusGift: String?
    /// Telegram Business: the opening hours row of the profile (`CachedUserData.businessHours`; week minutes from
    /// Monday 00:00) and the location row (`CachedUserData.businessLocation`; the map is `OfflineDemoProfile.mapSnapshot`).
    public var businessHours: TelegramBusinessHours?
    public var businessLocation: TelegramBusinessLocation?
    /// business_bots: a bot (`botInfo`), `isBusinessBot` = it can be connected to a business account; its username
    /// resolves offline (the resolved-by-name cache).
    public var isBot: Bool = false
    public var isBusinessBot: Bool = false
    /// business_bots: the chat is managed by this bot (by name): `CachedUserData.peerStatusSettings.managingBot`.
    public var managedByBot: String?
    /// message_privacy: only Premium users may message this contact / a fee per message (the chat's lock card).
    public var requiresPremium: Bool = false
    public var chargesStars: Int64 = 0
    public var botPaused: Bool = false

    public var fullName: String {
        return self.lastName.isEmpty ? self.firstName : "\(self.firstName) \(self.lastName)"
    }

    public init(firstName: String, lastName: String, phone: String, avatar: Data?, isOnline: Bool, messages: [Message], username: String? = nil) {
        self.firstName = firstName
        self.lastName = lastName
        self.phone = phone
        self.avatar = avatar
        self.isOnline = isOnline
        self.messages = messages
        self.username = username
    }
}

public struct OfflineDemoSecretChat {
    /// Name (first or full) of the contact on the other side.
    public var contact: String
    /// Self-destruct timer in seconds.
    public var timer: Int32?
    public var messages: [OfflineDemoContact.Message]
    public var unreadCount: Int32 = 0

    public init(contact: String, timer: Int32?, messages: [OfflineDemoContact.Message]) {
        self.contact = contact
        self.timer = timer
        self.messages = messages
    }
}

public struct OfflineDemoGroup {
    public var title: String
    public var avatar: Data?
    public var memberCount: Int32
    public var onlineCount: Int32
    public var isMuted: Bool = false
    public var isPinned: Bool = false
    public var unreadCount: Int32 = 0
    public var wallpaper: OfflineDemoImage?
    public var chatWallpaper: TelegramWallpaper?
    /// infinite_reactions: the account created the group (Pin and Delete in the message menu).
    public var isCreator: Bool = false
    /// Member names; message authors must be among them (or among the contacts).
    public var members: [String]
    public var messages: [OfflineDemoContact.Message]

    public init(title: String, avatar: Data?, memberCount: Int32, onlineCount: Int32, members: [String], messages: [OfflineDemoContact.Message]) {
        self.title = title
        self.avatar = avatar
        self.memberCount = memberCount
        self.onlineCount = onlineCount
        self.members = members
        self.messages = messages
    }
}

public struct OfflineDemoChannel {
    public var title: String
    public var username: String?
    public var avatar: Data?
    public var isVerified: Bool = false
    /// rich_formatting: the account owns the channel (the composer reads "Broadcast" instead of a Mute bar).
    public var isAdmin: Bool = false
    public var subscriberCount: Int32
    public var isMuted: Bool = false
    public var isPinned: Bool = false
    public var unreadCount: Int32 = 0
    /// Publishes a live-stream story: "LIVE" badge in the stories row and on the chat list avatar.
    public var isLive: Bool = false
    public var stories: [OfflineDemoImage] = []
    public var wallpaper: OfflineDemoImage?
    public var messages: [OfflineDemoContact.Message]
    /// no_ads: the channel's sponsored message (`afterMessage`: its place, 0 = after the oldest post).
    public var sponsored: (title: String, text: String, buttonText: String, url: String, canReport: Bool, afterMessage: Int?)?

    public init(title: String, username: String?, avatar: Data?, subscriberCount: Int32, messages: [OfflineDemoContact.Message]) {
        self.title = title
        self.username = username
        self.avatar = avatar
        self.subscriberCount = subscriberCount
        self.messages = messages
    }
}

public struct OfflineDemoFolder {
    public var title: String
    /// Names of `customEmoji` entries, one per character of `title`, drawn instead of the text.
    public var titleEmoji: [String] = []
    /// Chat names (contacts, groups, channels) included explicitly.
    public var chats: [String] = []
    public var includeGroups: Bool = false
    public var includeChannels: Bool = false
    public var includeBots: Bool = false
    public var includeContacts: Bool = false
    /// The folder's tag colour (0 red, 1 orange, 2 violet, 3 green, 4 cyan, 5 blue, 6 pink); nil draws no pills.
    public var color: Int32?

    public init(title: String) {
        self.title = title
    }
}

public struct OfflineDemoSavedMessages {
    public var isPinned: Bool
    public var messages: [OfflineDemoContact.Message]
    /// saved_tags: the chat's own wallpaper.
    public var wallpaper: OfflineDemoImage?
    /// saved_tags: customEmoji name -> title (the chip strip's labels).
    public var tagTitles: [String: String] = [:]

    public init(isPinned: Bool, messages: [OfflineDemoContact.Message]) {
        self.isPinned = isPinned
        self.messages = messages
    }
}

public struct OfflineDemoProfile {
    public var firstName: String
    public var lastName: String
    public var phone: String
    public var avatar: Data?
    public var contacts: [OfflineDemoContact]
    /// The account's public username (the QR code of the Settings screen encodes `https://t.me/<username>`).
    public var username: String?
    public var isPremium: Bool = true
    public var customEmoji: [String: OfflineDemoCustomEmoji] = [:]
    public var savedMessages: OfflineDemoSavedMessages?
    public var secretChats: [OfflineDemoSecretChat] = []
    public var groups: [OfflineDemoGroup] = []
    public var channels: [OfflineDemoChannel] = []
    public var folders: [OfflineDemoFolder] = []
    /// Settings ▸ Folders ▸ "Show Folder Tags": the rows draw the coloured pills of their folders (Premium).
    public var displayFolderTags: Bool = false
    /// The business_links clip: the Links to Chat list (`PreferencesKeys.businessLinks()`).
    public var businessLinks: [TelegramBusinessChatLinks.Link] = []
    /// quick_replies: the account's quick reply shortcuts (`/name`) with their messages.
    public var quickReplies: [OfflineDemoQuickReply] = []
    /// The account's emoji status, the name of a `customEmoji` entry (drawn next to the "Chats" title).
    public var emojiStatus: String?
    /// Peer names in the order their stories appear in the stories row (newest first).
    public var storyOrder: [String] = []
    /// Drawn as every map snapshot (live location bubbles) instead of Apple Maps tiles.
    public var mapSnapshot: Data?
    /// Seven TGS animations for the 🎲 dice: the rolling one, then the faces 1…6.
    public var dicePack: [Data] = []
    /// Server data of the QR code generator (emoji packs, collectible gifts, colour backdrops), seeded locally.
    public var qrStudio: OfflineDemoQrStudioData?
    /// wallpapers: an emoji's full-screen effect (`.animatedEmojiAnimations` item 1, played by an incoming lone emoji):
    /// emoji → TGS data.
    public var emojiEffects: [String: Data] = [:]
    /// peer_colors: the server's full colour palettes (21 name colours, 16 profile colours) instead of the seven named
    /// profile colours.
    public var fullPeerColors: Bool = false
    /// emoji_status: the status picker's default statuses after the star (`account.getDefaultEmojiStatuses` offline):
    /// names of `customEmoji` entries, in grid order.
    public var defaultStatusEmoji: [String] = []
    /// Stars charged for a message from a non-contact (Privacy ▸ Messages ▸ Charge for Messages), or nil for
    /// no charge: the QR generator then shows its "remove fee" pill.
    public var paidMessageStars: Int64?
    /// A TGS seeded as the one greeting sticker of every empty private chat (the `CloudGreetingStickers` list, which
    /// only `messages.getStickers` fills): the greeting card then shows it deterministically (the away_message clip).
    public var greetingSticker: Data?

    public init(firstName: String, lastName: String, phone: String, username: String? = nil, isPremium: Bool = true, avatar: Data?, contacts: [OfflineDemoContact], qrStudio: OfflineDemoQrStudioData? = nil) {
        self.firstName = firstName
        self.lastName = lastName
        self.phone = phone
        self.username = username
        self.isPremium = isPremium
        self.avatar = avatar
        self.contacts = contacts
        self.qrStudio = qrStudio
    }
}

// MARK: - Seeding

private let offlineDemoSelfId: Int64 = 1_034_557_120

private func offlineDemoUser(id: Int64, firstName: String, lastName: String, phone: String, username: String? = nil, avatar: Data?, isContact: Bool, mediaBox: MediaBox, flags: UserInfoFlags = [], emojiStatusFileId: Int64? = nil, profileColor: Int32? = nil, profileBackgroundEmojiId: Int64? = nil, botInfo: BotUserInfo? = nil, nameColor: Int32? = nil, backgroundEmojiId: Int64? = nil) -> TelegramUser {
    var photo: [TelegramMediaImageRepresentation] = []
    if let avatar {
        let resource = LocalFileMediaResource(fileId: Int64.random(in: Int64.min ... Int64.max))
        mediaBox.storeResourceData(resource.id, data: avatar, synchronous: true)
        photo.append(TelegramMediaImageRepresentation(
            dimensions: PixelDimensions(width: 640, height: 640),
            resource: resource,
            progressiveSizes: [],
            immediateThumbnailData: nil
        ))
    }
    var allFlags = flags
    if isContact {
        allFlags.insert(.mutualContact)
    }
    return TelegramUser(
        id: PeerId(namespace: Namespaces.Peer.CloudUser, id: PeerId.Id._internalFromInt64Value(id)),
        accessHash: .personal(Int64.random(in: 1 ... Int64.max)),
        firstName: firstName,
        lastName: lastName,
        username: username,
        phone: phone.isEmpty ? nil : phone,   // an empty number is a hidden one (privacy: nobody sees it)
        photo: photo,
        botInfo: botInfo,
        restrictionInfo: nil,
        flags: allFlags,
        emojiStatus: emojiStatusFileId.map { PeerEmojiStatus(content: .emoji(fileId: $0), expirationDate: nil) },
        usernames: username.map { [TelegramPeerUsername(flags: [.isActive], username: $0)] } ?? [],
        storiesHidden: nil,
        nameColor: nameColor.map { .preset(PeerNameColor(rawValue: $0)) },
        backgroundEmojiId: backgroundEmojiId,
        profileColor: profileColor.map { PeerNameColor(rawValue: $0) },
        profileBackgroundEmojiId: profileBackgroundEmojiId,
        subscriberCount: nil,
        verificationIconFileId: nil
    )
}

/// Everything one launch of the demo writes into the fresh Postbox, built from an `OfflineDemoProfile`.
private final class OfflineDemoSeeder {
    let transaction: Transaction
    let postbox: Postbox
    let profile: OfflineDemoProfile
    let now: Int32
    let selfUser: TelegramUser

    var peers: [Peer] = []
    var contactIds = Set<PeerId>()
    var presences: [PeerId: PeerPresence] = [:]
    var messages: [StoreMessage] = []
    var readStates: [PeerId: [MessageId.Namespace: PeerReadState]] = [:]
    var notificationSettings: [PeerId: PeerNotificationSettings] = [:]
    var pinnedPeerIds: [PeerId] = []
    var cloudPeerIds: [PeerId] = []
    var chatListPeerIds: [PeerId] = []
    var archivedPeerIds: Set<PeerId> = []
    var cachedUserData: [PeerId: CachedUserData] = [:]
    var cachedChannelData: [PeerId: CachedChannelData] = [:]
    var cachedSecretChatData: [PeerId: CachedSecretChatData] = [:]
    var storyPeers: [(peerId: PeerId, images: [OfflineDemoImage], isLive: Bool, name: String)] = []
    var storiesSeenPeers = Set<PeerId>()
    var usersByName: [String: TelegramUser] = [:]
    var peersByName: [String: PeerId] = [:]
    var customEmojiIds: [String: Int64] = [:]
    var savedTagCounts: [String: Int] = [:]
    var nextMessageId: Int32 = 1_000

    init(transaction: Transaction, postbox: Postbox, profile: OfflineDemoProfile, now: Int32) {
        self.transaction = transaction
        self.postbox = postbox
        self.profile = profile
        self.now = now
        // The custom emoji are seeded later under deterministic ids, so the status can point at one of them now.
        let emojiStatusFileId = profile.emojiStatus.flatMap { offlineDemoCustomEmojiFileIds(names: profile.customEmoji.keys)[$0] }
        self.selfUser = offlineDemoUser(id: offlineDemoSelfId, firstName: profile.firstName, lastName: profile.lastName, phone: profile.phone, username: profile.username, avatar: profile.avatar, isContact: false, mediaBox: postbox.mediaBox, flags: profile.isPremium ? [.isPremium] : [], emojiStatusFileId: emojiStatusFileId)
        self.peers.append(self.selfUser)
    }

    // MARK: Resources

    func storeResource(_ data: Data) -> LocalFileMediaResource {
        let resource = LocalFileMediaResource(fileId: Int64.random(in: Int64.min ... Int64.max), size: Int64(data.count))
        self.postbox.mediaBox.storeResourceData(resource.id, data: data, synchronous: true)
        return resource
    }

    func representation(_ image: OfflineDemoImage) -> TelegramMediaImageRepresentation {
        return TelegramMediaImageRepresentation(
            dimensions: PixelDimensions(width: image.width, height: image.height),
            resource: self.storeResource(image.data),
            progressiveSizes: [],
            immediateThumbnailData: nil
        )
    }

    func mediaImage(_ image: OfflineDemoImage) -> TelegramMediaImage {
        return TelegramMediaImage(
            imageId: MediaId(namespace: Namespaces.Media.LocalImage, id: Int64.random(in: 1 ... Int64.max)),
            representations: [self.representation(image)],
            immediateThumbnailData: image.thumbnailData,
            reference: nil,
            partialReference: nil,
            flags: []
        )
    }

    /// rich_formatting: the page with each `TGDEMOIMAGE<n>` paragraph replaced by an image block of photo n.
    func richTextWithImages(_ attribute: RichTextMessageAttribute, images: [OfflineDemoImage]) -> RichTextMessageAttribute {
        let page = attribute.instantPage
        var media = page.rawMedia
        var blocks: [InstantPageBlock] = []
        for block in page.blocks {
            if case let .paragraph(text) = block {
                let plain = text.plainText.trimmingCharacters(in: .whitespacesAndNewlines)
                if plain.hasPrefix("TGDEMOIMAGE"), let index = Int(plain.dropFirst("TGDEMOIMAGE".count)), index >= 0, index < images.count {
                    let image = self.mediaImage(images[index])
                    media[image.imageId] = image
                    blocks.append(.image(id: image.imageId, caption: InstantPageCaption(text: .empty, credit: .empty), url: nil, webpageId: nil, spoiler: false))
                    continue
                }
            }
            blocks.append(block)
        }
        let updated = InstantPage(blocks: blocks, rawMedia: media, isComplete: page.isComplete, rtl: page.rtl, url: page.url, views: page.views)
        return RichTextMessageAttribute(instantPage: updated, fullInstantPage: nil)
    }

    func wallpaper(_ image: OfflineDemoImage?) -> TelegramWallpaper? {
        guard let image else {
            return nil
        }
        return .image([self.representation(image)], WallpaperSettings())
    }

    func mediaFile(data: Data, mimeType: String, attributes: [TelegramMediaFileAttribute], thumbnail: OfflineDemoImage? = nil, id: MediaId? = nil) -> TelegramMediaFile {
        return TelegramMediaFile(
            fileId: id ?? MediaId(namespace: Namespaces.Media.LocalFile, id: Int64.random(in: 1 ... Int64.max)),
            partialReference: nil,
            resource: self.storeResource(data),
            previewRepresentations: thumbnail.map { [self.representation($0)] } ?? [],
            videoThumbnails: [],
            immediateThumbnailData: thumbnail?.thumbnailData,
            mimeType: mimeType,
            size: Int64(data.count),
            attributes: attributes,
            alternativeRepresentations: []
        )
    }

    /// Custom emoji live in the media table under cloud file ids, which is where `resolveInlineStickers` looks first.
    func seedCustomEmoji() {
        let fileIds = offlineDemoCustomEmojiFileIds(names: self.profile.customEmoji.keys)
        for (name, emoji) in self.profile.customEmoji.sorted(by: { $0.key < $1.key }) {
            guard let fileId = fileIds[name] else {
                continue
            }
            var attributes: [TelegramMediaFileAttribute] = [
                .CustomEmoji(isPremium: false, isSingleColor: false, alt: emoji.alt, packReference: nil),
                .ImageSize(size: PixelDimensions(width: 512, height: 512))
            ]
            if emoji.isAnimated {
                attributes.append(.FileName(fileName: "\(name).tgs"))
            }
            let file = self.mediaFile(data: emoji.data, mimeType: emoji.isAnimated ? "application/x-tgsticker" : "image/webp", attributes: attributes, id: MediaId(namespace: Namespaces.Media.CloudFile, id: fileId))
            self.transaction.storeMediaIfNotPresent(media: file)
            self.customEmojiIds[name] = fileId
        }
    }

    /// emoji_status: the default statuses (`CloudFeaturedStatusEmoji`, listed after the star and the recent statuses)
    /// and no recent statuses.
    func seedDefaultStatusEmoji() {
        guard !self.profile.defaultStatusEmoji.isEmpty else {
            return
        }
        var items: [OrderedItemListEntry] = []
        for name in self.profile.defaultStatusEmoji {
            guard let fileId = self.customEmojiIds[name], let file = self.transaction.getMedia(MediaId(namespace: Namespaces.Media.CloudFile, id: fileId)) as? TelegramMediaFile, let entry = CodableEntry(RecentMediaItem(file)) else {
                continue
            }
            items.append(OrderedItemListEntry(id: RecentMediaItemId(file.fileId).rawValue, contents: entry))
        }
        self.transaction.replaceOrderedItemListItems(collectionId: Namespaces.OrderedItemList.CloudFeaturedStatusEmoji, items: items)
        self.transaction.replaceOrderedItemListItems(collectionId: Namespaces.OrderedItemList.CloudRecentStatusEmoji, items: [])
    }

    /// The 🎲 animations: `ManagedDiceAnimationNode` only reads the cached sticker pack of the dice.
    func seedDicePack() {
        guard self.profile.dicePack.count == 7 else {
            return
        }
        let emoji = "🎲"
        let collectionId = ItemCollectionId(namespace: Namespaces.ItemCollection.CloudDice, id: Int64(murMurHashString32(emoji)))
        var items: [StickerPackItem] = []
        for (index, data) in self.profile.dicePack.enumerated() {
            let fileId = Int64.random(in: 1 ... Int64.max)
            let file = self.mediaFile(data: data, mimeType: "application/x-tgsticker", attributes: [
                .Sticker(displayText: emoji, packReference: nil, maskData: nil),
                .FileName(fileName: "dice-\(index).tgs")
            ], id: MediaId(namespace: Namespaces.Media.CloudFile, id: fileId))
            items.append(StickerPackItem(index: ItemCollectionItemIndex(index: Int32(index), id: fileId), file: file, indexKeys: []))
        }
        let info = StickerPackCollectionInfo(id: collectionId, flags: [], accessHash: 0, title: "Dice", shortName: "dice", thumbnail: nil, thumbnailFileId: nil, immediateThumbnailData: nil, hash: 0, count: Int32(items.count))
        cacheStickerPack(transaction: self.transaction, info: info, items: items, reference: .dice(emoji))
    }

    /// The greeting sticker of an empty private chat (`ChatEmptyNode` → `randomGreetingSticker`) comes from the
    /// `CloudGreetingStickers` ordered list, which only `messages.getStickers` fills: one seeded TGS makes the greeting
    /// card deterministic offline. The file needs the sticker mime type AND a `.tgs` file name (`isAnimatedSticker`),
    /// or it is drawn as a static image.
    func seedGreetingSticker() {
        guard let data = self.profile.greetingSticker else {
            return
        }
        let file = self.mediaFile(data: data, mimeType: "application/x-tgsticker", attributes: [
            .Sticker(displayText: "👋", packReference: nil, maskData: nil),
            .FileName(fileName: "greeting.tgs"),
            .ImageSize(size: PixelDimensions(width: 512, height: 512))
        ], id: MediaId(namespace: Namespaces.Media.CloudFile, id: 5_100_000_001))
        self.transaction.storeMediaIfNotPresent(media: file)
        if let entry = CodableEntry(RecentMediaItem(file)) {
            self.transaction.replaceOrderedItemListItems(collectionId: Namespaces.OrderedItemList.CloudGreetingStickers, items: [OrderedItemListEntry(id: RecentMediaItemId(file.fileId).rawValue, contents: entry)])
        }
    }

    /// The profile header palette for `PeerNameColor.blue` (the server normally supplies it).
    func seedProfileColors() {
        // The seven named profile colours (the server's palette is not reachable offline); a header's gradient is
        // `background`, its accents `palette`. `profileColor` in the profile JSON is the key (0 red … 6 pink).
        func option(_ key: PeerNameColor, _ accent: UInt32, _ top: UInt32, _ bottom: UInt32) -> EngineAvailableColorOptions.Option {
            let colors = EngineAvailableColorOptions.ColorOption(
                palette: EngineAvailableColorOptions.MultiColorPack(colors: [accent]),
                background: EngineAvailableColorOptions.MultiColorPack(colors: [top, bottom]),
                stories: nil
            )
            return EngineAvailableColorOptions.Option(key: key.rawValue, value: EngineAvailableColorOptions.ColorOptionPack(light: colors, dark: colors, isHidden: false, requiredChannelMinBoostLevel: nil, requiredGroupMinBoostLevel: nil))
        }
        let options = EngineAvailableColorOptions(hash: 1, options: [
            option(.red, 0xd84f4f, 0xe8706f, 0xd84f4f),
            option(.orange, 0xe0852e, 0xf0a35a, 0xe0852e),
            option(.violet, 0x7d5ce0, 0xa37bf5, 0x7d5ce0),
            option(.green, 0x3aa85c, 0x5cc47d, 0x3aa85c),
            option(.cyan, 0x2ea6c4, 0x56c3dc, 0x2ea6c4),
            option(.blue, 0x5c6ec9, 0x6c9edd, 0x5c6ec9),
            option(.pink, 0xd95a9a, 0xe97fb6, 0xd95a9a),
        ])
        if self.profile.fullPeerColors {
            self.seedFullPeerColors()
            return
        }
        _internal_setCachedAvailableColorOptions(transaction: self.transaction, scope: .profile, value: options)
    }

    /// peer_colors: the full palettes, as the server sends them (colours authored after the published palette: no
    /// export was available). Name colours: 0–6 single, 7–13 two-tone, 14–20 three-tone; profile colours: 0–7 single
    /// (a two-colour gradient each), 8–15 two-tone.
    func seedFullPeerColors() {
        func pack(_ colors: [UInt32]) -> EngineAvailableColorOptions.MultiColorPack {
            return EngineAvailableColorOptions.MultiColorPack(colors: colors)
        }
        let replies: [[UInt32]] = [
            [0xcc5049], [0xd67722], [0x955cdb], [0x40a920], [0x309eba], [0x368ad1], [0xc7508b],
            [0xe15052, 0xf9ae63], [0xe0802b, 0xfac534], [0xa05ff3, 0xf48fff], [0x27a910, 0xa7dc57], [0x27acce, 0x82e8d6], [0x3391d4, 0x7dd3f0], [0xdd4371, 0xffbe9f],
            [0x247bed, 0xf04856, 0xffffff], [0xd67722, 0x1ea011, 0xffffff], [0x179e42, 0xe84a3f, 0xffffff], [0x2894af, 0x6fc456, 0xffffff], [0x0c9ab3, 0xffad95, 0xffe6b5], [0x7757d6, 0xf79610, 0xffde8e], [0x1585cf, 0xf2ab1d, 0xffffff]
        ]
        var replyOptions: [EngineAvailableColorOptions.Option] = []
        for (index, colors) in replies.enumerated() {
            let option = EngineAvailableColorOptions.ColorOption(palette: pack(colors), background: pack(colors), stories: nil)
            replyOptions.append(EngineAvailableColorOptions.Option(key: Int32(index), value: EngineAvailableColorOptions.ColorOptionPack(light: option, dark: option, isHidden: false, requiredChannelMinBoostLevel: nil, requiredGroupMinBoostLevel: nil)))
        }
        _internal_setCachedAvailableColorOptions(transaction: self.transaction, scope: .replies, value: EngineAvailableColorOptions(hash: 1, options: replyOptions))
        // (accent, gradient top, gradient bottom)
        let profile: [(UInt32, [UInt32])] = [
            (0xba5650, [0xe8706f, 0xba5650]), (0xc27c3e, [0xf0a35a, 0xc27c3e]), (0x956ac8, [0xa37bf5, 0x7d5ce0]), (0x49a355, [0x5cc47d, 0x3aa85c]),
            (0x3e97ad, [0x56c3dc, 0x2ea6c4]), (0x5a8fbb, [0x6c9edd, 0x5c6ec9]), (0xb85378, [0xe97fb6, 0xd95a9a]), (0x7f8b95, [0x9aa5ae, 0x7f8b95]),
            (0xc9565d, [0xd97c57, 0xc9565d]), (0xcf7244, [0xe0a85a, 0xcf7244]), (0x9662d4, [0xc27ad8, 0x8a5fd0]), (0x3d9755, [0x89a650, 0x3d9755]),
            (0x3d95ba, [0x50ad98, 0x3d95ba]), (0x538bc2, [0x4da8bd, 0x538bc2]), (0xb04f74, [0xd1666d, 0xb04f74]), (0x637482, [0x7b8a97, 0x637482])
        ]
        var profileOptions: [EngineAvailableColorOptions.Option] = []
        for (index, item) in profile.enumerated() {
            let option = EngineAvailableColorOptions.ColorOption(palette: pack([item.0]), background: pack(item.1), stories: nil)
            profileOptions.append(EngineAvailableColorOptions.Option(key: Int32(index), value: EngineAvailableColorOptions.ColorOptionPack(light: option, dark: option, isHidden: false, requiredChannelMinBoostLevel: nil, requiredGroupMinBoostLevel: nil)))
        }
        _internal_setCachedAvailableColorOptions(transaction: self.transaction, scope: .profile, value: EngineAvailableColorOptions(hash: 1, options: profileOptions))
    }

    // MARK: Peers

    func seedUsers() {
        for (index, contact) in self.profile.contacts.enumerated() {
            var flags: UserInfoFlags = []
            if contact.isVerified {
                flags.insert(.isVerified)
            }
            if contact.isPremium {
                flags.insert(.isPremium)
            }
            if contact.requiresPremium {
                flags.insert(.requirePremium)
            }
            if contact.chargesStars > 0 {
                flags.insert(.requireStars)
            }
            let user = offlineDemoUser(
                id: 2_000_000_000 + Int64(index) * 7_919,
                firstName: contact.firstName,
                lastName: contact.lastName,
                phone: contact.phone,
                username: contact.username,
                avatar: contact.avatar,
                isContact: contact.isContact,
                mediaBox: self.postbox.mediaBox,
                flags: flags,
                emojiStatusFileId: contact.emojiStatus.flatMap { self.customEmojiIds[$0] },
                profileColor: contact.profileColor,
                profileBackgroundEmojiId: contact.profileBackgroundEmoji.flatMap { self.customEmojiIds[$0] },
                botInfo: contact.isBot ? BotUserInfo(flags: contact.isBusinessBot ? [.isBusiness] : [], inlinePlaceholder: nil) : nil,
                nameColor: contact.nameColor,
                backgroundEmojiId: contact.backgroundEmoji.flatMap { self.customEmojiIds[$0] }
            )
            self.peers.append(user)
            if contact.isBot, let username = contact.username, let entry = CodableEntry(CachedResolvedByNamePeer(peerId: user.id, timestamp: Int32(Date().timeIntervalSince1970))) {
                // business_bots: t.me/<username> resolves without contacts.resolveUsername (never answered offline)
                self.transaction.putItemCacheEntry(id: ItemCacheEntryId(collectionId: Namespaces.CachedItemCollection.resolvedByNamePeers, key: CachedResolvedByNamePeer.key(name: username)), entry: entry)
            }
            self.cloudPeerIds.append(user.id)
            self.usersByName[contact.firstName] = user
            self.usersByName[contact.fullName] = user
            self.peersByName[contact.firstName] = user.id
            self.peersByName[contact.fullName] = user.id
            if contact.isContact {
                self.contactIds.insert(user.id)
            }
            if contact.isOnline {
                self.presences[user.id] = TelegramUserPresence(status: .present(until: self.now + 3_600), lastActivity: self.now)
            } else {
                switch contact.lastSeen {
                case .online:
                    self.presences[user.id] = TelegramUserPresence(status: .present(until: self.now + 3_600), lastActivity: self.now)
                case .justNow:
                    self.presences[user.id] = TelegramUserPresence(status: .present(until: self.now - 1), lastActivity: self.now - 1)
                case .recently:
                    self.presences[user.id] = TelegramUserPresence(status: .recently(isHidden: false), lastActivity: 0)
                case .recentlyHidden:
                    self.presences[user.id] = TelegramUserPresence(status: .recently(isHidden: true), lastActivity: 0)
                case let .hoursAgo(hours):
                    // The take follows the launch by a minute or two, which stays inside the hour.
                    let statusTimestamp = self.now - hours * 3_600 - 30
                    self.presences[user.id] = TelegramUserPresence(status: .present(until: statusTimestamp), lastActivity: statusTimestamp)
                }
            }
            var cached = CachedUserData().withUpdatedBusinessIntro(nil)
            if let bio = contact.bio {
                cached = cached.withUpdatedAbout(bio)
            }
            if let birthday = contact.birthday {
                cached = cached.withUpdatedBirthday(birthday)
            }
            // `users.getFullUser` never answers offline: the business rows exist only through the cached data.
            if let businessHours = contact.businessHours {
                cached = cached.withUpdatedBusinessHours(businessHours)
            }
            if let businessLocation = contact.businessLocation {
                cached = cached.withUpdatedBusinessLocation(businessLocation)
            }
            if let wallpaper = self.wallpaper(contact.wallpaper) {
                cached = cached.withUpdatedWallpaper(wallpaper)
            }
            if let wallpaper = contact.chatWallpaper {
                cached = cached.withUpdatedWallpaper(wallpaper)
            }
            if let chatTheme = contact.chatTheme {
                cached = cached.withUpdatedChatTheme(.emoticon(chatTheme))
            }
            if let intro = contact.businessIntro {
                let sticker = intro.sticker.map { data in
                    self.mediaFile(data: data, mimeType: "application/x-tgsticker", attributes: [
                        .Sticker(displayText: intro.emoji, packReference: nil, maskData: nil),
                        .FileName(fileName: "sticker.tgs")
                    ])
                }
                cached = cached.withUpdatedBusinessIntro(TelegramBusinessIntro(title: intro.title, text: intro.text, stickerFile: sticker))
            }
            if case let .audio(data, title, performer, duration, fileName)? = contact.profileMusic {
                // The header's strip reads `CachedUserData.savedMusic`; the saved-music list context
                // never answers offline, so this file alone is what the header shows.
                cached = cached.withUpdatedSavedMusic(self.mediaFile(data: data, mimeType: "audio/mpeg", attributes: [
                    .Audio(isVoice: false, duration: Int(duration), title: title, performer: performer, waveform: nil),
                    .FileName(fileName: fileName)
                ]))
            }
            if !contact.profileGifts.isEmpty {
                // The Gifts tab and the header's gift cover are gated on the cached count; the gifts themselves are
                // seeded after `commit()` (`seedOfflineDemoProfileGifts`), once the peer exists.
                cached = cached.withUpdatedStarGiftsCount(Int32(contact.profileGifts.count))
            }
            if contact.requiresPremium {
                cached = cached.withUpdatedFlags(cached.flags.union(.premiumRequired))
            }
            if contact.chargesStars > 0 {
                cached = cached.withUpdatedSendPaidMessageStars(StarsAmount(value: contact.chargesStars, nanos: 0))
            }
            self.cachedUserData[user.id] = cached
            if contact.isMuted {
                self.notificationSettings[user.id] = TelegramPeerNotificationSettings.defaultSettings.withUpdatedMuteState(.muted(until: Int32.max))
            }
            if !contact.stories.isEmpty {
                self.storyPeers.append((user.id, contact.stories, false, contact.fullName))
                if contact.storiesSeen {
                    self.storiesSeenPeers.insert(user.id)
                }
            }

            self.seedHistory(peerId: user.id, messages: contact.messages, unreadCount: contact.unreadCount, incomingNamespace: Namespaces.Message.Cloud, outgoingNamespace: Namespaces.Message.Cloud, defaultAuthor: user.id)
            if !contact.messages.isEmpty {
                self.chatListPeerIds.append(user.id)
            }
            if contact.isArchived {
                self.archivedPeerIds.insert(user.id)
            }
            if contact.isPinned {
                self.pinnedPeerIds.append(user.id)
            }
        }
        for contact in self.profile.contacts {
            // business_bots: the "bot manages this chat" panel (users.getFullUser's settings.business_bot_id)
            guard let botName = contact.managedByBot, let bot = self.usersByName[botName], let user = self.usersByName[contact.fullName], let cached = self.cachedUserData[user.id] else {
                continue
            }
            self.cachedUserData[user.id] = cached.withUpdatedPeerStatusSettings(offlineDemoManagedStatus(botId: bot.id, isPaused: contact.botPaused))
            TelegramOfflineDemo.managedByBot[user.id] = (bot.id, contact.botPaused)
        }
        self.cachedUserData[self.selfUser.id] = CachedUserData().withUpdatedBusinessIntro(nil)
        if let wallpaper = self.wallpaper(self.profile.savedMessages?.wallpaper), let cached = self.cachedUserData[self.selfUser.id] {
            self.cachedUserData[self.selfUser.id] = cached.withUpdatedWallpaper(wallpaper)
        }
        self.cloudPeerIds.append(self.selfUser.id)
        self.peersByName["Saved Messages"] = self.selfUser.id
        if let saved = self.profile.savedMessages {
            self.seedHistory(peerId: self.selfUser.id, messages: saved.messages, unreadCount: 0, incomingNamespace: Namespaces.Message.Cloud, outgoingNamespace: Namespaces.Message.Cloud, defaultAuthor: self.selfUser.id)
            self.chatListPeerIds.append(self.selfUser.id)
            if saved.isPinned {
                self.pinnedPeerIds.insert(self.selfUser.id, at: 0)
            }
        }
    }

    func seedSecretChats() {
        for (index, chat) in self.profile.secretChats.enumerated() {
            guard let user = self.usersByName[chat.contact] else {
                Logger.shared.log("OfflineDemo", "secret chat with unknown contact \(chat.contact)")
                continue
            }
            let peerId = PeerId(namespace: Namespaces.Peer.SecretChat, id: PeerId.Id._internalFromInt64Value(100 + Int64(index)))
            let peer = TelegramSecretChat(id: peerId, creationDate: self.now - 86_400, regularPeerId: user.id, accessHash: Int64.random(in: 1 ... Int64.max), role: .creator, embeddedState: .active, messageAutoremoveTimeout: chat.timer)
            self.peers.append(peer)
            self.transaction.setPeerChatState(peerId, state: SecretChatState(role: .creator, embeddedState: .basicLayer, keychain: SecretChatKeychain(keys: []), keyFingerprint: nil, messageAutoremoveTimeout: chat.timer))
            self.cachedSecretChatData[peerId] = CachedSecretChatData(peerStatusSettings: nil)
            self.peersByName["secret:\(chat.contact)"] = peerId
            self.seedHistory(peerId: peerId, messages: chat.messages, unreadCount: chat.unreadCount, incomingNamespace: Namespaces.Message.SecretIncoming, outgoingNamespace: Namespaces.Message.Local, defaultAuthor: user.id)
            self.chatListPeerIds.append(peerId)
        }
    }

    func channelPhoto(_ avatar: Data?) -> [TelegramMediaImageRepresentation] {
        guard let avatar else {
            return []
        }
        return [TelegramMediaImageRepresentation(dimensions: PixelDimensions(width: 640, height: 640), resource: self.storeResource(avatar), progressiveSizes: [], immediateThumbnailData: nil)]
    }

    func seedGroups() {
        for (index, group) in self.profile.groups.enumerated() {
            let peerId = PeerId(namespace: Namespaces.Peer.CloudChannel, id: PeerId.Id._internalFromInt64Value(1_500_000_000 + Int64(index)))
            let channel = TelegramChannel(
                id: peerId, accessHash: .personal(Int64.random(in: 1 ... Int64.max)), title: group.title, username: nil,
                photo: self.channelPhoto(group.avatar), creationDate: self.now - 1_000_000, version: 0,
                participationStatus: .member, info: .group(TelegramChannelGroupInfo(flags: [])), flags: group.isCreator ? [.isCreator] : [],
                restrictionInfo: nil, adminRights: group.isCreator ? TelegramChatAdminRights(rights: TelegramChatAdminRightsFlags.all.subtracting(.canBeAnonymous)) : nil, bannedRights: nil, defaultBannedRights: nil, usernames: [],
                storiesHidden: nil, nameColor: nil, backgroundEmojiId: nil, profileColor: nil, profileBackgroundEmojiId: nil,
                emojiStatus: nil, approximateBoostLevel: nil, subscriptionUntilDate: nil, verificationIconFileId: nil,
                sendPaidMessageStars: nil, linkedMonoforumId: nil
            )
            self.peers.append(channel)
            self.cloudPeerIds.append(peerId)
            self.peersByName[group.title] = peerId
            var cached = CachedChannelData().withUpdatedParticipantsSummary(CachedChannelParticipantsSummary(memberCount: group.memberCount, adminCount: nil, bannedCount: nil, kickedCount: nil))
            if let wallpaper = group.chatWallpaper ?? self.wallpaper(group.wallpaper) {
                cached = cached.withUpdatedWallpaper(wallpaper)
            }
            self.cachedChannelData[peerId] = cached
            TelegramOfflineDemo.onlineMemberCounts[peerId] = group.onlineCount
            TelegramOfflineDemo.groupMemberCounts[peerId] = group.memberCount
            // emoji_status: the profile's member list (channels.getParticipants never answers offline): the named
            // members in order, the account last
            TelegramOfflineDemo.groupMembers[peerId] = group.members.compactMap { self.peersByName[$0] } + [self.selfUser.id]
            if group.isMuted {
                self.notificationSettings[peerId] = TelegramPeerNotificationSettings.defaultSettings.withUpdatedMuteState(.muted(until: Int32.max))
            }
            self.seedHistory(peerId: peerId, messages: group.messages, unreadCount: group.unreadCount, incomingNamespace: Namespaces.Message.Cloud, outgoingNamespace: Namespaces.Message.Cloud, defaultAuthor: peerId)
            self.chatListPeerIds.append(peerId)
            if group.isPinned {
                self.pinnedPeerIds.append(peerId)
            }
        }
    }

    func seedChannels() {
        for (index, channel) in self.profile.channels.enumerated() {
            let peerId = PeerId(namespace: Namespaces.Peer.CloudChannel, id: PeerId.Id._internalFromInt64Value(1_600_000_000 + Int64(index)))
            let peer = TelegramChannel(
                id: peerId, accessHash: .personal(Int64.random(in: 1 ... Int64.max)), title: channel.title, username: channel.username,
                photo: self.channelPhoto(channel.avatar), creationDate: self.now - 1_000_000, version: 0,
                participationStatus: .member, info: .broadcast(TelegramChannelBroadcastInfo(flags: [])), flags: TelegramChannelFlags(rawValue: (channel.isVerified ? TelegramChannelFlags.isVerified.rawValue : 0) | (channel.isAdmin ? TelegramChannelFlags.isCreator.rawValue : 0)),
                restrictionInfo: nil, adminRights: channel.isAdmin ? TelegramChatAdminRights(rights: .all) : nil, bannedRights: nil, defaultBannedRights: nil,
                usernames: channel.username.map { [TelegramPeerUsername(flags: [.isActive], username: $0)] } ?? [],
                storiesHidden: nil, nameColor: nil, backgroundEmojiId: nil, profileColor: nil, profileBackgroundEmojiId: nil,
                emojiStatus: nil, approximateBoostLevel: nil, subscriptionUntilDate: nil, verificationIconFileId: nil,
                sendPaidMessageStars: nil, linkedMonoforumId: nil
            )
            self.peers.append(peer)
            self.cloudPeerIds.append(peerId)
            self.peersByName[channel.title] = peerId
            var cached = CachedChannelData().withUpdatedParticipantsSummary(CachedChannelParticipantsSummary(memberCount: channel.subscriberCount, adminCount: nil, bannedCount: nil, kickedCount: nil))
            if let wallpaper = self.wallpaper(channel.wallpaper) {
                cached = cached.withUpdatedWallpaper(wallpaper)
            }
            self.cachedChannelData[peerId] = cached
            if channel.isMuted {
                self.notificationSettings[peerId] = TelegramPeerNotificationSettings.defaultSettings.withUpdatedMuteState(.muted(until: Int32.max))
            }
            if !channel.stories.isEmpty || channel.isLive {
                self.storyPeers.append((peerId, channel.stories, channel.isLive, channel.title))
            }
            // A channel's posts are the channel's own (incoming) unless a message says otherwise.
            let posts = channel.messages.map { message -> OfflineDemoContact.Message in
                var post = message
                if post.author == nil {
                    post.incoming = true
                }
                return post
            }
            if let ad = channel.sponsored {
                offlineDemoSeedAdMessage(transaction: self.transaction, peerId: peerId, title: ad.title, text: ad.text, buttonText: ad.buttonText, url: ad.url, canReport: ad.canReport)
                TelegramOfflineDemo.adAfterMessage = ad.afterMessage.map { (peerId, $0) }
            }
            self.seedHistory(peerId: peerId, messages: posts, unreadCount: channel.unreadCount, incomingNamespace: Namespaces.Message.Cloud, outgoingNamespace: Namespaces.Message.Cloud, defaultAuthor: peerId)
            self.chatListPeerIds.append(peerId)
            if channel.isPinned {
                self.pinnedPeerIds.append(peerId)
            }
        }
    }

    // MARK: Messages

    private struct BuiltMedia {
        var media: [Media] = []
        var attributes: [MessageAttribute] = []
        var groupingKey: Int64?
        /// Extra messages (the other photos of an album), each with its own media.
        var siblings: [[Media]] = []
    }

    private func build(_ media: OfflineDemoMedia, peerId: PeerId, timestamp: Int32, authorId: PeerId) -> BuiltMedia {
        var result = BuiltMedia()
        switch media {
        case let .scripted(inner, size, curve):
            result = self.build(inner, peerId: peerId, timestamp: timestamp, authorId: authorId)
            if let file = result.media.first as? TelegramMediaFile {
                result.media[0] = file.withUpdatedSize(size)
                if !curve.isEmpty {
                    // an empty curve = only the declared size (more_upload's recently sent files)
                    TelegramOfflineDemo.registerScriptedDownload(resourceId: file.resource.id, curve: curve, declaredSize: size)
                }
            }
        case let .photo(image, ttl):
            result.media = [self.mediaImage(image)]
            if let ttl {
                result.attributes.append(AutoremoveTimeoutMessageAttribute(timeout: ttl, countdownBeginTime: nil))
            }
        case let .album(images):
            result.groupingKey = Int64.random(in: 1 ... Int64.max)
            for (index, image) in images.enumerated() {
                if index == 0 {
                    result.media = [self.mediaImage(image)]
                } else {
                    result.siblings.append([self.mediaImage(image)])
                }
            }
        case let .video(data, thumbnail, duration, width, height, isRound):
            result.media = [self.mediaFile(data: data, mimeType: "video/mp4", attributes: [
                .Video(duration: duration, size: PixelDimensions(width: width, height: height), flags: isRound ? [.instantRoundVideo] : [.supportsStreaming], preloadSize: nil, coverTime: nil, videoCodec: nil),
                .FileName(fileName: isRound ? "round.mp4" : "video.mp4")
            ], thumbnail: thumbnail)]
        case let .voice(data, duration, transcription):
            result.media = [self.mediaFile(data: data, mimeType: "audio/ogg", attributes: [
                .Audio(isVoice: true, duration: Int(duration), title: nil, performer: nil, waveform: offlineDemoWaveform(seed: UInt64(bitPattern: Int64(timestamp))))
            ])]
            if let transcription, !transcription.isEmpty {
                // the server's finished transcription (offline `transcribeAudio` never answers)
                result.attributes.append(AudioTranscriptionMessageAttribute(id: 1, text: transcription, isPending: false, didRate: true, error: nil))
            }
        case let .audio(data, title, performer, duration, fileName):
            result.media = [self.mediaFile(data: data, mimeType: "audio/mpeg", attributes: [
                .Audio(isVoice: false, duration: Int(duration), title: title, performer: performer, waveform: nil),
                .FileName(fileName: fileName)
            ])]
        case let .file(data, fileName, mimeType, thumbnail):
            var attributes: [TelegramMediaFileAttribute] = [.FileName(fileName: fileName)]
            if let thumbnail {
                attributes.append(.ImageSize(size: PixelDimensions(width: thumbnail.width, height: thumbnail.height)))
            }
            result.media = [self.mediaFile(data: data, mimeType: mimeType, attributes: attributes, thumbnail: thumbnail)]
        case let .sticker(data, emoji, isAnimated):
            var attributes: [TelegramMediaFileAttribute] = [.Sticker(displayText: emoji, packReference: nil, maskData: nil)]
            if isAnimated {
                attributes.append(.FileName(fileName: "sticker.tgs"))
            } else {
                attributes.append(.ImageSize(size: PixelDimensions(width: 512, height: 512)))
            }
            result.media = [self.mediaFile(data: data, mimeType: isAnimated ? "application/x-tgsticker" : "image/webp", attributes: attributes)]
        case let .poll(question, options, votes, chosen, isAnonymous):
            var pollOptions: [TelegramMediaPollOption] = []
            var voters: [TelegramMediaPollOptionVoters] = []
            var total: Int32 = 0
            for (index, option) in options.enumerated() {
                let identifier = Data([UInt8(index + 1)])
                pollOptions.append(TelegramMediaPollOption(text: option, entities: [], opaqueIdentifier: identifier, date: nil, addedBy: nil))
                let count = index < votes.count ? votes[index] : 0
                total += count
                voters.append(TelegramMediaPollOptionVoters(selected: chosen == index, opaqueIdentifier: identifier, count: count, isCorrect: false))
            }
            result.media = [TelegramMediaPoll(
                pollId: MediaId(namespace: Namespaces.Media.CloudPoll, id: Int64.random(in: 1 ... Int64.max)),
                publicity: isAnonymous ? .anonymous : .public,
                kind: .poll(multipleAnswers: false),
                text: question,
                textEntities: [],
                options: pollOptions,
                correctAnswers: nil,
                results: TelegramMediaPollResults(voters: voters, totalVoters: total, recentVoters: [], solution: nil, hasUnseenVotes: false, canViewStats: false),
                isClosed: false,
                deadlineTimeout: nil,
                deadlineDate: nil,
                pollHash: 0
            )]
        case let .dice(emoji, value):
            result.media = [TelegramMediaDice(emoji: emoji, value: value)]
        case let .liveLocation(latitude, longitude, remaining):
            let timeout = max(1, (self.now - timestamp) + remaining)
            result.media = [TelegramMediaMap(latitude: latitude, longitude: longitude, heading: nil, accuracyRadius: nil, venue: nil, liveBroadcastingTimeout: timeout)]
            result.attributes.append(EditedMessageAttribute(date: self.now, isHidden: true))
        case let .call(_, duration, isVideo):
            result.media = [TelegramMediaAction(action: .phoneCall(callId: Int64.random(in: 1 ... Int64.max), discardReason: duration == nil ? .missed : .hangup, duration: duration, isVideo: isVideo))]
        case let .webpage(url, displayUrl, siteName, title, text, image, instantView):
            let coverImage = image.map { self.mediaImage($0) }
            var instantPage: InstantPage?
            if let instantView {
                var blocks: [InstantPageBlock] = []
                var pageMedia: [MediaId: Media] = [:]
                if let coverImage, let coverId = coverImage.id {
                    pageMedia[coverId] = coverImage
                    blocks.append(.cover(.image(id: coverId, caption: InstantPageCaption(text: .empty, credit: .empty), url: nil, webpageId: nil, spoiler: false)))
                }
                blocks.append(.title(.plain(title ?? "")))
                blocks.append(.authorDate(author: .plain(instantView.author), date: timestamp))
                for paragraph in instantView.paragraphs {
                    blocks.append(.paragraph(.plain(paragraph)))
                }
                instantPage = InstantPage(blocks: blocks, media: pageMedia.mapValues(EngineMedia.init), isComplete: true, rtl: false, url: url, views: nil)
            }
            result.media = [TelegramMediaWebpage(
                webpageId: MediaId(namespace: Namespaces.Media.LocalWebpage, id: Int64.random(in: 1 ... Int64.max)),
                content: .Loaded(TelegramMediaWebpageLoadedContent(
                    url: url, displayUrl: displayUrl, hash: 0, type: "article", websiteName: siteName, title: title, text: text,
                    embedUrl: nil, embedType: nil, embedSize: nil, duration: nil, author: nil, isMediaLargeByDefault: true,
                    imageIsVideoCover: false, image: coverImage, file: nil, story: nil, attributes: [], instantPage: instantPage
                ))
            )]
        case let .service(action):
            switch action {
            case .joined:
                result.media = [TelegramMediaAction(action: .addedMembers(peerIds: [authorId]))]
            case .screenshot:
                result.media = [TelegramMediaAction(action: .historyScreenshot)]
            case let .timer(period):
                result.media = [TelegramMediaAction(action: .messageAutoremoveTimeoutUpdated(period: period, autoSettingSource: nil))]
            case let .customText(text):
                result.media = [TelegramMediaAction(action: .customText(text: text, entities: [], additionalAttributes: nil))]
            }
        }
        return result
    }

    /// Writes one chat's messages (oldest first by `age`), assigns ids in that order, and records its read state.
    func seedHistory(peerId: PeerId, messages: [OfflineDemoContact.Message], unreadCount: Int32, incomingNamespace: MessageId.Namespace, outgoingNamespace: MessageId.Namespace, defaultAuthor: PeerId) {
        let ordered = messages.enumerated().sorted(by: { $0.element.age > $1.element.age })
        var idForIndex: [Int: MessageId] = [:]
        var incomingIds: [Int32] = []
        var lastId: Int32 = 0
        // Messages of one chat are ordered by (timestamp, namespace, id): two messages of the same
        // second would sort by namespace (outgoing before incoming in a secret chat), so every message
        // gets a timestamp strictly after the previous one.
        var previousTimestamp: Int32 = 0
        for (originalIndex, message) in ordered {
            var timestamp = self.now - message.age
            if timestamp <= previousTimestamp {
                timestamp = previousTimestamp + 1
            }
            previousTimestamp = timestamp
            let isIncoming: Bool
            let authorId: PeerId
            if message.forwardedFrom != nil {
                // saved_tags: a saved forward is the account's own message carrying the original sender (forwardInfo)
                authorId = self.selfUser.id
                isIncoming = false
            } else if let author = message.author, let user = self.usersByName[author] {
                authorId = user.id
                isIncoming = true
            } else if message.incoming {
                authorId = defaultAuthor
                isIncoming = true
            } else {
                authorId = self.selfUser.id
                isIncoming = false
            }
            let namespace = isIncoming ? incomingNamespace : outgoingNamespace
            let id = MessageId(peerId: peerId, namespace: namespace, id: self.nextMessageId)
            self.nextMessageId += 1
            idForIndex[originalIndex] = id
            lastId = id.id
            if let readAge = message.readAge {
                TelegramOfflineDemo.outboxReadDates[id] = self.now - readAge
            }
            if isIncoming {
                incomingIds.append(id.id)
            }

            var attributes: [MessageAttribute] = []
            var media: [Media] = []
            var groupingKey: Int64?
            var siblings: [[Media]] = []
            if let demoMedia = message.media {
                let built = self.build(demoMedia, peerId: peerId, timestamp: timestamp, authorId: authorId)
                media = built.media
                attributes.append(contentsOf: built.attributes)
                groupingKey = built.groupingKey
                siblings = built.siblings
            }
            if let replyTo = message.replyTo, let replyId = idForIndex[replyTo] {
                attributes.append(ReplyMessageAttribute(messageId: replyId, threadMessageId: nil, quote: nil, isQuote: false, innerSubject: nil))
            }
            if !message.reactions.isEmpty {
                var reactions: [MessageReaction] = []
                var recentPeers: [ReactionsMessageAttribute.RecentPeer] = []
                var chosenOrder = 0
                for reaction in message.reactions {
                    let value: MessageReaction.Reaction = reaction.customEmoji.flatMap { self.customEmojiIds[$0] }.map { .custom($0) } ?? .builtin(reaction.emoji)
                    reactions.append(MessageReaction(value: value, count: reaction.count, chosenOrder: reaction.chosen ? chosenOrder : nil))
                    if reaction.chosen {
                        chosenOrder += 1
                        recentPeers.append(ReactionsMessageAttribute.RecentPeer(value: value, isLarge: false, isUnseen: false, isMy: true, peerId: self.selfUser.id, timestamp: timestamp))
                    }
                    for name in reaction.reactors {
                        if let reactorId = self.peersByName[name] {
                            recentPeers.append(ReactionsMessageAttribute.RecentPeer(value: value, isLarge: false, isUnseen: false, isMy: false, peerId: reactorId, timestamp: timestamp))
                        }
                    }
                }
                if let count = message.reactionListCount {
                    TelegramOfflineDemo.reactionListStats[id] = (count, message.reactionListPeers.compactMap { self.peersByName[$0] })
                }
                attributes.append(ReactionsMessageAttribute(canViewList: !recentPeers.isEmpty || message.reactionListCount != nil, isTags: false, reactions: reactions, recentPeers: recentPeers, topPeers: []))
            }
            // saved_tags: the tags (custom emoji), a saved forward's source, a quote from another chat
            if !message.tags.isEmpty {
                let reactions: [MessageReaction] = message.tags.enumerated().compactMap { index, name in
                    return self.customEmojiIds[name].map { MessageReaction(value: .custom($0), count: 1, chosenOrder: index) }
                }
                if !reactions.isEmpty {
                    attributes.append(ReactionsMessageAttribute(canViewList: false, isTags: true, reactions: reactions, recentPeers: [], topPeers: []))
                    for name in message.tags {
                        self.savedTagCounts[name, default: 0] += 1
                    }
                }
            }
            var forwardInfo: StoreMessageForwardInfo?
            if let name = message.forwardedFrom, let user = self.usersByName[name] {
                forwardInfo = StoreMessageForwardInfo(authorId: user.id, sourceId: nil, sourceMessageId: nil, date: timestamp, authorSignature: nil, psaType: nil, flags: [])
                attributes.append(SourceReferenceMessageAttribute(messageId: MessageId(peerId: user.id, namespace: Namespaces.Message.Cloud, id: 1)))
            }
            if let name = message.replyQuoteAuthor, let user = self.usersByName[name], let text = message.replyQuoteText {
                attributes.append(QuotedReplyMessageAttribute(peerId: user.id, authorName: nil, quote: EngineMessageReplyQuote(text: text, offset: nil, entities: [], media: nil), isQuote: true))
            }
            if let views = message.views {
                attributes.append(ViewCountMessageAttribute(count: Int(views)))
            }
            // business_bots: [🪸](tg://emoji?name=coral) in a plain text = the profile's custom emoji (translations: the
            // whole markdown-lite)
            let (messageText, emojiEntities) = TelegramOfflineDemo.markdownText ? offlineDemoMarkdownLiteText(message.text, ids: self.customEmojiIds) : offlineDemoCustomEmojiText(message.text, ids: self.customEmojiIds)
            if !message.translations.isEmpty {
                TelegramOfflineDemo.translations[id] = message.translations
            }
            let entities = offlineDemoUrlEntities(in: messageText) + emojiEntities
            if !entities.isEmpty {
                attributes.append(TextEntitiesMessageAttribute(entities: entities))
            }
            if let richText = message.richText {
                attributes.append(message.richTextImages.isEmpty ? richText : self.richTextWithImages(richText, images: message.richTextImages))
            }
            let flags: StoreMessageFlags = isIncoming ? StoreMessageFlags(MessageFlags.Incoming) : StoreMessageFlags()
            let (tags, globalTags) = tagsForStoreMessage(incoming: isIncoming, attributes: attributes, media: media, textEntities: entities, isPinned: false)
            self.messages.append(StoreMessage(
                id: id, customStableId: nil, globallyUniqueId: nil, groupingKey: groupingKey, threadId: nil,
                timestamp: timestamp, flags: flags, tags: tags, globalTags: globalTags, localTags: [],
                forwardInfo: forwardInfo, authorId: authorId, text: messageText, attributes: attributes, media: media
            ))
            for siblingMedia in siblings {
                let siblingId = MessageId(peerId: peerId, namespace: namespace, id: self.nextMessageId)
                self.nextMessageId += 1
                lastId = siblingId.id
                if isIncoming {
                    incomingIds.append(siblingId.id)
                }
                let (siblingTags, siblingGlobalTags) = tagsForStoreMessage(incoming: isIncoming, attributes: [], media: siblingMedia, textEntities: nil, isPinned: false)
                self.messages.append(StoreMessage(
                    id: siblingId, customStableId: nil, globallyUniqueId: nil, groupingKey: groupingKey, threadId: nil,
                    timestamp: timestamp, flags: flags, tags: siblingTags, globalTags: siblingGlobalTags, localTags: [],
                    forwardInfo: nil, authorId: authorId, text: "", attributes: [], media: siblingMedia
                ))
            }
        }

        if peerId.namespace == Namespaces.Peer.SecretChat {
            self.readStates[peerId] = [
                incomingNamespace: .indexBased(maxIncomingReadIndex: MessageIndex.upperBound(peerId: peerId, namespace: incomingNamespace), maxOutgoingReadIndex: MessageIndex.upperBound(peerId: peerId, namespace: incomingNamespace), count: 0, markedUnread: false),
                outgoingNamespace: .indexBased(maxIncomingReadIndex: MessageIndex.upperBound(peerId: peerId, namespace: outgoingNamespace), maxOutgoingReadIndex: MessageIndex.upperBound(peerId: peerId, namespace: outgoingNamespace), count: 0, markedUnread: false)
            ]
        } else {
            // The badge is the stored count; every message is read by id, so a chat opens without the
            // "Unread Messages" separator the mockups do not show.
            let unread = min(Int(unreadCount), incomingIds.count)
            self.readStates[peerId] = [Namespaces.Message.Cloud: .idBased(maxIncomingReadId: lastId, maxOutgoingReadId: lastId, maxKnownId: lastId, count: Int32(unread), markedUnread: false)]
        }
    }

    /// quick_replies: the shortcuts (`PreferencesKeys.shortcutMessages()`, ids 1…n) and each one's messages in
    /// `QuickReplyCloud` (peer = the account, thread = the shortcut id) with the count summary the list's "+N more" reads.
    func seedQuickReplies() {
        guard !self.profile.quickReplies.isEmpty else {
            return
        }
        var shortcuts: [QuickReplyMessageShortcut] = []
        for (index, reply) in self.profile.quickReplies.enumerated() {
            let shortcutId = Int32(index + 1)
            shortcuts.append(QuickReplyMessageShortcut(id: shortcutId, shortcut: reply.shortcut))
            var messages: [StoreMessage] = []
            var lastId: Int32 = 0
            for (position, message) in reply.messages.enumerated() {
                let id = MessageId(peerId: self.selfUser.id, namespace: Namespaces.Message.QuickReplyCloud, id: shortcutId * 1_000 + Int32(position) + 1)
                lastId = id.id
                var media: [Media] = []
                var attributes: [MessageAttribute] = []
                if let demoMedia = message.media {
                    let built = self.build(demoMedia, peerId: self.selfUser.id, timestamp: self.now, authorId: self.selfUser.id)
                    media = built.media
                    attributes.append(contentsOf: built.attributes)
                }
                let (text, emojiEntities) = offlineDemoCustomEmojiText(message.text, ids: self.customEmojiIds)
                let entities = offlineDemoUrlEntities(in: text) + emojiEntities
                if !entities.isEmpty {
                    attributes.append(TextEntitiesMessageAttribute(entities: entities))
                }
                let (tags, globalTags) = tagsForStoreMessage(incoming: false, attributes: attributes, media: media, textEntities: entities, isPinned: false)
                messages.append(StoreMessage(
                    id: id, customStableId: nil, globallyUniqueId: nil, groupingKey: nil, threadId: Int64(shortcutId),
                    timestamp: self.now - 86_400 + Int32(index * 10 + position), flags: StoreMessageFlags(), tags: tags, globalTags: globalTags, localTags: [],
                    forwardInfo: nil, authorId: self.selfUser.id, text: text, attributes: attributes, media: media
                ))
            }
            let _ = self.transaction.addMessages(messages, location: .Random)
            self.transaction.replaceMessageTagSummary(peerId: self.selfUser.id, threadId: Int64(shortcutId), tagMask: [], namespace: Namespaces.Message.QuickReplyCloud, customTag: nil, count: Int32(reply.messages.count), maxId: lastId)
        }
        self.transaction.setPreferencesEntry(key: PreferencesKeys.shortcutMessages(), value: PreferencesEntry(QuickReplyMessageShortcutsState(shortcuts: shortcuts)))
    }

    // MARK: Stories and folders

    func seedStories() {
        var orderedPeers = self.storyPeers
        let order = self.profile.storyOrder
        orderedPeers.sort { lhs, rhs in
            let lhsIndex = order.firstIndex(of: lhs.name) ?? Int.max
            let rhsIndex = order.firstIndex(of: rhs.name) ?? Int.max
            return lhsIndex < rhsIndex
        }
        var subscriptionPeerIds: [PeerId] = []
        for (position, entry) in orderedPeers.enumerated() {
            var items: [StoryItemsTableEntry] = []
            var storyMedia: [Media] = entry.images.map { self.mediaImage($0) }
            if entry.isLive {
                storyMedia.append(TelegramMediaLiveStream(call: GroupCallReference(id: Int64.random(in: 1 ... Int64.max), accessHash: Int64.random(in: 1 ... Int64.max)), kind: .rtmp))
            }
            for (index, media) in storyMedia.enumerated() {
                let timestamp = self.now - Int32(position) * 600 - Int32(storyMedia.count - index) * 120
                let item = Stories.Item(
                    id: Int32(index + 1), timestamp: timestamp, expirationTimestamp: self.now + 86_400, media: media, alternativeMediaList: [], mediaAreas: [],
                    text: "", entities: [], views: nil, privacy: Stories.Item.Privacy(base: .everyone, additionallyIncludePeers: []),
                    isPinned: false, isExpired: false, isPublic: true, isCloseFriends: false, isContacts: false, isSelectedContacts: false,
                    isForwardingDisabled: false, isEdited: false, isMy: false, myReaction: nil, forwardInfo: nil, music: nil, authorId: nil, folderIds: nil
                )
                let stored = Stories.StoredItem.item(item)
                if let entryValue = CodableEntry(stored) {
                    items.append(StoryItemsTableEntry(value: entryValue, id: stored.id, expirationTimestamp: stored.expirationTimestamp, isCloseFriends: false, isLiveStream: stored.isLiveStream))
                }
            }
            self.transaction.setStoryItems(peerId: entry.peerId, items: items)
            self.transaction.setPeerStoryState(peerId: entry.peerId, state: Stories.PeerState(maxReadId: self.storiesSeenPeers.contains(entry.peerId) ? 1_000_000 : 0).postboxRepresentation)
            subscriptionPeerIds.append(entry.peerId)
            // The profile's "Posts" pane lists the cached story list head; the stories count as posts.
            let storedItems = items.compactMap { $0.value.get(Stories.StoredItem.self) }
            self.seedStoryListHead(peerId: entry.peerId, items: storedItems)
        }
        self.transaction.replaceAllStorySubscriptions(key: .filtered, state: CodableEntry(Stories.SubscriptionsState(opaqueState: "", refreshId: 0, hasMore: false)), peerIds: subscriptionPeerIds)
        // A profile hides every shared-media pane until the peer's story list head is cached
        // (`PeerStoryListContext.state.hasCache`), so every user gets one, empty where it has no stories.
        for user in self.usersByName.values where !self.storyPeers.contains(where: { $0.peerId == user.id }) {
            self.seedStoryListHead(peerId: user.id, items: [])
        }
    }

    private func seedStoryListHead(peerId: PeerId, items: [Stories.StoredItem]) {
        let key = ValueBoxKey(length: 8 + 1)
        key.setInt64(0, value: peerId.toInt64())
        key.setInt8(8, value: 0)
        if let entry = CodableEntry(CachedPeerStoryListHead(items: items, pinnedIds: [], totalCount: Int32(items.count), folders: [])) {
            self.transaction.putItemCacheEntry(id: ItemCacheEntryId(collectionId: Namespaces.CachedItemCollection.cachedPeerStoryListHeads, key: key), entry: entry)
        }
    }

    func seedFolders() {
        guard !self.profile.folders.isEmpty else {
            return
        }
        var filters: [ChatListFilter] = [.allChats]
        for (index, folder) in self.profile.folders.enumerated() {
            var categories: ChatListFilterPeerCategories = []
            if folder.includeGroups {
                categories.insert(.groups)
            }
            if folder.includeChannels {
                categories.insert(.channels)
            }
            if folder.includeBots {
                categories.insert(.bots)
            }
            if folder.includeContacts {
                categories.insert(.contacts)
            }
            var includePeers = ChatListFilterIncludePeers()
            for name in folder.chats {
                if let peerId = self.peersByName[name] {
                    let _ = includePeers.addPeer(peerId)
                } else {
                    Logger.shared.log("OfflineDemo", "folder \(folder.title): unknown chat \(name)")
                }
            }
            var entities: [MessageTextEntity] = []
            if folder.titleEmoji.count == folder.title.count {
                for (position, name) in folder.titleEmoji.enumerated() {
                    if let fileId = self.customEmojiIds[name] {
                        entities.append(MessageTextEntity(range: position ..< position + 1, type: .CustomEmoji(stickerPack: nil, fileId: fileId)))
                    }
                }
            }
            filters.append(.filter(
                id: Int32(2 + index),
                title: ChatFolderTitle(text: folder.title, entities: entities, enableAnimations: true),
                emoticon: nil,
                data: ChatListFilterData(isShared: false, hasSharedLinks: false, categories: categories, excludeMuted: false, excludeRead: false, excludeArchived: false, includePeers: includePeers, excludePeers: folder.chats.contains("Saved Messages") ? [] : [self.selfUser.id], color: folder.color.flatMap { PeerNameColor(rawValue: $0) })
            ))
        }
        let _ = updateChatListFiltersState(transaction: self.transaction) { state in
            var state = state
            state.filters = filters
            state.remoteFilters = filters
            if self.profile.displayFolderTags {
                // Settings ▸ Folders ▸ "Show Folder Tags", as the server would have answered it (nothing left to sync).
                state.displayTags = true
                state.remoteDisplayTags = true
            }
            return state
        }
    }

    // MARK: Commit

    // The offline history is complete by construction, including each seeded tag.
    func commit() {
        self.transaction.updatePeersInternal(self.peers, update: { _, updated in updated })
        // A private chat waits for the user's cached data (business intro) before it shows history.
        for (peerId, data) in self.cachedUserData {
            self.transaction.updatePeerCachedData(peerIds: Set([peerId]), update: { _, _ in data })
        }
        for (peerId, data) in self.cachedChannelData {
            self.transaction.updatePeerCachedData(peerIds: Set([peerId]), update: { _, _ in data })
        }
        for (peerId, data) in self.cachedSecretChatData {
            self.transaction.updatePeerCachedData(peerIds: Set([peerId]), update: { _, _ in data })
        }
        self.transaction.replaceContactPeerIds(self.contactIds)
        self.transaction.updatePeerPresencesInternal(presences: self.presences, merge: { _, updated in updated })
        if !self.notificationSettings.isEmpty {
            self.transaction.updateCurrentPeerNotificationSettings(self.notificationSettings)
        }
        let _ = self.transaction.addMessages(self.messages, location: .InOrder)
        // The seed and subsequent scripted arrivals are a complete ordered stream. UpperHistoryBlock
        // marks earlier messages as missing on anchored histories. Close the seeded ranges after
        // storing the stream, including the gap before the first synthetic message id.
        if let titles = self.profile.savedMessages?.tagTitles, !titles.isEmpty {
            // saved_tags: the chip strip's titles (the counts come from the local summaries)
            let tags: [SavedMessageTags.Tag] = titles.compactMap { name, title in
                return self.customEmojiIds[name].map { SavedMessageTags.Tag(reaction: .custom($0), title: title, count: self.savedTagCounts[name] ?? 0) }
            }
            _internal_setSavedMessageTags(transaction: self.transaction, savedMessageTags: SavedMessageTags(hash: 0, tags: tags))
            // A tag's filtered history has its own hole (the whole id range, from the first read): while it stays, the
            // chat filtered by that tag shows a spinner over an empty list.
            for name in self.savedTagCounts.keys {
                if let id = self.customEmojiIds[name] {
                    let customTag = ReactionsMessageAttribute.messageTag(reaction: .custom(id))
                    self.transaction.closeHistoryRange(peerId: self.selfUser.id, threadId: nil, namespace: Namespaces.Message.Cloud, space: .customTag(customTag, nil), range: 1 ... (Int32.max - 1))
                }
            }
        }
        for peerId in self.cloudPeerIds {
            self.transaction.closeHistoryRange(peerId: peerId, threadId: nil, namespace: Namespaces.Message.Cloud, space: .everywhere, range: 1 ... (Int32.max - 1))
            // The shared media panes of a profile read tag-filtered history views (photos, files, links,
            // music, …), which have their own holes; while those stay, the panes stay "loading".
            for tag in self.postbox.seedConfiguration.messageHoles[peerId.namespace]?[Namespaces.Message.Cloud] ?? [] {
                self.transaction.closeHistoryRange(peerId: peerId, threadId: nil, namespace: Namespaces.Message.Cloud, space: .tag(tag), range: 1 ... (Int32.max - 1))
            }
        }
        self.transaction.resetIncomingReadStates(self.readStates)
        for peerId in self.chatListPeerIds {
            let groupId: PeerGroupId = self.archivedPeerIds.contains(peerId) ? Namespaces.PeerGroup.archive : .root
            self.transaction.updatePeerChatListInclusion(peerId, inclusion: .ifHasMessagesOrOneOf(groupId: groupId, pinningIndex: nil, minTimestamp: nil))
        }
        if !self.pinnedPeerIds.isEmpty {
            self.transaction.setPinnedItemIds(groupId: .root, itemIds: self.pinnedPeerIds.map { .peer($0) })
        }
    }
}

/// voice_to_text: the scripted waveform a recorded voice is sent with (`TelegramOfflineDemo.recordedVoiceDuration`).
public func offlineDemoScriptedWaveform(seed: UInt64) -> Data {
    return offlineDemoWaveform(seed: seed)
}

/// A 5-bit packed pseudo-random waveform (100 samples), the format `AudioWaveform(bitstream:bitsPerSample: 5)` reads.
private func offlineDemoWaveform(seed: UInt64) -> Data {
    let count = 100
    var bytes = [UInt8](repeating: 0, count: (count * 5 + 7) / 8 + 4)
    var x = seed | 1
    for i in 0 ..< count {
        x ^= x << 13
        x ^= x >> 7
        x ^= x << 17
        let envelope = 0.55 + 0.45 * sin(Double(i) / 7.0)
        let value = UInt32(min(31.0, 6.0 + Double(x % 24) * envelope)) & 31
        let bitOffset = i * 5
        let byteIndex = bitOffset / 8
        let shift = UInt32(bitOffset % 8)
        var word = UInt32(bytes[byteIndex]) | (UInt32(bytes[byteIndex + 1]) << 8)
        word |= value << shift
        bytes[byteIndex] = UInt8(word & 0xff)
        bytes[byteIndex + 1] = UInt8((word >> 8) & 0xff)
    }
    return Data(bytes.prefix((count * 5 + 7) / 8))
}

/// The media ids `seedCustomEmoji` gives a profile's custom emoji: by name in sorted order from 5_000_000_001.
/// The profile loader uses the same ids to point a rich message's `tg://emoji?name=…` at them before the
/// account is seeded.
public func offlineDemoCustomEmojiFileIds<S: Sequence>(names: S) -> [String: Int64] where S.Element == String {
    var result: [String: Int64] = [:]
    for (index, name) in Set(names).sorted().enumerated() {
        result[name] = 5_000_000_001 + Int64(index)
    }
    return result
}

/// The quote-replies clip's send, confirmed as the server would: each pending message keeps its stable id (the chat
/// updates the bubble in place, clock to check) and becomes a sent cloud message, as `applyUpdateMessage` turns it.
/// Offline the request would never be answered. `timestamp` replaces the send's own (nil keeps it); `markRead` also
/// moves the chat's outgoing read mark past the message (check-check instead of one check).
public func offlineDemoConfirmSentMessages(account: Account, ids: [MessageId], timestamp: Int32?, markRead: Bool = false) -> Signal<Void, NoError> {
    return account.postbox.transaction { transaction -> Void in
        for id in ids where id.namespace == Namespaces.Message.Local {
            offlineDemoConfirmSentMessage(transaction: transaction, id: id, timestamp: timestamp, markRead: markRead)
        }
    }
}

/// Confirm exactly the ids returned by one native enqueue. The ordered result
/// contains the cloud ids to use for this pass's later cleanup. Never claim
/// another pending message, even when sends overlap in the same conversation.
public func offlineDemoConfirmEnqueuedMessages(account: Account, ids: [MessageId], markRead: Bool, newest: Bool) -> Signal<[MessageId], NoError> {
    return account.postbox.transaction { transaction -> [MessageId] in
        guard TelegramOfflineDemo.isEnabled, let peerId = ids.first?.peerId, Set(ids).count == ids.count,
              ids.allSatisfy({ $0.peerId == peerId && $0.namespace == Namespaces.Message.Local && transaction.getMessage($0) != nil }) else {
            return []
        }
        var topId: Int32 = 0
        if newest {
            transaction.withAllMessages(peerId: peerId, namespace: Namespaces.Message.Cloud, { message in
                topId = max(topId, message.id.id)
                return true
            })
        }
        var confirmed: [MessageId] = []
        for id in ids {
            let base = 1_000_000 + id.id % 1_000_000
            guard !newest || topId < Int32.max else { return [] }
            var value = newest ? max(topId + 1, base) : base
            var target = MessageId(peerId: peerId, namespace: Namespaces.Message.Cloud, id: value)
            while transaction.getMessage(target) != nil || confirmed.contains(target) {
                guard value < Int32.max else { return [] }
                value += 1
                target = MessageId(peerId: peerId, namespace: Namespaces.Message.Cloud, id: value)
            }
            topId = value
            confirmed.append(target)
        }
        for (local, cloud) in zip(ids, confirmed) {
            offlineDemoConfirmSentMessage(transaction: transaction, id: local, cloudIdValue: cloud.id, timestamp: nil, markRead: markRead)
        }
        return confirmed.allSatisfy({ transaction.getMessage($0) != nil }) ? confirmed : []
    }
}

/// Scoped counterpart of the legacy session-wide reset. Deletion goes
/// through the same history transaction as the original offline client.
public func offlineDemoRemoveMessages(account: Account, ids: [MessageId]) -> Signal<Bool, NoError> {
    return account.postbox.transaction { transaction -> Bool in
        guard TelegramOfflineDemo.isEnabled else { return false }
        if !ids.isEmpty {
            transaction.deleteMessages(ids, forEachMedia: nil)
        }
        return ids.allSatisfy { transaction.getMessage($0) == nil }
    }
}

/// Every pending (`Local`) message of `peerId` confirmed as above, whether or not its bubble is on screen yet: the
/// script autopilot's `confirmSentMessages` runs a frame or two after the send button's touch-up, before the item node
/// exists. Returns the ids it confirmed (none: nothing was pending yet, so the caller retries).
/// `newest` (voice_to_text, stage 2 DECISIONS 42): each send is numbered as the server numbers a new message — above every
/// cloud message of the chat (at least 1_000_000 + its local id, the session range the resets delete). The plain
/// 1_000_000 + local id lies below scripted arrivals (1_900_000 up) although the send is dated after them, and Postbox
/// re-sorts a cloud space by id whenever it refills it after a removal (`OrderedHistoryViewEntries.fixMonotony`; every
/// in-place `updateMessage` is a remove + insert): the sent voice jumped above both arrivals at its transcript.
public func offlineDemoConfirmPendingMessages(account: Account, peerId: PeerId, timestamp: Int32?, markRead: Bool, newest: Bool = false) -> Signal<[MessageId], NoError> {
    return account.postbox.transaction { transaction -> [MessageId] in
        var pending: [(id: MessageId, index: MessageIndex)] = []
        transaction.withAllMessages(peerId: peerId, namespace: Namespaces.Message.Local, { message in
            pending.append((message.id, message.index))
            return true
        })
        var topId: Int32 = 0
        if newest {
            transaction.withAllMessages(peerId: peerId, namespace: Namespaces.Message.Cloud, { message in
                topId = max(topId, message.id.id)
                return true
            })
            pending.sort(by: { $0.index < $1.index })
        }
        var ids: [MessageId] = []
        for entry in pending {
            var cloudIdValue = 1_000_000 + entry.id.id % 1_000_000
            if newest {
                cloudIdValue = max(topId + 1, cloudIdValue)
                topId = cloudIdValue
            }
            offlineDemoConfirmSentMessage(transaction: transaction, id: entry.id, cloudIdValue: cloudIdValue, timestamp: timestamp, markRead: markRead)
            ids.append(entry.id)
        }
        return ids
    }
}

private func offlineDemoConfirmSentMessage(transaction: Transaction, id: MessageId, cloudIdValue: Int32? = nil, timestamp: Int32?, markRead: Bool) {
    // Seeded cloud ids count up from 1000; a sent message's id is clear of them and sorts after them.
    let cloudId = MessageId(peerId: id.peerId, namespace: Namespaces.Message.Cloud, id: cloudIdValue ?? (1_000_000 + id.id % 1_000_000))
    transaction.updateMessage(id, update: { currentMessage in
        // The send's own bookkeeping attribute stays (its correlation id keys the send animation), as in a
        // confirmed upload.
        return .update(StoreMessage(
            id: cloudId, customStableId: nil, globallyUniqueId: currentMessage.globallyUniqueId, groupingKey: currentMessage.groupingKey, threadId: currentMessage.threadId,
            timestamp: timestamp ?? currentMessage.timestamp, flags: [], tags: currentMessage.tags, globalTags: currentMessage.globalTags, localTags: currentMessage.localTags,
            forwardInfo: nil, authorId: currentMessage.author?.id, text: currentMessage.text, attributes: currentMessage.attributes, media: currentMessage.media
        ))
    })
    if markRead {
        transaction.applyOutgoingReadMaxId(cloudId)
    }
}

/// The away_message clip's reply (the script autopilot's `injectMessage`): an incoming text from `peerId`, stored as
/// the server would deliver it — a cloud message, read at once (no "Unread Messages" separator), with an id above the
/// seeded range and the session's confirmed sends, so the warm-up reset (`offlineDemoDeleteSessionMessages`) removes
/// it too. Returns its id.
public func offlineDemoAddIncomingMessage(account: Account, peerId: PeerId, text: String, entities: [MessageTextEntity], timestamp: Int32) -> Signal<MessageId, NoError> {
    return account.postbox.transaction { transaction -> MessageId in
        var nextId: Int32 = 1_900_000
        if let top = transaction.getTopPeerMessageIndex(peerId: peerId, namespace: Namespaces.Message.Cloud), top.id.id >= nextId {
            nextId = top.id.id + 1
        }
        let id = MessageId(peerId: peerId, namespace: Namespaces.Message.Cloud, id: nextId)
        var attributes: [MessageAttribute] = []
        if !entities.isEmpty {
            attributes.append(TextEntitiesMessageAttribute(entities: entities))
        }
        let (tags, globalTags) = tagsForStoreMessage(incoming: true, attributes: attributes, media: [], textEntities: entities, isPinned: false)
        let _ = transaction.addMessages([StoreMessage(
            id: id, customStableId: nil, globallyUniqueId: nil, groupingKey: nil, threadId: nil,
            timestamp: timestamp, flags: StoreMessageFlags(MessageFlags.Incoming), tags: tags, globalTags: globalTags, localTags: [],
            forwardInfo: nil, authorId: peerId, text: text, attributes: attributes, media: []
        )], location: .InOrder)
        transaction.applyIncomingReadMaxId(id)
        return id
    }
}

/// The todo clip (the script autopilot's `remoteTodoCompletion`): member `authorId` marks task `taskId` of the chat's
/// newest checklist done, as the server would deliver it — the checklist message gets the completion (its bubble
/// animates the check, the completer's avatar and name, the counter) and the service message "Jennie marked "🎂 Cake"
/// as done." arrives (an action with a reply to the checklist, so its text names the task), read at once, with an id
/// above the session's sends so `offlineDemoDeleteSessionMessages` removes it. Its timestamp is never before the
/// checklist's (the seeded history may lie in the future of the clock), so it sorts below the checklist. Returns the
/// service message's id, nil without a checklist.
public func offlineDemoRemoteTodoCompletion(account: Account, peerId: PeerId, taskId: Int32, authorId: PeerId, timestamp: Int32) -> Signal<MessageId?, NoError> {
    return account.postbox.transaction { transaction -> MessageId? in
        var todoMessage: Message?
        transaction.withAllMessages(peerId: peerId, { message in
            if message.media.contains(where: { $0 is TelegramMediaTodo }), todoMessage == nil || message.index > todoMessage!.index {
                todoMessage = message
            }
            return true
        })
        guard let todoMessage, let todo = todoMessage.media.first(where: { $0 is TelegramMediaTodo }) as? TelegramMediaTodo else {
            return nil
        }
        let stamp = max(timestamp, todoMessage.timestamp)
        transaction.updateMessage(todoMessage.id, update: { currentMessage in
            let storeForwardInfo = currentMessage.forwardInfo.flatMap(StoreMessageForwardInfo.init)
            var completions = todo.completions.filter { $0.id != taskId }
            completions.append(TelegramMediaTodo.Completion(id: taskId, date: stamp, completedBy: authorId))
            let media: [Media] = currentMessage.media.map { $0 is TelegramMediaTodo ? todo.withUpdated(completions: completions) : $0 }
            return .update(StoreMessage(id: currentMessage.id, customStableId: nil, globallyUniqueId: currentMessage.globallyUniqueId, groupingKey: currentMessage.groupingKey, threadId: currentMessage.threadId, timestamp: currentMessage.timestamp, flags: StoreMessageFlags(currentMessage.flags), tags: currentMessage.tags, globalTags: currentMessage.globalTags, localTags: currentMessage.localTags, forwardInfo: storeForwardInfo, authorId: currentMessage.author?.id, text: currentMessage.text, attributes: currentMessage.attributes, media: media))
        })
        var nextId: Int32 = 1_900_000
        if let top = transaction.getTopPeerMessageIndex(peerId: peerId, namespace: Namespaces.Message.Cloud), top.id.id >= nextId {
            nextId = top.id.id + 1
        }
        let id = MessageId(peerId: peerId, namespace: Namespaces.Message.Cloud, id: nextId)
        let media: [Media] = [TelegramMediaAction(action: .todoCompletions(completed: [taskId], incompleted: []))]
        let attributes: [MessageAttribute] = [ReplyMessageAttribute(messageId: todoMessage.id, threadMessageId: nil, quote: nil, isQuote: false, innerSubject: nil)]
        let (tags, globalTags) = tagsForStoreMessage(incoming: true, attributes: attributes, media: media, textEntities: nil, isPinned: false)
        let _ = transaction.addMessages([StoreMessage(
            id: id, customStableId: nil, globallyUniqueId: nil, groupingKey: nil, threadId: nil,
            timestamp: stamp, flags: StoreMessageFlags(MessageFlags.Incoming), tags: tags, globalTags: globalTags, localTags: [],
            forwardInfo: nil, authorId: authorId, text: "", attributes: attributes, media: media
        )], location: .InOrder)
        transaction.applyIncomingReadMaxId(id)
        return id
    }
}

/// business_bots: `PeerStatusSettings` with the managing bot (no action bar; Stop / Start drawn while it can reply or is paused).
func offlineDemoManagedStatus(botId: PeerId, isPaused: Bool) -> PeerStatusSettings {
    var settings = PeerStatusSettings()
    settings.managingBot = PeerStatusSettings.ManagingBot(id: botId, manageUrl: nil, isPaused: isPaused, canReply: true)
    return settings
}

/// business_bots' warm-up reset: the chat's managing bot back as seeded (a Stop in the warm-up paused it).
public func offlineDemoSetManagingBot(account: Account, peerId: PeerId, botId: PeerId, isPaused: Bool) -> Signal<Void, NoError> {
    return account.postbox.transaction { transaction -> Void in
        transaction.updatePeerCachedData(peerIds: Set([peerId]), update: { _, current in
            return ((current as? CachedUserData) ?? CachedUserData()).withUpdatedPeerStatusSettings(offlineDemoManagedStatus(botId: botId, isPaused: isPaused))
        })
    }
}

/// translations: markdown-lite in a plain text — `**bold**`, `_italic_` (at word edges), `[text](url)` and
/// `[alt](tg://emoji?name=…)` (the profile's custom emoji) → the text and its entities (UTF-16 offsets).
public func offlineDemoMarkdownLiteText(_ text: String, ids: [String: Int64]) -> (String, [MessageTextEntity]) {
    guard let regex = try? NSRegularExpression(pattern: "\\[([^\\]]+)\\]\\(([^)]+)\\)|\\*\\*(.+?)\\*\\*|(?<![\\p{L}\\p{N}])_(.+?)_(?![\\p{L}\\p{N}])", options: [.dotMatchesLineSeparators]) else {
        return (text, [])
    }
    let ns = text as NSString
    var result = ""
    var entities: [MessageTextEntity] = []
    var last = 0
    for match in regex.matches(in: text, range: NSRange(location: 0, length: ns.length)) {
        result += ns.substring(with: NSRange(location: last, length: match.range.location - last))
        let start = (result as NSString).length
        if match.range(at: 1).location != NSNotFound {
            let alt = ns.substring(with: match.range(at: 1))
            let target = ns.substring(with: match.range(at: 2))
            result += alt
            let end = (result as NSString).length
            if target.hasPrefix("tg://emoji?name=") {
                if let fileId = ids[String(target.dropFirst("tg://emoji?name=".count))] {
                    entities.append(MessageTextEntity(range: start ..< end, type: .CustomEmoji(stickerPack: nil, fileId: fileId)))
                }
            } else {
                entities.append(MessageTextEntity(range: start ..< end, type: .TextUrl(url: target)))
            }
        } else {
            let isBold = match.range(at: 3).location != NSNotFound
            let inner = ns.substring(with: match.range(at: isBold ? 3 : 4))
            // a custom emoji link inside the span keeps working
            let (innerText, nested) = inner.contains("](") ? offlineDemoMarkdownLiteText(inner, ids: ids) : (inner, [])
            result += innerText
            let end = (result as NSString).length
            entities.append(MessageTextEntity(range: start ..< end, type: isBold ? .Bold : .Italic))
            for entity in nested {
                entities.append(MessageTextEntity(range: (entity.range.lowerBound + start) ..< (entity.range.upperBound + start), type: entity.type))
            }
        }
        last = match.range.location + match.range.length
    }
    result += ns.substring(from: last)
    return (result, entities)
}

/// translations (`deliverIncomingMessage`): an incoming text from `authorId` in a chat, stored read (an unread one
/// would open the chat at "Unread Messages") above the session's sends (the warm-up reset deletes it), with its
/// canned translations, and handed to the app's in-app notification as a pushed message would be.
/// pm_noforwards: messages.toggleNoForwards never answers offline. Enabling sets the chat's cached flag and stores the
/// outgoing service message, dated after the chat's newest one; disabling clears the flag and removes that message.
func offlineDemoToggleCopyProtection(account: Account, peerId: PeerId, enabled: Bool) -> Signal<CopyProtectionResult, NoError> {
    return account.postbox.transaction { transaction -> CopyProtectionResult in
        let date = Int32(CFAbsoluteTimeGetCurrent() + kCFAbsoluteTimeIntervalSince1970)
        transaction.updatePeerCachedData(peerIds: [peerId], update: { _, current in
            guard let previous = current as? CachedUserData else {
                return current
            }
            var flags = previous.flags
            if enabled {
                flags.insert(.myCopyProtectionEnabled)
            } else {
                flags.remove(.myCopyProtectionEnabled)
            }
            return previous.withUpdatedFlags(flags).withUpdatedMyCopyProtectionEnableDate(enabled ? date : nil)
        })
        if enabled {
            var nextId: Int32 = 1_900_000
            if let top = transaction.getTopPeerMessageIndex(peerId: peerId, namespace: Namespaces.Message.Cloud), top.id.id >= nextId {
                nextId = top.id.id + 1
            }
            var timestamp = date
            if let top = transaction.getTopPeerMessageIndex(peerId: peerId), top.timestamp >= timestamp {
                timestamp = top.timestamp + 1
            }
            let media = TelegramMediaAction(action: .copyProtectionToggle(previousValue: false, newValue: true))
            let (tags, globalTags) = tagsForStoreMessage(incoming: false, attributes: [], media: [media], textEntities: nil, isPinned: false)
            let _ = transaction.addMessages([StoreMessage(
                id: MessageId(peerId: peerId, namespace: Namespaces.Message.Cloud, id: nextId), customStableId: nil, globallyUniqueId: nil, groupingKey: nil, threadId: nil,
                timestamp: timestamp, flags: StoreMessageFlags(), tags: tags, globalTags: globalTags, localTags: [],
                forwardInfo: nil, authorId: account.peerId, text: "", attributes: [], media: [media]
            )], location: .InOrder)
        } else if let top = transaction.getTopPeerMessageIndex(peerId: peerId, namespace: Namespaces.Message.Cloud), let message = transaction.getMessage(top.id), message.media.contains(where: { media in
            if let action = media as? TelegramMediaAction, case .copyProtectionToggle = action.action {
                return true
            }
            return false
        }) {
            transaction.deleteMessages([top.id], forEachMedia: { _ in })
        }
        return .applied
    }
}

/// last_seen: the contact's presence becomes "last seen today at <until>" (the "when?" reveal of the clip); `until` 0 puts
/// back "last seen recently" with the "when?" pill (a presence revealed by an earlier take persists across launches).
public func offlineDemoSetPresence(account: Account, peerId: PeerId, until: Int32) -> Signal<Void, NoError> {
    return account.postbox.transaction { transaction -> Void in
        let status: UserPresenceStatus = until > 0 ? .present(until: until) : .recently(isHidden: true)
        transaction.updatePeerPresencesInternal(presences: [peerId: TelegramUserPresence(status: status, lastActivity: 0)], merge: { _, updated in updated })
    }
}

public func offlineDemoDeliverIncomingMessage(account: Account, peerId: PeerId, authorId: PeerId, text: String, translations: [String: String], timestamp: Int32, replyTo: MessageId? = nil, notify: Bool = true) -> Signal<MessageId, NoError> {
    return account.postbox.transaction { transaction -> (MessageId, Message?) in
        var nextId: Int32 = 1_900_000
        if let top = transaction.getTopPeerMessageIndex(peerId: peerId, namespace: Namespaces.Message.Cloud), top.id.id >= nextId {
            nextId = top.id.id + 1
        }
        let id = MessageId(peerId: peerId, namespace: Namespaces.Message.Cloud, id: nextId)
        // dated after the chat's newest message: the seeded "9:41 PM" history may lie ahead of the Mac's clock, and a
        // higher id with an older date made the history list the message twice (CoreList's unique-identity trap)
        var timestamp = timestamp
        if let top = transaction.getTopPeerMessageIndex(peerId: peerId), top.timestamp >= timestamp {
            timestamp = top.timestamp + 1
        }
        let (plain, entities) = TelegramOfflineDemo.markdownText ? offlineDemoMarkdownLiteText(text, ids: TelegramOfflineDemo.customEmojiFileIds) : (text, [])
        var attributes: [MessageAttribute] = []
        if let replyTo, replyTo.peerId == peerId, transaction.getMessage(replyTo) != nil {
            attributes.append(ReplyMessageAttribute(messageId: replyTo, threadMessageId: nil, quote: nil, isQuote: false, innerSubject: nil))
        }
        if !entities.isEmpty {
            attributes.append(TextEntitiesMessageAttribute(entities: entities))
        }
        let (tags, globalTags) = tagsForStoreMessage(incoming: true, attributes: attributes, media: [], textEntities: entities, isPinned: false)
        let _ = transaction.addMessages([StoreMessage(
            id: id, customStableId: nil, globallyUniqueId: nil, groupingKey: nil, threadId: nil,
            timestamp: timestamp, flags: StoreMessageFlags(MessageFlags.Incoming), tags: tags, globalTags: globalTags, localTags: [],
            forwardInfo: nil, authorId: authorId, text: plain, attributes: attributes, media: []
        )], location: .InOrder)
        transaction.applyIncomingReadMaxId(id)
        if !translations.isEmpty {
            TelegramOfflineDemo.translations[id] = translations
        }
        return (id, transaction.getMessage(id))
    }
    |> deliverOnMainQueue
    |> map { id, message -> MessageId in
        if notify, let message {
            TelegramOfflineDemo.demoNotificationMessagesPipe.putNext([([message], .root, true, nil)])
        }
        return id
    }
}

/// translations: the canned translations of `messageIds` into `toLang` stored as their `TranslationMessageAttribute`
/// after the profile's latency (a message without one keeps its text); nil when none of them has a canned text.
func offlineDemoAnswerTranslations(account: Account, messageIds: [MessageId], toLang: String) -> Signal<Void, TranslationError>? {
    guard TelegramOfflineDemo.isEnabled else {
        return nil
    }
    let canned = messageIds.filter { TelegramOfflineDemo.translations[$0]?[toLang] != nil }
    NSLog("OfflineDemo translate: %@ -> %@ (%d canned of %d known)", messageIds.map { "\($0.id)" }.joined(separator: ","), toLang, canned.count, TelegramOfflineDemo.translations.count)
    guard !canned.isEmpty else {
        return nil
    }
    let store: Signal<Void, NoError> = account.postbox.transaction { transaction -> Void in
        for messageId in messageIds {
            guard let canned = TelegramOfflineDemo.translations[messageId]?[toLang] else {
                continue
            }
            let (text, entities) = offlineDemoMarkdownLiteText(canned, ids: TelegramOfflineDemo.customEmojiFileIds)
            transaction.updateMessage(messageId, update: { currentMessage in
                let storeForwardInfo = currentMessage.forwardInfo.flatMap(StoreMessageForwardInfo.init)
                var attributes = currentMessage.attributes.filter { !($0 is TranslationMessageAttribute) }
                attributes.append(TranslationMessageAttribute(text: text, entities: entities, toLang: toLang))
                return .update(StoreMessage(id: currentMessage.id, customStableId: nil, globallyUniqueId: currentMessage.globallyUniqueId, groupingKey: currentMessage.groupingKey, threadId: currentMessage.threadId, timestamp: currentMessage.timestamp, flags: StoreMessageFlags(currentMessage.flags), tags: currentMessage.tags, globalTags: currentMessage.globalTags, localTags: currentMessage.localTags, forwardInfo: storeForwardInfo, authorId: currentMessage.author?.id, text: currentMessage.text, attributes: attributes, media: currentMessage.media))
            })
        }
    }
    // another language over existing translations answers after `retranslationLatency` (the Arabic step lands in time)
    let isRetranslation: Signal<Bool, NoError> = account.postbox.transaction { transaction -> Bool in
        return messageIds.contains { id in transaction.getMessage(id)?.attributes.contains(where: { $0 is TranslationMessageAttribute }) ?? false }
    }
    return isRetranslation
    |> mapToSignal { retranslation -> Signal<Void, NoError> in
        let latency = retranslation ? TelegramOfflineDemo.retranslationLatency : TelegramOfflineDemo.translationLatency
        return (Signal<Void, NoError>.complete() |> delay(latency, queue: Queue.concurrentDefaultQueue()))
        |> then(store)
    }
    |> castError(TranslationError.self)
}

/// message_privacy (`setRequirement`): a contact's requirement to message them — only Premium users, or a fee per
/// message — in its user flags and cached data, as `users.getFullUser` / `getRequirementsToContact` would bring it.
public func offlineDemoSetRequirementToContact(account: Account, peerId: PeerId, premium: Bool, stars: Int64) -> Signal<Void, NoError> {
    return account.postbox.transaction { transaction -> Void in
        if let user = transaction.getPeer(peerId) as? TelegramUser {
            var flags = user.flags
            if premium {
                flags.insert(.requirePremium)
            } else {
                flags.remove(.requirePremium)
            }
            if stars > 0 {
                flags.insert(.requireStars)
            } else {
                flags.remove(.requireStars)
            }
            updatePeersCustom(transaction: transaction, peers: [user.withUpdatedFlags(flags)], update: { _, updated in updated })
        }
        transaction.updatePeerCachedData(peerIds: Set([peerId]), update: { _, current in
            let cached = (current as? CachedUserData) ?? CachedUserData()
            let flags = premium ? cached.flags.union(.premiumRequired) : cached.flags.subtracting(.premiumRequired)
            return cached.withUpdatedFlags(flags).withUpdatedSendPaidMessageStars(stars > 0 ? StarsAmount(value: stars, nanos: 0) : nil)
        })
    }
}

/// The warm-up's reset: the seeded messages' translations dropped (a stored translation would show at once, with no
/// translating shimmer, in the take).
public func offlineDemoClearTranslations(account: Account) -> Signal<Void, NoError> {
    let ids = Array(TelegramOfflineDemo.translations.keys)
    return account.postbox.transaction { transaction -> Void in
        for messageId in ids {
            transaction.updateMessage(messageId, update: { currentMessage in
                guard currentMessage.attributes.contains(where: { $0 is TranslationMessageAttribute }) else {
                    return .skip
                }
                let storeForwardInfo = currentMessage.forwardInfo.flatMap(StoreMessageForwardInfo.init)
                let attributes = currentMessage.attributes.filter { !($0 is TranslationMessageAttribute) }
                return .update(StoreMessage(id: currentMessage.id, customStableId: nil, globallyUniqueId: currentMessage.globallyUniqueId, groupingKey: currentMessage.groupingKey, threadId: currentMessage.threadId, timestamp: currentMessage.timestamp, flags: StoreMessageFlags(currentMessage.flags), tags: currentMessage.tags, globalTags: currentMessage.globalTags, localTags: currentMessage.localTags, forwardInfo: storeForwardInfo, authorId: currentMessage.author?.id, text: currentMessage.text, attributes: attributes, media: currentMessage.media))
            })
        }
    }
}

/// `[🧨](tg://emoji?name=firecracker)` links: the link text kept, a `.CustomEmoji` entity for `ids[name]` (UTF-16 offsets).
public func offlineDemoCustomEmojiText(_ text: String, ids: [String: Int64]) -> (String, [MessageTextEntity]) {
    guard text.contains("](tg://emoji?name="), let regex = try? NSRegularExpression(pattern: "\\[([^\\]]+)\\]\\(tg://emoji\\?name=([^)]+)\\)") else {
        return (text, [])
    }
    let ns = text as NSString
    var result = ""
    var entities: [MessageTextEntity] = []
    var last = 0
    for match in regex.matches(in: text, range: NSRange(location: 0, length: ns.length)) {
        result += ns.substring(with: NSRange(location: last, length: match.range.location - last))
        let alt = ns.substring(with: match.range(at: 1))
        let name = ns.substring(with: match.range(at: 2))
        let start = (result as NSString).length
        result += alt
        if let fileId = ids[name] {
            entities.append(MessageTextEntity(range: start ..< (result as NSString).length, type: .CustomEmoji(stickerPack: nil, fileId: fileId)))
        }
        last = match.range.location + match.range.length
    }
    result += ns.substring(from: last)
    return (result, entities)
}

/// A quick reply shortcut of the quick_replies clip: its name (typed after "/") and the messages it sends.
public struct OfflineDemoQuickReply {
    public var shortcut: String
    public var messages: [OfflineDemoContact.Message]

    public init(shortcut: String, messages: [OfflineDemoContact.Message]) {
        self.shortcut = shortcut
        self.messages = messages
    }
}

/// quick_replies: the shortcut's messages (seeded in `QuickReplyCloud`, thread = the shortcut id) copied into the chat as
/// the server would deliver a sent quick reply — cloud messages above the seeded range (the warm-up reset deletes them),
/// stamped `timestamp` or a second after the chat's newest message, outgoing and read. Returns the ids.
public func offlineDemoSendShortcut(account: Account, peerId: PeerId, shortcutId: Int32, timestamp: Int32) -> Signal<[MessageId], NoError> {
    return account.postbox.transaction { transaction -> [MessageId] in
        var source: [Message] = []
        transaction.withAllMessages(peerId: account.peerId, namespace: Namespaces.Message.QuickReplyCloud, { message in
            if message.threadId == Int64(shortcutId) {
                source.append(message)
            }
            return true
        })
        source.sort(by: { $0.index < $1.index })
        var nextId: Int32 = 1_900_000
        var stamp = timestamp
        if let top = transaction.getTopPeerMessageIndex(peerId: peerId, namespace: Namespaces.Message.Cloud) {
            if top.id.id >= nextId {
                nextId = top.id.id + 1
            }
            stamp = max(stamp, top.timestamp + 1)
        }
        var ids: [MessageId] = []
        var messages: [StoreMessage] = []
        for message in source {
            let id = MessageId(peerId: peerId, namespace: Namespaces.Message.Cloud, id: nextId)
            nextId += 1
            ids.append(id)
            let attributes = message.attributes.filter { $0 is TextEntitiesMessageAttribute }
            let entities = (attributes.first as? TextEntitiesMessageAttribute)?.entities
            let (tags, globalTags) = tagsForStoreMessage(incoming: false, attributes: attributes, media: message.media, textEntities: entities, isPinned: false)
            messages.append(StoreMessage(
                id: id, customStableId: nil, globallyUniqueId: nil, groupingKey: message.groupingKey, threadId: nil,
                timestamp: stamp, flags: StoreMessageFlags(), tags: tags, globalTags: globalTags, localTags: [],
                forwardInfo: nil, authorId: account.peerId, text: message.text, attributes: attributes, media: message.media
            ))
        }
        let _ = transaction.addMessages(messages, location: .InOrder)
        if let last = ids.last {
            transaction.applyOutgoingReadMaxId(last)
        }
        return ids
    }
}

/// One scripted arrival of the business_bots clip (`deliver`): a text, or photos (one album) with the text on the first.
public struct OfflineDemoArrival {
    public var peer: String
    public var incoming: Bool
    public var text: String
    public var images: [OfflineDemoImage]
    /// An outgoing message sent by this business bot (by name): the bubble signs with the bot's name.
    public var viaBusinessBot: String?
    /// voice_to_text: a voice message or a round video instead of photos (`.voice` / `.video`), and the transcript
    /// `messages.transcribeAudio` answers with after `transcriptionDelay` seconds.
    public var media: OfflineDemoMedia?
    public var transcription: String?
    public var transcriptionDelay: Double
    /// effects: the message effect the chat plays when the arrival shows (an id of `TelegramOfflineDemo.messageEffects`).
    public var effectId: Int64?

    public init(peer: String, incoming: Bool, text: String, images: [OfflineDemoImage], viaBusinessBot: String?, media: OfflineDemoMedia? = nil, transcription: String? = nil, transcriptionDelay: Double = 0.0, effectId: Int64? = nil) {
        self.peer = peer
        self.incoming = incoming
        self.text = text
        self.images = images
        self.viaBusinessBot = viaBusinessBot
        self.media = media
        self.transcription = transcription
        self.transcriptionDelay = transcriptionDelay
        self.effectId = effectId
    }
}

/// voice_to_text: an arrival's voice / round video as the media box and message would hold it (the unplayed dot on).
private func offlineDemoArrivalFile(account: Account, media: OfflineDemoMedia, timestamp: Int32) -> TelegramMediaFile? {
    func store(_ data: Data) -> LocalFileMediaResource {
        let resource = LocalFileMediaResource(fileId: Int64.random(in: Int64.min ... Int64.max), size: Int64(data.count))
        account.postbox.mediaBox.storeResourceData(resource.id, data: data, synchronous: true)
        return resource
    }
    switch media {
    case let .voice(data, duration, _):
        return TelegramMediaFile(
            fileId: MediaId(namespace: Namespaces.Media.LocalFile, id: Int64.random(in: 1 ... Int64.max)), partialReference: nil,
            resource: store(data), previewRepresentations: [], videoThumbnails: [], immediateThumbnailData: nil, mimeType: "audio/ogg",
            size: Int64(data.count),
            attributes: [.Audio(isVoice: true, duration: Int(duration), title: nil, performer: nil, waveform: offlineDemoWaveform(seed: UInt64(bitPattern: Int64(timestamp))))],
            alternativeRepresentations: []
        )
    case let .video(data, thumbnail, duration, width, height, isRound):
        var previews: [TelegramMediaImageRepresentation] = []
        if let thumbnail {
            previews.append(TelegramMediaImageRepresentation(dimensions: PixelDimensions(width: thumbnail.width, height: thumbnail.height), resource: store(thumbnail.data), progressiveSizes: [], immediateThumbnailData: nil))
        }
        return TelegramMediaFile(
            fileId: MediaId(namespace: Namespaces.Media.LocalFile, id: Int64.random(in: 1 ... Int64.max)), partialReference: nil,
            resource: store(data), previewRepresentations: previews, videoThumbnails: [], immediateThumbnailData: thumbnail?.thumbnailData, mimeType: "video/mp4",
            size: Int64(data.count),
            attributes: [
                .Video(duration: duration, size: PixelDimensions(width: width, height: height), flags: isRound ? [.instantRoundVideo] : [.supportsStreaming], preloadSize: nil, coverTime: nil, videoCodec: nil),
                .FileName(fileName: isRound ? "round.mp4" : "video.mp4")
            ],
            alternativeRepresentations: []
        )
    case let .sticker(data, emoji, isAnimated):
        // message_privacy: Alice's sticker reply
        var attributes: [TelegramMediaFileAttribute] = [.Sticker(displayText: emoji, packReference: nil, maskData: nil)]
        if isAnimated {
            attributes.append(.FileName(fileName: "sticker.tgs"))
        } else {
            attributes.append(.ImageSize(size: PixelDimensions(width: 512, height: 512)))
        }
        return TelegramMediaFile(
            fileId: MediaId(namespace: Namespaces.Media.LocalFile, id: Int64.random(in: 1 ... Int64.max)), partialReference: nil,
            resource: store(data), previewRepresentations: [], videoThumbnails: [], immediateThumbnailData: nil, mimeType: isAnimated ? "application/x-tgsticker" : "image/webp",
            size: Int64(data.count),
            attributes: attributes,
            alternativeRepresentations: []
        )
    default:
        return nil
    }
}

/// business_bots: `arrival` stored as the server would deliver it — cloud messages above the seeded range (the warm-up
/// reset deletes them), an album as one grouping key, read at once (an outgoing one with ✓✓). Returns the ids.
public func offlineDemoAddArrival(account: Account, peerId: PeerId, arrival: OfflineDemoArrival, botId: PeerId?, customEmojiIds: [String: Int64], timestamp: Int32) -> Signal<[MessageId], NoError> {
    return account.postbox.transaction { transaction -> [MessageId] in
        var nextId: Int32 = 1_900_000
        if let top = transaction.getTopPeerMessageIndex(peerId: peerId, namespace: Namespaces.Message.Cloud), top.id.id >= nextId {
            nextId = top.id.id + 1
        }
        let (text, entities) = offlineDemoCustomEmojiText(arrival.text, ids: customEmojiIds)
        let images: [OfflineDemoImage?] = arrival.images.isEmpty ? [nil] : arrival.images.map { Optional($0) }
        let groupingKey: Int64? = images.count > 1 ? Int64.random(in: 1 ... Int64.max) : nil
        var ids: [MessageId] = []
        var messages: [StoreMessage] = []
        for (index, image) in images.enumerated() {
            let id = MessageId(peerId: peerId, namespace: Namespaces.Message.Cloud, id: nextId + Int32(index))
            ids.append(id)
            var media: [Media] = []
            if index == 0, let arrivalMedia = arrival.media, let file = offlineDemoArrivalFile(account: account, media: arrivalMedia, timestamp: timestamp) {
                media.append(file)
            }
            if let image {
                let resource = LocalFileMediaResource(fileId: Int64.random(in: Int64.min ... Int64.max), size: Int64(image.data.count))
                account.postbox.mediaBox.storeResourceData(resource.id, data: image.data, synchronous: true)
                media.append(TelegramMediaImage(
                    imageId: MediaId(namespace: Namespaces.Media.LocalImage, id: Int64.random(in: 1 ... Int64.max)),
                    representations: [TelegramMediaImageRepresentation(dimensions: PixelDimensions(width: image.width, height: image.height), resource: resource, progressiveSizes: [], immediateThumbnailData: nil)],
                    immediateThumbnailData: image.thumbnailData,
                    reference: nil,
                    partialReference: nil,
                    flags: []
                ))
            }
            var attributes: [MessageAttribute] = []
            let messageEntities = index == 0 ? entities : []
            if !messageEntities.isEmpty {
                attributes.append(TextEntitiesMessageAttribute(entities: messageEntities))
            }
            var isPlayable = false
            switch arrival.media {
            case .voice?, .video?:
                isPlayable = true
            default:
                break
            }
            if index == 0, isPlayable, arrival.incoming {
                // the unplayed dot of an incoming voice / round video
                attributes.append(ConsumableContentMessageAttribute(consumed: false))
            }
            if index == 0, let effectId = arrival.effectId {
                attributes.append(EffectMessageAttribute(id: effectId))
            }
            if let botId, !arrival.incoming {
                // the bot's name as the server's title would read (the peer's own display title has a trailing space
                // for an empty last name: "Flower Bot , 9:41 PM")
                attributes.append(InlineBusinessBotMessageAttribute(peerId: botId, title: arrival.viaBusinessBot))
            }
            let (tags, globalTags) = tagsForStoreMessage(incoming: arrival.incoming, attributes: attributes, media: media, textEntities: messageEntities, isPinned: false)
            messages.append(StoreMessage(
                id: id, customStableId: nil, globallyUniqueId: nil, groupingKey: groupingKey, threadId: nil,
                timestamp: timestamp, flags: arrival.incoming ? StoreMessageFlags(MessageFlags.Incoming) : StoreMessageFlags(), tags: tags, globalTags: globalTags, localTags: [],
                forwardInfo: nil, authorId: arrival.incoming ? peerId : account.peerId, text: index == 0 ? text : "", attributes: attributes, media: media
            ))
        }
        let _ = transaction.addMessages(messages, location: .InOrder)
        if let first = ids.first, let transcription = arrival.transcription, !transcription.isEmpty {
            TelegramOfflineDemo.transcriptions[first] = (transcription, arrival.transcriptionDelay)
        }
        if let last = ids.last {
            if arrival.incoming {
                transaction.applyIncomingReadMaxId(last)
            } else {
                transaction.applyOutgoingReadMaxId(last)
            }
        }
        return ids
    }
}

/// ai_compose: the AI Editor's data (profile `aiEditor`): the styles seeded into the cloud styles cache at bootstrap
/// (`emoji` = a profile customEmoji name, the chip's icon) and the scripted results `_internal_composeAIMessage`
/// answers with after their latency (`style` = the standard style's type; `emoji` entities and `diff` in UTF-16 units).
public struct OfflineDemoAIStyle {
    public var type: String
    public var title: String
    public var emoji: String?

    public init(type: String, title: String, emoji: String?) {
        self.type = type
        self.title = title
        self.emoji = emoji
    }
}

public struct OfflineDemoAIResponse {
    public var mode: String
    public var style: String?
    public var emojify: Bool
    public var latency: Double
    public var text: String
    public var emoji: [(name: String, offset: Int, length: Int)]
    public var diff: [(offset: Int, length: Int)]

    public init(mode: String, style: String?, emojify: Bool, latency: Double, text: String, emoji: [(name: String, offset: Int, length: Int)], diff: [(offset: Int, length: Int)]) {
        self.mode = mode
        self.style = style
        self.emojify = emojify
        self.latency = latency
        self.text = text
        self.emoji = emoji
        self.diff = diff
    }
}

public enum OfflineDemoAICompose {
    public static var styles: [OfflineDemoAIStyle] = []
    public static var responses: [OfflineDemoAIResponse] = []
}

func offlineDemoSeedAIStyles(transaction: Transaction) {
    guard !OfflineDemoAICompose.styles.isEmpty else {
        return
    }
    let items = OfflineDemoAICompose.styles.map { style in
        TelegramComposeAIMessageMode.CloudStyle(content: .standard(TelegramComposeAIMessageMode.CloudStyle.Standard(type: style.type, title: style.title, emojiFileId: style.emoji.flatMap { TelegramOfflineDemo.customEmojiFileIds[$0] })))
    }
    _internal_setCachedCloudAITextStyles(transaction: transaction, styles: CachedCloudAITextStyles(items: items, hash: 1))
}

/// The scripted result for `mode` and its latency (s), or nil (not scripted: the request goes out and is never answered).
func offlineDemoComposeAIResult(mode: TelegramComposeAIMessageMode) -> (TelegramAIComposeMessageResult, Double)? {
    let wanted: (mode: String, style: String?, emojify: Bool)
    switch mode {
    case .proofread:
        wanted = ("fix", nil, false)
    case let .stylize(emojify, style):
        var type: String?
        if case let .style(reference) = style, case let .standard(value) = reference {
            type = value
        }
        wanted = ("stylize", type, emojify)
    default:
        return nil
    }
    guard let response = OfflineDemoAICompose.responses.first(where: { $0.mode == wanted.mode && (wanted.mode == "fix" || ($0.style == wanted.style && $0.emojify == wanted.emojify)) }) else {
        return nil
    }
    var entities: [MessageTextEntity] = []
    for emoji in response.emoji {
        if let fileId = TelegramOfflineDemo.customEmojiFileIds[emoji.name] {
            entities.append(MessageTextEntity(range: emoji.offset ..< (emoji.offset + emoji.length), type: .CustomEmoji(stickerPack: nil, fileId: fileId)))
        }
    }
    let diffRanges = response.diff.map { $0.offset ..< ($0.offset + $0.length) }
    return (TelegramAIComposeMessageResult(text: .plain(text: response.text, entities: entities), diffRanges: diffRanges), response.latency)
}

/// voice_to_text: `peerId`'s reaction `emoji` on `messageId` as the server's update would store it — a count of one
/// and the reactor as an unseen recent peer (the open chat plays the reaction's effect for an unseen reaction on an
/// outgoing message, `ChatHistoryListNode`). Returns whether the message was there.
public func offlineDemoAddIncomingReaction(account: Account, messageId: MessageId, emoji: String, from peerId: PeerId, isLarge: Bool) -> Signal<Bool, NoError> {
    return account.postbox.transaction { transaction -> Bool in
        var found = false
        let timestamp = Int32(Date().timeIntervalSince1970)
        transaction.updateMessage(messageId, update: { current in
            found = true
            var attributes = current.attributes.filter { !($0 is ReactionsMessageAttribute) }
            attributes.append(ReactionsMessageAttribute(
                canViewList: true,
                isTags: false,
                reactions: [MessageReaction(value: .builtin(emoji), count: 1, chosenOrder: nil)],
                recentPeers: [ReactionsMessageAttribute.RecentPeer(value: .builtin(emoji), isLarge: isLarge, isUnseen: true, isMy: false, peerId: peerId, timestamp: timestamp)],
                topPeers: []
            ))
            let storeForwardInfo = current.forwardInfo.flatMap(StoreMessageForwardInfo.init)
            return .update(StoreMessage(id: current.id, customStableId: nil, globallyUniqueId: current.globallyUniqueId, groupingKey: current.groupingKey, threadId: current.threadId, timestamp: current.timestamp, flags: StoreMessageFlags(current.flags), tags: current.tags, globalTags: current.globalTags, localTags: current.localTags, forwardInfo: storeForwardInfo, authorId: current.author?.id, text: current.text, attributes: attributes, media: current.media))
        })
        return found
    }
}

/// The script autopilot's warm-up reset (`OfflineDemoScriptRunner`): every message the session sent in `peerIds`
/// is deleted, so the recorded take starts from the seeded chats. Seeded cloud ids count up from 1000 and a
/// confirmed send takes 1_000_000 + its local id (`offlineDemoConfirmSentMessages`), so a session's messages are
/// the `Local` ones and the cloud ones from 1_000_000 up.
public func offlineDemoDeleteSessionMessages(account: Account, peerIds: [PeerId]) -> Signal<Void, NoError> {
    return account.postbox.transaction { transaction -> Void in
        for peerId in peerIds {
            var ids: [MessageId] = []
            transaction.withAllMessages(peerId: peerId, { message in
                if message.id.namespace == Namespaces.Message.Local || (message.id.namespace == Namespaces.Message.Cloud && message.id.id >= 1_000_000) {
                    ids.append(message.id)
                }
                return true
            })
            if !ids.isEmpty {
                transaction.deleteMessages(ids, forEachMedia: nil)
            }
        }
    }
}

/// `.Url` entities for bare domains and links in a message, so "ft.com" is tappable and blue.
private func offlineDemoUrlEntities(in text: String) -> [MessageTextEntity] {
    guard let detector = try? NSDataDetector(types: NSTextCheckingResult.CheckingType.link.rawValue) else {
        return []
    }
    let nsText = text as NSString
    return detector.matches(in: text, options: [], range: NSRange(location: 0, length: nsText.length)).compactMap { match in
        guard match.url?.scheme == "http" || match.url?.scheme == "https" else {
            return nil
        }
        return MessageTextEntity(range: match.range.location ..< (match.range.location + match.range.length), type: .Url)
    }
}

/// Creates an authorized account record for the offline demo and seeds its Postbox with the
/// profile, contacts and chats. Called once per launch, on a freshly wiped data directory, before
/// `SharedAccountContext` starts observing account records. Everything is local: the network engine
/// of a demo account never connects (`OfflineNetworkEngine`).
public func bootstrapOfflineDemoAccount(
    accountManager: AccountManager<TelegramAccountManagerTypes>,
    rootPath: String,
    encryptionParameters: ValueBoxEncryptionParameters,
    appVersion: String,
    profile: OfflineDemoProfile
) -> Signal<Void, NoError> {
    return accountManager.transaction { transaction -> AccountRecordId? in
        if let current = transaction.getCurrent() {
            return current.0
        }
        let id = transaction.createRecord([
            .environment(AccountEnvironmentAttribute(environment: .production)),
            .sortOrder(AccountSortOrderAttribute(order: 0))
        ])
        transaction.setCurrentId(id)
        transaction.removeAuth()
        return id
    }
    |> mapToSignal { id -> Signal<Void, NoError> in
        guard let id else {
            return .single(Void())
        }
        return accountTransaction(rootPath: rootPath, id: id, encryptionParameters: encryptionParameters, isReadOnly: false) { postbox, transaction -> Void in
            if transaction.getState() is AuthorizedAccountState {
                return
            }
            let now = Int32(Date().timeIntervalSince1970)
            let seeder = OfflineDemoSeeder(transaction: transaction, postbox: postbox, profile: profile, now: now)

            transaction.setState(AuthorizedAccountState(
                isTestingEnvironment: false,
                masterDatacenterId: 2,
                peerId: seeder.selfUser.id,
                state: AuthorizedAccountState.State(pts: 1, qts: 0, date: now, seq: 0),
                invalidatedChannels: []
            ))
            if let hole = postbox.seedConfiguration.initializeChatListWithHole.topLevel {
                transaction.replaceChatListHole(groupId: .root, index: hole.index, hole: nil)
            }
            if let hole = postbox.seedConfiguration.initializeChatListWithHole.groups {
                transaction.replaceChatListHole(groupId: Namespaces.PeerGroup.archive, index: hole.index, hole: nil)
            }
            initializedAppSettingsAfterLogin(transaction: transaction, appVersion: appVersion, syncContacts: false)

            TelegramOfflineDemo.mapSnapshotData = profile.mapSnapshot
            seeder.seedCustomEmoji()
            seeder.seedDefaultStatusEmoji()
            seeder.seedDicePack()
            seeder.seedGreetingSticker()
            seeder.seedProfileColors()
            seeder.seedUsers()
            seeder.seedSecretChats()
            seeder.seedGroups()
            seeder.seedChannels()
            seeder.commit()
            seeder.seedQuickReplies()
            seeder.seedStories()
            seeder.seedFolders()
            TelegramOfflineDemo.peerIdsByName = seeder.peersByName
            if !profile.businessLinks.isEmpty {
                transaction.setPreferencesEntry(key: PreferencesKeys.businessLinks(), value: PreferencesEntry(TelegramBusinessChatLinks(links: profile.businessLinks)))
            }
            if let qrStudio = profile.qrStudio {
                seedOfflineDemoQrStudio(postbox: postbox, transaction: transaction, accountPeerId: seeder.selfUser.id, data: qrStudio)
            }
            if !profile.emojiEffects.isEmpty {
                seedOfflineDemoEmojiEffects(postbox: postbox, transaction: transaction, effects: profile.emojiEffects)
            }
            for (index, contact) in profile.contacts.enumerated() where !contact.profileGifts.isEmpty {
                if let peerId = seeder.peersByName[contact.fullName] {
                    seedOfflineDemoProfileGifts(postbox: postbox, transaction: transaction, peerId: peerId, gifts: contact.profileGifts, pinnedCount: contact.pinnedGiftCount, statusGiftSlug: contact.statusGift, idBase: 6_400_000_000 + Int64(index) * 1_000)
                }
            }
            if let stars = profile.paidMessageStars, stars > 0 {
                // `account.updateGlobalPrivacySettings` never answers offline, so the setting the pill reads is written here.
                let settings = GlobalPrivacySettings(automaticallyArchiveAndMuteNonContacts: false, keepArchivedUnmuted: false, keepArchivedFolders: false, hideReadTime: false, nonContactChatsPrivacy: .paidMessages(StarsAmount(value: stars, nanos: 0)), disallowedGifts: [], displayGiftButton: true)
                transaction.setPreferencesEntry(key: PreferencesKeys.globalPrivacySettings, value: PreferencesEntry(settings))
            }
            seedOfflineDemoReportDemo(transaction: transaction, postbox: postbox, selfPeerId: seeder.selfUser.id, now: now)
            offlineDemoSeedAIStyles(transaction: transaction)
            offlineDemoSeedMessageEffects(transaction: transaction, postbox: postbox)
        }
        |> map { _ -> Void in }
        |> `catch` { _ -> Signal<Void, NoError> in
            return .single(Void())
        }
    }
}


// MARK: - Language

/// Builds a `LocalizationSettings` for the offline demo from an iOS `.strings` file (the format of
/// `Telegram-iOS/en.lproj/Localizable.strings`; a translation export from translations.telegram.org
/// has the same shape). Plural forms use the `_0`, `_1`, `_2`, `_3_10`, `_many`, `_any` suffixes.
public func offlineDemoLocalizationSettings(stringsPath: String, languageCode: String) -> LocalizationSettings? {
    guard let dictionary = NSDictionary(contentsOfFile: stringsPath) as? [String: String], !dictionary.isEmpty else {
        return nil
    }
    let suffixes: [(String, Int)] = [("_0", 0), ("_1", 1), ("_2", 2), ("_3_10", 3), ("_many", 4), ("_any", 5)]
    var plurals: [String: [String?]] = [:]
    var entries: [LocalizationEntry] = []
    for (key, value) in dictionary {
        var matched = false
        for (suffix, index) in suffixes where key.hasSuffix(suffix) {
            let base = String(key.dropLast(suffix.count))
            var forms = plurals[base] ?? [String?](repeating: nil, count: 6)
            forms[index] = value
            plurals[base] = forms
            matched = true
            break
        }
        if !matched {
            entries.append(.string(key: key, value: value))
        }
    }
    for (key, forms) in plurals {
        entries.append(.pluralizedString(key: key, zero: forms[0], one: forms[1], two: forms[2], few: forms[3], many: forms[4], other: forms[5] ?? forms[1] ?? ""))
    }
    let localization = Localization(version: 1, entries: entries)
    return LocalizationSettings(
        primaryComponent: LocalizationComponent(languageCode: languageCode, localizedName: languageCode, localization: localization, customPluralizationCode: nil),
        secondaryComponent: nil
    )
}

/// Makes the given language the UI language of the offline demo (it is stored in the account manager's
/// shared data, exactly as a downloaded language pack would be).
public func applyOfflineDemoLocalization(accountManager: AccountManager<TelegramAccountManagerTypes>, settings: LocalizationSettings) -> Signal<Void, NoError> {
    return accountManager.transaction { transaction -> Void in
        transaction.updateSharedData(SharedDataKeys.localizationSettings, { _ in
            return PreferencesEntry(settings)
        })
    }
}


/// wallpapers: the `.animatedEmojiAnimations` pack — item "<emoji> 1️⃣" is the emoji's full-screen effect, which an
/// incoming lone emoji plays once (`AccountContext.additionalAnimatedEmojiStickers`, index 1).
func seedOfflineDemoEmojiEffects(postbox: Postbox, transaction: Transaction, effects: [String: Data]) {
    let collectionId = ItemCollectionId(namespace: Namespaces.ItemCollection.CloudAnimatedEmojiAnimations, id: 0)
    var items: [ItemCollectionItem] = []
    var nextFileId: Int64 = 5_400_000_000_000_000
    for (index, (emoji, data)) in effects.sorted(by: { $0.key < $1.key }).enumerated() {
        let resource = LocalFileMediaResource(fileId: Int64.random(in: Int64.min ... Int64.max))
        postbox.mediaBox.storeResourceData(resource.id, data: data, synchronous: true)
        nextFileId += 1
        let file = TelegramMediaFile(
            fileId: MediaId(namespace: Namespaces.Media.CloudFile, id: nextFileId),
            partialReference: nil,
            resource: resource,
            previewRepresentations: [],
            videoThumbnails: [],
            immediateThumbnailData: nil,
            mimeType: "application/x-tgsticker",
            size: Int64(data.count),
            attributes: [.FileName(fileName: "sticker.tgs"), .ImageSize(size: PixelDimensions(width: 512, height: 512)), .Sticker(displayText: emoji, packReference: .animatedEmojiAnimations, maskData: nil)],
            alternativeRepresentations: []
        )
        items.append(StickerPackItem(index: ItemCollectionItemIndex(index: Int32(index), id: file.fileId.id), file: file, indexKeys: [MemoryBuffer(data: emoji.data(using: .utf8) ?? Data()), MemoryBuffer(data: "1️⃣".data(using: .utf8) ?? Data())]))
    }
    let info = StickerPackCollectionInfo(id: collectionId, flags: [.isOfficial], accessHash: 0, title: "Emoji Animations", shortName: "EmojiAnimations", thumbnail: nil, thumbnailFileId: nil, immediateThumbnailData: nil, hash: 0, count: Int32(items.count))
    transaction.replaceItemCollections(namespace: collectionId.namespace, itemCollections: [(collectionId, info, items)])
}

/// wallpapers: the chat's own wallpaper back to the seeded one (none) — the reset at the clip's end.
public func offlineDemoSetChatWallpaper(account: Account, peerId: PeerId, wallpaper: TelegramWallpaper?) -> Signal<Void, NoError> {
    return account.postbox.transaction { transaction -> Void in
        transaction.updatePeerCachedData(peerIds: Set([peerId]), update: { _, current in
            if let current = current as? CachedUserData {
                return current.withUpdatedWallpaper(wallpaper)
            }
            return current
        })
    }
}


/// infinite_reactions: other users' reactions arrive on a message (each `(reaction, count, reactor)` adds `count` to that
/// reaction, a new pill if needed, and the reactor as an unseen recent peer), as a server update would store them.
public func offlineDemoAddReactions(account: Account, messageId: MessageId, reactions: [(value: MessageReaction.Reaction, count: Int32, reactor: PeerId?)]) -> Signal<Bool, NoError> {
    return account.postbox.transaction { transaction -> Bool in
        var found = false
        let timestamp = Int32(Date().timeIntervalSince1970)
        transaction.updateMessage(messageId, update: { current in
            found = true
            let existing = current.attributes.first(where: { $0 is ReactionsMessageAttribute }) as? ReactionsMessageAttribute
            var list = existing?.reactions ?? []
            var recentPeers = existing?.recentPeers ?? []
            for item in reactions {
                if let index = list.firstIndex(where: { $0.value == item.value }) {
                    list[index] = MessageReaction(value: item.value, count: list[index].count + item.count, chosenOrder: list[index].chosenOrder)
                } else {
                    list.append(MessageReaction(value: item.value, count: item.count, chosenOrder: nil))
                }
                if let reactor = item.reactor {
                    recentPeers.append(ReactionsMessageAttribute.RecentPeer(value: item.value, isLarge: false, isUnseen: true, isMy: false, peerId: reactor, timestamp: timestamp))
                }
            }
            var attributes = current.attributes.filter { !($0 is ReactionsMessageAttribute) }
            attributes.append(ReactionsMessageAttribute(canViewList: existing?.canViewList ?? true, isTags: false, reactions: list, recentPeers: recentPeers, topPeers: existing?.topPeers ?? []))
            let storeForwardInfo = current.forwardInfo.flatMap(StoreMessageForwardInfo.init)
            return .update(StoreMessage(id: current.id, customStableId: nil, globallyUniqueId: current.globallyUniqueId, groupingKey: current.groupingKey, threadId: current.threadId, timestamp: current.timestamp, flags: StoreMessageFlags(current.flags), tags: current.tags, globalTags: current.globalTags, localTags: current.localTags, forwardInfo: storeForwardInfo, authorId: current.author?.id, text: current.text, attributes: attributes, media: current.media))
        })
        return found
    }
}

/// infinite_reactions: the reactions of `messageIds` as they are now (seeded), to put back with `offlineDemoRestoreReactions`.
public func offlineDemoSnapshotReactions(account: Account, messageIds: [MessageId]) -> Signal<[MessageId: ReactionsMessageAttribute], NoError> {
    return account.postbox.transaction { transaction -> [MessageId: ReactionsMessageAttribute] in
        var result: [MessageId: ReactionsMessageAttribute] = [:]
        for id in messageIds {
            if let message = transaction.getMessage(id), let attribute = message.attributes.first(where: { $0 is ReactionsMessageAttribute }) as? ReactionsMessageAttribute {
                result[id] = attribute
            }
        }
        return result
    }
}

/// infinite_reactions: the loop reset — every message of `messageIds` gets its snapshot reactions back (none if it had
/// none), pending own reactions are dropped, and the recently used reactions are cleared (the panel reads POPULAR again).
public func offlineDemoRestoreReactions(account: Account, messageIds: [MessageId], snapshot: [MessageId: ReactionsMessageAttribute]) -> Signal<Void, NoError> {
    return account.postbox.transaction { transaction -> Void in
        for id in messageIds {
            transaction.updateMessage(id, update: { current in
                var attributes = current.attributes.filter { !($0 is ReactionsMessageAttribute) && !($0 is PendingReactionsMessageAttribute) }
                if let attribute = snapshot[id] {
                    attributes.append(attribute)
                }
                let storeForwardInfo = current.forwardInfo.flatMap(StoreMessageForwardInfo.init)
                return .update(StoreMessage(id: current.id, customStableId: nil, globallyUniqueId: current.globallyUniqueId, groupingKey: current.groupingKey, threadId: current.threadId, timestamp: current.timestamp, flags: StoreMessageFlags(current.flags), tags: current.tags, globalTags: current.globalTags, localTags: current.localTags, forwardInfo: storeForwardInfo, authorId: current.author?.id, text: current.text, attributes: attributes, media: current.media))
            })
        }
        transaction.replaceOrderedItemListItems(collectionId: Namespaces.OrderedItemList.CloudRecentReactions, items: [])
    }
}


/// peer_colors: a contact's colours change at once (the real feature edits only the account's own): the name colour and
/// its pattern (`nameColor` 0…20, `backgroundEmojiId`), the profile colour and its pattern. nil keeps a value.
public func offlineDemoSetPeerColors(account: Account, peerId: PeerId, nameColor: Int32?, backgroundEmojiId: Int64?, profileColor: Int32?, profileBackgroundEmojiId: Int64?) -> Signal<Void, NoError> {
    return account.postbox.transaction { transaction -> Void in
        guard var user = transaction.getPeer(peerId) as? TelegramUser else {
            return
        }
        if let nameColor {
            user = user.withUpdatedNameColor(.preset(PeerNameColor(rawValue: nameColor)))
        }
        if let backgroundEmojiId {
            user = user.withUpdatedBackgroundEmojiId(backgroundEmojiId)
        }
        if let profileColor {
            user = user.withUpdatedProfileColor(PeerNameColor(rawValue: profileColor))
        }
        if let profileBackgroundEmojiId {
            user = user.withUpdatedProfileBackgroundEmojiId(profileBackgroundEmojiId)
        }
        updatePeersCustom(transaction: transaction, peers: [user], update: { _, updated in updated })
    }
}

/// emoji_status: a user's emoji status set or cleared locally (`fileId` nil = none; the account's own as well).
public func offlineDemoSetEmojiStatus(account: Account, peerId: PeerId, fileId: Int64?) -> Signal<Void, NoError> {
    return account.postbox.transaction { transaction -> Void in
        guard let user = transaction.getPeer(peerId) as? TelegramUser else {
            return
        }
        let status = fileId.map { PeerEmojiStatus(content: .emoji(fileId: $0), expirationDate: nil) }
        updatePeersCustom(transaction: transaction, peers: [user.withUpdatedEmojiStatus(status)], update: { _, updated in updated })
    }
}
