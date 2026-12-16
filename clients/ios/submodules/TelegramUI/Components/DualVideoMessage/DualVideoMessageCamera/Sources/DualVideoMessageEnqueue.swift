import Foundation
import UIKit
import AVFoundation
import Display
import TelegramCore
import AccountContext
import MediaResources
import DualRoundVideoFile
import DualRoundVideoModel

/// Where `makeMessage` puts the file and its pictures: the account's media box (a test records the calls instead).
protocol DualVideoMessageResourceStore {
    func moveResourceData(id: EngineMediaResource.Id, fromTempPath: String)
    func storeResourceData(id: EngineMediaResource.Id, data: Data)
    func storeCachedRepresentation(resource: EngineMediaResource, representation: EngineMediaResourceRepresentation, data: Data)
}

private struct EngineResourceStore: DualVideoMessageResourceStore {
    let resources: TelegramEngine.Resources

    func moveResourceData(id: EngineMediaResource.Id, fromTempPath: String) {
        self.resources.moveResourceData(id: id, fromTempPath: fromTempPath)
    }

    func storeResourceData(id: EngineMediaResource.Id, data: Data) {
        self.resources.storeResourceData(id: id, data: data)
    }

    func storeCachedRepresentation(resource: EngineMediaResource, representation: EngineMediaResourceRepresentation, data: Data) {
        self.resources.storeCachedRepresentation(resource: resource, representation: representation, data: data)
    }
}

/// A recorded dual round video as a message: the side-by-side `.mp4` as a round video, its layout metadata in the
/// message's derived data (local: the chat on this device replays it to draw the message; nothing is sent to the
/// server but the file).
public enum DualVideoMessageEnqueue {
    public static func messageAttributes(metadata: DualRoundVideoMetadata, isViewOnce: Bool) -> [EngineMessage.Attribute] {
        var attributes: [EngineMessage.Attribute] = [
            DerivedDataMessageAttribute(data: [DualRoundVideoMetadata.derivedDataKey: EngineCodableEntry(data: metadata.encodedData())])
        ]
        if isViewOnce {
            attributes.append(AutoremoveTimeoutMessageAttribute(timeout: viewOnceTimeout, countdownBeginTime: nil))
        }
        return attributes
    }

    /// The message for a recorded file, off the main queue. The recorder's own file (`isFinished` false: a single part,
    /// untrimmed) is finished for sending first (`DualRoundVideoFileFinisher`: fast start), into a file of its own; should
    /// that fail, the recorder's file goes as it is. Then the drawn preview, then `makeMessage`. The file at `fileURL`
    /// stays where it is (its owner removes it). Nil when the file has no video track.
    public static func prepareMessage(context: AccountContext, fileURL: URL, isFinished: Bool, metadata: DualRoundVideoMetadata, isViewOnce: Bool) async -> EnqueueMessage? {
        var sentURL = fileURL
        var finishedURL: URL?
        if !isFinished {
            let url = fileURL.deletingLastPathComponent().appendingPathComponent("dual-round-\(UUID().uuidString).mp4")
            do {
                try await DualRoundVideoFileFinisher.finish(AVURLAsset(url: fileURL), timeRange: nil, to: url)
                sentURL = url
                finishedURL = url
            } catch {
                try? FileManager.default.removeItem(at: url)
            }
        }
        let previewImage = await DualRoundVideoPreviewImage.make(fileURL: sentURL, metadata: metadata)
        let message = self.makeMessage(context: context, fileURL: sentURL, metadata: metadata, previewImage: previewImage, isViewOnce: isViewOnce)
        if let finishedURL {
            // The media box has its copy.
            try? FileManager.default.removeItem(at: finishedURL)
        }
        return message
    }

    /// Puts a copy of the file at `fileURL` into the media box and builds the message; nil when the file has no video
    /// track. `previewImage` (`DualRoundVideoPreviewImage`, the message drawn at its start) is its thumbnail and the
    /// first frame the chat shows until the video plays: the file's own first frame is its two sides. The file itself
    /// stays where it is: the screen's preview plays it until the screen has gone, and its owner removes it then.
    /// (Should the copy fail, the file itself is moved in.)
    public static func makeMessage(context: AccountContext, fileURL: URL, metadata: DualRoundVideoMetadata, previewImage: UIImage?, isViewOnce: Bool) -> EnqueueMessage? {
        return self.makeMessage(resources: EngineResourceStore(resources: context.engine.resources), fileURL: fileURL, metadata: metadata, previewImage: previewImage, isViewOnce: isViewOnce)
    }

    static func makeMessage(resources: DualVideoMessageResourceStore, fileURL: URL, metadata: DualRoundVideoMetadata, previewImage: UIImage?, isViewOnce: Bool) -> EnqueueMessage? {
        let asset = AVURLAsset(url: fileURL)
        guard let track = asset.tracks(withMediaType: .video).first else {
            return nil
        }
        let naturalSize = track.naturalSize
        let dimensions = PixelDimensions(width: Int32(naturalSize.width.rounded()), height: Int32(naturalSize.height.rounded()))
        let fileSize = (try? FileManager.default.attributesOfItem(atPath: fileURL.path)[.size] as? NSNumber)?.int64Value

        // A clone on the same volume: no time, no space.
        var sourcePath = fileURL.path
        let copyURL = fileURL.deletingLastPathComponent().appendingPathComponent("send-\(Int64.random(in: 1 ... Int64.max)).mp4")
        if (try? FileManager.default.copyItem(at: fileURL, to: copyURL)) != nil {
            sourcePath = copyURL.path
        }
        let resource = LocalFileMediaResource(fileId: Int64.random(in: Int64.min ... Int64.max))
        resources.moveResourceData(id: EngineMediaResource.Id(resource.id), fromTempPath: sourcePath)

        var previewRepresentations: [TelegramMediaImageRepresentation] = []
        if let previewImage {
            let thumbnailResource = LocalFileMediaResource(fileId: Int64.random(in: Int64.min ... Int64.max))
            let pixelSize = CGSize(width: previewImage.size.width * previewImage.scale, height: previewImage.size.height * previewImage.scale)
            let thumbnailSize = pixelSize.aspectFitted(CGSize(width: 320.0, height: 320.0))
            if let thumbnailData = self.scaled(previewImage, to: thumbnailSize).jpegData(compressionQuality: 0.4) {
                resources.storeResourceData(id: EngineMediaResource.Id(thumbnailResource.id), data: thumbnailData)
                previewRepresentations.append(TelegramMediaImageRepresentation(dimensions: PixelDimensions(thumbnailSize), resource: thumbnailResource, progressiveSizes: [], immediateThumbnailData: nil, hasVideo: false, isPersonal: false))
            }
            if let firstFrameData = previewImage.jpegData(compressionQuality: 0.7) {
                resources.storeCachedRepresentation(resource: EngineMediaResource(resource), representation: CachedVideoFirstFrameRepresentation(), data: firstFrameData)
            }
        }

        let media = TelegramMediaFile(fileId: EngineMedia.Id(namespace: Namespaces.Media.LocalFile, id: Int64.random(in: Int64.min ... Int64.max)), partialReference: nil, resource: resource, previewRepresentations: previewRepresentations, videoThumbnails: [], immediateThumbnailData: nil, mimeType: "video/mp4", size: fileSize, attributes: [.FileName(fileName: "video.mp4"), .Video(duration: metadata.duration, size: dimensions, flags: [.instantRoundVideo], preloadSize: nil, coverTime: nil, videoCodec: nil)], alternativeRepresentations: [])
        return .message(text: "", attributes: self.messageAttributes(metadata: metadata, isViewOnce: isViewOnce), inlineStickers: [:], mediaReference: .standalone(media: media), threadId: nil, replyToMessageId: nil, replyToStoryId: nil, localGroupingKey: nil, correlationId: nil, bubbleUpEmojiOrStickersets: [])
    }

    private static func scaled(_ image: UIImage, to size: CGSize) -> UIImage {
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1.0
        return UIGraphicsImageRenderer(size: size, format: format).image { _ in
            image.draw(in: CGRect(origin: CGPoint(), size: size))
        }
    }
}
