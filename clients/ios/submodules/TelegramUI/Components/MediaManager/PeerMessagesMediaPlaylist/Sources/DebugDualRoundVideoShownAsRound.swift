import Foundation
import TelegramCore
import DualRoundVideoModel

#if DEBUG
/// Video message v2, DEBUG builds only (the user's call, 2026-12-10). The server keeps `round_message` only for a square
/// video of side <= 640, so its copy of a dual round video message (848x848) comes back a plain video, which the chat
/// draws in a video bubble and the media playlist does not play. Until the server raises the limit, a DEBUG build shows
/// a message that carries a valid dual layout entry (the sending device's own copy) as the round video it was sent as:
/// its file gets the round flag back. Applied where the chat builds its message entries and where the playlist makes
/// its items; nothing is stored.
public func debugDualRoundVideoShownAsRound(_ message: EngineRawMessage) -> EngineRawMessage {
    guard let attribute = message.attributes.first(where: { $0 is DerivedDataMessageAttribute }) as? DerivedDataMessageAttribute, let entry = attribute.data[DualRoundVideoMetadata.derivedDataKey], DualRoundVideoMetadata.decodeIfSupported(entry.data) != nil else {
        return message
    }
    var updated = false
    let media = message.media.map { media -> EngineRawMedia in
        guard let file = media as? TelegramMediaFile else {
            return media
        }
        var attributes = file.attributes
        for i in 0 ..< attributes.count {
            if case let .Video(duration, size, flags, preloadSize, coverTime, videoCodec) = attributes[i], !flags.contains(.instantRoundVideo) {
                var flags = flags
                flags.insert(.instantRoundVideo)
                attributes[i] = .Video(duration: duration, size: size, flags: flags, preloadSize: preloadSize, coverTime: coverTime, videoCodec: videoCodec)
                updated = true
            }
        }
        return updated ? file.withUpdatedAttributes(attributes) : file
    }
    return updated ? message.withUpdatedMedia(media) : message
}
#endif
