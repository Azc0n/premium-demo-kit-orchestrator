import XCTest
import AVFoundation
import CoreMedia
import DualRoundVideoModel
@testable import DualVideoMessageCamera

private final class HeldAudioSessionHost: DualCameraAudioSessionHost {
    var completions: [() -> Void] = []
    func activate(allowsOtherAudio: Bool, completion: @escaping () -> Void) {
        self.completions.append(completion)
    }
    func deactivate() {}
}

private final class CountingDelegate: DualCameraSourceDelegate {
    var interruptions = 0
    func cameraSource(_ source: DualCameraSource, didOutputVideo sampleBuffer: CMSampleBuffer, camera: DualCameraPosition) {}
    func cameraSource(_ source: DualCameraSource, didOutputAudio sampleBuffer: CMSampleBuffer) {}
    func cameraSourceWasInterrupted(_ source: DualCameraSource) {
        self.interruptions += 1
    }
}

/// Counts its starts (the simulator has no cameras, so a real session's state says nothing).
private final class CountingSession: AVCaptureSession {
    private(set) var startCount = 0
    private var didStart = false
    override var isRunning: Bool {
        return self.didStart
    }
    override func startRunning() {
        self.startCount += 1
        self.didStart = true
    }
    override func stopRunning() {
        self.didStart = false
    }
}

@available(iOS 17.0, *)
final class AVDualCameraSourceTests: XCTestCase {
    func testFormatWithOnlyFasterRatesIsNotUsable() {
        XCTAssertFalse(AVDualCameraSource.supportsFixed30([(min: 60.0, max: 60.0)]))
        XCTAssertFalse(AVDualCameraSource.supportsFixed30([(min: 120.0, max: 120.0), (min: 60.0, max: 60.0)]))
    }

    func testFormatWithARangeAroundThirtyIsUsable() {
        XCTAssertTrue(AVDualCameraSource.supportsFixed30([(min: 1.0, max: 30.0)]))
        XCTAssertTrue(AVDualCameraSource.supportsFixed30([(min: 30.0, max: 30.0)]))
        XCTAssertTrue(AVDualCameraSource.supportsFixed30([(min: 1.0, max: 120.0)]))
        XCTAssertTrue(AVDualCameraSource.supportsFixed30([(min: 60.0, max: 60.0), (min: 15.0, max: 30.0)]))
    }

    func testFormatWithOnlySlowerRatesIsNotUsable() {
        XCTAssertFalse(AVDualCameraSource.supportsFixed30([(min: 1.0, max: 24.0)]))
    }

    func testOwnSessionInterruptionIsForwardedOncePerNotification() {
        let source = AVDualCameraSource(audio: false, audioSessionHost: HeldAudioSessionHost(), session: CountingSession())
        let delegate = CountingDelegate()
        source.delegate = delegate
        NotificationCenter.default.post(name: AVCaptureSession.wasInterruptedNotification, object: source.session)
        XCTAssertEqual(delegate.interruptions, 1)
    }

    func testOwnSessionRuntimeErrorIsForwardedOncePerNotification() {
        let source = AVDualCameraSource(audio: false, audioSessionHost: HeldAudioSessionHost(), session: CountingSession())
        let delegate = CountingDelegate()
        source.delegate = delegate
        NotificationCenter.default.post(name: AVCaptureSession.runtimeErrorNotification, object: source.session)
        XCTAssertEqual(delegate.interruptions, 1)
    }

    func testForeignSessionInterruptionIsNotForwarded() {
        let source = AVDualCameraSource(audio: false, audioSessionHost: HeldAudioSessionHost(), session: CountingSession())
        let delegate = CountingDelegate()
        source.delegate = delegate
        let foreign = AVCaptureSession()
        NotificationCenter.default.post(name: AVCaptureSession.wasInterruptedNotification, object: foreign)
        NotificationCenter.default.post(name: AVCaptureSession.runtimeErrorNotification, object: foreign)
        XCTAssertEqual(delegate.interruptions, 0)
    }

    func testStopBeforeTheActivationCompletesDoesNotStartTheSession() {
        let host = HeldAudioSessionHost()
        let session = CountingSession()
        let source = AVDualCameraSource(audio: true, audioSessionHost: host, session: session)
        source.startRunning()
        source.stopRunning()
        source.sessionQueue.sync {}
        XCTAssertEqual(host.completions.count, 1)
        host.completions.first?()
        source.sessionQueue.sync {}
        XCTAssertEqual(session.startCount, 0)
    }

    func testActivationCompletionStartsTheSessionOnceWhenNotStopped() {
        let host = HeldAudioSessionHost()
        let session = CountingSession()
        let source = AVDualCameraSource(audio: true, audioSessionHost: host, session: session)
        source.startRunning()
        source.sessionQueue.sync {}
        XCTAssertEqual(session.startCount, 0)
        host.completions.first?()
        source.sessionQueue.sync {}
        XCTAssertEqual(session.startCount, 1)
    }

    func testStaleActivationAfterStopAndStartDoesNotStartTheSession() {
        let host = HeldAudioSessionHost()
        let session = CountingSession()
        let source = AVDualCameraSource(audio: true, audioSessionHost: host, session: session)
        source.startRunning()
        source.stopRunning()
        source.startRunning()
        source.sessionQueue.sync {}
        XCTAssertEqual(host.completions.count, 2)
        host.completions[0]()
        source.sessionQueue.sync {}
        XCTAssertEqual(session.startCount, 0)
        host.completions[1]()
        source.sessionQueue.sync {}
        XCTAssertEqual(session.startCount, 1)
    }
}
