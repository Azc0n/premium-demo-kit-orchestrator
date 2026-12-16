import XCTest
import CoreGraphics
@testable import DualVideoMessageCamera

/// The recording screen lays its bottom controls out in the chat's input row: the row of the panel's buttons, which
/// keeps the panel's side insets, not the panel's frame, which is the window's width.
final class DualVideoMessageInputRowTests: XCTestCase {
    func testRunsFromTheAttachButtonToTheVideoButton() {
        // A 402 pt phone: the attach button 26 pt in, the video button's right edge 26 pt from the right.
        let row = DualVideoMessageCameraScreen.Host.inputRow(
            attachButton: CGRect(x: 26.0, y: 806.0, width: 40.0, height: 40.0),
            field: CGRect(x: 72.0, y: 806.0, width: 258.0, height: 40.0),
            videoButtonCenter: CGPoint(x: 356.0, y: 826.0)
        )
        XCTAssertEqual(row, CGRect(x: 26.0, y: 806.0, width: 350.0, height: 40.0))
    }

    func testStartsAtTheFieldWithoutAnAttachButton() {
        let row = DualVideoMessageCameraScreen.Host.inputRow(
            attachButton: nil,
            field: CGRect(x: 26.0, y: 806.0, width: 304.0, height: 40.0),
            videoButtonCenter: CGPoint(x: 356.0, y: 826.0)
        )
        XCTAssertEqual(row, CGRect(x: 26.0, y: 806.0, width: 350.0, height: 40.0))
    }

    func testIsOnTheVideoButtonUnderATallField() {
        // A field of three lines: the attach pill and the field are taller, the video button stays at the bottom.
        let row = DualVideoMessageCameraScreen.Host.inputRow(
            attachButton: CGRect(x: 26.0, y: 762.0, width: 40.0, height: 84.0),
            field: CGRect(x: 72.0, y: 762.0, width: 258.0, height: 84.0),
            videoButtonCenter: CGPoint(x: 356.0, y: 826.0)
        )
        XCTAssertEqual(row, CGRect(x: 26.0, y: 806.0, width: 350.0, height: 40.0))
    }
}
