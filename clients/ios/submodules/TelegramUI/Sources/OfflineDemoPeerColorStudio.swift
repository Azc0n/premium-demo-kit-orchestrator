import Foundation
import UIKit
import Display
import AsyncDisplayKit
import SwiftSignalKit
import TelegramCore
import AccountContext
import PeerNameColorItem
import ChatMessageItemView

/// peer_colors: the demo's colour studio (the old clip's mock-up, built from the app's own pieces): the chat blurs, the
/// contact's message (with its avatar) zooms up and a card of the app's name-colour swatches pops in; each pick
/// recolours the contact (`offlineDemoSetPeerColors`: name, quote, link preview, pattern) and the zoomed copy cross-fades
/// to the re-rendered message. In the profile a frosted card of profile-colour swatches recolours the header.
final class OfflineDemoPeerColorStudio {
    static var current: OfflineDemoPeerColorStudio?

    /// The cards' swatches in display order (colour ids of the seeded full palette).
    static let nameGrid: [[Int32]] = [[5, 3, 1, 0, 2, 4, 6], [12, 10, 8, 7, 9, 11, 13], [14, 15, 20, 16, 19, 17, 18]]
    static let profileGrid: [[Int32]] = [[5, 3, 1, 0, 2, 4, 6, 7], [13, 11, 9, 8, 10, 12, 14, 15]]

    final class Swatch: UIControl {
        let colorId: Int32
        private let fillView = UIImageView()
        private let ringView = UIImageView()
        var onPick: ((Int32) -> Void)?

        init(colorId: Int32, colors: PeerNameColors.Colors, size: CGFloat) {
            self.colorId = colorId
            super.init(frame: CGRect(x: 0.0, y: 0.0, width: size, height: size))
            let bounds = CGRect(x: 0.0, y: 0.0, width: size, height: size)
            self.fillView.frame = bounds
            self.ringView.frame = bounds
            self.fillView.image = generatePeerNameColorImage(nameColor: colors, isDark: false, bounds: bounds.size, size: bounds.size)
            self.ringView.image = generateImage(bounds.size, rotatedContext: { size, context in
                context.clear(CGRect(origin: CGPoint(), size: size))
                context.setStrokeColor(colors.main.cgColor)
                context.setLineWidth(2.0)
                context.strokeEllipse(in: CGRect(origin: CGPoint(), size: size).insetBy(dx: 1.0, dy: 1.0))
            })
            self.fillView.isUserInteractionEnabled = false
            self.ringView.isUserInteractionEnabled = false
            self.ringView.alpha = 0.0
            self.addSubview(self.fillView)
            self.addSubview(self.ringView)
            // the pick applies on touch-down: its onset is the beat's
            self.addTarget(self, action: #selector(self.pressed), for: .touchDown)
        }

        required init?(coder: NSCoder) {
            fatalError("init(coder:) has not been implemented")
        }

        @objc private func pressed() {
            self.onPick?(self.colorId)
        }

        func setSelected(_ selected: Bool, animated: Bool) {
            let apply = {
                self.fillView.transform = selected ? CGAffineTransform(scaleX: 0.75, y: 0.75) : .identity
                self.ringView.alpha = selected ? 1.0 : 0.0
            }
            if animated {
                UIView.animate(withDuration: 0.31, delay: 0.0, usingSpringWithDamping: 0.67, initialSpringVelocity: 0.25, options: [.beginFromCurrentState, .allowUserInteraction], animations: apply)
            } else {
                apply()
            }
        }
    }

    let context: AccountContext
    let peerId: EnginePeer.Id
    private weak var chat: ChatControllerImpl?
    private let messagePrefix: String
    private let log: (String) -> Void

    private var container: UIView?
    private var zoomView: UIView?
    private var bubbleSnapshot: UIView?
    private var bubbleFrame = CGRect()
    private var avatarControl: UIControl?
    private var nameSwatches: [Int32: Swatch] = [:]
    private var profileSwatches: [Int32: Swatch] = [:]
    private var namePatterns: [Int64]
    private var profilePatterns: [Int64]
    private var namePick = 0
    private var profilePick = 0
    private var profileCard: UIView?
    var openProfile: (() -> Void)?

    init(context: AccountContext, chat: ChatControllerImpl, peerId: EnginePeer.Id, messagePrefix: String, namePatterns: [Int64], profilePatterns: [Int64], log: @escaping (String) -> Void) {
        self.context = context
        self.chat = chat
        self.peerId = peerId
        self.messagePrefix = messagePrefix
        self.namePatterns = namePatterns
        self.profilePatterns = profilePatterns
        self.log = log
    }

    // MARK: The message

    private func messageNode() -> ChatMessageItemView? {
        var found: ChatMessageItemView?
        self.chat?.chatDisplayNode.historyNode.forEachVisibleMessageItemNode { itemNode in
            if found == nil, let item = itemNode.item, item.message.text.hasPrefix(self.messagePrefix) {
                found = itemNode
            }
        }
        return found
    }

    /// The avatar drawn next to the message: a layer-backed list header of the history (not part of the item), found
    /// in the node tree and rendered into an image.
    private func avatarSnapshot(near frame: CGRect, in view: UIView) -> (UIView, CGRect)? {
        guard let history = self.chat?.chatDisplayNode.historyNode else {
            return nil
        }
        var best: (ASDisplayNode, CGRect, CGFloat)?
        func visit(_ node: ASDisplayNode) {
            if String(describing: type(of: node)).contains("AvatarHeaderNode") {
                let nodeFrame = node.layer.convert(node.layer.bounds, to: view.layer)
                let distance = abs(nodeFrame.maxY - frame.maxY) + abs(nodeFrame.minX - 7.0)
                if nodeFrame.width > 10.0, distance < 120.0, distance < (best?.2 ?? .greatestFiniteMagnitude) {
                    best = (node, nodeFrame, distance)
                }
            }
            for subnode in node.subnodes ?? [] {
                visit(subnode)
            }
        }
        visit(history)
        guard let (node, nodeFrame, _) = best else {
            // not in the node tree (CoreList hosts the headers apart): the avatar's place on screen, 34 pt at x 7, its
            // bottom 2 pt above the bubble's (measured on a take), cut out as a circle
            let rect = CGRect(x: 7.0, y: frame.maxY - 36.0, width: 34.0, height: 34.0)
            guard let snapshot = view.resizableSnapshotView(from: rect, afterScreenUpdates: false, withCapInsets: .zero) else {
                return nil
            }
            snapshot.frame = CGRect(origin: CGPoint(), size: rect.size)
            let holder = UIView(frame: CGRect(origin: CGPoint(), size: rect.size))
            holder.clipsToBounds = true
            holder.layer.cornerRadius = rect.width / 2.0
            holder.addSubview(snapshot)
            return (holder, rect)
        }
        let renderer = UIGraphicsImageRenderer(bounds: node.layer.bounds)
        let image = renderer.image { context in
            node.layer.render(in: context.cgContext)
        }
        let imageView = UIImageView(image: image)
        return (imageView, nodeFrame)
    }

    // MARK: The studio

    func studioIn(cardBottom: CGFloat, zoom: CGFloat, zoomCenterY: CGFloat) {
        guard let chat = self.chat, let node = self.messageNode() else {
            self.log("studioIn: no message starting with \(self.messagePrefix) on screen")
            return
        }
        let view: UIView = chat.view
        let earlyContentFrame = node.view.convert(node.contentFrame(), to: view)
        let earlyAvatar = self.avatarSnapshot(near: earlyContentFrame, in: view)
        let container = UIView(frame: view.bounds)
        container.isUserInteractionEnabled = true
        view.addSubview(container)
        self.container = container

        let blur = UIVisualEffectView(effect: nil)
        blur.frame = container.bounds
        container.addSubview(blur)
        let tint = UIView(frame: container.bounds)
        tint.backgroundColor = UIColor(white: 1.0, alpha: 0.18)
        tint.alpha = 0.0
        container.addSubview(tint)

        let bubbleFrame = node.view.convert(node.view.bounds, to: view)
        self.bubbleFrame = bubbleFrame
        let contentFrame = node.view.convert(node.contentFrame(), to: view)
        var unionFrame = bubbleFrame
        var focusFrame = contentFrame
        let avatar = earlyAvatar
        var avatarFrame: CGRect?
        if let (_, frame) = avatar {
            avatarFrame = frame
            unionFrame = unionFrame.union(frame)
            focusFrame = focusFrame.union(frame)
        }
        let zoomView = UIView(frame: unionFrame)
        container.addSubview(zoomView)
        self.zoomView = zoomView
        if let snapshot = node.view.snapshotView(afterScreenUpdates: false) {
            snapshot.frame = bubbleFrame.offsetBy(dx: -unionFrame.minX, dy: -unionFrame.minY)
            zoomView.addSubview(snapshot)
            self.bubbleSnapshot = snapshot
        }
        if let (snapshot, avatarFrame) = avatar {
            snapshot.frame = avatarFrame.offsetBy(dx: -unionFrame.minX, dy: -unionFrame.minY)
            zoomView.addSubview(snapshot)
            let control = UIControl(frame: snapshot.frame)
            control.addTarget(self, action: #selector(self.avatarPressed), for: .touchDown)
            zoomView.addSubview(control)
            self.avatarControl = control
        }

        let colors = self.context.peerNameColors
        let (card, nameSwatches) = self.makeCard(grid: OfflineDemoPeerColorStudio.nameGrid, colors: { colors.get(PeerNameColor(rawValue: $0)) }, frosted: false, onPick: { [weak self] id in
            self?.pickName(id)
        })
        self.nameSwatches = nameSwatches
        card.frame.origin = CGPoint(x: floor((view.bounds.width - card.frame.width) / 2.0), y: cardBottom - card.frame.height)
        container.addSubview(card)
        if let current = self.currentNameColor() {
            self.nameSwatches[current]?.setSelected(true, animated: false)
        }

        // the bubble with its avatar (not the full-width row) lands centred, scaled about the row's centre
        let targetCenter = CGPoint(x: view.bounds.width / 2.0, y: zoomCenterY)
        let focusCenter = CGPoint(x: focusFrame.midX, y: focusFrame.midY)
        let rowCenter = zoomView.center
        let dx = targetCenter.x - (rowCenter.x + (focusCenter.x - rowCenter.x) * zoom)
        let dy = targetCenter.y - (rowCenter.y + (focusCenter.y - rowCenter.y) * zoom)
        card.transform = CGAffineTransform(translationX: 0.0, y: 28.0).scaledBy(x: 0.58, y: 0.58)
        card.alpha = 0.0
        UIView.animate(withDuration: 0.365, delay: 0.0, options: [.curveEaseInOut, .allowUserInteraction], animations: {
            blur.effect = UIBlurEffect(style: .light)
            tint.alpha = 1.0
            zoomView.transform = CGAffineTransform(translationX: dx, y: dy).scaledBy(x: zoom, y: zoom)
        })
        UIView.animate(withDuration: 0.395, delay: 0.192, usingSpringWithDamping: 0.686, initialSpringVelocity: 0.0, options: [.allowUserInteraction], animations: {
            card.transform = .identity
            card.alpha = 1.0
        })
        self.log("studioIn: bubble \(bubbleFrame), avatar \(avatarFrame.map { "\($0)" } ?? "none"), card \(card.frame)")
    }

    func studioOut() {
        self.container?.removeFromSuperview()
        self.container = nil
        self.zoomView = nil
        self.bubbleSnapshot = nil
        self.nameSwatches = [:]
        if let card = self.profileCard {
            self.profileCard = nil
            UIView.animate(withDuration: 0.16, delay: 0.0, options: [.curveEaseIn], animations: {
                card.alpha = 0.0
                card.transform = CGAffineTransform(scaleX: 0.85, y: 0.85)
            }, completion: { _ in
                card.removeFromSuperview()
            })
        }
    }

    @objc private func avatarPressed() {
        self.openProfile?()
    }

    private func contactUser() -> TelegramUser? {
        return self.messageNode()?.item?.message.author as? TelegramUser
    }

    private func currentNameColor() -> Int32? {
        if case let .preset(color)? = self.contactUser()?.nameColor {
            return color.rawValue
        }
        return nil
    }

    private func makeCard(grid: [[Int32]], colors: (Int32) -> PeerNameColors.Colors, frosted: Bool, onPick: @escaping (Int32) -> Void) -> (UIView, [Int32: Swatch]) {
        var swatches: [Int32: Swatch] = [:]
        let width: CGFloat = frosted ? 342.0 : 334.0
        let perRow = CGFloat(grid.first?.count ?? 7)
        let sideInset: CGFloat = frosted ? 15.0 : 12.0
        let iconSize: CGFloat = perRow >= 8 ? 32.0 : 35.0
        let spacing = (width - sideInset * 2.0 - iconSize * perRow) / (perRow - 1.0)
        let rowSpacing: CGFloat = frosted ? 10.0 : 11.0
        let topBottomPad: CGFloat = frosted ? 13.0 : 11.0
        let height = topBottomPad * 2.0 + iconSize * CGFloat(grid.count) + rowSpacing * CGFloat(grid.count - 1)
        let card: UIView
        if frosted {
            let effect = UIVisualEffectView(effect: UIBlurEffect(style: .systemUltraThinMaterialLight))
            effect.frame = CGRect(x: 0.0, y: 0.0, width: width, height: height)
            effect.contentView.backgroundColor = UIColor(white: 1.0, alpha: 0.46)
            card = effect
        } else {
            let effect = UIVisualEffectView(effect: UIBlurEffect(style: .systemChromeMaterialLight))
            effect.frame = CGRect(x: 0.0, y: 0.0, width: width, height: height)
            effect.contentView.backgroundColor = UIColor(white: 1.0, alpha: 0.78)
            card = effect
        }
        card.layer.cornerCurve = .continuous
        card.layer.cornerRadius = 24.0
        card.layer.borderColor = UIColor(white: 1.0, alpha: 0.65).cgColor
        card.layer.borderWidth = 0.75
        card.clipsToBounds = true
        let content = (card as? UIVisualEffectView)?.contentView ?? card
        for (row, ids) in grid.enumerated() {
            for (column, id) in ids.enumerated() {
                let swatch = Swatch(colorId: id, colors: colors(id), size: iconSize)
                swatch.frame.origin = CGPoint(x: sideInset + CGFloat(column) * (iconSize + spacing), y: topBottomPad + CGFloat(row) * (iconSize + rowSpacing))
                swatch.onPick = onPick
                content.addSubview(swatch)
                swatches[id] = swatch
            }
        }
        return (card, swatches)
    }

    // MARK: Picks

    private func pickName(_ id: Int32) {
        for (key, swatch) in self.nameSwatches {
            swatch.setSelected(key == id, animated: true)
        }
        let pattern = self.namePatterns.isEmpty ? nil : self.namePatterns[self.namePick % self.namePatterns.count]
        self.namePick += 1
        self.log("studio: name colour \(id)")
        // A quoted outgoing message uses the chat owner's accent. Keep the quote's
        // real author and update her accent in sync with the preview sender.
        let _ = offlineDemoSetPeerColors(account: self.context.account, peerId: self.context.account.peerId, nameColor: id, backgroundEmojiId: pattern, profileColor: nil, profileBackgroundEmojiId: nil).start()
        let _ = (offlineDemoSetPeerColors(account: self.context.account, peerId: self.peerId, nameColor: id, backgroundEmojiId: pattern, profileColor: nil, profileBackgroundEmojiId: nil)
        |> deliverOnMainQueue).start(completed: { [weak self] in
            Queue.mainQueue().after(0.045) {
                self?.refreshBubble()
            }
        })
    }

    /// The zoomed copy cross-fades to the re-rendered message.
    private func refreshBubble() {
        guard let zoomView = self.zoomView, let chat = self.chat, let node = self.messageNode(), let old = self.bubbleSnapshot, let snapshot = node.view.snapshotView(afterScreenUpdates: true) else {
            return
        }
        let frame = node.view.convert(node.view.bounds, to: chat.view)
        snapshot.frame = CGRect(origin: old.frame.origin, size: frame.size)
        snapshot.alpha = 0.0
        zoomView.insertSubview(snapshot, aboveSubview: old)
        self.bubbleSnapshot = snapshot
        UIView.animate(withDuration: 0.16, delay: 0.0, options: [.curveEaseInOut, .allowUserInteraction], animations: {
            snapshot.alpha = 1.0
        }, completion: { _ in
            old.removeFromSuperview()
        })
    }

    /// The frosted card of profile colours on the profile screen (a child of its view: it slides with the push).
    func showProfileCard(in controller: ViewController, cardBottom: CGFloat, delay: Double) {
        let colors = self.context.peerNameColors
        let (card, profileSwatches) = self.makeCard(grid: OfflineDemoPeerColorStudio.profileGrid, colors: { colors.getProfile(PeerNameColor(rawValue: $0), subject: $0 < 8 ? .palette : .background) }, frosted: true, onPick: { [weak self] id in
            self?.pickProfile(id)
        })
        self.profileSwatches = profileSwatches
        // the pushed screen is not laid out yet (zero width): centre in the window's width
        let width = self.chat?.view.bounds.width ?? UIScreen.main.bounds.width
        card.frame.origin = CGPoint(x: floor((width - card.frame.width) / 2.0), y: cardBottom - card.frame.height)
        controller.view.addSubview(card)
        self.profileCard = card
        if let current = self.contactUser()?.profileColor?.rawValue {
            self.profileSwatches[current]?.setSelected(true, animated: false)
        }
        card.transform = CGAffineTransform(translationX: 0.0, y: 20.0).scaledBy(x: 0.5, y: 0.5)
        card.alpha = 0.0
        UIView.animate(withDuration: 0.365, delay: max(0.0, delay - 0.075), usingSpringWithDamping: 0.70, initialSpringVelocity: 0.0, options: [.allowUserInteraction], animations: {
            card.transform = .identity
            card.alpha = 1.0
        })
        // V5.3: Once the pushed profile fully covers the chat, remove the blurred chat modal underneath so
        // nav.back pops cleanly onto the live Dragon Tales chat without any hard cut at loop end!
        Queue.mainQueue().after(0.60) { [weak self] in
            guard let self else { return }
            self.container?.removeFromSuperview()
            self.container = nil
            self.zoomView = nil
            self.bubbleSnapshot = nil
            self.nameSwatches = [:]
        }
    }

    private func pickProfile(_ id: Int32) {
        for (key, swatch) in self.profileSwatches {
            swatch.setSelected(key == id, animated: true)
        }
        let pattern = self.profilePatterns.isEmpty ? nil : self.profilePatterns[self.profilePick % self.profilePatterns.count]
        self.profilePick += 1
        self.log("studio: profile colour \(id)")
        let _ = offlineDemoSetPeerColors(account: self.context.account, peerId: self.peerId, nameColor: nil, backgroundEmojiId: nil, profileColor: id, profileBackgroundEmojiId: pattern).start()
    }

    // MARK: Targets

    /// `studio.name:rXcY`, `studio.profile:rXcY` (1-based), `studio.avatar`.
    func target(element: String, label: String?) -> UIView? {
        switch element {
        case "avatar":
            return self.avatarControl
        case "name", "profile":
            guard let label, label.hasPrefix("r"), let c = label.firstIndex(of: "c"), let row = Int(label[label.index(after: label.startIndex) ..< c]), let column = Int(label[label.index(after: c)...]) else {
                return nil
            }
            let grid = element == "name" ? OfflineDemoPeerColorStudio.nameGrid : OfflineDemoPeerColorStudio.profileGrid
            guard row >= 1, row <= grid.count, column >= 1, column <= grid[row - 1].count else {
                return nil
            }
            let id = grid[row - 1][column - 1]
            return element == "name" ? self.nameSwatches[id] : self.profileSwatches[id]
        default:
            return nil
        }
    }
}
