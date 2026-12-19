import Foundation

/// One pass, driven only by display ticks. Children use the actual start of
/// their predecessor, even if an earlier transition missed its planned tick.
final class OfflineDemoTimeline {
    struct Stage: Decodable {
        let role: String
        let peak: Double
        let window: Double
    }
    struct Cue: Decodable {
        let stage: Stage?
        let id: String
        let at: Double?
        let after: String?
        /// Wait for a native callback. A declared duration alone cannot
        /// complete a sheet opening, enqueue, acknowledgement or history deletion.
        let when: String?
        let native: [String]?
        let preloadTab: String?
        let sends: Bool?
        /// A shortcut or injected message is stored directly, without a pending local send.
        let tracksMessage: Bool?
        /// Match the next native message effect to this send or arrival.
        let tracksEffect: Bool?
        let replyFromHistory: Int?
        let checkBottom: Bool?
        let overlap: String?
        let delay: Double?
        let settled: String?
        let earliest: Double?
        let latest: Double?
    }

    struct Entry {
        let index: Int
        let cue: Cue
        let duration: Double
    }

    enum Failure: Error {
        case invalidCue(String)
        case missedDeadline(String)
    }

    private var waiting: [Entry]
    private var started: [String: (start: Double, end: Double)] = [:]
    private var completed: [String: Double] = [:]
    private var stableSince: [Int: Double] = [:]
    private let deadline: Double

    init(entries: [Entry], deadline: Double) throws {
        self.waiting = entries
        self.deadline = deadline
        var known = Set<String>()
        for entry in entries {
            let cue = entry.cue
            let reference = cue.after ?? cue.overlap ?? cue.when
            // References point backwards in script order, ruling out cycles.
            guard !cue.id.isEmpty, !known.contains(cue.id),
                  [cue.at != nil, cue.after != nil, cue.overlap != nil, cue.when != nil].filter({ $0 }).count == 1,
                  reference.map({ known.contains($0) }) ?? true,
                  entry.duration >= 0, (cue.delay ?? 0) >= 0,
                  (cue.earliest ?? -.infinity) <= (cue.latest ?? deadline),
                  (cue.latest ?? deadline) <= deadline else {
                throw Failure.invalidCue(cue.id)
            }
            known.insert(cue.id)
        }
    }

    func didStart(_ entry: Entry, at now: Double) {
        self.started[entry.cue.id] = (now, now + entry.duration)
    }

    func didComplete(_ id: String, at now: Double) {
        guard let action = self.started[id], now >= action.start, self.completed[id] == nil else { return }
        self.completed[id] = now
    }

    /// Seek a covered player so that the last tick flows into frame zero.
    func loopPhase(from id: String, at now: Double, duration: Double) -> Double? {
        guard let origin = self.started[id]?.start, now - origin >= duration else { return nil }
        return now - origin - duration
    }

    var hasWaitingCues: Bool { !self.waiting.isEmpty }

    /// Hand a beat to the existing runner once, early enough for its touch
    /// pre-resolution and composer fades. UI probes run only after the parent.
    func release(now: Double, isSettled: (String) -> Bool) throws -> [(time: Double, index: Int)] {
        var result: [(time: Double, index: Int)] = []
        for entry in self.waiting {
            let cue = entry.cue
            let limit = cue.latest ?? self.deadline
            if now > limit + 0.020 { throw Failure.missedDeadline(cue.id) }
            let end = cue.after.flatMap { self.started[$0]?.end }
            let start = cue.overlap.flatMap { self.started[$0]?.start }
            let completion = cue.when.flatMap { self.completed[$0] }
            guard var base = cue.at ?? end ?? start ?? completion else { continue }
            if let target = cue.settled {
                guard now >= base else { continue }
                guard isSettled(target) else {
                    self.stableSince[entry.index] = nil
                    continue
                }
                // A single frame at the destination can be a spring crossing.
                if self.stableSince[entry.index] == nil { self.stableSince[entry.index] = now }
                guard now - (self.stableSince[entry.index] ?? now) >= 0.030 else { continue }
                base = now
            }
            let time = max(base + (cue.delay ?? 0), cue.earliest ?? -.infinity)
            if time > limit + 0.002 { throw Failure.missedDeadline(cue.id) }
            result.append((time, entry.index))
        }
        if !result.isEmpty {
            self.waiting.removeAll { item in result.contains { $0.index == item.index } }
        }
        return result
    }
}
