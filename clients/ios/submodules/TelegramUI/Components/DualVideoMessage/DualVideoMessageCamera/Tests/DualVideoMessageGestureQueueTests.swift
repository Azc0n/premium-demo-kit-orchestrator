import XCTest
import CoreGraphics
@testable import DualVideoMessageCamera

/// The chat's hold gesture can reach the screen before it is laid out (a lock requested before the press became a
/// recording locks it at presentation): what comes then waits, in order, and goes to the screen once it has a size.
final class DualVideoMessageGestureQueueTests: XCTestCase {
    func testKeepsOrder() {
        var queue = DualVideoMessageGestureQueue()
        queue.enqueue(.translation(CGPoint(x: 0.0, y: -20.0)))
        queue.enqueue(.lock)
        queue.enqueue(.end)
        XCTAssertEqual(queue.drain(), [.translation(CGPoint(x: 0.0, y: -20.0)), .lock, .end])
    }

    func testCoalescesTranslationsInARow() {
        var queue = DualVideoMessageGestureQueue()
        queue.enqueue(.translation(CGPoint(x: -10.0, y: 0.0)))
        queue.enqueue(.translation(CGPoint(x: -30.0, y: 0.0)))
        queue.enqueue(.cancelHeld)
        queue.enqueue(.translation(CGPoint(x: -40.0, y: 0.0)))
        XCTAssertEqual(queue.drain(), [.translation(CGPoint(x: -30.0, y: 0.0)), .cancelHeld, .translation(CGPoint(x: -40.0, y: 0.0))])
    }

    func testDrainEmptiesIt() {
        var queue = DualVideoMessageGestureQueue()
        queue.enqueue(.end)
        _ = queue.drain()
        XCTAssertEqual(queue.drain(), [])
    }
}
