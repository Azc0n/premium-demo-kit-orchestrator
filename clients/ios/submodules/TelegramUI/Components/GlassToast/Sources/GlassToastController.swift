import Foundation
import UIKit
import AsyncDisplayKit
import Display
import GlassBackgroundComponent

/// Presents a `GlassToastView` the way `UndoOverlayController` presents its toasts: `present(_, in: .current)`
/// over the current screen, centred above the input area (the layout's input insets, so above a chat's
/// input panel), touches passing through around it, dismissing itself once the toast has closed.
public final class GlassToastController: ViewController {
    /// Where the toast sits: above the input area (the default, the chat's toast) or in the middle of the screen,
    /// moved down by `offset` points (a confirmation over a profile, where nothing competes for the centre).
    public enum Placement {
        case aboveInput
        case center(offset: CGFloat)
    }

    private final class Node: ASDisplayNode {
        let toastView = GlassToastView()
        private var validLayout: ContainerViewLayout?
        private var bottomMargin: CGFloat
        var placement: Placement = .aboveInput

        init(bottomMargin: CGFloat) {
            self.bottomMargin = bottomMargin
            super.init()
            self.view.addSubview(self.toastView)
        }

        func containerLayoutUpdated(layout: ContainerViewLayout) {
            self.validLayout = layout
            let insets = layout.insets(options: [.input])
            let x = floorToScreenPixels(layout.safeInsets.left + (layout.size.width - layout.safeInsets.left - layout.safeInsets.right) * 0.5)
            switch self.placement {
            case .aboveInput:
                self.toastView.center = CGPoint(x: x, y: layout.size.height - insets.bottom - self.bottomMargin - self.toastView.bounds.height * 0.5)
            case let .center(offset):
                self.toastView.center = CGPoint(x: x, y: floorToScreenPixels(layout.size.height * 0.5 + offset))
            }
        }

        override func hitTest(_ point: CGPoint, with event: UIEvent?) -> UIView? {
            return self.toastView.hitTest(self.view.convert(point, to: self.toastView), with: event)
        }
    }

    private let toast: GlassToast
    private let isLight: Bool
    private let glassTint: GlassBackgroundView.TintColor
    private let bottomMargin: CGFloat
    /// Set before presenting; `.aboveInput` unless told otherwise.
    public var placement: Placement = .aboveInput
    private var dismissed = false
    /// Called once the toast has closed and the controller dismissed itself.
    public var onDismissed: (() -> Void)?

    /// - Parameters:
    ///   - isLight: a light toast (dark text) for light surfaces; the default is the dark toast of the chat.
    ///   - bottomMargin: distance from the input area (the chat's input panel) to the toast.
    public init(toast: GlassToast, isLight: Bool = false, glassTint: GlassBackgroundView.TintColor = GlassBackgroundView.TintColor(kind: .panel), bottomMargin: CGFloat = 12.0) {
        self.toast = toast
        self.isLight = isLight
        self.glassTint = glassTint
        self.bottomMargin = bottomMargin

        super.init(navigationBarPresentationData: nil)

        self.statusBar.statusBarStyle = .Ignore
    }

    required init(coder aDecoder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    override public func loadDisplayNode() {
        let node = Node(bottomMargin: self.bottomMargin)
        node.placement = self.placement
        node.toastView.dismissed = { [weak self] in
            self?.dismiss()
        }
        self.displayNode = node
        self.displayNodeDidLoad()
    }

    override public func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        guard let node = self.displayNode as? Node, !node.toastView.isPresenting else {
            return
        }
        node.toastView.show(self.toast, isLight: self.isLight, glassTint: self.glassTint)
        if let layout = self.validLayout {
            node.containerLayoutUpdated(layout: layout)
        }
    }

    private var validLayout: ContainerViewLayout?

    override public func containerLayoutUpdated(_ layout: ContainerViewLayout, transition: ContainedViewLayoutTransition) {
        super.containerLayoutUpdated(layout, transition: transition)
        self.validLayout = layout
        (self.displayNode as? Node)?.containerLayoutUpdated(layout: layout)
    }

    override public func dismiss(completion: (() -> Void)? = nil) {
        guard !self.dismissed else {
            return
        }
        self.dismissed = true
        self.presentingViewController?.dismiss(animated: false, completion: nil)
        completion?()
        self.onDismissed?()
    }
}
