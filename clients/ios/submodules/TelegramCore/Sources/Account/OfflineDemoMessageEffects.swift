import Foundation
import Postbox

/// effects (pipeline/clips/effects): the message effects the send-options screen, its effect bar and picker and the
/// chat's effect replay read, seeded into the `availableMessageEffects` item cache at bootstrap (offline nobody
/// answers `messages.getAvailableEffects`). An emoji effect = its icon TGS (`effectSticker`, the bar's and the grid's
/// cell) + the full-screen TGS (`effectAnimation`); a premium sticker effect = the sticker TGS with its full-screen
/// effect as the sticker's video thumbnail (no `effectAnimation`: that is what lists it under "Message Effects").
/// Set by the profile loader (TelegramUI, profile `messageEffects.manifest`) before the bootstrap.
public struct OfflineDemoMessageEffect {
    public var id: Int64
    public var emoticon: String
    public var isPremium: Bool
    public var isSticker: Bool
    /// The bar / grid cell (emoji) or the sticker itself (sticker effect): TGS data.
    public var stickerData: Data
    /// The full-screen effect: TGS data.
    public var effectData: Data

    public init(id: Int64, emoticon: String, isPremium: Bool, isSticker: Bool, stickerData: Data, effectData: Data) {
        self.id = id
        self.emoticon = emoticon
        self.isPremium = isPremium
        self.isSticker = isSticker
        self.stickerData = stickerData
        self.effectData = effectData
    }
}

public extension TelegramOfflineDemo {
    /// effects: the seeded message effects in the server's order (the bar shows the first ones).
    static var messageEffects: [OfflineDemoMessageEffect] = []
    /// effects: each seeded effect's cell file id (its `effectSticker`), by effect id — the picker's items are keyed by
    /// it (script targets effectPicker.item / .sticker).
    static var messageEffectFileIds: [Int64: Int64] = [:]
}

private func offlineDemoEffectResource(mediaBox: MediaBox, data: Data) -> LocalFileMediaResource {
    let resource = LocalFileMediaResource(fileId: Int64.random(in: Int64.min ... Int64.max), size: Int64(data.count))
    mediaBox.storeResourceData(resource.id, data: data, synchronous: true)
    return resource
}

private func offlineDemoEffectFile(mediaBox: MediaBox, data: Data, emoji: String, videoThumbnails: [TelegramMediaFile.VideoThumbnail] = []) -> TelegramMediaFile {
    return TelegramMediaFile(
        fileId: MediaId(namespace: Namespaces.Media.CloudFile, id: Int64.random(in: 1 ... Int64.max)),
        partialReference: nil,
        resource: offlineDemoEffectResource(mediaBox: mediaBox, data: data),
        previewRepresentations: [],
        videoThumbnails: videoThumbnails,
        immediateThumbnailData: nil,
        mimeType: "application/x-tgsticker",
        size: Int64(data.count),
        attributes: [
            .FileName(fileName: "sticker.tgs"),
            .Sticker(displayText: emoji, packReference: nil, maskData: nil),
            .ImageSize(size: PixelDimensions(width: 512, height: 512)),
            .Animated
        ],
        alternativeRepresentations: []
    )
}

/// Writes `TelegramOfflineDemo.messageEffects` into the item cache (a no-op without them).
func offlineDemoSeedMessageEffects(transaction: Transaction, postbox: Postbox) {
    let effects = TelegramOfflineDemo.messageEffects
    guard !effects.isEmpty else {
        return
    }
    let mediaBox = postbox.mediaBox
    var items: [AvailableMessageEffects.MessageEffect] = []
    for effect in effects {
        if effect.isSticker {
            let thumbnail = TelegramMediaFile.VideoThumbnail(dimensions: PixelDimensions(width: 512, height: 512), resource: offlineDemoEffectResource(mediaBox: mediaBox, data: effect.effectData))
            let sticker = offlineDemoEffectFile(mediaBox: mediaBox, data: effect.stickerData, emoji: effect.emoticon, videoThumbnails: [thumbnail])
            items.append(AvailableMessageEffects.MessageEffect(id: effect.id, isPremium: effect.isPremium, emoticon: effect.emoticon, staticIcon: nil, effectSticker: TelegramMediaFile.Accessor(sticker), effectAnimation: nil))
            TelegramOfflineDemo.messageEffectFileIds[effect.id] = sticker.fileId.id
        } else {
            let icon = offlineDemoEffectFile(mediaBox: mediaBox, data: effect.stickerData, emoji: effect.emoticon)
            let animation = offlineDemoEffectFile(mediaBox: mediaBox, data: effect.effectData, emoji: effect.emoticon)
            items.append(AvailableMessageEffects.MessageEffect(id: effect.id, isPremium: effect.isPremium, emoticon: effect.emoticon, staticIcon: nil, effectSticker: TelegramMediaFile.Accessor(icon), effectAnimation: TelegramMediaFile.Accessor(animation)))
            TelegramOfflineDemo.messageEffectFileIds[effect.id] = icon.fileId.id
        }
    }
    _internal_setCachedAvailableMessageEffects(transaction: transaction, availableMessageEffects: AvailableMessageEffects(hash: 1, messageEffects: items))
}
