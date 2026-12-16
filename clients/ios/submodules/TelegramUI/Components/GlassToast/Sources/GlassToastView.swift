import Foundation
import UIKit
import Display
import ComponentFlow
import GlassBackgroundComponent
import UIKitRuntimeUtils
import LottieComponent

/// The icon at the left of a glass toast.
public enum GlassToastIcon: Equatable {
    /// A Lottie animation from the app bundle (`Cop`, `PoliceCar`, …), played once as the toast opens.
    /// `tinted` draws it in the text colour (monochrome icons); otherwise in its own colours.
    case animation(name: String, tinted: Bool)
    /// A template image from the app bundle, tinted with the text colour.
    case image(String)
}

public struct GlassToast {
    public struct Action {
        public var title: String
        public var perform: () -> Void

        public init(title: String, perform: @escaping () -> Void) {
            self.title = title
            self.perform = perform
        }
    }

    public var icon: GlassToastIcon
    public var text: String
    public var action: Action?
    /// How long the toast stays before it closes on its own.
    public var holdDuration: Double

    public init(icon: GlassToastIcon, text: String, action: Action? = nil, holdDuration: Double = 3.0) {
        self.icon = icon
        self.text = text
        self.action = action
        self.holdDuration = holdDuration
    }
}

/// A toast on liquid glass: the pill opens as a lens growing out of its centre (content scaling and
/// un-blurring with it), holds, and closes the same way. The same presentation as the QR studio's toasts.
public final class GlassToastView: UIView {
    private enum Phase {
        case opening(Double)
        case holding(Double)
        case closing(Double)
    }

    private static let iconFrame = CGRect(x: 14.0, y: 0.0, width: 30.0, height: 30.0)

    private let glass = GlassBackgroundView()
    private let contentView = UIView()
    private let contentMask = CAShapeLayer()
    private let iconView = UIImageView()
    private let label = UILabel()
    private let animationIcon = ComponentView<Empty>()
    private let actionLabel = UILabel()
    private var action: GlassToast.Action?
    private var holdDuration: Double = 3.0
    private var phase: Phase?
    private var contentSize = CGSize()
    private var glassWidth: CGFloat = 0.0
    private var lastTick: Double?
    private var tint = GlassBackgroundView.TintColor(kind: .panel)
    private var isLight = false
    private var foregroundColor = UIColor.white
    private var displayLink: SharedDisplayLinkDriver.Link?

    /// Called once the toast has closed and hidden itself.
    public var dismissed: (() -> Void)?

    public var isPresenting: Bool {
        return self.phase != nil
    }

    override public init(frame: CGRect) {
        super.init(frame: frame)

        self.isUserInteractionEnabled = false
        self.isHidden = true

        self.addSubview(self.glass)

        self.iconView.contentMode = .center
        self.contentView.addSubview(self.iconView)

        self.label.font = Font.medium(14.0)
        self.label.numberOfLines = 2
        self.contentView.addSubview(self.label)

        self.actionLabel.font = Font.semibold(15.0)
        self.actionLabel.textColor = UIColor(red: 0.45, green: 0.73, blue: 1.0, alpha: 1.0)
        self.contentView.addSubview(self.actionLabel)

        self.addGestureRecognizer(UITapGestureRecognizer(target: self, action: #selector(self.handleTap(_:))))

        self.contentView.layer.mask = self.contentMask
        self.addSubview(self.contentView)
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    override public func hitTest(_ point: CGPoint, with event: UIEvent?) -> UIView? {
        guard self.action != nil, let phase = self.phase, !self.isHidden else {
            return nil
        }
        if case .closing = phase {
            return nil
        }
        let area = CGRect(x: self.bounds.width - 120.0, y: 0.0, width: 120.0, height: self.bounds.height)
        return area.contains(point) ? self : nil
    }

    @objc private func handleTap(_ recognizer: UITapGestureRecognizer) {
        guard case .ended = recognizer.state, let action = self.action else {
            return
        }
        UIImpactFeedbackGenerator(style: .light).impactOccurred()
        self.action = nil
        self.isUserInteractionEnabled = false
        self.phase = .closing(GlassToastLens.now)
        action.perform()
    }

    /// Shows the toast; the view sizes itself (`bounds`) and the caller positions its `center`.
    public func show(_ toast: GlassToast, isLight: Bool, glassTint: GlassBackgroundView.TintColor) {
        self.action = toast.action
        self.holdDuration = toast.holdDuration
        self.isUserInteractionEnabled = toast.action != nil
        self.actionLabel.text = toast.action?.title
        self.actionLabel.isHidden = toast.action == nil
        self.isLight = isLight
        self.tint = glassTint
        let color = isLight ? UIColor(white: 0.1, alpha: 1.0) : UIColor(white: 0.96, alpha: 1.0)
        self.foregroundColor = color
        self.iconView.tintColor = color
        self.label.textColor = color
        self.label.text = toast.text
        self.layoutContent()
        self.setIcon(toast.icon)
        self.present()
    }

    /// Closes the toast ahead of its hold time.
    public func close() {
        guard let phase = self.phase else {
            return
        }
        if case .closing = phase {
            return
        }
        self.action = nil
        self.isUserInteractionEnabled = false
        self.phase = .closing(GlassToastLens.now)
    }

    private func setIcon(_ icon: GlassToastIcon) {
        let iconDelay = 0.08
        switch icon {
        case let .image(name):
            self.iconView.image = UIImage(bundleImageName: name)?.withRenderingMode(.alwaysTemplate)
            self.iconView.isHidden = self.iconView.image == nil
            self.animationIcon.view?.isHidden = true
        case let .animation(name, tinted):
            self.iconView.image = nil
            self.iconView.isHidden = true
            let _ = self.animationIcon.update(
                transition: .immediate,
                component: AnyComponent(LottieComponent(content: LottieComponent.AppBundleContent(name: name), color: tinted ? self.foregroundColor : nil, startingPosition: .begin, size: CGSize(width: 30.0, height: 30.0))),
                environment: {},
                containerSize: CGSize(width: 30.0, height: 30.0)
            )
            if let view = self.animationIcon.view as? LottieComponent.View {
                if view.superview == nil {
                    self.contentView.addSubview(view)
                }
                view.frame = self.iconView.frame
                view.isHidden = false
                view.playOnce(delay: iconDelay, force: true)
            }
        }
    }

    private func present() {
        self.glassWidth = self.contentSize.width
        self.contentView.transform = .identity
        self.isHidden = false
        self.phase = .opening(GlassToastLens.now)
        self.startDisplayLink()
        self.tick()
    }

    private func layoutContent() {
        let textCount = self.label.text?.count ?? 0
        // An explicit line break in the text sets the lines; the pill then hugs the longer one.
        let hasLineBreak = self.label.text?.contains("\n") ?? false
        let maxTextWidth: CGFloat = self.action != nil ? 200.0 : (textCount > 36 && !hasLineBreak ? 260.0 : 270.0)
        let textSize = self.label.sizeThatFits(CGSize(width: maxTextWidth, height: CGFloat.greatestFiniteMagnitude))
        let textWidth = self.action != nil || (textCount > 36 && !hasLineBreak) ? maxTextWidth : min(maxTextWidth, ceil(textSize.width))
        let textHeight = ceil(self.label.sizeThatFits(CGSize(width: textWidth, height: CGFloat.greatestFiniteMagnitude)).height)
        let height = max(48.0, textHeight + 18.0)
        var actionWidth: CGFloat = 0.0
        if self.action != nil {
            actionWidth = 12.0 + ceil(self.actionLabel.sizeThatFits(CGSize(width: 200.0, height: 40.0)).width)
        }
        self.contentSize = CGSize(width: 14.0 + 30.0 + 12.0 + textWidth + actionWidth + 20.0, height: height)
        let iconFrame = CGRect(x: GlassToastView.iconFrame.minX, y: floor((height - 30.0) * 0.5), width: 30.0, height: 30.0)
        let transform = self.contentView.transform
        self.contentView.transform = .identity
        self.bounds = CGRect(origin: CGPoint(), size: self.contentSize)
        self.contentView.frame = self.bounds
        self.contentView.transform = transform
        self.iconView.frame = iconFrame
        self.animationIcon.view?.frame = iconFrame
        self.label.frame = CGRect(x: 14.0 + 30.0 + 12.0, y: floor((height - textHeight) * 0.5), width: textWidth, height: textHeight)
        if self.action != nil {
            let actionSize = self.actionLabel.sizeThatFits(CGSize(width: 200.0, height: 40.0))
            self.actionLabel.frame = CGRect(x: self.label.frame.maxX + 12.0, y: floor((height - ceil(actionSize.height)) * 0.5), width: ceil(actionSize.width), height: ceil(actionSize.height))
        }
    }

    private func startDisplayLink() {
        if self.displayLink == nil {
            self.lastTick = nil
            self.displayLink = SharedDisplayLinkDriver.shared.add(framesPerSecond: .fps(60), { [weak self] _ in
                self?.tick()
            })
        }
    }

    private func tick() {
        guard let phase = self.phase else {
            return
        }
        let now = GlassToastLens.now
        let dt = self.lastTick.map { now - $0 } ?? 0.0
        self.lastTick = now
        self.glassWidth = GlassToastLens.approach(self.glassWidth, to: self.contentSize.width, dt: dt)
        let p: CGFloat
        switch phase {
        case let .opening(start):
            p = GlassToastLens.opening(now - start)
            if now - start >= GlassToastLens.openDuration * 1.6 {
                self.phase = .holding(now)
            }
        case let .holding(start):
            p = 1.0
            if GlassToastLens.closesAfterHold(holding: now - start, holdDuration: self.holdDuration) {
                self.phase = .closing(now)
            }
        case let .closing(start):
            if now - start >= GlassToastLens.closeDuration {
                self.phase = nil
                self.action = nil
                self.isUserInteractionEnabled = false
                self.displayLink = nil
                self.isHidden = true
                self.dismissed?()
                return
            }
            p = GlassToastLens.closing(now - start)
        }
        self.apply(p)
    }

    private func apply(_ p: CGFloat) {
        let size = GlassToastLens.size(p, width: self.glassWidth, height: self.contentSize.height)
        let c = GlassToastLens.ramp(p, 0.2, 0.95)
        let cornerRadius = min(size.height * 0.5, 24.0)
        let glassFrame = CGRect(x: (self.contentSize.width - size.width) * 0.5, y: (self.contentSize.height - size.height) * 0.5, width: size.width, height: size.height)

        CATransaction.begin()
        CATransaction.setDisableActions(true)

        self.glass.frame = glassFrame
        if case .clear = self.tint.kind {
            self.glass.nativeBlurRadius = 8.0
        } else {
            self.glass.nativeBlurRadius = nil
        }
        self.glass.update(size: size, cornerRadius: cornerRadius, isDark: !self.isLight, tintColor: self.tint, transition: .immediate)

        let scale = 1.0 + 0.85 * (1.0 - c)
        self.contentView.transform = CGAffineTransform(scaleX: scale, y: scale)
        self.contentView.alpha = GlassToastLens.ramp(p, 0.08, 0.5)

        let radius = 5.0 * (1.0 - c)
        if radius > 0.05, let filter = makeBlurFilter() {
            filter.setValue(radius as NSNumber, forKey: "inputRadius")
            self.contentView.layer.filters = [filter]
        } else {
            self.contentView.layer.filters = nil
        }

        let center = CGPoint(x: self.contentSize.width * 0.5, y: self.contentSize.height * 0.5)
        let local = CGRect(x: center.x + (glassFrame.minX - center.x) / scale, y: center.y + (glassFrame.minY - center.y) / scale, width: glassFrame.width / scale, height: glassFrame.height / scale)
        self.contentMask.frame = CGRect(origin: CGPoint(), size: self.contentSize)
        self.contentMask.path = UIBezierPath(roundedRect: local, cornerRadius: cornerRadius / scale).cgPath

        CATransaction.commit()
    }
}
