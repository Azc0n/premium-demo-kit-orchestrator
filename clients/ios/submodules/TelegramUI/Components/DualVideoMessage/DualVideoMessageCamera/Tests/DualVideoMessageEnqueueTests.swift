import Foundation
import XCTest
import CoreGraphics
import CoreMedia
import AVFoundation
import CoreVideo
import UIKit
import MediaResources
import TelegramCore
import DualRoundVideoModel
@testable import DualVideoMessageCamera

final class DualVideoMessageEnqueueTests: XCTestCase {
    private let metadata = DualRoundVideoMetadata(hadDual: true, frame: .standard, duration: 3.0, initialState: DualRoundVideoState(mainCamera: .front, isDualEnabled: true), inputs: [
        DualRoundVideoTimedInput(time: 0.4, input: .setShape(.heart, animated: true)),
        DualRoundVideoTimedInput(time: 1.0, input: .beginPipDrag),
        DualRoundVideoTimedInput(time: 1.1, input: .updatePipDrag(center: CGPoint(x: 0.3, y: 0.7))),
        DualRoundVideoTimedInput(time: 1.2, input: .endPipDrag(velocity: CGPoint(x: -1.0, y: 2.0)))
    ], reactions: [], flips: [])

    func testAttributesCarryDecodableMetadata() {
        let attributes = DualVideoMessageEnqueue.messageAttributes(metadata: self.metadata, isViewOnce: false)
        let derived = attributes.compactMap { $0 as? DerivedDataMessageAttribute }.first
        XCTAssertNotNil(derived)
        let data = derived?.data[DualRoundVideoMetadata.derivedDataKey]?.data ?? Data()
        XCTAssertEqual(DualRoundVideoMetadata.decodeIfSupported(data), self.metadata)
        XCTAssertFalse(attributes.contains { $0 is AutoremoveTimeoutMessageAttribute })
    }

    func testViewOnceAddsAutoremoveAttribute() {
        let attributes = DualVideoMessageEnqueue.messageAttributes(metadata: self.metadata, isViewOnce: true)
        let timers = attributes.compactMap { $0 as? AutoremoveTimeoutMessageAttribute }
        XCTAssertEqual(timers.count, 1)
        XCTAssertEqual(timers.first?.timeout, viewOnceTimeout)
    }

    /// The message shows the drawn preview (the compositor's first frame), not the file's first frame (its two sides);
    /// its size is the file's.
    func testMessageUsesDrawnPreviewAndFileSize() async throws {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("enqueue-test-\(UUID().uuidString).mp4")
        defer {
            try? FileManager.default.removeItem(at: url)
        }
        try await Self.writeBlueFile(to: url)
        let fileSize = try XCTUnwrap(FileManager.default.attributesOfItem(atPath: url.path)[.size] as? NSNumber).int64Value

        let preview = UIGraphicsImageRenderer(size: CGSize(width: 576.0, height: 576.0), format: Self.pointFormat()).image { context in
            UIColor.red.setFill()
            context.fill(CGRect(x: 0.0, y: 0.0, width: 576.0, height: 576.0))
        }
        let store = RecordingResourceStore()
        let message = DualVideoMessageEnqueue.makeMessage(resources: store, fileURL: url, metadata: self.metadata, previewImage: preview, isViewOnce: false)
        guard case let .message(_, _, _, mediaReference, _, _, _, _, _, _)? = message, let file = mediaReference?.media as? TelegramMediaFile else {
            XCTFail("no file message")
            return
        }
        let sizes: [PixelDimensions] = file.attributes.compactMap { attribute in
            if case let .Video(_, size, _, _, _, _) = attribute {
                return size
            }
            return nil
        }
        XCTAssertEqual(sizes, [PixelDimensions(width: 848, height: 848)])
        XCTAssertEqual(file.size, fileSize)
        XCTAssertEqual(store.moved.map(\.id), [EngineMediaResource.Id(file.resource.id)])
        for moved in store.moved {
            try? FileManager.default.removeItem(atPath: moved.path)
        }

        let thumbnail = try XCTUnwrap(file.previewRepresentations.first)
        let thumbnailData = try XCTUnwrap(store.stored[EngineMediaResource.Id(thumbnail.resource.id)])
        XCTAssertTrue(Self.isRed(thumbnailData), "the thumbnail is the drawn preview")

        XCTAssertEqual(store.cached.count, 1)
        let cached = try XCTUnwrap(store.cached.first)
        XCTAssertEqual(cached.resource, EngineMediaResource.Id(file.resource.id))
        XCTAssertTrue(cached.representation is CachedVideoFirstFrameRepresentation)
        XCTAssertTrue(Self.isRed(cached.data), "the first frame stored for the chat is the drawn preview")
    }

    /// A file without a video track makes no message: the builder returns nil and moves nothing into the media box. (The
    /// screen's report of it is not checked here.)
    func testAudioOnlyFileMakesNoMessage() throws {
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("enqueue-audio-\(UUID().uuidString).m4a")
        defer {
            try? FileManager.default.removeItem(at: url)
        }
        let settings: [String: Any] = [
            AVFormatIDKey: kAudioFormatMPEG4AAC,
            AVSampleRateKey: 44100.0,
            AVNumberOfChannelsKey: 1
        ]
        do {
            let file = try AVAudioFile(forWriting: url, settings: settings)
            let buffer = try XCTUnwrap(AVAudioPCMBuffer(pcmFormat: file.processingFormat, frameCapacity: 4410))
            buffer.frameLength = 4410
            try file.write(from: buffer)
        }
        XCTAssertTrue(FileManager.default.fileExists(atPath: url.path))

        let store = RecordingResourceStore()
        let message = DualVideoMessageEnqueue.makeMessage(resources: store, fileURL: url, metadata: self.metadata, previewImage: nil, isViewOnce: false)
        XCTAssertNil(message)
        XCTAssertTrue(store.moved.isEmpty, "nothing goes into the media box")
    }

    private static func pointFormat() -> UIGraphicsImageRendererFormat {
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1.0
        return format
    }

    /// The middle of a JPEG is red.
    private static func isRed(_ data: Data) -> Bool {
        guard let image = UIImage(data: data)?.cgImage else {
            return false
        }
        var pixel = [UInt8](repeating: 0, count: 4)
        guard let context = CGContext(data: &pixel, width: 1, height: 1, bitsPerComponent: 8, bytesPerRow: 4, space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else {
            return false
        }
        // The image's middle pixel, alone in the 1×1 bitmap.
        let width = CGFloat(image.width)
        let height = CGFloat(image.height)
        context.interpolationQuality = .none
        context.draw(image, in: CGRect(x: -width / 2.0, y: -height / 2.0, width: width, height: height))
        return pixel[0] > 200 && pixel[1] < 60 && pixel[2] < 60
    }

    /// An 848×848 file whose frames are blue, as the writer makes it.
    private static func writeBlueFile(to url: URL) async throws {
        let writer = try RoundVideoWriter(url: url, geometry: .standard, audio: false)
        for i in 0 ..< 3 {
            let deadline = Date().addingTimeInterval(5.0)
            while !writer.isReadyForVideo, Date() < deadline {
                try await Task.sleep(nanoseconds: 1_000_000)
            }
            let pool = try XCTUnwrap(writer.pixelBufferPool)
            var buffer: CVPixelBuffer?
            CVPixelBufferPoolCreatePixelBuffer(nil, pool, &buffer)
            let pixelBuffer = try XCTUnwrap(buffer)
            CVPixelBufferLockBaseAddress(pixelBuffer, [])
            let base = try XCTUnwrap(CVPixelBufferGetBaseAddress(pixelBuffer)).assumingMemoryBound(to: UInt8.self)
            let rowBytes = CVPixelBufferGetBytesPerRow(pixelBuffer)
            for y in 0 ..< CVPixelBufferGetHeight(pixelBuffer) {
                for x in 0 ..< CVPixelBufferGetWidth(pixelBuffer) {
                    // BGRA
                    let pixel = base + y * rowBytes + x * 4
                    pixel[0] = 255
                    pixel[1] = 0
                    pixel[2] = 0
                    pixel[3] = 255
                }
            }
            CVPixelBufferUnlockBaseAddress(pixelBuffer, [])
            writer.appendVideo(pixelBuffer, time: CMTime(value: CMTimeValue(i), timescale: 30), left: .front)
        }
        let written: URL? = await withCheckedContinuation { continuation in
            writer.finish { url in
                continuation.resume(returning: url)
            }
        }
        XCTAssertEqual(written, url)
    }
}

/// Records what `makeMessage` puts into the media box.
private final class RecordingResourceStore: DualVideoMessageResourceStore {
    var moved: [(id: EngineMediaResource.Id, path: String)] = []
    var stored: [EngineMediaResource.Id: Data] = [:]
    var cached: [(resource: EngineMediaResource.Id, representation: EngineMediaResourceRepresentation, data: Data)] = []

    func moveResourceData(id: EngineMediaResource.Id, fromTempPath: String) {
        self.moved.append((id, fromTempPath))
    }

    func storeResourceData(id: EngineMediaResource.Id, data: Data) {
        self.stored[id] = data
    }

    func storeCachedRepresentation(resource: EngineMediaResource, representation: EngineMediaResourceRepresentation, data: Data) {
        self.cached.append((resource.id, representation, data))
    }
}
