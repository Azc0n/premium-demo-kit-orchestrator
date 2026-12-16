import Foundation
import UIKit
import AsyncDisplayKit
import Display
import PeerInfoScreen

/// emoji_status, stage 2 (DECISIONS 59, iOS): the group's member list (the video chat's stand-in, DECISIONS 60 not in
/// this pass) and the loop's return to Settings by the app's own pop instead of the finisher's 30-frame dissolve.
///
/// - `profileScroll {by, duration, easing, wait}`: the profile on top scrolls `by` pt (default 140: the product's own
///   rest point of a collapsed header, `PeerInfoScreenNode.scrollViewWillEndDragging`) over `duration` s (default 0.4,
///   `easing` one of the runner's, default easeInOut) by setting its scroll view's offset every display frame, so the
///   screen's own scroll handling collapses the header into the bar as under a finger (no finger, no ring: DECISIONS
///   16). A profile opened from the chat's title is lent to the expansion transition until that spring rests (~0.77 s
///   after the push starts); meanwhile `PeerInfoScreenNode.scrollViewDidScroll` puts every offset back
///   (`isLentToExpansion` / `contentOffsetWhenLent` — the stage-1 takes' scroll at 15.78 s and finger drag were
///   swallowed so). The clock therefore starts on the first frame whose offset stays; `wait` s (default 1.0) after the
///   beat the command gives up (logged).
/// - `selectRootTab {tab: "settings" | "chats"}`: the root tab bar selects the tab under the screens pushed above it,
///   so the closing `open settings` beat pops straight onto Settings (the pop's bottom screen and its bar transition
///   are the selected tab's from the first frame; selecting after the pop began would morph the Chats bar). The tab
///   bar is off the window then, where Core Animation would hold the switch's own animations (the new screen's 0.1 s
///   fade and scale, the old one's scale, the old node's removal when the fade ends) and start them on the pop's first
///   frames: they are removed and the old screen's node goes now. It also arms
///   `PeerInfoScreenImpl.demoImmediateOffWindowUpdates`, so the own status's reset lays Settings out at once while it is
///   off the window (else its 0.3 s spring — the duck shrinking, the star growing — would play on the pop's first
///   frames). Schedule it under a transition: the switch displays the tab's screen synchronously (a main-thread stall
///   that 13.2's render-server push hides).
final class OfflineDemoProfileScroll: NSObject {
    private static var current: OfflineDemoProfileScroll?

    private weak var runner: OfflineDemoScriptRunner?
    private weak var scrollView: UIScrollView?
    private let by: CGFloat
    private let duration: Double
    private let easing: OfflineDemoFinger.Easing
    private let deadline: Double
    private var startOffset: CGFloat = 0.0
    private var startTime: Double?
    private var heldFrames = 0
    private var link: CADisplayLink?

    private init(runner: OfflineDemoScriptRunner, scrollView: UIScrollView, by: CGFloat, duration: Double, easing: OfflineDemoFinger.Easing, deadline: Double) {
        self.runner = runner
        self.scrollView = scrollView
        self.by = by
        self.duration = duration
        self.easing = easing
        self.deadline = deadline
        super.init()
    }

    static func start(runner: OfflineDemoScriptRunner, scrollView: UIScrollView, by: CGFloat, duration: Double, easing: OfflineDemoFinger.Easing, wait: Double) {
        self.current?.stop()
        let driver = OfflineDemoProfileScroll(runner: runner, scrollView: scrollView, by: by, duration: duration, easing: easing, deadline: runner.now + wait)
        let link = CADisplayLink(target: driver, selector: #selector(OfflineDemoProfileScroll.tick(_:)))
        if #available(iOS 15.0, *) {
            link.preferredFrameRateRange = CAFrameRateRange(minimum: 60.0, maximum: 60.0, preferred: 60.0)
        }
        link.add(to: .main, forMode: .common)
        driver.link = link
        self.current = driver
    }

    private func stop() {
        self.link?.invalidate()
        self.link = nil
        if OfflineDemoProfileScroll.current === self {
            OfflineDemoProfileScroll.current = nil
        }
    }

    @objc private func tick(_ link: CADisplayLink) {
        guard let runner = self.runner, let scrollView = self.scrollView else {
            self.stop()
            return
        }
        // the clip time of the frame this tick draws
        let clip = link.targetTimestamp - (CACurrentMediaTime() - runner.now)
        guard let startTime = self.startTime else {
            if scrollView.window != nil {
                // one frame's step from where the list rests (at least a quarter point, so the profile sees a change);
                // while the expansion holds the profile's views the screen puts the offset back at once
                let current = scrollView.contentOffset.y
                var step = self.by * CGFloat(self.easing.apply(1.0 / (60.0 * self.duration)))
                if abs(step) < 0.25 {
                    step = self.by < 0.0 ? -0.25 : 0.25
                }
                // the expansion has returned the profile's views: the screen keeps offsets from now on (11-15 take:
                // the probe below never matched — the scroll view rounds offsets to the screen's pixels, 1/3 pt)
                let released = (runner.targets.topController as? PeerInfoScreenImpl).map { !$0.demoIsLentToExpansion } ?? false
                if released {
                    self.startOffset = current
                    self.startTime = clip - 1.0 / 60.0
                    runner.log("command profileScroll: started at \(String(format: "%.3f", clip)) after \(self.heldFrames) held frames (released), offset \(Int(current.rounded())) -> \(Int((current + self.by).rounded())) over \(self.duration) s")
                    return
                }
                let first = current + step
                scrollView.setContentOffset(CGPoint(x: scrollView.contentOffset.x, y: first), animated: false)
                if abs(scrollView.contentOffset.y - first) < 0.5 {
                    self.startOffset = current
                    self.startTime = clip - 1.0 / 60.0
                    runner.log("command profileScroll: started at \(String(format: "%.3f", clip)) after \(self.heldFrames) held frames, offset \(Int(current.rounded())) -> \(Int((current + self.by).rounded())) over \(self.duration) s")
                    return
                }
            }
            self.heldFrames += 1
            if self.heldFrames % 20 == 1, let profile = runner.targets.topController as? PeerInfoScreenImpl {
                // diagnostic (11-15): why the offset does not stay
                runner.log("profileScroll wait \(self.heldFrames): window \(scrollView.window != nil), lent \(profile.demoIsLentToExpansion), same view \(profile.demoScrollView === scrollView), offset \(String(format: "%.2f", scrollView.contentOffset.y))")
            }
            if clip > self.deadline {
                runner.log("command profileScroll: the profile kept its offset for \(self.heldFrames) frames, given up at \(String(format: "%.3f", clip))")
                self.stop()
            }
            return
        }
        guard scrollView.window != nil else {
            runner.log("command profileScroll: the profile left the window at \(String(format: "%.3f", clip))")
            self.stop()
            return
        }
        let progress = min(1.0, max(0.0, (clip - startTime) / self.duration))
        let y = self.startOffset + self.by * CGFloat(self.easing.apply(progress))
        scrollView.setContentOffset(CGPoint(x: scrollView.contentOffset.x, y: y), animated: false)
        if progress >= 1.0 {
            runner.log("command profileScroll: done at \(String(format: "%.3f", clip)), offset \(Int(scrollView.contentOffset.y.rounded()))")
            self.stop()
        }
    }
}

extension OfflineDemoScriptRunner {
    /// `profileScroll` (see `OfflineDemoProfileScroll`).
    func demoProfileScroll(_ params: [String: OfflineDemoScript.JSONValue]) {
        guard let profile = self.targets.topController as? PeerInfoScreenImpl, let scrollView = profile.demoScrollView else {
            self.log("command profileScroll: no profile on top")
            return
        }
        let by = CGFloat(params["by"]?.doubleValue ?? 140.0)
        let duration = max(1.0 / 60.0, params["duration"]?.doubleValue ?? 0.4)
        let easing = OfflineDemoFinger.Easing(rawValue: params["easing"]?.stringValue ?? "easeInOut") ?? .easeInOut
        let wait = params["wait"]?.doubleValue ?? 1.0
        self.log("command profileScroll: by \(Int(by.rounded())) over \(duration) s (\(easing.rawValue)), from \(Int(scrollView.contentOffset.y.rounded()))")
        OfflineDemoProfileScroll.start(runner: self, scrollView: scrollView, by: by, duration: duration, easing: easing, wait: wait)
    }

    /// `selectRootTab` (see `OfflineDemoProfileScroll`'s note).
    func demoSelectRootTab(_ params: [String: OfflineDemoScript.JSONValue]) {
        let tab = params["tab"]?.stringValue ?? "settings"
        PeerInfoScreenImpl.demoImmediateOffWindowUpdates = true
        guard let root = self.targets.topController?.navigationController as? TelegramRootController, let tabs = root.rootTabController else {
            self.log("command selectRootTab: no root tab bar")
            return
        }
        let wanted: Int?
        switch tab {
        case "chats", "chatList":
            wanted = tabs.controllers.firstIndex(where: { $0 === root.chatListController })
        default:
            wanted = tabs.controllers.firstIndex(where: { $0 === root.accountSettingsController })
        }
        guard let index = wanted else {
            self.log("command selectRootTab: no \(tab) tab")
            return
        }
        let before = tabs.selectedIndex
        let previous = tabs.currentController
        if before != index {
            tabs.selectedIndex = index
            if let current = tabs.currentController, current !== previous {
                // TabBarControllerImpl.updateSelectedIndex's switch animations ("opacity" / "transform.scale" keys of
                // Display's animateAlpha / animateScale) and its commit (the old node leaves when the fade ends)
                current.view.layer.removeAnimation(forKey: "opacity")
                current.view.layer.removeAnimation(forKey: "transform.scale")
                if let previous {
                    previous.view.layer.removeAnimation(forKey: "transform.scale")
                    if previous.displayNode.supernode != nil && previous.displayNode.supernode === current.displayNode.supernode {
                        previous.displayNode.removeFromSupernode()
                    }
                }
            }
        }
        self.log("command selectRootTab \(tab): index \(before) -> \(index), on window: \(tabs.view.window != nil)")
    }
}
