import Foundation
import UIKit
import CoreImage

/// advanced_chat_management (stage 2, DECISIONS 35): the old clip's archive — the rows lift as cards and fly one after
/// another up into the "Archived Chats" row (measured on the old iOS clip: each card's avatar ~21-23 frames up-right
/// into the archive row, shrinking to ~0.6-0.7, then gone under it; pipeline/clips/advanced_chat_management/drafts/
/// cards/track.txt). Each card is a still picture of its row with a shadow, played as keyframe animations on the render
/// server (a list's main-thread work does not hold it); the row is hidden at its card's takeoff and the chat archived
/// there (`archive`), so the list's own rows rise under the cards and the archive row's preview updates.
///
/// The way back (`runBack`, MY-REMARKS 07 (3): the return by reverse animations): the same cards come out of the
/// archive row and fly down into their rows; each chat is unarchived just before its card lands and the card fades out
/// once the list shows the row under it.
///
/// The cards are made ahead (`prepare`, on a still screen): taking three row snapshots and building their layers took
/// 31 ms of the main thread at the takeoff (take acm_ios_s2_7), two frames in which the screen could not move.
final class OfflineDemoArchiveFly {
    struct Card {
        let key: AnyHashable
        let row: UIView
        let delay: Double
        let endScale: CGFloat
        let archive: () -> Void
    }

    struct BackCard {
        let key: AnyHashable
        let delay: Double
        let unarchive: () -> Void
        /// the row's view in the list once it is back (nil while it is not)
        let rowView: () -> UIView?
    }

    /// a card ready to fly: its plate (in the window, hidden) and where it flies between
    final class Prepared {
        let plate: CALayer
        let snapshot: CALayer
        let blurredSnapshot: CALayer
        let rowFrame: CGRect
        let avatarInRow: CGPoint
        let target: CGPoint
        var endScale: CGFloat = 0.65

        init(plate: CALayer, snapshot: CALayer, blurredSnapshot: CALayer, rowFrame: CGRect, avatarInRow: CGPoint, target: CGPoint) {
            self.plate = plate
            self.snapshot = snapshot
            self.blurredSnapshot = blurredSnapshot
            self.rowFrame = rowFrame
            self.avatarInRow = avatarInRow
            self.target = target
        }
    }

    /// the cards of the last archive flight, by key (the peer id), kept for the way back
    private static var kept: [AnyHashable: Prepared] = [:]
    private static var preview: UIImageView?
    private static var stack: CALayer?
    private static var backdrop: CALayer?
    private static var returnList: (paper: CALayer, stack: CALayer, preview: UIImageView?)?


    /// cards prepared for the next archive flight, by key
    private static var prepared: [AnyHashable: Prepared] = [:]
    private static var running: [OfflineDemoArchiveFly] = []
    private var layers: [CALayer] = []
    private static let blurContext = CIContext(options: nil)

    private static func makePlate(row: UIView, window: UIWindow, avatarInRow: CGPoint, target: CGPoint) -> Prepared? {
        guard row.window != nil, row.bounds.width > 1.0, row.bounds.height > 1.0 else {
            return nil
        }
        // a still picture of the row, not snapshotView: that is a live replica which keeps its source hidden while it
        // is on screen — when the list put the same row node back for an unarchived chat, the row stayed hidden under
        // its card and showed pale through the card's fade-out (take acm_ios_s2_10 f256-f258: the row identical before
        // and after the fade, washed out only during it)
        let format = UIGraphicsImageRendererFormat()
        format.scale = max(1.0, row.traitCollection.displayScale)
        format.opaque = false
        let image = UIGraphicsImageRenderer(bounds: row.bounds, format: format).image { _ in
            row.drawHierarchy(in: row.bounds, afterScreenUpdates: false)
        }
        let snapshot = CALayer()
        snapshot.contents = image.cgImage
        snapshot.contentsScale = format.scale
        let blurredSnapshot = CALayer()
        if let cg = image.cgImage, let filter = CIFilter(name: "CIGaussianBlur") {
            let ci = CIImage(cgImage: cg).clampedToExtent()
            filter.setValue(ci, forKey: kCIInputImageKey)
            filter.setValue(6.0 * format.scale, forKey: kCIInputRadiusKey)
            let ciCtx = Self.blurContext
            if let outCI = filter.outputImage?.cropped(to: CIImage(cgImage: cg).extent),
               let blurredCG = ciCtx.createCGImage(outCI, from: CIImage(cgImage: cg).extent) {
                blurredSnapshot.contents = blurredCG
            } else {
                blurredSnapshot.contents = cg
            }
        } else {
            blurredSnapshot.contents = image.cgImage
        }
        blurredSnapshot.contentsScale = format.scale
        let rowFrame = row.convert(row.bounds, to: window)
        let plate = CALayer()
        plate.allowsGroupOpacity = true
        plate.bounds = CGRect(origin: .zero, size: rowFrame.size)
        plate.backgroundColor = UIColor.white.cgColor
        plate.cornerRadius = 0.0
        plate.shadowColor = UIColor(white: 0.13, alpha: 1.0).cgColor
        plate.shadowOpacity = 0.0
        plate.shadowRadius = 0.0
        plate.shadowOffset = CGSize(width: 0.0, height: 1.65)
        // Let Core Animation derive the silhouette from the actual rounded plate.
        // A fixed shadow path was still rounded as the card merged with its row.
        plate.cornerCurve = .continuous
        snapshot.cornerCurve = .continuous
        blurredSnapshot.cornerCurve = .continuous
        snapshot.frame = CGRect(origin: .zero, size: rowFrame.size)
        snapshot.cornerRadius = 0.0
        snapshot.masksToBounds = true
        blurredSnapshot.frame = CGRect(origin: .zero, size: rowFrame.size)
        blurredSnapshot.cornerRadius = 0.0
        blurredSnapshot.masksToBounds = true
        blurredSnapshot.opacity = 0.0
        plate.addSublayer(snapshot)
        plate.addSublayer(blurredSnapshot)
        plate.anchorPoint = CGPoint(x: avatarInRow.x / rowFrame.width, y: avatarInRow.y / rowFrame.height)
        plate.position = CGPoint(x: rowFrame.minX + avatarInRow.x, y: rowFrame.minY + avatarInRow.y)
        plate.opacity = 0.0
        window.layer.addSublayer(plate)
        return Prepared(plate: plate, snapshot: snapshot, blurredSnapshot: blurredSnapshot, rowFrame: rowFrame, avatarInRow: avatarInRow, target: target)
    }

    /// Snapshots and layers of the rows, made on a still screen before the flight (`run` uses them by key).
    static func prepare(rows: [(key: AnyHashable, row: UIView)], window: UIWindow, avatarInRow: CGPoint, target: CGPoint, log: @escaping (String) -> Void) {
        let start = CACurrentMediaTime()
        for (_, card) in OfflineDemoArchiveFly.prepared {
            card.plate.removeFromSuperlayer()
        }
        OfflineDemoArchiveFly.prepared = [:]
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        // Build the rest of the list in its original geometry before Postbox changes
        // the row order. The following cells are already laid out beyond the fold.
        Self.returnList = nil
        Self.preview?.removeFromSuperview()
        Self.preview = nil
        Self.stack?.removeFromSuperlayer()
        Self.backdrop?.removeFromSuperlayer()
        Self.stack = nil
        Self.backdrop = nil
        if let first = rows.first?.row, let last = rows.last?.row, let parent = first.superview {
            let firstFrame = first.convert(first.bounds, to: window)
            let lastFrame = last.convert(last.bounds, to: window)
            let paper = CALayer()
            paper.backgroundColor = UIColor.white.cgColor
            paper.frame = CGRect(x: 0, y: firstFrame.minY, width: window.bounds.width, height: window.bounds.height - firstFrame.minY)
            paper.isHidden = true
            window.layer.addSublayer(paper)
            Self.backdrop = paper
            // Preserve the whole subtitle, including its last line, until the new
            // labels below have settled. It will uncover progressively, from left.
            let summary = CGRect(x: 80, y: firstFrame.minY - firstFrame.height + 26, width: firstFrame.width - 80, height: firstFrame.height - 27)
            let image = UIGraphicsImageRenderer(size: summary.size).image { ctx in
                ctx.cgContext.translateBy(x: -summary.minX, y: -summary.minY)
                window.drawHierarchy(in: window.bounds, afterScreenUpdates: false)
            }
            let cover = UIImageView(image: image)
            cover.isUserInteractionEnabled = false
            cover.frame = summary
            cover.isHidden = true
            window.addSubview(cover)
            Self.preview = cover

            let stack = CALayer()
            stack.frame = CGRect(x: 0, y: lastFrame.maxY, width: firstFrame.width, height: paper.bounds.height)
            let format = UIGraphicsImageRendererFormat()
            format.scale = window.traitCollection.displayScale
            format.opaque = true
            var count = 0
            let contents = UIGraphicsImageRenderer(size: stack.bounds.size, format: format).image { ctx in
                UIColor.white.setFill()
                ctx.fill(stack.bounds)
                // Use the fully composed list for the normal visible area.
                ctx.cgContext.saveGState()
                ctx.cgContext.translateBy(x: 0, y: -lastFrame.maxY)
                window.drawHierarchy(in: window.bounds, afterScreenUpdates: false)
                ctx.cgContext.restoreGState()
                // Native preloaded rows replace the area below the tab bar.
                for row in parent.subviews where !row.isHidden && row.alpha > 0.1 {
                    let rect = row.convert(row.bounds, to: window)
                    guard rect.minY >= lastFrame.maxY - 0.5, rect.width > firstFrame.width * 0.95, rect.height > 52, rect.height < 110 else { continue }
                    let dest = rect.offsetBy(dx: 0, dy: -lastFrame.maxY)
                    guard dest.minY < stack.bounds.height else { continue }
                    if rect.maxY > window.bounds.height - 125 {
                        ctx.cgContext.saveGState()
                        ctx.cgContext.clip(to: dest)
                        // An individual ChatListItemNode has transparent margins.
                        // UIKit can clear a destination rectangle with copy blending
                        // before painting it. Capture the row with alpha first, then
                        // composite over the same white used by the live list.
                        let transparent = UIGraphicsImageRendererFormat()
                        transparent.opaque = false
                        transparent.scale = format.scale
                        let rowImage = UIGraphicsImageRenderer(bounds: row.bounds, format: transparent).image { canvas in
                            canvas.cgContext.translateBy(x: row.bounds.minX, y: row.bounds.minY)
                            row.layer.render(in: canvas.cgContext)
                        }
                        ctx.cgContext.setFillColor(UIColor.white.cgColor)
                        ctx.cgContext.fill(dest)
                        rowImage.draw(in: dest, blendMode: .normal, alpha: 1.0)
                        ctx.cgContext.restoreGState()
                    }
                    count += 1
                }
            }
            stack.contents = contents.cgImage
            stack.contentsScale = format.scale
            stack.isHidden = true
            window.layer.addSublayer(stack)
            Self.stack = stack
            log("archiveFly: stack y=\(lastFrame.maxY) to \(firstFrame.minY), \(count) following rows")
        }
        for item in rows {
            if let card = OfflineDemoArchiveFly.makePlate(row: item.row, window: window, avatarInRow: avatarInRow, target: target) {
                OfflineDemoArchiveFly.prepared[item.key] = card
            }
        }
        CATransaction.commit()
        log("archiveFly: prepared \(OfflineDemoArchiveFly.prepared.count) cards in \(Int(((CACurrentMediaTime() - start) * 1000.0).rounded())) ms")
    }

    /// Spatial samples of the three avatar centres in the supplied 60 fps
    /// master. x is travel in points, y is progress towards the archive,
    /// the third channel is scale. Their different turning radii are important.
    private static let traces: [[(CGFloat, CGFloat, CGFloat)]] = [
        [
            (0.0, 0.0, 1), (0.69, 0.0087, 0.995), (2.06, 0.0261, 0.995), (2.75, 0.0435, 0.98),
            (4.12, 0.0696, 0.98), (5.5, 0.113, 0.965), (6.87, 0.1565, 0.96), (8.25, 0.213, 0.95),
            (9.28, 0.2826, 0.95), (9.62, 0.3652, 0.94), (10.31, 0.4522, 0.94), (10.65, 0.5522, 0.935),
            (11.68, 0.6522, 0.93), (13.74, 0.7565, 0.915), (16.15, 0.8522, 0.91), (19.24, 0.9391, 0.89),
            (22.33, 1.0217, 0.87), (26.11, 1.0957, 0.84), (30.24, 1.1565, 0.815), (35.05, 1.2087, 0.795),
            (39.86, 1.2522, 0.76), (45.01, 1.2174, 0.73), (50.16, 1.1783, 0.69), (55.16, 1.1673, 0.65),
            (60.16, 1.1563, 0.61), (65.16, 1.1453, 0.57),
        ],
        [
            (0.0, 0.0, 1), (0.34, 0.0066, 0.995), (1.37, 0.0219, 0.985), (2.41, 0.0416, 0.98),
            (3.78, 0.07, 0.975), (5.15, 0.1072, 0.965), (6.53, 0.1488, 0.96), (7.56, 0.2013, 0.95),
            (8.59, 0.2626, 0.95), (9.28, 0.3326, 0.95), (9.62, 0.4114, 0.935), (9.96, 0.4967, 0.935),
            (11.34, 0.5864, 0.92), (13.06, 0.6783, 0.92), (15.46, 0.7681, 0.905), (18.21, 0.8534, 0.885),
            (21.65, 0.93, 0.87), (25.43, 0.9934, 0.845), (29.55, 1.046, 0.82), (34.02, 1.0853, 0.795),
            (38.83, 1.1116, 0.755), (43.83, 1.1006, 0.715), (48.83, 1.0896, 0.675), (53.83, 1.0786, 0.635),
        ],
        [
            (0.0, 0.0, 1), (0.34, 0.0029, 1.0), (0.69, 0.0116, 0.995), (1.72, 0.0276, 0.985),
            (2.75, 0.0494, 0.98), (4.12, 0.0814, 0.975), (5.5, 0.1206, 0.96), (6.87, 0.1701, 0.96),
            (8.25, 0.2297, 0.955), (8.93, 0.2965, 0.94), (9.62, 0.3765, 0.935), (9.96, 0.4637, 0.935),
            (10.65, 0.5567, 0.935), (12.37, 0.6526, 0.92), (15.12, 0.7456, 0.91), (18.55, 0.8314, 0.89),
            (23.02, 0.907, 0.86), (28.17, 0.968, 0.825), (33.67, 1.0174, 0.8), (39.51, 1.0509, 0.755),
            (46.04, 1.0698, 0.725), (52.57, 1.0581, 0.68), (59.1, 1.0436, 0.64), (65.97, 1.0305, 0.59),
            (72.84, 1.0174, 0.555), (78.84, 1.0064, 0.515), (84.84, 0.9954, 0.475), (90.84, 0.9844, 0.435),
        ],
    ]

    // Normalized motion of the first following row. Starts with the last
    // takeoff, peaks at 9% of the distance per frame and rolls into rest.
    private static let collapse: [Double] = [0, 0.004, 0.017, 0.030, 0.051, 0.081, 0.124, 0.179, 0.261, 0.350, 0.436, 0.513, 0.581, 0.632, 0.679, 0.718, 0.752, 0.782, 0.808, 0.833, 0.855, 0.872, 0.889, 0.906, 0.919, 0.932, 0.941, 0.953, 0.962, 0.966, 0.974, 0.979, 0.983, 0.991, 0.993, 0.997, 1]

    private static func animate(_ layer: CALayer, _ key: String, _ values: [Any], begin: Double, duration: Double) {
        let animation = CAKeyframeAnimation(keyPath: key)
        animation.values = values
        animation.calculationMode = .linear
        animation.duration = duration
        animation.beginTime = layer.convertTime(begin, from: nil)
        animation.fillMode = .both
        animation.isRemovedOnCompletion = false
        layer.add(animation, forKey: "archiveFly." + key)
    }

    static func run(cards: [Card], window: UIWindow, avatarInRow: CGPoint, target: CGPoint, flightFrames: Int, log: @escaping (String) -> Void) {
        let now = CACurrentMediaTime()
        guard let paper = Self.backdrop, let stack = Self.stack, cards.allSatisfy({ Self.prepared[$0.key] != nil }) else {
            log("archiveFly: no prepared list")
            cards.forEach { $0.archive() }
            return
        }
        Self.backdrop = nil
        Self.stack = nil
        Self.kept = [:]
        let summary = Self.preview
        Self.preview = nil
        Self.returnList = (paper, stack, summary)
        let finalLaunch = cards.map { $0.delay }.max() ?? 0
        let settleStart = now + finalLaunch
        let settleDuration = Double(Self.collapse.count - 1) / 60
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        paper.isHidden = false
        stack.isHidden = false
        let rise = stack.frame.minY - paper.frame.minY
        let positions = Self.collapse.map { NSNumber(value: Double(stack.position.y) - $0 * Double(rise)) }
        Self.animate(stack, "position.y", positions, begin: settleStart, duration: settleDuration)
        // Lift the old paragraph, then reveal the whole new paragraph.
        // The opaque strip between the two is the actual empty right edge
        // of this same archive cell, above its bottom separator.
        var backing: CALayer?
        if let cover = summary {
            cover.isHidden = false
            let strip = CALayer()
            strip.frame = cover.frame
            strip.contents = cover.image?.cgImage
            strip.contentsRect = CGRect(x: 0.986, y: 0.44, width: 0.006, height: 0.08)
            window.layer.insertSublayer(strip, below: cover.layer)
            backing = strip
            let fade = (0 ... 8).map { n -> NSNumber in
                let t = Double(n) / 8.0
                return NSNumber(value: 1.0 - t * t * (3.0 - 2.0 * t))
            }
            Self.animate(cover.layer, "opacity", fade, begin: settleStart + 0.192, duration: 0.135)
            Self.animate(strip, "opacity", fade, begin: settleStart + 0.327, duration: 0.165)
        }
        for (index, card) in cards.enumerated() {
            guard let prepared = Self.prepared.removeValue(forKey: card.key) else { continue }
            Self.kept[card.key] = prepared
            prepared.endScale = card.endScale
            let plate = prepared.plate
            let trace = Self.traces[min(Self.traces.count - 1, index)]
            let time = now + card.delay
            let duration = Double(trace.count - 1) / 60.0
            let origin = CGPoint(x: prepared.rowFrame.minX + prepared.avatarInRow.x, y: prepared.rowFrame.minY + prepared.avatarInRow.y)
            let height = origin.y - prepared.target.y
            let widthFactor = Double(window.bounds.width / 402.0)
            let count = trace.count - 1
            var positions: [NSValue] = []
            var scales: [NSNumber] = []
            var opacity: [NSNumber] = []
            var corners: [NSNumber] = []
            var shadows: [NSNumber] = []
            var radii: [NSNumber] = []
            var blur: [NSNumber] = []
            func soften(_ t: Double) -> Double {
                let p = min(1.0, max(0.0, t))
                return p * p * (3 - 2 * p)
            }
            for (n, sample) in trace.enumerated() {
                let lift = soften(Double(n) / 6)
                let remain = Double(count - n)
                let dissolve = soften(remain / 3.7)
                let shadow = lift * soften(remain / 7.0)
                let px = origin.x + sample.0 * CGFloat(widthFactor)
                let py = origin.y - height * sample.1
                positions.append(NSValue(cgPoint: CGPoint(x: px, y: py)))
                scales.append(NSNumber(value: Double(sample.2)))
                opacity.append(NSNumber(value: dissolve))
                corners.append(NSNumber(value: 12.0 * lift))
                shadows.append(NSNumber(value: 0.115 * shadow))
                radii.append(NSNumber(value: 5.75 * shadow))
                blur.append(NSNumber(value: 1 - soften((remain - 2.8) / 4.0)))
            }
            plate.opacity = 1
            // All rows start on their own centres. A later card never takes
            // the position of a row that has already left the list.
            Self.animate(plate, "position", positions, begin: time, duration: duration)
            Self.animate(plate, "transform.scale", scales, begin: time, duration: duration)
            Self.animate(plate, "opacity", opacity, begin: time, duration: duration)
            Self.animate(plate, "shadowOpacity", shadows, begin: time, duration: duration)
            Self.animate(plate, "shadowRadius", radii, begin: time, duration: duration)
            for layer in [plate, prepared.snapshot, prepared.blurredSnapshot] {
                Self.animate(layer, "cornerRadius", corners, begin: time, duration: duration)
            }
            Self.animate(prepared.blurredSnapshot, "opacity", blur, begin: time, duration: duration)
        }
        // Once the animated stack covers the complete list, retire the
        // underlay first. Cross-fading *both* formerly created a bright flash
        // between the two perfectly aligned copies of the same row.
        Self.animate(paper, "opacity", [1.0, 0.0], begin: settleStart + settleDuration, duration: 1.0 / 60.0)
        Self.animate(stack, "opacity", [1.0, 0.8, 0.5, 0.2, 0.0], begin: settleStart + settleDuration + 1.0 / 60.0, duration: 4.0 / 60.0)
        CATransaction.commit()
        // The data source commits once behind the moving stack. Both the
        // target list order and its summary have time to draw before reveal.
        cards.first?.archive()
        log("archiveFly: \(Self.kept.count) rows, one transaction, rise \(rise) pt")
        let cardsToRemove = Array(Self.kept.values)
        DispatchQueue.main.asyncAfter(deadline: .now() + finalLaunch + settleDuration + 0.12) {
            CATransaction.begin()
            CATransaction.setDisableActions(true)
            summary?.removeFromSuperview()
            backing?.removeFromSuperlayer()
            paper.removeFromSuperlayer()
            stack.removeFromSuperlayer()
            for item in cardsToRemove {
                item.plate.removeAllAnimations()
                item.plate.opacity = 0
                item.plate.removeFromSuperlayer()
            }
            CATransaction.commit()
        }
    }

    /// Return the original list as one scrolling surface below the pinned
    /// archive. Use the same row contents prepared for the outgoing flight.
    /// No plate, shadow, opacity or scale animation is replayed on any row.
    static func restoreList(keys: [AnyHashable], window: UIWindow, frames: Int, restore: @escaping () -> Void,
                            landed: @escaping () -> Bool, log: @escaping (String) -> Void) -> Bool {
        guard let list = Self.returnList, frames > 0, !keys.isEmpty else { return false }
        let rows = keys.compactMap { Self.kept[$0] }
        let viewport = list.paper
        let travel = list.stack.frame.minY - viewport.frame.minY
        guard rows.count == keys.count, travel > 0, rows.allSatisfy({ $0.snapshot.contents != nil }) else { return false }
        Self.returnList = nil
        Self.kept.removeAll()
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        viewport.removeAllAnimations()
        viewport.isHidden = false
        viewport.opacity = 1
        viewport.masksToBounds = true
        let content = CALayer()
        content.frame = CGRect(x: 0, y: 0, width: viewport.bounds.width, height: viewport.bounds.height + travel)
        content.backgroundColor = UIColor.white.cgColor
        viewport.addSublayer(content)
        for row in rows {
            let item = CALayer()
            item.contents = row.snapshot.contents
            item.contentsScale = row.snapshot.contentsScale
            item.frame = row.rowFrame.offsetBy(dx: -viewport.frame.minX, dy: -viewport.frame.minY)
            content.addSublayer(item)
        }
        let following = list.stack
        following.removeAllAnimations()
        following.isHidden = false
        following.opacity = 1
        following.frame = CGRect(origin: CGPoint(x: 0, y: travel), size: following.bounds.size)
        content.addSublayer(following)
        window.layer.addSublayer(viewport)
        let now = CACurrentMediaTime()
        let duration = Double(frames) / 60.0
        let positions = (0 ... frames).map { frame -> NSNumber in
            let progress = Self.ease(Double(frame) / Double(frames))
            return NSNumber(value: Double(content.position.y) - Double(travel) * (1.0 - progress))
        }
        Self.animate(content, "position.y", positions, begin: now, duration: duration)
        if let preview = list.preview {
            preview.layer.removeAllAnimations()
            preview.isHidden = false
            window.addSubview(preview)
            Self.animate(preview.layer, "opacity", [0.0, 0.08, 0.3, 0.7, 0.92, 1.0], begin: now, duration: 0.15)
        }
        CATransaction.commit()
        log("archiveList: \(rows.count) rows in one strip, travel \(Int(travel)) pt over \(frames) frames")
        // The live order changes once, while the scrolling surface covers it.
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.16, execute: restore)
        DispatchQueue.main.asyncAfter(deadline: .now() + duration + 0.06) {
            let aligned = landed()
            CATransaction.begin()
            CATransaction.setDisableActions(true)
            viewport.removeFromSuperlayer()
            list.preview?.removeFromSuperview()
            CATransaction.commit()
            log("archiveList: aligned \(aligned)")
        }
        return true
    }

    /// The way back: each kept card comes out of the archive row (fading in at its end point, its end scale) and flies
    /// down on the same curve into its row; `landingLead` s before it lands the chat is unarchived (the list inserts the
    /// row under it); 9 frames after the last landing all cards fade out together (6 frames).
    static func runBack(cards: [BackCard], window: UIWindow, flightFrames: Int, landingLead: Double, log: @escaping (String) -> Void) {
        let flight = OfflineDemoArchiveFly()
        OfflineDemoArchiveFly.running.append(flight)
        let now = CACurrentMediaTime()
        let duration = Double(flightFrames) / 60.0
        var maxEnd = 0.0
        CATransaction.begin()
        CATransaction.setDisableActions(true)
        // The list inserts three rows independently. Keep the following
        // rows on the same display clock as the last returning card until
        // they reach the exact positions of the live cells underneath.
        let list = Self.returnList
        Self.returnList = nil
        if let list, let last = cards.last {
            let paper = list.paper
            let stack = list.stack
            for layer in [paper, stack] {
                layer.removeAllAnimations()
                layer.isHidden = false
                layer.opacity = 1.0
                window.layer.addSublayer(layer)
            }
            let rise = Double(stack.frame.minY - paper.frame.minY)
            let positions = (0 ... flightFrames).map { frame -> NSNumber in
                let t = Double(frame) / Double(flightFrames)
                let progress = Self.ease(t)
                // Let the card open space first, while its rounded lower
                // edge is still smaller than the full-width row.
                let expansion = progress - 0.13 * progress * (1.0 - progress)
                return NSNumber(value: Double(stack.position.y) - rise * (1.0 - expansion))
            }
            Self.animate(stack, "position.y", positions, begin: now + last.delay, duration: duration)
            if let preview = list.preview {
                // The original archive caption is already rendered. Reveal
                // it once, before the individual database inserts start.
                preview.layer.removeAllAnimations()
                preview.isHidden = false
                window.addSubview(preview)
                let finish = now + max(0, duration - landingLead - 1.0 / 60.0)
                Self.animate(preview.layer, "opacity", [0.0, 0.08, 0.3, 0.7, 0.92, 1.0], begin: finish - 0.12, duration: 0.12)
            }
            log("unarchiveFly: following rows travel \(Int(rise)) pt with card \(cards.count)")
        }
        for card in cards {
            guard let kept = OfflineDemoArchiveFly.kept[card.key] else {
                log("unarchiveFly: no card kept for \(card.key) (no archive flight before)")
                continue
            }
            let plate = kept.plate
            plate.removeAllAnimations()
            kept.snapshot.removeAllAnimations()
            kept.blurredSnapshot.removeAllAnimations()
            kept.snapshot.opacity = 1.0
            kept.blurredSnapshot.opacity = 0.0
            plate.opacity = 0.0
            let rowPoint = CGPoint(x: kept.rowFrame.minX + kept.avatarInRow.x, y: kept.rowFrame.minY + kept.avatarInRow.y)
            plate.position = rowPoint
            plate.transform = CATransform3DIdentity
            window.layer.addSublayer(plate)
            flight.layers.append(plate)
            var positions: [NSValue] = []
            var scales: [NSNumber] = []
            var opacities: [NSNumber] = []
            var radii: [NSNumber] = []
            var shadowOpacities: [NSNumber] = []
            var shadowRadii: [NSNumber] = []
            var blurOpacities: [NSNumber] = []
            var sharpOpacities: [NSNumber] = []
            var keyTimes: [NSNumber] = []
            let startScale = max(0.52, kept.endScale * 0.67)
            for n in 0 ... flightFrames {
                let t = Double(n) / Double(flightFrames)
                let p = OfflineDemoArchiveFly.ease(t)
                let arc = sin(t * Double.pi) * 8.0
                let remaining = min(1.0, Double(flightFrames - n) / 7.0)
                let settle = remaining * remaining * (3.0 - 2.0 * remaining)
                let emerge = min(1.0, Double(n) / 5.0)
                let blurT = n <= 6 ? max(0.0, 1.0 - Double(n) / 6.0) : 0.0
                positions.append(NSValue(cgPoint: CGPoint(x: kept.target.x + (rowPoint.x - kept.target.x) * CGFloat(p) + CGFloat(arc), y: kept.target.y + (rowPoint.y - kept.target.y) * CGFloat(p))))
                scales.append(NSNumber(value: Double(startScale + (1.0 - startScale) * CGFloat(p * (2.0 - p)))))
                opacities.append(NSNumber(value: n <= 5 ? Double(n + 1) / 6.0 : 1.0))
                radii.append(NSNumber(value: 15.0 * settle))
                shadowOpacities.append(NSNumber(value: 0.18 * emerge * settle))
                shadowRadii.append(NSNumber(value: 11.0 * emerge * settle))
                blurOpacities.append(NSNumber(value: blurT))
                sharpOpacities.append(NSNumber(value: 1.0 - blurT * 0.85))
                keyTimes.append(NSNumber(value: t))
            }
            let beginTime = plate.convertTime(now, from: nil) + card.delay
            for (key, values) in [
                ("position", positions as [Any]),
                ("transform.scale", scales as [Any]),
                ("opacity", opacities as [Any]),
                ("cornerRadius", radii as [Any]),
                ("shadowOpacity", shadowOpacities as [Any]),
                ("shadowRadius", shadowRadii as [Any])
            ] {
                let animation = CAKeyframeAnimation(keyPath: key)
                animation.values = values
                animation.keyTimes = keyTimes
                animation.calculationMode = .linear
                animation.duration = duration
                animation.beginTime = beginTime
                animation.fillMode = .forwards
                animation.isRemovedOnCompletion = false
                plate.add(animation, forKey: "unarchiveFly." + key)
            }
            for (sub, opVals) in [(kept.snapshot, sharpOpacities), (kept.blurredSnapshot, blurOpacities)] {
                let rAnim = CAKeyframeAnimation(keyPath: "cornerRadius")
                rAnim.values = radii
                rAnim.keyTimes = keyTimes
                rAnim.calculationMode = .linear
                rAnim.duration = duration
                rAnim.beginTime = beginTime
                rAnim.fillMode = .forwards
                rAnim.isRemovedOnCompletion = false
                sub.add(rAnim, forKey: "unarchiveFly.cornerRadius")
                let oAnim = CAKeyframeAnimation(keyPath: "opacity")
                oAnim.values = opVals
                oAnim.keyTimes = keyTimes
                oAnim.calculationMode = .linear
                oAnim.duration = duration
                oAnim.beginTime = beginTime
                oAnim.fillMode = .forwards
                oAnim.isRemovedOnCompletion = false
                sub.add(oAnim, forKey: "unarchiveFly.opacity")
            }
            let index = flight.layers.count
            DispatchQueue.main.asyncAfter(deadline: .now() + max(0.0, card.delay + duration - landingLead), execute: {
                card.unarchive()
                log("unarchiveFly: card \(index) unarchived at +\(Int(((CACurrentMediaTime() - now) * 1000.0).rounded())) ms")
            })
            maxEnd = max(maxEnd, card.delay + duration)
        }
        // the cards fade out together, 9 frames after the last one lands (6 frames), on the render server's clock: by then
        // every row is in place under its card and drawn (an inserted row's content is drawn a few frames after it is
        // in place). Faded one by one from main-thread polls, two cards' fades left a single still frame between them
        // in half the takes (a held frame at f267 / f269, takes acm_ios_s2_10 / s2_11).
        let fadeBegin = now + maxEnd + 9.0 / 60.0
        if let list {
            // Retire the white underlay before fading the row snapshots
            // so the handoff cannot expose a white frame.
            Self.animate(list.paper, "opacity", [1.0, 0.0], begin: fadeBegin - 1.0 / 60.0, duration: 1.0 / 60.0)
            Self.animate(list.stack, "opacity", [1.0, 0.8, 0.5, 0.2, 0.0], begin: fadeBegin, duration: 6.0 / 60.0)
        }
        for plate in flight.layers {
            let fade = CABasicAnimation(keyPath: "opacity")
            fade.fromValue = 1.0
            fade.toValue = 0.0
            fade.beginTime = plate.convertTime(fadeBegin, from: nil)
            fade.duration = 6.0 / 60.0
            fade.fillMode = .forwards
            fade.isRemovedOnCompletion = false
            plate.add(fade, forKey: "unarchiveFly.fade")
        }
        CATransaction.commit()
        // whether the rows are in place when the cards start to fade (diagnostic)
        DispatchQueue.main.asyncAfter(deadline: .now() + max(0.0, fadeBegin - CACurrentMediaTime() - 1.0 / 60.0), execute: {
            var states: [String] = []
            for (index, card) in cards.enumerated() {
                guard let kept = OfflineDemoArchiveFly.kept[card.key] else {
                    continue
                }
                if let view = card.rowView(), view.window != nil {
                    let frame = view.convert(view.bounds, to: window)
                    states.append("\(index + 1): dy \(Int((frame.minY - kept.rowFrame.minY).rounded())) alpha \(view.alpha)")
                } else {
                    states.append("\(index + 1): no row")
                }
            }
            log("unarchiveFly: cards fade at +\(Int(((fadeBegin - now) * 1000.0).rounded())) ms; rows " + states.joined(separator: ", "))
        })
        DispatchQueue.main.asyncAfter(deadline: .now() + max(0.0, fadeBegin - CACurrentMediaTime()) + 6.0 / 60.0 + 0.05, execute: {
            CATransaction.begin()
            CATransaction.setDisableActions(true)
            list?.paper.removeFromSuperlayer()
            list?.stack.removeFromSuperlayer()
            list?.preview?.removeFromSuperview()
            for plate in flight.layers {
                plate.removeAllAnimations()
                plate.opacity = 0.0
                plate.removeFromSuperlayer()
            }
            CATransaction.commit()
        })
        log("unarchiveFly: \(flight.layers.count) cards, \(flightFrames) frames each, landed by \(Int((maxEnd * 1000.0).rounded())) ms")
        DispatchQueue.main.asyncAfter(deadline: .now() + maxEnd + 0.5, execute: {
            OfflineDemoArchiveFly.running.removeAll(where: { $0 === flight })
        })
    }

    /// Whether a layer or one of its sublayers (4 levels down) runs an opacity animation (an inserted row's fade-in).
    static func fading(_ layer: CALayer, depth: Int) -> Bool {
        if let keys = layer.animationKeys() {
            for key in keys {
                // a finite fade (an insertion); looping or long ones (an indicator's pulse) do not count
                if let animation = layer.animation(forKey: key) as? CAPropertyAnimation, let path = animation.keyPath, path == "opacity", animation.repeatCount < 2.0, animation.duration < 1.0 {
                    return true
                }
            }
        }
        if depth < 4, let sublayers = layer.sublayers {
            for sublayer in sublayers where OfflineDemoArchiveFly.fading(sublayer, depth: depth + 1) {
                return true
            }
        }
        return false
    }

    private final class MainThreadWatch: NSObject {
        let start: Double
        let until: Double
        let log: (String) -> Void
        var last: Double?
        var late: [String] = []
        var link: CADisplayLink?

        init(start: Double, until: Double, log: @escaping (String) -> Void) {
            self.start = start
            self.until = until
            self.log = log
        }

        @objc func tick(_ link: CADisplayLink) {
            let t = link.timestamp
            if let last = self.last, t - last > 1.5 / 60.0 {
                self.late.append("+\(Int(((last - self.start) * 1000.0).rounded()))..+\(Int(((t - self.start) * 1000.0).rounded()))")
            }
            self.last = t
            if t >= self.until {
                link.invalidate()
                self.link = nil
                self.log("archiveFly: main-thread frame gaps over 25 ms: " + (self.late.isEmpty ? "none" : self.late.joined(separator: ", ")))
                OfflineDemoArchiveFly.watches.removeAll(where: { $0 === self })
            }
        }
    }

    private static var watches: [MainThreadWatch] = []

    private static func watchMainThread(from start: Double, until: Double, log: @escaping (String) -> Void) {
        let watch = MainThreadWatch(start: start, until: until, log: log)
        let link = CADisplayLink(target: watch, selector: #selector(MainThreadWatch.tick(_:)))
        link.add(to: .main, forMode: .common)
        watch.link = link
        OfflineDemoArchiveFly.watches.append(watch)
    }

    /// cubic-bezier(0.35, 0.0, 0.25, 1.0): the old cards' travel (slow lift, fast middle, long settle)
    static func ease(_ x: Double) -> Double {
        let x1 = 0.38, y1 = 0.0, x2 = 0.39, y2 = 1.0
        var lo = 0.0, hi = 1.0
        for _ in 0 ..< 40 {
            let t = (lo + hi) / 2.0
            let bx = 3.0 * (1.0 - t) * (1.0 - t) * t * x1 + 3.0 * (1.0 - t) * t * t * x2 + t * t * t
            if bx < x {
                lo = t
            } else {
                hi = t
            }
        }
        let t = (lo + hi) / 2.0
        return 3.0 * (1.0 - t) * (1.0 - t) * t * y1 + 3.0 * (1.0 - t) * t * t * y2 + t * t * t
    }
}
