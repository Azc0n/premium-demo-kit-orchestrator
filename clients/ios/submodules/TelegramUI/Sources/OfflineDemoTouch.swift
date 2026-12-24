import Foundation
import UIKit
import ObjectiveC

/// A fabricated finger for the script autopilot (`OfflineDemoScriptRunner`): a real `UITouch` driven through the
/// application's own touches event, the way KIF does, so the app's gesture recognizers and controls see it exactly as
/// a touch from the screen (highlight, `ContextGesture` long press, scroll-view pans, knobs).
///
/// UIKit keeps the setters private; they are called through their `IMP`s, which needs no Objective-C shim. Verified on
/// the iOS 27.0 simulator (Xcode 27.1): `UITouch` answers `setWindow:`, `setView:`, `setPhase:`, `setTapCount:`,
/// `setTimestamp:`, `_setLocationInWindow:resetPrevious:`, `_setIsFirstTouchForView:`, `_setPathIndex:`,
/// `_setPathIdentity:`, `_setType:`, `_setSenderID:`, `_setEdgeType:`, `_setIsTapToClick:` and `_setHIDEvent:` (the
/// lower-case `_setHidEvent:` of older KIF is gone, as are `setGestureView:` and `_setPreviousLocationInWindow:`);
/// `-[UIApplication _touchesEvent]` returns the process's `UITouchesEvent`, which answers `_clearTouches`,
/// `_addTouch:forDelayedDelivery:` and `_setTimestamp:`. No HID event is needed: a tap selects a table row, a 0.5 s
/// hold fires `UILongPressGestureRecognizer`, a UIButton fires `.touchUpInside` and a drag scrolls a scroll view.
/// Anything missing is listed in `missingSelectors` and logged by the runner; the touch then degrades silently, so
/// check that list first when a beat does nothing.
final class OfflineDemoSyntheticTouch {
    private typealias SetPointBool = @convention(c) (AnyObject, Selector, CGPoint, Bool) -> Void
    private typealias SetObject = @convention(c) (AnyObject, Selector, AnyObject?) -> Void
    private typealias SetInt = @convention(c) (AnyObject, Selector, Int) -> Void
    private typealias SetUInt = @convention(c) (AnyObject, Selector, UInt) -> Void
    private typealias SetUInt64 = @convention(c) (AnyObject, Selector, UInt64) -> Void
    private typealias SetBool = @convention(c) (AnyObject, Selector, Bool) -> Void
    private typealias SetDouble = @convention(c) (AnyObject, Selector, Double) -> Void
    private typealias Call = @convention(c) (AnyObject, Selector) -> Void
    private typealias SetObjectBool = @convention(c) (AnyObject, Selector, AnyObject, Bool) -> Void

    /// Private selectors this process does not answer (filled in by the first touch).
    private(set) static var missingSelectors: [String] = []
    private static var didProbe = false

    let touch: UITouch
    let window: UIWindow
    private(set) var location: CGPoint
    private(set) var phase: UITouch.Phase = .began
    /// The view hit at the touch-down point, for the log.
    private(set) var hitView: UIView?

    private static func implementation(_ object: AnyObject, _ name: String) -> (IMP, Selector)? {
        let selector = NSSelectorFromString(name)
        guard object.responds(to: selector), let imp = class_getMethodImplementation(type(of: object), selector) else {
            if !missingSelectors.contains(name) {
                missingSelectors.append(name)
            }
            return nil
        }
        return (imp, selector)
    }

    init(at point: CGPoint, in window: UIWindow) {
        self.touch = UITouch()
        self.window = window
        self.location = point
        let touch = self.touch as AnyObject
        if let (imp, selector) = Self.implementation(touch, "setWindow:") {
            unsafeBitCast(imp, to: SetObject.self)(touch, selector, window)
        }
        if let (imp, selector) = Self.implementation(touch, "_setLocationInWindow:resetPrevious:") {
            unsafeBitCast(imp, to: SetPointBool.self)(touch, selector, point, true)
        }
        if let (imp, selector) = Self.implementation(touch, "setTapCount:") {
            unsafeBitCast(imp, to: SetUInt.self)(touch, selector, 1)
        }
        if let (imp, selector) = Self.implementation(touch, "setPhase:") {
            unsafeBitCast(imp, to: SetInt.self)(touch, selector, UITouch.Phase.began.rawValue)
        }
        if let (imp, selector) = Self.implementation(touch, "_setIsFirstTouchForView:") {
            unsafeBitCast(imp, to: SetBool.self)(touch, selector, true)
        }
        let view = window.hitTest(point, with: nil)
        self.hitView = view
        if let (imp, selector) = Self.implementation(touch, "setView:") {
            unsafeBitCast(imp, to: SetObject.self)(touch, selector, view)
        }
        if let (imp, selector) = Self.implementation(touch, "_setPathIndex:") {
            unsafeBitCast(imp, to: SetInt.self)(touch, selector, 1)
        }
        if let (imp, selector) = Self.implementation(touch, "_setPathIdentity:") {
            unsafeBitCast(imp, to: SetInt.self)(touch, selector, 2)
        }
        if let (imp, selector) = Self.implementation(touch, "_setType:") {
            // UITouchTypeDirect
            unsafeBitCast(imp, to: SetInt.self)(touch, selector, 0)
        }
        if let (imp, selector) = Self.implementation(touch, "_setSenderID:") {
            // The sender id KIF uses (https://github.com/kif-framework/KIF/issues/1197).
            unsafeBitCast(imp, to: SetUInt64.self)(touch, selector, 0x0acefade00000002)
        }
        self.updateTimestamp()
        Self.didProbe = true
    }

    private func updateTimestamp() {
        let touch = self.touch as AnyObject
        if let (imp, selector) = Self.implementation(touch, "setTimestamp:") {
            unsafeBitCast(imp, to: SetDouble.self)(touch, selector, ProcessInfo.processInfo.systemUptime)
        }
    }

    private func setPhase(_ phase: UITouch.Phase) {
        self.phase = phase
        let touch = self.touch as AnyObject
        if let (imp, selector) = Self.implementation(touch, "setPhase:") {
            unsafeBitCast(imp, to: SetInt.self)(touch, selector, phase.rawValue)
        }
    }

    /// The touch goes through `UIApplication.sendEvent` as the only touch of the process's touches event.
    private func send() {
        let application = UIApplication.shared
        guard let event = application.perform(NSSelectorFromString("_touchesEvent"))?.takeUnretainedValue() else {
            if !Self.missingSelectors.contains("_touchesEvent") {
                Self.missingSelectors.append("_touchesEvent")
            }
            return
        }
        let eventObject = event as AnyObject
        if let (imp, selector) = Self.implementation(eventObject, "_clearTouches") {
            unsafeBitCast(imp, to: Call.self)(eventObject, selector)
        }
        if let (imp, selector) = Self.implementation(eventObject, "_setTimestamp:") {
            unsafeBitCast(imp, to: SetDouble.self)(eventObject, selector, ProcessInfo.processInfo.systemUptime)
        }
        if let (imp, selector) = Self.implementation(eventObject, "_addTouch:forDelayedDelivery:") {
            unsafeBitCast(imp, to: SetObjectBool.self)(eventObject, selector, self.touch, false)
        }
        if let event = event as? UIEvent {
            application.sendEvent(event)
        }
    }

    /// Finger down (the phase set by `init`).
    func begin() {
        self.updateTimestamp()
        self.send()
    }

    func move(to point: CGPoint) {
        self.location = point
        let touch = self.touch as AnyObject
        if let (imp, selector) = Self.implementation(touch, "_setLocationInWindow:resetPrevious:") {
            unsafeBitCast(imp, to: SetPointBool.self)(touch, selector, point, false)
        }
        self.updateTimestamp()
        self.setPhase(.moved)
        self.send()
    }

    func end() {
        guard self.phase != .ended && self.phase != .cancelled else {
            return
        }
        self.updateTimestamp()
        self.setPhase(.ended)
        self.send()
    }

    func cancel() {
        guard self.phase != .ended && self.phase != .cancelled else {
            return
        }
        self.updateTimestamp()
        self.setPhase(.cancelled)
        self.send()
    }
}

/// A finger's choreography on the runner's clock: down at `start`, the path's moves as their times come, up at
/// `end`. Times are clip seconds.
final class OfflineDemoFinger {
    enum Easing: String {
        case linear
        case easeIn
        case easeOut
        case easeInOut
        /// no_ads: a fling — a short quadratic run-up (the first 20 %), then a long decay, velocity continuous.
        case fling

        func apply(_ t: Double) -> Double {
            let t = max(0.0, min(1.0, t))
            switch self {
            case .fling:
                // a run-up from a third of the top speed (the first frame already moves), then a long decay
                let u = t < 0.15 ? 0.35 * t + (0.65 / 0.3) * t * t : t - 0.04875
                return 1.0 - pow(1.0 - u / 0.95125, 3.5)
            case .linear:
                return t
            case .easeIn:
                return t * t * t
            case .easeOut:
                return 1.0 - pow(1.0 - t, 3.0)
            case .easeInOut:
                return t < 0.5 ? 4.0 * t * t * t : 1.0 - pow(-2.0 * t + 2.0, 3.0) / 2.0
            }
        }
    }

    let touch: OfflineDemoSyntheticTouch
    let start: Double
    let end: Double
    private let from: CGPoint
    private let to: CGPoint?
    private let moveStart: Double
    private let moveEnd: Double
    private let easing: Easing
    private var move: OfflineDemoMotion.Track?
    private(set) var isDone = false
    var keepDown = false
    var completion: (() -> Void)?

    /// A tap or a hold: down at `start`, up at `start + hold`.
    init(touch: OfflineDemoSyntheticTouch, start: Double, hold: Double) {
        self.touch = touch
        self.start = start
        self.end = start + hold
        self.from = touch.location
        self.to = nil
        self.moveStart = start
        self.moveEnd = start
        self.easing = .linear
    }

    /// A drag: down at `start`, the finger moves from its point to `to` between `start + settle` and
    /// `start + settle + duration` along `easing`, and lifts `release` seconds after it stops (a still finger lifts
    /// without a fling).
    init(touch: OfflineDemoSyntheticTouch, start: Double, to: CGPoint, duration: Double, easing: Easing, move: OfflineDemoMotion.Track? = nil, settle: Double = 0.05, release: Double = 0.05) {
        self.touch = touch
        self.start = start
        self.from = touch.location
        self.to = to
        self.moveStart = start + settle
        self.moveEnd = start + settle + max(duration, 1.0 / 60.0)
        self.end = self.moveEnd + release
        self.easing = easing
        self.move = move
    }

    /// Advances the finger to `time` (clip seconds): sends the moves due and the lift.
    func advance(to time: Double) {
        guard !self.isDone else {
            return
        }
        if let to = self.to, time >= self.moveStart {
            let fraction = (time - self.moveStart) / (self.moveEnd - self.moveStart)
            let progress = self.move?.value(fraction) ?? self.easing.apply(fraction)
            let point = CGPoint(x: self.from.x + (to.x - self.from.x) * CGFloat(progress), y: self.from.y + (to.y - self.from.y) * CGFloat(progress))
            if point != self.touch.location || time < self.moveEnd {
                self.touch.move(to: point)
            }
        }
        if time >= self.end {
            if !self.keepDown { self.touch.end() }
            self.isDone = true
            self.completion?()
        }
    }

    func cancel() {
        guard !self.isDone else {
            return
        }
        self.touch.cancel()
        self.isDone = true
    }
}
