import Foundation
import CoreGraphics
import TelegramCore
import DualRoundVideoModel

/// The outline a dual round video message's thumbnail is cut to in a `size` box, nil for any other message. The
/// thumbnail is the message drawn at its start over its whole canvas, flattened onto white (outside the message's shape
/// it is white), so it is cut to the shape the message starts in, as the chat cuts the same picture. A layout entry this
/// build cannot read leaves the thumbnail as it is, as the chat then plays the message plain.
func chatListDualRoundVideoThumbnailOutline(message: EngineMessage, size: CGSize) -> CGPath? {
    for attribute in message.attributes {
        if let attribute = attribute as? DerivedDataMessageAttribute, let entry = attribute.data[DualRoundVideoMetadata.derivedDataKey] {
            return DualRoundVideoMetadata.decodeIfSupported(entry.data)?.startOutline(inCanvas: CGRect(origin: CGPoint(), size: size))
        }
    }
    return nil
}
