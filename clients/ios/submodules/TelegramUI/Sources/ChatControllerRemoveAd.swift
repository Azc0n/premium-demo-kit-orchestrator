import Foundation
import UIKit
import TelegramPresentationData
import AccountContext
import TelegramCore
import SwiftSignalKit
import Display
import TelegramPresentationData
import PresentationDataUtils
import ChatMessageItemView

public extension ChatControllerImpl {
    func removeAd(opaqueId: Data) {
        var foundItemNode: ChatMessageItemView?
        self.chatDisplayNode.historyNode.forEachItemNode { itemNode in
            if let itemNode = itemNode as? ChatMessageItemView, let item = itemNode.item, let adAttribute = item.message.adAttribute, adAttribute.opaqueId == opaqueId {
                foundItemNode = itemNode
            }
        }
        if let foundItemNode, let message = foundItemNode.item?.message {
            if TelegramOfflineDemo.isEnabled, TelegramOfflineDemo.adAfterMessage != nil, !TelegramOfflineDemo.liftsRemovedAd || self.liftSponsoredCard(foundItemNode) {
                // The history still removes the real message and closes its gap. The lifted
                // card replaces the normal deletion particles while the duck catches it.
                foundItemNode.view.isHidden = true
            } else {
                self.chatDisplayNode.historyNode.setCurrentDeleteAnimationCorrelationIds(Set([message.stableId]))
            }
        }
        self.chatDisplayNode.adMessagesContext?.remove(opaqueId: opaqueId)
    }

    func demoSponsoredCard(_ node: ChatMessageItemView) -> UIImageView? {
        let view = node.view
        let rect = node.contentFrame()
        guard let window = view.window, rect.width > 32.0, rect.height > 32.0 else {
            return nil
        }
        let initial = view.convert(rect, to: window)
        let format = UIGraphicsImageRendererFormat()
        format.scale = window.traitCollection.displayScale
        format.opaque = false
        let image = UIGraphicsImageRenderer(size: rect.size, format: format).image { context in
            context.cgContext.translateBy(x: -rect.minX, y: -rect.minY)
            view.layer.render(in: context.cgContext)
        }
        let card = UIImageView(image: image)
        card.frame = initial
        card.isUserInteractionEnabled = false
        card.layer.shadowColor = UIColor.black.cgColor
        card.layer.shadowPath = UIBezierPath(roundedRect: card.bounds, cornerRadius: 15.0).cgPath
        card.layer.shadowRadius = 6.0
        card.layer.shadowOffset = CGSize(width: 0, height: 3)
        return card
    }

    private func liftSponsoredCard(_ node: ChatMessageItemView) -> Bool {
        guard let window = node.view.window, let card = self.demoSponsoredCard(node) else {
            return false
        }
        let initial = card.frame
        window.addSubview(card)

        // Offsets follow the live list settling, then the two short wing movements.
        // The card enters the bill edge first and disappears by scale alone.
        let frames: [Double] = [0, 6, 15, 23, 35, 42, 49, 57, 62, 65]
        let scales: [Double] = [1.0, 0.93, 0.78, 0.74, 0.74, 0.68, 0.63, 0.39, 0.19, 0.001]
        let turns: [Double] = [0, -1.5, 4.5, 7.5, 5, 3.5, 6.5, -3, 2, 0]
        let shade: [Double] = [0, 0.08, 0.13, 0.14, 0.14, 0.12, 0.11, 0.07, 0.02, 0]
        let offsets: [CGPoint] = [.zero, CGPoint(x: -8, y: -8), CGPoint(x: -22, y: 16), CGPoint(x: -28, y: 28), CGPoint(x: -29, y: 27), CGPoint(x: -28, y: 24), CGPoint(x: -31, y: 23), CGPoint(x: -32, y: 11), CGPoint(x: -32, y: 2), CGPoint(x: -32, y: 0)]
        let times = frames.map { NSNumber(value: $0 / 65.0) }
        let duration = 65.0 / 60.0
        let begin = card.layer.convertTime(CACurrentMediaTime(), from: nil)
        func drive(_ key: String, _ values: [Any]) {
            let animation = CAKeyframeAnimation(keyPath: key)
            animation.keyTimes = times
            animation.values = values
            animation.calculationMode = .cubic
            animation.duration = duration
            animation.beginTime = begin
            animation.fillMode = .both
            animation.isRemovedOnCompletion = false
            card.layer.add(animation, forKey: "sponsoredCard." + key)
        }
        drive("position", offsets.map { NSValue(cgPoint: CGPoint(x: initial.midX + $0.x, y: initial.midY + $0.y)) })
        drive("transform.scale", scales.map { NSNumber(value: $0) })
        drive("transform.rotation.z", turns.map { NSNumber(value: $0 * Double.pi / 180.0) })
        drive("shadowOpacity", shade.map { NSNumber(value: $0) })
        DispatchQueue.main.asyncAfter(deadline: .now() + duration) {
            card.removeFromSuperview()
        }
        return true
    }
}
