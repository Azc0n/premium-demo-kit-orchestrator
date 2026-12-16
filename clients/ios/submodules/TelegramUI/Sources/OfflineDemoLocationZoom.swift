import Foundation
import UIKit
import Display
import AsyncDisplayKit
import TelegramCore
import LocationUI

/// business_location, stage 2 (pipeline/review-2026-11-09/DECISIONS.md item 26), script key `zoomTransition`: the
/// Location screen opened from a profile's location row grows out of the row's map thumbnail and, when its close
/// button is touched, shrinks back into it, while the profile under it dims — the old clip's After Effects move, made
/// by the app. The product's modal card (it slides up over a scaled profile on a black backdrop, which turned the
/// status bar white-on-black for the whole hold) is not used.
///
/// How: `PeerInfoScreen.openLocation` hands the controller it was about to push to `LocationViewController
/// .offlineDemoPush`; this class presents it over the root window instead (`present(in: .window(.root))`: the profile
/// stays live and unscaled under it, the status bar keeps its style) and drives one progress `p` from a display link:
///  - the card's rectangle goes linearly in `p` from the thumbnail's to the whole screen, its corner radius from
///    `thumbRadius` to `cornerRadius`, by way of `peakRadius` when that is set (a mask on the screen's layer, in the
///    scaled layer's own coordinates);
///  - inside the card the screen is scaled by `lerp(fromScale, 1, p)` about the map's centre (where the pin stands),
///    and that point travels linearly from the thumbnail's centre to its own place;
///  - the profile is covered by black at `dim * p`;
///  - a picture of the thumbnail lies over the card until `p = thumbFade` (the first frames in, the last ones back).
/// `p` = cubic-bezier `curve` of the elapsed share of `duration` (old clip: 20 frames on (0.35, 0.05, 0, 1)); the way
/// back plays the same curve from 1 to 0. `LocationViewController.offlineDemoDismiss` starts the way back and the
/// controller is dismissed, unanimated, when it ends.
final class OfflineDemoLocationZoom: NSObject {
    struct Config {
        var duration: Double = 0.333
        var curve: [Double] = [0.35, 0.05, 0.0, 1.0]
        var dim: CGFloat = 0.295
        var fromScale: CGFloat = 0.2
        var thumbFade: CGFloat = 0.06
        var thumbRadius: CGFloat = 8.0
        /// The card's corner radius at the end, pt.
        var cornerRadius: CGFloat = 0.0
        /// > 0: the radius grows with the card towards this value (pt, a phone screen's corners, as the old iOS clip's
        /// card) and falls to `cornerRadius` over the last 15 % of the progress; 0 = straight from `thumbRadius` to
        /// `cornerRadius`.
        var peakRadius: CGFloat = 0.0
    }

    /// Set from the script (`OfflineDemoScript.current`); nil = no zoom, the product's modal card.
    static var config: Config?
    static var log: ((String) -> Void)?
    /// The profile's map thumbnail in window coordinates (the runner's targets).
    static var thumbnailFrame: (() -> CGRect?)?
    private static var current: OfflineDemoLocationZoom?

    /// The Location screen while it is shown by the zoom (it is not on the navigation stack).
    static var presentedController: LocationViewController? {
        return self.current?.controller
    }

    static func install() {
        guard TelegramOfflineDemo.isEnabled, self.config != nil else {
            return
        }
        LocationViewController.offlineDemoPush = { controller, parent in
            return OfflineDemoLocationZoom.open(controller, from: parent)
        }
        LocationViewController.offlineDemoDismiss = { controller in
            return OfflineDemoLocationZoom.close(controller)
        }
    }

    private let config: Config
    private let controller: LocationViewController
    private var thumb: CGRect
    private let dimView = UIView()
    private let maskLayer = CALayer()
    private var thumbView: UIView?
    private var proxyView: UIImageView?
    private var cachedProxyImage: UIImage?
    private var link: CADisplayLink?
    private var opening = true
    private var startTime: CFTimeInterval = 0.0
    private var started = false
    private var waitedFrames = 0
    /// The map's centre in the screen's own coordinates.
    private var pin: CGPoint?
    private var dismissing = false

    private init(config: Config, controller: LocationViewController, thumb: CGRect) {
        self.config = config
        self.controller = controller
        self.thumb = thumb
        super.init()
        self.dimView.backgroundColor = .black
        self.dimView.alpha = 0.0
        self.dimView.isUserInteractionEnabled = false
        self.maskLayer.backgroundColor = UIColor.black.cgColor
        if #available(iOS 13.0, *) {
            self.maskLayer.cornerCurve = .continuous
        }
    }

    private static func open(_ controller: LocationViewController, from parent: ViewController) -> Bool {
        guard let config = self.config, self.current == nil, let thumb = self.thumbnailFrame?(), thumb.width > 1.0, thumb.height > 1.0 else {
            self.log?("zoomTransition: not used (no script key, a zoom on screen, or no map thumbnail) — the app's own modal")
            return false
        }
        let zoom = OfflineDemoLocationZoom(config: config, controller: controller, thumb: thumb)
        self.current = zoom
        if let window = parent.view.window {
            zoom.thumbView = window.resizableSnapshotView(from: thumb, afterScreenUpdates: false, withCapInsets: UIEdgeInsets())
            zoom.thumbView?.isUserInteractionEnabled = false
        }
        // The screen fills the window instead of the modal card: its glass controls go below the status bar (16 pt from
        // the card's top otherwise) and the demo's sheet position is measured from the window's top.
        let statusBarHeight = parent.view.window?.windowScene?.statusBarManager?.statusBarFrame.height ?? 54.0
        LocationViewController.offlineDemoTopInset = max(1.0, (statusBarHeight > 0.0 ? statusBarHeight : 54.0) - 10.0)
        // nothing of the screen shows before the zoom's first frame: an empty mask
        zoom.maskLayer.frame = CGRect()
        controller.displayNode.layer.mask = zoom.maskLayer
        parent.present(controller, in: .window(.root))
        zoom.startLink()
        return true
    }

    private static func close(_ controller: LocationViewController) -> Bool {
        guard let zoom = self.current, zoom.controller === controller else {
            return false
        }
        if zoom.dismissing {
            return false // the real dismissal at the end of the way back
        }
        if zoom.link != nil {
            return true // already moving
        }
        zoom.opening = false
        zoom.started = false
        if let thumb = self.thumbnailFrame?(), thumb.width > 1.0, thumb.height > 1.0 {
            zoom.thumb = thumb
        }
        zoom.maskLayer.frame = controller.displayNode.bounds
        zoom.maskLayer.cornerRadius = zoom.config.cornerRadius
        controller.displayNode.layer.mask = zoom.maskLayer
        zoom.startLink()
        return true
    }

    private func startLink() {
        let link = CADisplayLink(target: self, selector: #selector(self.tick(_:)))
        if #available(iOS 15.0, *) {
            link.preferredFrameRateRange = CAFrameRateRange(minimum: 60.0, maximum: 60.0, preferred: 60.0)
        }
        link.add(to: .main, forMode: .common)
        self.link = link
    }

    private func captureProxy(for view: UIView, in superview: UIView) {
        // V5.2: MKMapView is Metal-backed; layer.render(in:) yields a black frame and drawHierarchy causes strobe flashes.
        // Animate the live LocationViewController view directly under self.maskLayer for crisp 60fps zoom without blanks.
        self.proxyView?.removeFromSuperview()
        self.proxyView = nil
        view.isHidden = false
        view.layer.mask = self.maskLayer
    }

    @objc private func tick(_ link: CADisplayLink) {
        guard self.controller.isNodeLoaded, let view = self.controller.view, let superview = view.superview, view.window != nil else {
            return // not on screen yet (the presentation waits for the screen's `ready`)
        }
        let frame = link.targetTimestamp - link.timestamp
        if !self.started {
            if self.pin == nil {
                // Wait 1 frame for first layout so map center is resolved quickly
                self.waitedFrames += 1
                if self.waitedFrames < 1 {
                    return
                }
                guard let center = self.controller.demoMapCenter else {
                    return
                }
                self.pin = view.convert(center, from: nil)
            }
            if self.dimView.superview !== superview {
                self.dimView.frame = superview.bounds
                superview.insertSubview(self.dimView, belowSubview: view)
            }
            // Snapshot live MKMapView offscreen without flashing unmasked view
            self.captureProxy(for: view, in: superview)
            if let thumbView = self.thumbView {
                let targetAbove = self.proxyView ?? view
                superview.insertSubview(thumbView, aboveSubview: targetAbove)
            }
            self.started = true
            self.startTime = link.targetTimestamp - frame // this tick draws the first step
            OfflineDemoLocationZoom.log?("zoomTransition \(self.opening ? "open" : "close") start: thumb \(Int(self.thumb.minX)),\(Int(self.thumb.minY)),\(Int(self.thumb.width)),\(Int(self.thumb.height)) pin \(self.pin.flatMap { "\(Int($0.x)),\(Int($0.y))" } ?? "?") duration \(self.config.duration)")
        }
        let t = max(0.0, min(1.0, (link.targetTimestamp - self.startTime) / max(0.001, self.config.duration)))
        let curve = self.config.curve
        let eased = CGFloat(OfflineDemoLocationZoom.bezier(curve[0], curve[1], curve[2], curve[3], t))
        self.apply(self.opening ? eased : 1.0 - eased)
        if t >= 1.0 {
            self.finish()
        }
    }

    private func apply(_ p: CGFloat) {
        guard let view = self.controller.view, let pin = self.pin else {
            return
        }
        let animView: UIView = self.proxyView ?? view
        let c = self.config
        let bounds = animView.bounds
        let thumb = self.thumb
        let s = c.fromScale + (1.0 - c.fromScale) * p
        // where the map's centre is on screen: from the thumbnail's centre to its own place
        let a = CGPoint(x: thumb.midX + (pin.x - thumb.midX) * p, y: thumb.midY + (pin.y - thumb.midY) * p)
        // the screen scaled by s about its map centre (the layer transforms about its own centre)
        let center = CGPoint(x: bounds.midX, y: bounds.midY)
        let tx = a.x - center.x - s * (pin.x - center.x)
        let ty = a.y - center.y - s * (pin.y - center.y)
        // the card on screen and, for the mask, in the scaled layer's own coordinates
        let card = CGRect(x: thumb.minX * (1.0 - p), y: thumb.minY * (1.0 - p), width: thumb.width + (bounds.width - thumb.width) * p, height: thumb.height + (bounds.height - thumb.height) * p)
        let origin = CGPoint(x: a.x - s * pin.x, y: a.y - s * pin.y)
        let radius: CGFloat
        if c.peakRadius > 0.0 {
            let rise = c.thumbRadius + (c.peakRadius - c.thumbRadius) * p
            let tail: CGFloat = 0.85
            radius = p <= tail ? rise : c.cornerRadius + (rise - c.cornerRadius) * max(0.0, (1.0 - p) / (1.0 - tail))
        } else {
            radius = c.thumbRadius + (c.cornerRadius - c.thumbRadius) * p
        }

        CATransaction.begin()
        CATransaction.setDisableActions(true)
        animView.layer.setAffineTransform(CGAffineTransform(a: s, b: 0.0, c: 0.0, d: s, tx: tx, ty: ty))
        self.maskLayer.frame = CGRect(x: (card.minX - origin.x) / s, y: (card.minY - origin.y) / s, width: card.width / s, height: card.height / s)
        self.maskLayer.cornerRadius = radius / s
        self.dimView.alpha = c.dim * p
        if let thumbView = self.thumbView {
            let alpha = c.thumbFade > 0.0 ? max(0.0, 1.0 - p / c.thumbFade) : (p <= 0.0 ? 1.0 : 0.0)
            thumbView.alpha = alpha
            thumbView.isHidden = alpha <= 0.0
            // the picture grows with the screen about the same point, so its map stays on the map under it
            let k = s / c.fromScale
            thumbView.bounds = CGRect(origin: CGPoint(), size: thumb.size)
            thumbView.center = a
            thumbView.transform = CGAffineTransform(scaleX: k, y: k)
        }
        CATransaction.commit()
    }

    private func finish() {
        self.link?.invalidate()
        self.link = nil
        OfflineDemoLocationZoom.log?("zoomTransition \(self.opening ? "open" : "close") end")
        if self.opening {
            // the whole screen, as the app lays it out
            CATransaction.begin()
            CATransaction.setDisableActions(true)
            self.controller.view.isHidden = false
            self.controller.view.layer.setAffineTransform(.identity)
            self.controller.displayNode.layer.mask = nil
            self.proxyView?.removeFromSuperview()
            self.proxyView = nil
            self.thumbView?.isHidden = true
            CATransaction.commit()
        } else {
            self.dismissing = true
            self.proxyView?.removeFromSuperview()
            self.proxyView = nil
            self.thumbView?.removeFromSuperview()
            self.dimView.removeFromSuperview()
            self.controller.view.isHidden = false
            self.controller.dismiss()
            self.controller.displayNode.layer.mask = nil
            LocationViewController.offlineDemoTopInset = 0.0
            if OfflineDemoLocationZoom.current === self {
                OfflineDemoLocationZoom.current = nil
            }
        }
    }

    /// y of the cubic bezier (0,0) (x1,y1) (x2,y2) (1,1) at x = `x`.
    private static func bezier(_ x1: Double, _ y1: Double, _ x2: Double, _ y2: Double, _ x: Double) -> Double {
        if x <= 0.0 {
            return 0.0
        }
        if x >= 1.0 {
            return 1.0
        }
        func coordinate(_ a: Double, _ b: Double, _ t: Double) -> Double {
            let u = 1.0 - t
            return 3.0 * u * u * t * a + 3.0 * u * t * t * b + t * t * t
        }
        var low = 0.0
        var high = 1.0
        var t = x
        for _ in 0 ..< 40 {
            let value = coordinate(x1, x2, t)
            if abs(value - x) < 1e-6 {
                break
            }
            if value < x {
                low = t
            } else {
                high = t
            }
            t = (low + high) / 2.0
        }
        return coordinate(y1, y2, t)
    }
}
