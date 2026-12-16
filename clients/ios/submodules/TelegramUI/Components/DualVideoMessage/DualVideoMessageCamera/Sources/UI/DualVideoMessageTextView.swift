import Foundation
import UIKit
import ComponentFlow
import MultilineTextComponent

/// The recording screen's text: a `MultilineTextComponent` with the few properties of a label the ported screen sets
/// (text and font and colour, or an attributed text; alignment, line count), so its layout code keeps its shape. Like a
/// label it is sized by whoever lays it out (`sizeThatFits`, or `sizeToFit` when that is the caller), and draws its
/// text at the top left of its bounds (centred when `textAlignment` is `.center`).
@available(iOS 17.0, *)
final class DualVideoMessageTextView: UIView {
    private let content = ComponentView<Empty>()

    var text: String? {
        didSet {
            if self.text != oldValue {
                self.update()
            }
        }
    }
    var font: UIFont = UIFont.systemFont(ofSize: 17.0) {
        didSet {
            self.update()
        }
    }
    var textColor: UIColor = .white {
        didSet {
            self.update()
        }
    }
    /// When set, it is drawn instead of `text`, `font` and `textColor`.
    var attributedText: NSAttributedString? {
        didSet {
            if self.attributedText != oldValue {
                self.update()
            }
        }
    }
    var textAlignment: NSTextAlignment = .natural {
        didSet {
            self.update()
        }
    }
    var numberOfLines: Int = 1 {
        didSet {
            self.update()
        }
    }

    private var measured: (width: CGFloat, size: CGSize)?

    override init(frame: CGRect) {
        super.init(frame: frame)
        self.isUserInteractionEnabled = false
    }

    required init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    private var string: NSAttributedString {
        if let attributedText = self.attributedText {
            return attributedText
        }
        return NSAttributedString(string: self.text ?? "", attributes: [.font: self.font, .foregroundColor: self.textColor])
    }

    private func component() -> MultilineTextComponent {
        return MultilineTextComponent(text: .plain(self.string), horizontalAlignment: self.textAlignment, maximumNumberOfLines: self.numberOfLines)
    }

    @discardableResult
    private func measure(width: CGFloat) -> CGSize {
        let size = self.content.update(transition: .immediate, component: AnyComponent(self.component()), environment: {}, containerSize: CGSize(width: width, height: 10000.0))
        self.measured = (width, size)
        return size
    }

    private func update() {
        self.measured = nil
        self.setNeedsLayout()
        self.invalidateIntrinsicContentSize()
    }

    override func sizeThatFits(_ size: CGSize) -> CGSize {
        let width = size.width > 0.0 ? size.width : 10000.0
        let fitted = self.measure(width: width)
        return CGSize(width: ceil(fitted.width), height: ceil(fitted.height))
    }

    override func sizeToFit() {
        let size = self.sizeThatFits(CGSize(width: 10000.0, height: 10000.0))
        self.bounds.size = size
        self.layoutIfNeeded()
    }

    override var intrinsicContentSize: CGSize {
        return self.sizeThatFits(CGSize(width: 10000.0, height: 10000.0))
    }

    override func layoutSubviews() {
        super.layoutSubviews()
        let width = self.bounds.width > 0.0 ? self.bounds.width : 10000.0
        let size: CGSize
        if let measured = self.measured, measured.width == width {
            size = measured.size
        } else {
            size = self.measure(width: width)
        }
        guard let view = self.content.view else {
            return
        }
        if view.superview == nil {
            self.addSubview(view)
        }
        var origin = CGPoint(x: 0.0, y: floor((self.bounds.height - size.height) / 2.0))
        switch self.textAlignment {
        case .center:
            origin.x = floor((self.bounds.width - size.width) / 2.0)
        case .right:
            origin.x = self.bounds.width - size.width
        default:
            break
        }
        view.frame = CGRect(origin: origin, size: size)
    }
}
