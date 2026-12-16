import Foundation
import UIKit
import QuartzCore
import ObjectiveC
import TelegramCore

/// Offline promo demo (script key `maxFrameRate`, ported 2026-11-25 from the Nov Demos 13.3.1 tree where it removed the
/// simulator's mixed-cadence holds): the app runs its animations at most at this rate, as Telegram does on a 60 Hz iPhone.
/// The iPhone 18 Pro simulator otherwise composites at up to 120 Hz while main-thread list animations reach it at ~90 Hz
/// and Core Animation at 120 Hz, at mixed phases; a 60 fps recording of that cannot show every motion evenly (half steps,
/// then double steps), and the main thread commits twice as often as a 60 Hz phone would. Clamps what the app asks for:
/// `UIScreen.maximumFramesPerSecond`, `CADisplayLink.preferredFrameRateRange` / `preferredFramesPerSecond` and
/// `CAAnimation.preferredFrameRateRange`. Installed once, before the first window, only with the demo flag.
private var offlineDemoFrameRateCapInstalled = false

func offlineDemoInstallFrameRateCap(_ maximum: Float) {
    guard TelegramOfflineDemo.isEnabled, maximum > 0, !offlineDemoFrameRateCapInstalled else {
        return
    }
    offlineDemoFrameRateCapInstalled = true
    typealias RangeSetter = @convention(c) (AnyObject, Selector, CAFrameRateRange) -> Void
    typealias IntSetter = @convention(c) (AnyObject, Selector, Int) -> Void
    typealias IntGetter = @convention(c) (AnyObject, Selector) -> Int
    // 2026-11-26: a clamped range must stay valid for Core Animation (min <= preferred <= max, min > 0): the first
    // version produced ranges CADisplayLink rejects with an exception (UISwitch's AnimationKit spring, last_seen A).
    // A range already within the cap passes unchanged; any other becomes (min(its minimum, cap) or the cap, cap, cap).
    func clamp(_ range: CAFrameRateRange) -> CAFrameRateRange {
        if range.maximum > 0.0 && range.maximum < maximum - 0.5 && range.maximum < 25.0 {
            return range
        }
        // Strict lock to (maximum, maximum, maximum): prevents both 120 Hz aliasing AND 30 Hz drops under load,
        // and satisfies CoreAnimation's invariant 0 < minimum <= preferred <= maximum.
        return CAFrameRateRange(minimum: maximum, maximum: maximum, preferred: maximum)
    }
    let lockedRange = CAFrameRateRange(minimum: maximum, maximum: maximum, preferred: maximum)
    func swizzleRange(_ cls: AnyClass, _ name: String) {
        let selector = NSSelectorFromString(name)
        guard let method = class_getInstanceMethod(cls, selector) else {
            NSLog("OfflineDemo: no %@ on %@", name, NSStringFromClass(cls))
            return
        }
        let original = unsafeBitCast(method_getImplementation(method), to: RangeSetter.self)
        let block: @convention(block) (AnyObject, CAFrameRateRange) -> Void = { object, range in
            original(object, selector, clamp(range))
        }
        method_setImplementation(method, imp_implementationWithBlock(block))
    }
    if #available(iOS 15.0, *) {
        swizzleRange(CADisplayLink.self, "setPreferredFrameRateRange:")
        swizzleRange(CAAnimation.self, "setPreferredFrameRateRange:")
        // Lock EVERY CADisplayLink at registration time (fixes SharedDisplayLinkDriver skipping setPreferredFrameRateRange
        // when UIScreen.maximumFramesPerSecond is already clamped to 60).
        typealias AddToRunLoop = @convention(c) (AnyObject, Selector, RunLoop, NSString) -> Void
        let addRunLoopSel = #selector(CADisplayLink.add(to:forMode:))
        if let method = class_getInstanceMethod(CADisplayLink.self, addRunLoopSel) {
            let original = unsafeBitCast(method_getImplementation(method), to: AddToRunLoop.self)
            let block: @convention(block) (AnyObject, RunLoop, NSString) -> Void = { object, runLoop, mode in
                if let link = object as? CADisplayLink {
                    link.preferredFrameRateRange = lockedRange
                }
                original(object, addRunLoopSel, runLoop, mode)
            }
            method_setImplementation(method, imp_implementationWithBlock(block))
        }
        // Lock EVERY standard CAAnimation (UIKit transitions, springs, glass morphs, keyframes) added to any CALayer
        // so CoreAnimation never runs at 120 Hz while CADisplayLink runs at 60 Hz.
        // Always mutate a fresh copy (never mutate `anim` in place — QuartzCore passes frozen/immutable CAAnimations
        // during view teardown such as UIVisualEffectView dealloc -> CA::Layer::remove_sublayer).
        typealias AddAnim = @convention(c) (AnyObject, Selector, CAAnimation, NSString?) -> Void
        let addAnimSel = #selector(CALayer.add(_:forKey:))
        if let method = class_getInstanceMethod(CALayer.self, addAnimSel) {
            let original = unsafeBitCast(method_getImplementation(method), to: AddAnim.self)
            let orderOutKey = kCAOnOrderOut as NSString
            let block: @convention(block) (AnyObject, CAAnimation, NSString?) -> Void = { object, anim, key in
                if key !== orderOutKey && key != orderOutKey {
                    let cls: AnyClass = type(of: anim)
                    if cls === CABasicAnimation.self || cls === CASpringAnimation.self || cls === CAKeyframeAnimation.self || cls === CAAnimationGroup.self {
                        let cur = anim.preferredFrameRateRange
                        if cur.maximum == 0.0 || cur.maximum > maximum || cur.minimum < maximum {
                            if let copy = anim.copy() as? CAAnimation {
                                copy.preferredFrameRateRange = lockedRange
                                original(object, addAnimSel, copy, key)
                                return
                            }
                        }
                    }
                }
                original(object, addAnimSel, anim, key)
            }
            method_setImplementation(method, imp_implementationWithBlock(block))
        }
    }
    let fpsSelector = NSSelectorFromString("setPreferredFramesPerSecond:")
    if let method = class_getInstanceMethod(CADisplayLink.self, fpsSelector) {
        let original = unsafeBitCast(method_getImplementation(method), to: IntSetter.self)
        let block: @convention(block) (AnyObject, Int) -> Void = { object, value in
            original(object, fpsSelector, value <= 0 ? Int(maximum) : min(value, Int(maximum)))
        }
        method_setImplementation(method, imp_implementationWithBlock(block))
    }
    let maxSelector = NSSelectorFromString("maximumFramesPerSecond")
    if let method = class_getInstanceMethod(UIScreen.self, maxSelector) {
        let original = unsafeBitCast(method_getImplementation(method), to: IntGetter.self)
        let block: @convention(block) (AnyObject) -> Int = { object in
            return min(original(object, maxSelector), Int(maximum))
        }
        method_setImplementation(method, imp_implementationWithBlock(block))
    }
    NSLog("OfflineDemo: animations capped at %.0f Hz", maximum)
}
