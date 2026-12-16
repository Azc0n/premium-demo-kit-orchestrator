import Foundation
import Postbox
import SwiftSignalKit

/// Server data of the QR code generator (Settings ▸ QR code), seeded into the offline demo account's
/// Postbox so the screen works with no network (see `TelegramOfflineDemo`):
/// - the animated emoji pack (the Unicode emoji the Emoji tab offers as background patterns),
/// - installed custom emoji packs (the custom emoji section of the same tab),
/// - the account's collectible gifts (the Gifts tab), each with a model, a pattern and a backdrop,
/// - the share-theme backdrops (the Colors tab).
/// Animations are TGS data supplied by the caller (the app bundles a number of animated emoji).
public struct OfflineDemoQrStudioData {
    public struct Animation {
        /// The Unicode emoji this animation stands for (the pack's index key), or a sticker name for gift parts.
        public let emoji: String
        public let name: String
        public let data: Data

        public init(emoji: String, name: String, data: Data) {
            self.emoji = emoji
            self.name = name
            self.data = data
        }
    }

    public struct Pack {
        public let title: String
        public let shortName: String
        public let emoji: [Animation]

        public init(title: String, shortName: String, emoji: [Animation]) {
            self.title = title
            self.shortName = shortName
            self.emoji = emoji
        }
    }

    public struct Gift {
        public let title: String
        public let number: Int32
        public let slug: String
        public let issued: Int32
        public let total: Int32
        public let model: Animation
        public let pattern: Animation
        public let backdropName: String
        public let backdropId: Int32
        public let innerColor: UInt32
        public let outerColor: UInt32
        public let patternColor: UInt32
        public let textColor: UInt32

        public init(title: String, number: Int32, slug: String, issued: Int32, total: Int32, model: Animation, pattern: Animation, backdropName: String, backdropId: Int32, innerColor: UInt32, outerColor: UInt32, patternColor: UInt32, textColor: UInt32) {
            self.title = title
            self.number = number
            self.slug = slug
            self.issued = issued
            self.total = total
            self.model = model
            self.pattern = pattern
            self.backdropName = backdropName
            self.backdropId = backdropId
            self.innerColor = innerColor
            self.outerColor = outerColor
            self.patternColor = patternColor
            self.textColor = textColor
        }
    }

    public struct Backdrop {
        public let id: Int32
        public let name: String
        public let centerColor: UInt32
        public let edgeColor: UInt32
        public let patternColor: UInt32
        public let textColor: UInt32

        public init(id: Int32, name: String, centerColor: UInt32, edgeColor: UInt32, patternColor: UInt32, textColor: UInt32) {
            self.id = id
            self.name = name
            self.centerColor = centerColor
            self.edgeColor = edgeColor
            self.patternColor = patternColor
            self.textColor = textColor
        }
    }

    /// A regular (non-collectible) gift on the profile: a sticker and its Stars price. Deletable from its sheet.
    public struct PlainGift {
        public let title: String
        public let sticker: Animation
        public let stars: Int64

        public init(title: String, sticker: Animation, stars: Int64) {
            self.title = title
            self.sticker = sticker
            self.stars = stars
        }
    }

    public let animatedEmoji: [Animation]
    public let packs: [Pack]
    public let gifts: [Gift]
    public let backdrops: [Backdrop]
    /// Regular gifts listed after the collectibles (the gift-deletion demo).
    public var plainGifts: [PlainGift] = []
    /// Index into `gifts` of the collectible shown as the account's emoji status (its backdrop and pattern
    /// then also dress the Settings header), or nil for no status.
    public let statusGiftIndex: Int?
    /// gifts: the first N own collectibles are pinned (they float around the avatar in the profile header).
    public var pinnedOwnGiftCount: Int = 0
    /// gifts: this plain gift can be upgraded (prepaid: the upgrade page's button reads "Confirm").
    public var upgradablePlainIndex: Int?
    /// gifts: the collectible an upgrade turns into (the reveal's final model, pattern and backdrop).
    public var upgradeResult: Gift?
    /// gifts: the profile opens on its Gifts tab; the own collectibles are the appearance screen's "My Gifts".
    public var giftsTabFirst = false
    /// gifts: a resale listing (the store screen of `resaleTitle`): each item copies the model, pattern and backdrop of
    /// `gifts[giftIndex]` with its own number and Stars price; `resaleCount` is the listed total.
    public struct ResaleItem {
        public let number: Int32
        public let stars: Int64
        public let giftIndex: Int

        public init(number: Int32, stars: Int64, giftIndex: Int) {
            self.number = number
            self.stars = stars
            self.giftIndex = giftIndex
        }
    }
    public var resaleTitle: String?
    public var resaleCount: Int32 = 0
    public var resaleItems: [ResaleItem] = []

    public init(animatedEmoji: [Animation], packs: [Pack], gifts: [Gift], backdrops: [Backdrop], statusGiftIndex: Int? = nil) {
        self.animatedEmoji = animatedEmoji
        self.packs = packs
        self.gifts = gifts
        self.backdrops = backdrops
        self.statusGiftIndex = statusGiftIndex
    }
}

/// Writes the QR generator's data into the demo account's Postbox. Runs inside the bootstrap transaction.
func seedOfflineDemoQrStudio(postbox: Postbox, transaction: Transaction, accountPeerId: PeerId, data: OfflineDemoQrStudioData) {
    var nextFileId: Int64 = 5_300_000_000_000_000
    func makeFile(_ animation: OfflineDemoQrStudioData.Animation, attributes: [TelegramMediaFileAttribute]) -> TelegramMediaFile {
        let resource = LocalFileMediaResource(fileId: Int64.random(in: Int64.min ... Int64.max))
        postbox.mediaBox.storeResourceData(resource.id, data: animation.data, synchronous: true)
        nextFileId += 1
        return TelegramMediaFile(
            fileId: MediaId(namespace: Namespaces.Media.CloudFile, id: nextFileId),
            partialReference: nil,
            resource: resource,
            previewRepresentations: [],
            videoThumbnails: [],
            immediateThumbnailData: nil,
            mimeType: "application/x-tgsticker",
            size: Int64(animation.data.count),
            attributes: [.FileName(fileName: "sticker.tgs"), .ImageSize(size: PixelDimensions(width: 512, height: 512))] + attributes,
            alternativeRepresentations: []
        )
    }

    // The animated emoji pack: `AccountContext.animatedEmojiStickers` reads it through `loadedStickerPack(.animatedEmoji)`.
    let animatedEmojiId = ItemCollectionId(namespace: Namespaces.ItemCollection.CloudAnimatedEmoji, id: 0)
    var animatedItems: [ItemCollectionItem] = []
    for (index, entry) in data.animatedEmoji.enumerated() {
        let file = makeFile(entry, attributes: [.Sticker(displayText: entry.emoji, packReference: .animatedEmoji, maskData: nil)])
        animatedItems.append(StickerPackItem(index: ItemCollectionItemIndex(index: Int32(index), id: file.fileId.id), file: file, indexKeys: [MemoryBuffer(data: entry.emoji.data(using: .utf8) ?? Data())]))
    }
    if !animatedItems.isEmpty {
        let info = StickerPackCollectionInfo(id: animatedEmojiId, flags: [.isOfficial], accessHash: 0, title: "Animated Emoji", shortName: "AnimatedEmojies", thumbnail: nil, thumbnailFileId: nil, immediateThumbnailData: nil, hash: 0, count: Int32(animatedItems.count))
        transaction.replaceItemCollections(namespace: animatedEmojiId.namespace, itemCollections: [(animatedEmojiId, info, animatedItems)])
    }

    // Installed custom emoji packs (the emoji keyboard lists `CloudEmojiPacks`).
    var packs: [(ItemCollectionId, ItemCollectionInfo, [ItemCollectionItem])] = []
    for (packIndex, pack) in data.packs.enumerated() {
        let id = ItemCollectionId(namespace: Namespaces.ItemCollection.CloudEmojiPacks, id: 7_100_000_000 + Int64(packIndex))
        let accessHash: Int64 = 1_000 + Int64(packIndex)
        var items: [ItemCollectionItem] = []
        for (index, entry) in pack.emoji.enumerated() {
            let file = makeFile(entry, attributes: [.CustomEmoji(isPremium: false, isSingleColor: false, alt: entry.emoji, packReference: .id(id: id.id, accessHash: accessHash))])
            transaction.storeMediaIfNotPresent(media: file)
            items.append(StickerPackItem(index: ItemCollectionItemIndex(index: Int32(index), id: file.fileId.id), file: file, indexKeys: [MemoryBuffer(data: entry.emoji.data(using: .utf8) ?? Data())]))
        }
        let info = StickerPackCollectionInfo(id: id, flags: [.isEmoji], accessHash: accessHash, title: pack.title, shortName: pack.shortName, thumbnail: nil, thumbnailFileId: (items.first as? StickerPackItem)?.file.fileId.id, immediateThumbnailData: nil, hash: 0, count: Int32(items.count))
        packs.append((id, info, items))
        TelegramOfflineDemo.emojiPackItems[pack.shortName.lowercased()] = zip(items, pack.emoji).compactMap { item, entry in
            (item as? StickerPackItem).map { (fileId: $0.file.fileId.id, alt: entry.emoji) }
        }
        for (item, entry) in zip(items, pack.emoji) {
            if let item = item as? StickerPackItem {
                // infinite_reactions: a pack item by its manifest name (reaction targets and scripted reactions)
                TelegramOfflineDemo.emojiPackItemNames[entry.name] = item.file.fileId.id
            }
        }
        TelegramOfflineDemo.emojiPackCollectionIds[pack.shortName.lowercased()] = id
    }
    if !packs.isEmpty {
        transaction.replaceItemCollections(namespace: Namespaces.ItemCollection.CloudEmojiPacks, itemCollections: packs)
    }

    // Share-theme backdrops (`engine.peers.shareThemeBackdrops()` reads this cache entry first).
    if !data.backdrops.isEmpty {
        let backdrops = data.backdrops.map { backdrop in
            TelegramShareThemeBackdrop(id: backdrop.id, name: backdrop.name, centerColor: Int32(bitPattern: backdrop.centerColor), edgeColor: Int32(bitPattern: backdrop.edgeColor), patternColor: Int32(bitPattern: backdrop.patternColor), textColor: Int32(bitPattern: backdrop.textColor))
        }
        if let entry = CodableEntry(CachedShareThemeBackdrops(hash: 1, backdrops: backdrops)) {
            transaction.putItemCacheEntry(id: cachedShareThemeBackdropsEntryId, entry: entry)
        }
    }

    // The account's collectible gifts (`ProfileGiftsContext` reads the cached profile gifts of the peer).
    if !data.gifts.isEmpty {
        let now = Int32(Date().timeIntervalSince1970)
        var gifts: [ProfileGiftsContext.State.StarGift] = []
        var walletGifts: [StarGift.UniqueGift] = []
        for (index, gift) in data.gifts.enumerated() {
            let built = offlineDemoUniqueGiftEntry(index: index, gift: gift, owner: accountPeerId, now: now, idBase: 6_200_000_000, pinned: index < data.pinnedOwnGiftCount, makeFile: makeFile)
            if index == data.statusGiftIndex, let user = transaction.getPeer(accountPeerId) as? TelegramUser {
                // The status references the files by id (`associatedMediaIds`), so they must be in the media table.
                transaction.storeMediaIfNotPresent(media: built.model)
                transaction.storeMediaIfNotPresent(media: built.pattern)
                let status = PeerEmojiStatus(content: .starGift(id: 6_200_000_000 + Int64(index), fileId: built.model.fileId.id, title: gift.title, slug: gift.slug, patternFileId: built.pattern.fileId.id, innerColor: Int32(bitPattern: gift.innerColor), outerColor: Int32(bitPattern: gift.outerColor), patternColor: Int32(bitPattern: gift.patternColor), textColor: Int32(bitPattern: gift.textColor)), expirationDate: nil)
                transaction.updatePeersInternal([user.withUpdatedEmojiStatus(status)], update: { _, updated in updated })
            }
            gifts.append(built.entry)
            if case let .unique(unique) = built.entry.gift {
                walletGifts.append(unique)
            }
        }
        TelegramOfflineDemo.walletGifts = walletGifts
        TelegramOfflineDemo.walletGiftsSignal.set(.single(walletGifts))
        if data.giftsTabFirst {
            // the appearance screen's "My Gifts" tiles (online: account.getCollectibleEmojiStatuses), the status gift first
            // The store's resale inventory and the contact's collection follow
            // the account inventory in the offline assets manifest.
            var ordered = data.upgradeResult == nil ? walletGifts : Array(walletGifts.prefix(29))
            if let statusIndex = data.statusGiftIndex, statusIndex < ordered.count {
                ordered.insert(ordered.remove(at: statusIndex), at: 0)
            }
            let items = ordered.compactMap { gift -> OrderedItemListEntry? in
                guard let entry = CodableEntry(RecentStarGiftItem(gift)) else {
                    return nil
                }
                return OrderedItemListEntry(id: RecentStarGiftItemId(gift.id).rawValue, contents: entry)
            }
            transaction.replaceOrderedItemListItems(collectionId: Namespaces.OrderedItemList.CloudUniqueStarGifts, items: items)
        }
        // gifts: the resale listing (answered by ResaleGiftsContextImpl offline)
        if let title = data.resaleTitle, !data.resaleItems.isEmpty {
            let resaleGiftId: Int64 = 5_250_000_000
            var listing: [StarGift.UniqueGift] = []
            for (index, item) in data.resaleItems.enumerated() where item.giftIndex < walletGifts.count {
                let source = walletGifts[item.giftIndex]
                listing.append(StarGift.UniqueGift(
                    id: 7_000_000_000 + Int64(index),
                    giftId: resaleGiftId,
                    title: title,
                    number: item.number,
                    slug: "\(title.replacingOccurrences(of: " ", with: ""))-\(item.number)",
                    owner: .peerId(accountPeerId),
                    attributes: source.attributes,
                    availability: StarGift.UniqueGift.Availability(issued: 14_500, total: 15_000),
                    giftAddress: nil,
                    resellAmounts: [CurrencyAmount(amount: StarsAmount(value: item.stars, nanos: 0), currency: .stars)],
                    resellForTonOnly: false,
                    releasedBy: nil,
                    valueAmount: nil,
                    valueCurrency: nil,
                    valueUsdAmount: nil,
                    flags: [],
                    themePeerId: nil,
                    peerColor: nil,
                    hostPeerId: nil,
                    minOfferStars: nil,
                    craftChancePermille: nil
                ))
            }
            var storeFile: TelegramMediaFile?
            for attribute in listing.first?.attributes ?? [] {
                if case let .model(_, file, _, _) = attribute {
                    storeFile = file
                }
            }
            if let storeFile {
                let minStars = data.resaleItems.map { $0.stars }.min()
                TelegramOfflineDemo.resaleGift = StarGift.Gift(id: resaleGiftId, title: title, file: storeFile, price: 0, convertStars: 0, availability: StarGift.Gift.Availability(remains: 0, total: 15_000, resale: Int64(max(data.resaleCount, Int32(listing.count))), minResaleStars: minStars), soldOut: nil, flags: [], upgradeStars: nil, releasedBy: nil, perUserLimit: nil, lockedUntilDate: nil, auctionSlug: nil, auctionGiftsPerRound: nil, auctionStartDate: nil, upgradeVariantsCount: nil, background: nil)
                TelegramOfflineDemo.resaleListings[resaleGiftId] = listing
                // the context's count must be the list's (the store lays out `count` items; the listed total is the
                // gift's availability.resale, its subtitle)
                TelegramOfflineDemo.resaleCount = Int32(listing.count)
            }
        }
        // gifts: the upgrade preview's sample attributes (the reveal rolls through them) and the upgrade's result
        var previewAttributes: [StarGift.UniqueGift.Attribute] = []
        // A collectible only cycles through models from its own collection.
        let matchingModels = walletGifts.filter { $0.title == data.upgradeResult?.title }
        for gift in matchingModels.isEmpty ? walletGifts : matchingModels {
            previewAttributes.append(contentsOf: gift.attributes)
        }
        if let result = data.upgradeResult {
            let built = offlineDemoUniqueGiftEntry(index: 90, gift: result, owner: accountPeerId, now: now, idBase: 6_200_000_000, pinned: false, makeFile: makeFile)
            transaction.storeMediaIfNotPresent(media: built.model)
            transaction.storeMediaIfNotPresent(media: built.pattern)
            if case let .unique(unique) = built.entry.gift {
                previewAttributes.append(contentsOf: unique.attributes)
                TelegramOfflineDemo.giftUpgradeResult = { reference in
                    return ProfileGiftsContext.State.StarGift(
                        gift: .unique(unique),
                        reference: reference,
                        fromPeer: nil,
                        date: now,
                        text: nil,
                        entities: nil,
                        nameHidden: false,
                        savedToProfile: true,
                        pinnedToTop: false,
                        convertStars: nil,
                        canUpgrade: false,
                        canExportDate: nil,
                        upgradeStars: nil,
                        transferStars: nil,
                        canTransferDate: nil,
                        canResaleDate: nil,
                        collectionIds: nil,
                        prepaidUpgradeHash: nil,
                        upgradeSeparate: false,
                        dropOriginalDetailsStars: nil,
                        number: nil,
                        isRefunded: false,
                        canCraftAt: nil
                    )
                }
            }
        }
        if !previewAttributes.isEmpty {
            TelegramOfflineDemo.giftUpgradePreview = StarGiftUpgradePreview(attributes: previewAttributes, prices: [], nextPrices: [])
        }
        // Regular gifts: `.generic` with no availability (that is what makes them deletable), sent by the first
        // contact. They go in second place, among the collectibles, so that deleting one makes the cards around it
        // glide into the gap (the gift-deletion clip).
        let sender = transaction.getContactPeerIds().sorted().first.flatMap { transaction.getPeer($0) }.flatMap(EnginePeer.init)
        var plainGifts: [ProfileGiftsContext.State.StarGift] = []
        for (index, plain) in data.plainGifts.enumerated() {
            let file = makeFile(plain.sticker, attributes: [.Sticker(displayText: "", packReference: nil, maskData: nil)])
            let upgradable = index == data.upgradablePlainIndex
            let gift = StarGift.Gift(id: 5_300_000_000 + Int64(index), title: plain.title, file: file, price: plain.stars, convertStars: max(1, plain.stars * 4 / 5), availability: upgradable ? StarGift.Gift.Availability(remains: 500, total: 15_000, resale: 0, minResaleStars: nil) : nil, soldOut: nil, flags: [], upgradeStars: upgradable ? 25 : nil, releasedBy: nil, perUserLimit: nil, lockedUntilDate: nil, auctionSlug: nil, auctionGiftsPerRound: nil, auctionStartDate: nil, upgradeVariantsCount: nil, background: nil)
            plainGifts.append(ProfileGiftsContext.State.StarGift(
                gift: .generic(gift),
                reference: .peer(peerId: accountPeerId, id: 6_300_000_000 + Int64(index)),
                fromPeer: sender,
                date: now - Int32(data.gifts.count + index + 1) * 86_400,
                text: nil,
                entities: nil,
                nameHidden: false,
                savedToProfile: true,
                pinnedToTop: false,
                convertStars: max(1, plain.stars * 4 / 5),
                canUpgrade: upgradable,
                canExportDate: nil,
                upgradeStars: upgradable ? 25 : nil,
                transferStars: nil,
                canTransferDate: nil,
                canResaleDate: nil,
                collectionIds: nil,
                prepaidUpgradeHash: nil,
                upgradeSeparate: false,
                dropOriginalDetailsStars: nil,
                number: nil,
                isRefunded: false,
                canCraftAt: nil
            ))
        }
        if data.upgradeResult != nil && data.gifts.count >= 47 {
            gifts = Array(gifts.prefix(29))
            gifts.insert(contentsOf: plainGifts, at: min(7, gifts.count))
            seedOfflineDemoCollections(transaction: transaction, peerId: accountPeerId, gifts: gifts, groups: [
                ("Electric Purple", [1, 8, 11]), ("Plush Pepe", [1, 12, 13, 14]), ("Helmets", [0, 3, 24, 25])
            ])
        } else {
            gifts.insert(contentsOf: plainGifts, at: min(1, gifts.count))
        }
        if let entry = CodableEntry(CachedProfileGifts(gifts: gifts, count: Int32(gifts.count), notificationsEnabled: nil)) {
            transaction.putItemCacheEntry(id: giftsEntryId(peerId: accountPeerId, collectionId: nil), entry: entry)
        }
        // The profile shows its Gifts tab only for a cached gift count (the server's `users.getFullUser` answer).
        transaction.updatePeerCachedData(peerIds: Set([accountPeerId]), update: { _, cachedData -> CachedPeerData? in
            var updated = ((cachedData as? CachedUserData) ?? CachedUserData()).withUpdatedStarGiftsCount(Int32(gifts.count))
            if data.giftsTabFirst {
                updated = updated.withUpdatedMainProfileTab(.gifts)
            }
            return updated
        })
    }
}

/// The demo's answer to `contacts.exportNoPaidMessagesToken` (the QR generator's "remove fee" pill): a fresh
/// token on every call, encoded as `https://t.me/<username>?free=<token>` — the link form the app parses — so
/// the code sweeps to the new matrix exactly as it does online. A temporary token expires in 60 s, the pill's
/// default fuse (`QrStudioCodeState.lifetime`), so the fuse visibly burns down within a clip; the real server's
/// lifetime may differ. Answered after a short delay, like a round trip.
func offlineDemoNoPaidMessagesToken(account: Account, temporary: Bool) -> Signal<ExportedNoPaidMessagesToken?, NoError> {
    let network = account.network
    return account.postbox.transaction { transaction -> String? in
        return (transaction.getPeer(account.peerId) as? TelegramUser)?.addressName
    }
    |> delay(0.35, queue: Queue.mainQueue())
    |> map { username -> ExportedNoPaidMessagesToken? in
        let alphabet = Array("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789")
        let token = String((0 ..< 16).map { _ in alphabet.randomElement()! })
        let url = "https://t.me/\(username ?? "")?free=\(token)"
        return ExportedNoPaidMessagesToken(token: token, url: url, expires: temporary ? network.getApproximateRemoteTimestamp() + 60 : nil)
    }
}

/// One collectible of a peer's profile: the unique gift, its reference and the two sticker files it is made of.
private func offlineDemoUniqueGiftEntry(index: Int, gift: OfflineDemoQrStudioData.Gift, owner: PeerId, now: Int32, idBase: Int64, pinned: Bool, makeFile: (OfflineDemoQrStudioData.Animation, [TelegramMediaFileAttribute]) -> TelegramMediaFile) -> (entry: ProfileGiftsContext.State.StarGift, model: TelegramMediaFile, pattern: TelegramMediaFile) {
    let model = makeFile(gift.model, [.Sticker(displayText: "", packReference: nil, maskData: nil)])
    let pattern = makeFile(gift.pattern, [.Sticker(displayText: "", packReference: nil, maskData: nil)])
    // Use the same sample rates as PromoDemoGifts on Android. The store index is unrelated to rarity.
    let unique = StarGift.UniqueGift(
        id: idBase + Int64(index),
        giftId: 5_200_000_000 + Int64(index),
        title: gift.title,
        number: gift.number,
        slug: gift.slug,
        owner: .peerId(owner),
        attributes: [
            .model(name: gift.model.name, file: model, rarity: .permille(15), crafted: false),
            .pattern(name: gift.pattern.name, file: pattern, rarity: .permille(20)),
            .backdrop(name: gift.backdropName, id: gift.backdropId, innerColor: Int32(bitPattern: gift.innerColor), outerColor: Int32(bitPattern: gift.outerColor), patternColor: Int32(bitPattern: gift.patternColor), textColor: Int32(bitPattern: gift.textColor), rarity: .permille(12)),
        ],
        availability: StarGift.UniqueGift.Availability(issued: gift.issued, total: gift.total),
        giftAddress: nil,
        resellAmounts: nil,
        resellForTonOnly: false,
        releasedBy: nil,
        valueAmount: nil,
        valueCurrency: nil,
        valueUsdAmount: nil,
        flags: [],
        themePeerId: nil,
        peerColor: nil,
        hostPeerId: nil,
        minOfferStars: nil,
        craftChancePermille: nil
    )
    let entry = ProfileGiftsContext.State.StarGift(
        gift: .unique(unique),
        reference: .peer(peerId: owner, id: unique.id),
        fromPeer: nil,
        date: now - Int32(index + 1) * 86_400,
        text: nil,
        entities: nil,
        nameHidden: false,
        savedToProfile: true,
        pinnedToTop: pinned,
        convertStars: nil,
        canUpgrade: false,
        canExportDate: nil,
        upgradeStars: nil,
        transferStars: nil,
        canTransferDate: nil,
        canResaleDate: nil,
        collectionIds: nil,
        prepaidUpgradeHash: nil,
        upgradeSeparate: false,
        dropOriginalDetailsStars: nil,
        number: nil,
        isRefunded: false,
        canCraftAt: nil
    )
    return (entry, model, pattern)
}

/// A contact's collectibles, the first `pinnedCount` of them pinned so the profile header floats them around the
/// avatar (`PeerInfoGiftsCoverComponent` shows the pinned unique gifts, up to 12). `idBase` keeps the gift and file
/// ids apart from the account's own. Runs inside the bootstrap transaction, after the peer exists.
func seedOfflineDemoProfileGifts(postbox: Postbox, transaction: Transaction, peerId: PeerId, gifts: [OfflineDemoQrStudioData.Gift], pinnedCount: Int, statusGiftSlug: String? = nil, idBase: Int64) {
    guard !gifts.isEmpty else {
        return
    }
    var nextFileId: Int64 = idBase * 1_000
    func makeFile(_ animation: OfflineDemoQrStudioData.Animation, attributes: [TelegramMediaFileAttribute]) -> TelegramMediaFile {
        let resource = LocalFileMediaResource(fileId: Int64.random(in: Int64.min ... Int64.max))
        postbox.mediaBox.storeResourceData(resource.id, data: animation.data, synchronous: true)
        nextFileId += 1
        return TelegramMediaFile(
            fileId: MediaId(namespace: Namespaces.Media.CloudFile, id: nextFileId),
            partialReference: nil,
            resource: resource,
            previewRepresentations: [],
            videoThumbnails: [],
            immediateThumbnailData: nil,
            mimeType: "application/x-tgsticker",
            size: Int64(animation.data.count),
            attributes: [.FileName(fileName: "sticker.tgs"), .ImageSize(size: PixelDimensions(width: 512, height: 512))] + attributes,
            alternativeRepresentations: []
        )
    }
    let now = Int32(Date().timeIntervalSince1970)
    var entries: [ProfileGiftsContext.State.StarGift] = []
    for (index, gift) in gifts.enumerated() {
        let built = offlineDemoUniqueGiftEntry(index: index, gift: gift, owner: peerId, now: now, idBase: idBase, pinned: index < pinnedCount, makeFile: makeFile)
        transaction.storeMediaIfNotPresent(media: built.model)
        transaction.storeMediaIfNotPresent(media: built.pattern)
        entries.append(built.entry)
        if gift.slug == statusGiftSlug, let user = transaction.getPeer(peerId) as? TelegramUser {
            // Worn as the status: the header takes the gift's backdrop colours and pattern (no `profileColor` needed).
            let status = PeerEmojiStatus(content: .starGift(id: idBase + Int64(index), fileId: built.model.fileId.id, title: gift.title, slug: gift.slug, patternFileId: built.pattern.fileId.id, innerColor: Int32(bitPattern: gift.innerColor), outerColor: Int32(bitPattern: gift.outerColor), patternColor: Int32(bitPattern: gift.patternColor), textColor: Int32(bitPattern: gift.textColor)), expirationDate: nil)
            transaction.updatePeersInternal([user.withUpdatedEmojiStatus(status)], update: { _, updated in updated })
        }
    }
    if gifts.first?.slug == "SnoopCigar-187" && entries.count >= 12 {
        seedOfflineDemoCollections(transaction: transaction, peerId: peerId, gifts: entries, groups: [
            ("Snoop Dogg", [1, 12, 0, 2, 13]), ("Pepe", [3, 4, 5]), ("Indigo", [6, 7, 8, 9, 10, 11])
        ])
    }
    if let entry = CodableEntry(CachedProfileGifts(gifts: entries, count: Int32(entries.count), notificationsEnabled: nil)) {
        transaction.putItemCacheEntry(id: giftsEntryId(peerId: peerId, collectionId: nil), entry: entry)
    }
    transaction.updatePeerCachedData(peerIds: Set([peerId]), update: { _, cachedData -> CachedPeerData? in
        return ((cachedData as? CachedUserData) ?? CachedUserData()).withUpdatedStarGiftsCount(Int32(entries.count))
    })
}
