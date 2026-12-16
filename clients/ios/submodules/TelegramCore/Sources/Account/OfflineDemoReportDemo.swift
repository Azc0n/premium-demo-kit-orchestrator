import Foundation
import Postbox
import SwiftSignalKit

/// The "report a message" promo (`tools/promo-demo/report/`): a broadcast channel with a photo post
/// (caption, views, reactions) and an animated sticker, plus the mocked `messages.report` options tree.
/// The data is filled from the `"reportDemo"` object of the `--demo-profile` JSON by
/// `offlineDemoLoadReportDemo()` (TelegramUI, which can render emoji) before the account is seeded.
public enum OfflineDemoReportDemo {
    public struct Reaction {
        public let emoji: String
        public let count: Int32

        public init(emoji: String, count: Int32) {
            self.emoji = emoji
            self.count = count
        }
    }

    public struct Sticker {
        /// TGS (`application/x-tgsticker`) or static WebP data.
        public let data: Data
        public let isAnimated: Bool
        public let emoji: String
        /// Send as an emoji text message drawn with this animation (the animated-emoji pack is seeded
        /// with it), which renders at the smaller emoji size, instead of as a sticker.
        public let asEmoji: Bool

        public init(data: Data, isAnimated: Bool, emoji: String, asEmoji: Bool = false) {
            self.data = data
            self.isAnimated = isAnimated
            self.emoji = emoji
            self.asEmoji = asEmoji
        }
    }

    public struct Channel {
        public let title: String
        public let username: String?
        public let subscriberCount: Int32
        /// 640×640 JPEG.
        public let avatar: Data?
        /// JPEG of the post.
        public let photo: Data
        public let photoWidth: Int32
        public let photoHeight: Int32
        public let caption: String
        public let views: Int32
        public let reactions: [Reaction]
        /// Unix timestamp of the post; the sticker follows `stickerDelay` seconds later.
        public let postTimestamp: Int32
        public let sticker: Sticker?
        public let stickerDelay: Int32
        public let stickerViews: Int32
        /// Channel direct messages enabled (the bottom bar then offers the message button next to Mute).
        public let hasDirectMessages: Bool

        public init(title: String, username: String?, subscriberCount: Int32, avatar: Data?, photo: Data, photoWidth: Int32, photoHeight: Int32, caption: String, views: Int32, reactions: [Reaction], postTimestamp: Int32, sticker: Sticker?, stickerDelay: Int32, stickerViews: Int32 = 0, hasDirectMessages: Bool = false) {
            self.title = title
            self.username = username
            self.subscriberCount = subscriberCount
            self.avatar = avatar
            self.photo = photo
            self.photoWidth = photoWidth
            self.photoHeight = photoHeight
            self.caption = caption
            self.views = views
            self.reactions = reactions
            self.postTimestamp = postTimestamp
            self.sticker = sticker
            self.stickerDelay = stickerDelay
            self.stickerViews = stickerViews
            self.hasDirectMessages = hasDirectMessages
        }
    }

    /// One entry of the reaction bar / reaction buttons: a TGS per animation role, as the server's
    /// reaction set has them. A missing role falls back to `sticker` (the emoji itself).
    public struct ReactionAsset {
        public enum Role: Hashable {
            case appear, select, activate, effect, around, center
        }
        public let emoji: String
        public let sticker: Sticker
        public let roles: [Role: Sticker]

        public init(emoji: String, sticker: Sticker, roles: [Role: Sticker] = [:]) {
            self.emoji = emoji
            self.sticker = sticker
            self.roles = roles
        }
    }

    public static var channel: Channel?
    /// The reactions offered in the context menu's bar (in order) and used to draw reaction counts.
    public static var reactionAssets: [ReactionAsset] = []

    /// The id of the seeded channel (nil until seeded).
    public internal(set) static var channelPeerId: PeerId?

    // MARK: - Report options tree (what `messages.report` would answer)

    static let title = "What is wrong with this message?"

    struct Node {
        let text: String
        let option: String
        let children: [Node]
    }

    static let tree: [Node] = [
        Node(text: "I don't like it", option: "dislike", children: []),
        Node(text: "Child abuse", option: "child_abuse", children: []),
        Node(text: "Violence", option: "violence", children: []),
        Node(text: "Illegal goods", option: "illegal_goods", children: [
            Node(text: "Weapons", option: "weapons", children: []),
            Node(text: "Drugs", option: "drugs", children: []),
            Node(text: "Fake documents", option: "fake_documents", children: []),
            Node(text: "Counterfeit money", option: "counterfeit_money", children: []),
            Node(text: "Other goods", option: "other_goods", children: []),
        ]),
        Node(text: "Illegal adult content", option: "adult", children: []),
        Node(text: "Personal data", option: "personal_data", children: []),
        Node(text: "Terrorism", option: "terrorism", children: []),
        Node(text: "Scam or spam", option: "spam", children: []),
        Node(text: "Copyright", option: "copyright", children: []),
        Node(text: "Other", option: "other", children: []),
        Node(text: "It's not illegal, but must be taken down", option: "takedown", children: []),
    ]

    static func options(_ nodes: [Node], prefix: String) -> ReportContentResult {
        return .options(title: title, options: nodes.map { node in
            ReportContentResult.Option(text: node.text, option: Data((prefix + node.option).utf8))
        })
    }
}

/// The offline answer to `messages.report`: walks the options tree above; a leaf asks for a comment
/// and a comment reports. A short delay stands in for the round trip.
func offlineDemoReportContent(option: Data?, message: String?) -> Signal<ReportContentResult, ReportContentError> {
    let result: ReportContentResult
    if let option, let path = String(data: option, encoding: .utf8) {
        if message != nil {
            result = .reported
        } else {
            var nodes = OfflineDemoReportDemo.tree
            var node: OfflineDemoReportDemo.Node?
            for component in path.split(separator: "/") {
                node = nodes.first(where: { $0.option == component })
                nodes = node?.children ?? []
            }
            if let node, !node.children.isEmpty {
                result = OfflineDemoReportDemo.options(node.children, prefix: path + "/")
            } else {
                result = .addComment(optional: false, option: option)
            }
        }
    } else {
        result = OfflineDemoReportDemo.options(OfflineDemoReportDemo.tree, prefix: "")
    }
    return .single(result)
    |> delay(message != nil ? 0.5 : 0.15, queue: Queue.concurrentDefaultQueue())
}

// MARK: - Seeding

private func offlineDemoStoreFile(mediaBox: MediaBox, data: Data) -> LocalFileMediaResource {
    let resource = LocalFileMediaResource(fileId: Int64.random(in: Int64.min ... Int64.max), size: Int64(data.count))
    mediaBox.storeResourceData(resource.id, data: data, synchronous: true)
    return resource
}

private func offlineDemoStickerFile(mediaBox: MediaBox, sticker: OfflineDemoReportDemo.Sticker, packReference: StickerPackReference? = nil) -> TelegramMediaFile {
    let resource = offlineDemoStoreFile(mediaBox: mediaBox, data: sticker.data)
    var attributes: [TelegramMediaFileAttribute] = [
        .FileName(fileName: sticker.isAnimated ? "sticker.tgs" : "sticker.webp"),
        .Sticker(displayText: sticker.emoji, packReference: packReference, maskData: nil),
        .ImageSize(size: PixelDimensions(width: 512, height: 512)),
    ]
    if sticker.isAnimated {
        attributes.append(.Animated)
    }
    return TelegramMediaFile(
        fileId: MediaId(namespace: Namespaces.Media.CloudFile, id: Int64.random(in: 1 ... Int64.max)),
        partialReference: nil,
        resource: resource,
        previewRepresentations: [],
        videoThumbnails: [],
        immediateThumbnailData: nil,
        mimeType: sticker.isAnimated ? "application/x-tgsticker" : "image/webp",
        size: Int64(sticker.data.count),
        attributes: attributes,
        alternativeRepresentations: []
    )
}

/// Caches the reaction set the context menu's bar and the reaction buttons read
/// (`AvailableReactions` + the `CloudTopReactions` order), with one file per reaction.
func seedOfflineDemoReactions(transaction: Transaction, postbox: Postbox, assets: [OfflineDemoReportDemo.ReactionAsset]) {
    guard !assets.isEmpty else {
        return
    }
    var reactions: [AvailableReactions.Reaction] = []
    var topItems: [OrderedItemListEntry] = []
    for asset in assets {
        let file = offlineDemoStickerFile(mediaBox: postbox.mediaBox, sticker: asset.sticker)
        func role(_ role: OfflineDemoReportDemo.ReactionAsset.Role) -> TelegramMediaFile {
            guard let sticker = asset.roles[role] else {
                return file
            }
            return offlineDemoStickerFile(mediaBox: postbox.mediaBox, sticker: sticker)
        }
        reactions.append(AvailableReactions.Reaction(
            isEnabled: true,
            isPremium: false,
            value: .builtin(asset.emoji),
            title: asset.emoji,
            staticIcon: file,
            appearAnimation: role(.appear),
            selectAnimation: role(.select),
            activateAnimation: role(.activate),
            effectAnimation: role(.effect),
            aroundAnimation: role(.around),
            centerAnimation: role(.center)
        ))
        let item = RecentReactionItem(.builtin(asset.emoji))
        if let entry = CodableEntry(item), topItems.count < (TelegramOfflineDemo.topReactionCount ?? Int.max) {
            topItems.append(OrderedItemListEntry(id: item.id.rawValue, contents: entry))
        }
    }
    _internal_setCachedAvailableReactions(transaction: transaction, availableReactions: AvailableReactions(hash: 1, reactions: reactions))
    transaction.replaceOrderedItemListItems(collectionId: Namespaces.OrderedItemList.CloudTopReactions, items: topItems)
}

/// Seeds the report demo's channel (see `OfflineDemoReportDemo`). Called from
/// `bootstrapOfflineDemoAccount` inside its seeding transaction; a no-op unless a profile set the data.
func seedOfflineDemoReportDemo(transaction: Transaction, postbox: Postbox, selfPeerId: PeerId, now: Int32) {
    seedOfflineDemoReactions(transaction: transaction, postbox: postbox, assets: OfflineDemoReportDemo.reactionAssets)
    guard let channelData = OfflineDemoReportDemo.channel else {
        return
    }
    let mediaBox = postbox.mediaBox

    var photo: [TelegramMediaImageRepresentation] = []
    if let avatar = channelData.avatar {
        photo.append(TelegramMediaImageRepresentation(
            dimensions: PixelDimensions(width: 640, height: 640),
            resource: offlineDemoStoreFile(mediaBox: mediaBox, data: avatar),
            progressiveSizes: [],
            immediateThumbnailData: nil
        ))
    }
    let channelId = PeerId(namespace: Namespaces.Peer.CloudChannel, id: PeerId.Id._internalFromInt64Value(1_700_000_001))
    let channel = TelegramChannel(
        id: channelId,
        accessHash: .personal(Int64.random(in: 1 ... Int64.max)),
        title: channelData.title,
        username: channelData.username,
        photo: photo,
        creationDate: now - 365 * 86_400,
        version: 1,
        participationStatus: .member,
        info: .broadcast(TelegramChannelBroadcastInfo(flags: channelData.hasDirectMessages ? [.hasMonoforum] : [])),
        flags: [],
        restrictionInfo: nil,
        adminRights: nil,
        bannedRights: nil,
        defaultBannedRights: nil,
        usernames: channelData.username.map { [TelegramPeerUsername(flags: [.isActive], username: $0)] } ?? [],
        storiesHidden: nil,
        nameColor: nil,
        backgroundEmojiId: nil,
        profileColor: nil,
        profileBackgroundEmojiId: nil,
        emojiStatus: nil,
        approximateBoostLevel: nil,
        subscriptionUntilDate: nil,
        verificationIconFileId: nil,
        sendPaidMessageStars: nil,
        linkedMonoforumId: nil
    )
    OfflineDemoReportDemo.channelPeerId = channelId

    transaction.updatePeersInternal([channel], update: { _, updated in updated })
    transaction.setPeerChatState(channelId, state: ChannelState(pts: 1, invalidatedPts: nil, synchronizedUntilMessageId: nil))
    transaction.updatePeerCachedData(peerIds: Set([channelId]), update: { _, _ in
        return CachedChannelData()
            .withUpdatedParticipantsSummary(CachedChannelParticipantsSummary(memberCount: channelData.subscriberCount, adminCount: nil, bannedCount: nil, kickedCount: nil))
    })

    var messages: [StoreMessage] = []
    var lastId: Int32 = 0

    // The post: a photo with a caption, views and reactions.
    do {
        let imageResource = offlineDemoStoreFile(mediaBox: mediaBox, data: channelData.photo)
        let image = TelegramMediaImage(
            imageId: MediaId(namespace: Namespaces.Media.CloudImage, id: Int64.random(in: 1 ... Int64.max)),
            representations: [TelegramMediaImageRepresentation(
                dimensions: PixelDimensions(width: channelData.photoWidth, height: channelData.photoHeight),
                resource: imageResource,
                progressiveSizes: [],
                immediateThumbnailData: nil
            )],
            immediateThumbnailData: nil,
            reference: nil,
            partialReference: nil,
            flags: []
        )
        let media: [Media] = [image]
        var attributes: [MessageAttribute] = [ViewCountMessageAttribute(count: Int(channelData.views))]
        if !channelData.reactions.isEmpty {
            attributes.append(ReactionsMessageAttribute(
                canViewList: false,
                isTags: false,
                reactions: channelData.reactions.map { MessageReaction(value: .builtin($0.emoji), count: $0.count, chosenOrder: nil) },
                recentPeers: [],
                topPeers: []
            ))
        }
        let id = MessageId(peerId: channelId, namespace: Namespaces.Message.Cloud, id: 1)
        lastId = id.id
        let (tags, globalTags) = tagsForStoreMessage(incoming: true, attributes: attributes, media: media, textEntities: nil, isPinned: false)
        messages.append(StoreMessage(
            id: id, customStableId: nil, globallyUniqueId: nil, groupingKey: nil, threadId: nil,
            timestamp: channelData.postTimestamp, flags: StoreMessageFlags(MessageFlags.Incoming), tags: tags, globalTags: globalTags, localTags: [],
            forwardInfo: nil, authorId: channelId, text: channelData.caption, attributes: attributes, media: media
        ))
    }

    if let sticker = channelData.sticker {
        var media: [Media] = []
        var text = ""
        if sticker.asEmoji {
            // `AccountContext.animatedEmojiStickers` reads the CloudAnimatedEmoji pack (id 0).
            let file = offlineDemoStickerFile(mediaBox: mediaBox, sticker: sticker, packReference: .animatedEmoji)
            let packId = ItemCollectionId(namespace: Namespaces.ItemCollection.CloudAnimatedEmoji, id: 0)
            var items = transaction.getItemCollectionItems(collectionId: packId).compactMap { $0 as? StickerPackItem }
            items.append(StickerPackItem(index: ItemCollectionItemIndex(index: Int32(items.count), id: file.fileId.id), file: file, indexKeys: [MemoryBuffer(data: sticker.emoji.data(using: .utf8) ?? Data())]))
            let info = StickerPackCollectionInfo(id: packId, flags: [.isOfficial], accessHash: 0, title: "Animated Emoji", shortName: "AnimatedEmojies", thumbnail: nil, thumbnailFileId: nil, immediateThumbnailData: nil, hash: 0, count: Int32(items.count))
            transaction.replaceItemCollections(namespace: packId.namespace, itemCollections: [(packId, info, items)])
            text = sticker.emoji
        } else {
            media = [offlineDemoStickerFile(mediaBox: mediaBox, sticker: sticker)]
        }
        let id = MessageId(peerId: channelId, namespace: Namespaces.Message.Cloud, id: 2)
        lastId = id.id
        let attributes: [MessageAttribute] = channelData.stickerViews > 0 ? [ViewCountMessageAttribute(count: Int(channelData.stickerViews))] : []
        let (tags, globalTags) = tagsForStoreMessage(incoming: true, attributes: attributes, media: media, textEntities: nil, isPinned: false)
        messages.append(StoreMessage(
            id: id, customStableId: nil, globallyUniqueId: nil, groupingKey: nil, threadId: nil,
            timestamp: channelData.postTimestamp + channelData.stickerDelay, flags: StoreMessageFlags(MessageFlags.Incoming), tags: tags, globalTags: globalTags, localTags: [],
            forwardInfo: nil, authorId: channelId, text: text, attributes: attributes, media: media
        ))
    }

    let _ = transaction.addMessages(messages, location: .InOrder)
    transaction.closeHistoryRange(peerId: channelId, threadId: nil, namespace: Namespaces.Message.Cloud, space: .everywhere, range: 1 ... (Int32.max - 1))
    transaction.resetIncomingReadStates([channelId: [Namespaces.Message.Cloud: .idBased(maxIncomingReadId: lastId, maxOutgoingReadId: lastId, maxKnownId: lastId, count: 0, markedUnread: false)]])
    transaction.updatePeerChatListInclusion(channelId, inclusion: .ifHasMessagesOrOneOf(groupId: .root, pinningIndex: nil, minTimestamp: nil))
}
