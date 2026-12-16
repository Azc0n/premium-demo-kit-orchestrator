import XCTest
import TelegramCore
import DualRoundVideoModel
@testable import ChatListUI

/// A dual round video message's thumbnail is the message at its start drawn over its canvas on white: the chat list cuts
/// it to the shape the message starts in, so no white shows around a heart or a hexagon.
final class ChatListDualRoundVideoThumbnailTests: XCTestCase {
    private let heart = DualRoundVideoMetadata(hadDual: true, frame: .standard, duration: 2.0, initialState: DualRoundVideoState(mainCamera: .front, isDualEnabled: true), inputs: [DualRoundVideoTimedInput(time: 0.0, input: .setShape(.heart, animated: false))], reactions: [], flips: [])

    private func message(derivedData: [String: Data]?) -> EngineMessage {
        let peerId = EnginePeer.Id(namespace: Namespaces.Peer.CloudUser, id: EnginePeer.Id.Id._internalFromInt64Value(1))
        var attributes: [EngineMessage.Attribute] = []
        if let derivedData {
            attributes.append(DerivedDataMessageAttribute(data: derivedData.mapValues { EngineCodableEntry(data: $0) }))
        }
        return EngineMessage(stableId: 1, stableVersion: 0, id: EngineMessage.Id(peerId: peerId, namespace: Namespaces.Message.Cloud, id: 1), globallyUniqueId: nil, groupingKey: nil, groupInfo: nil, threadId: nil, timestamp: 0, flags: [], tags: [], globalTags: [], localTags: [], customTags: [], forwardInfo: nil, author: nil, text: "", attributes: attributes, media: [], peers: [:], associatedMessages: [:], associatedMessageIds: [], associatedMedia: [:], associatedThreadInfo: nil, associatedStories: [:])
    }

    func testADualMessagesThumbnailIsCutToTheShapeItStartsIn() throws {
        let size = CGSize(width: 40.0, height: 40.0)
        let message = self.message(derivedData: [DualRoundVideoMetadata.derivedDataKey: self.heart.encodedData()])
        let outline = try XCTUnwrap(chatListDualRoundVideoThumbnailOutline(message: message, size: size))
        let expected = self.heart.startOutline(inCanvas: CGRect(origin: CGPoint(), size: size))
        XCTAssertEqual(outline.boundingBoxOfPath, expected.boundingBoxOfPath)
        XCTAssertTrue(outline.contains(CGPoint(x: 20.0, y: 20.0)))
        // The canvas's corners and the heart's cleft are white in the thumbnail.
        XCTAssertFalse(outline.contains(CGPoint(x: 1.0, y: 1.0)))
        XCTAssertFalse(outline.contains(CGPoint(x: 39.0, y: 39.0)))
        let square = DualRoundVideoLayout.square(in: CGRect(origin: CGPoint(), size: size))
        let cleft = DualRoundVideoShape.heart.profile.radius(at: -.pi / 2.0)
        XCTAssertFalse(outline.contains(CGPoint(x: square.midX, y: square.midY - square.width / 2.0 * (cleft + 1.0) / 2.0)))
    }

    func testAnyOtherMessagesThumbnailIsLeftAsItIs() {
        let size = CGSize(width: 40.0, height: 40.0)
        XCTAssertNil(chatListDualRoundVideoThumbnailOutline(message: self.message(derivedData: nil), size: size), "a plain video")
        XCTAssertNil(chatListDualRoundVideoThumbnailOutline(message: self.message(derivedData: ["widgetStorage": self.heart.encodedData()]), size: size), "another derived data entry")
        XCTAssertNil(chatListDualRoundVideoThumbnailOutline(message: self.message(derivedData: [DualRoundVideoMetadata.derivedDataKey: Data("garbage".utf8)]), size: size), "an entry this build cannot read")
    }
}
