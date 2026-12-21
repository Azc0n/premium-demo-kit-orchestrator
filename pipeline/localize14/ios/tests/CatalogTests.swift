import Foundation
@main struct PassCatalog {
    struct Plan: Decodable {
        let scene: String
        let lead, deadline, nativeDurationScale: Double
        let warmup: Bool
        let beats: [Beat]
        let motion: [String: OfflineDemoMotion]
    }
    struct Beat: Decodable {
        let action: String
        let name: String?
        let cue: OfflineDemoTimeline.Cue
        let warmup, warmupOnly: Bool?
        let hold: Double?
        let dragDuration: Double?
    }
    static func main() throws {
        let data = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))
        let fixtures = try JSONDecoder().decode([Plan].self, from: data)
        var passes = 0, actions = 0, callbacks = 0, failed = 0
        for plan in fixtures {
            for m in plan.motion.values {
                for track in [m.zoomIn, m.zoomOut, m.sheet, m.move, m.flight?.x, m.flight?.y,
                              m.flight?.reveal, m.bounce?.down, m.bounce?.up].compactMap({ $0 }) {
                    let samples = track.values
                    precondition(samples.first == 0 && abs(samples.last! - 1) < 1e-8, plan.scene)
                    if track.quint != nil {
                        precondition(zip(samples, samples.dropFirst()).allSatisfy { $0 <= $1 }, plan.scene)
                    }
                }
            }
            for warmup in (plan.warmup ? [true, false] : [false]) {
                let active = plan.beats.enumerated().filter { warmup ? ($0.element.warmup ?? true) : !($0.element.warmupOnly ?? false) }
                let entries = active.map { i,b -> OfflineDemoTimeline.Entry in
                    let m = plan.motion[b.cue.id]
                    var duration = m?.move?.duration ?? b.dragDuration ?? 0
                    if b.action == "tap" { duration = m?.hold ?? b.hold ?? 0.033 }
                    if ["hold", "longPress", "press"].contains(b.action) { duration = m?.hold ?? b.hold ?? 0.6 }
                    if ["drag", "swipe"].contains(b.action) {
                        duration += (m?.settle ?? 0.05) + (m?.release ?? 0.05)
                    }
                    if b.action == "effect", let m { duration = (m.zoomIn?.duration ?? 0) + (m.hold ?? 0) + (m.zoomOut?.duration ?? 0) }
                    return .init(index: i, cue: b.cue, duration: duration)
                }
                do {
                    let clock = try OfflineDemoTimeline(entries: entries, deadline: plan.deadline)
                    var queue: [(time: Double, index: Int)] = []
                    var executed = Set<String>()
                    var results: [(Double, String)] = []
                    let byIndex = Dictionary(uniqueKeysWithValues: entries.map { ($0.index, $0) })
                    for frame in Int(floor(-plan.lead * 60)) ... Int(ceil(plan.deadline * 60)) + 1 {
                        let time = Double(frame)/60
                        for event in results where event.0 <= time { clock.didComplete(event.1, at: time) }
                        results.removeAll { $0.0 <= time }
                        if clock.hasWaitingCues { queue += try clock.release(now: time) { _ in true } }
                        while let i = queue.firstIndex(where: { $0.time <= time + 0.002 }) {
                            let next = queue.remove(at: i)
                            let entry = byIndex[next.index]!
                            precondition(executed.insert(entry.cue.id).inserted)
                            clock.didStart(entry, at: time)
                            let beat = plan.beats[entry.index]
                            if entry.cue.native?.contains("glassIn") == true {
                                results.append((time + entry.duration + 0.4 * plan.nativeDurationScale, entry.cue.id))
                                callbacks += 1
                            } else if entry.cue.sends == true || entry.cue.tracksMessage == true || entry.cue.replyFromHistory != nil ||
                                (beat.name == "deliver" && entry.cue.tracksEffect == true) ||
                                ["confirmSentMessages", "deleteSent"].contains(beat.name ?? "") {
                                results.append((time + 0.03, entry.cue.id))
                                callbacks += 1
                            }
                            if clock.hasWaitingCues { queue += try clock.release(now: time) { _ in true } }
                        }
                    }
                    guard executed.count == entries.count else { failed += 1; print(plan.scene, "missing actions", entries.count-executed.count); continue }
                    actions += executed.count
                    passes += 1
                } catch {
                    print(plan.scene, warmup, error)
                    failed += 1
                }
            }
        }
        print("Fixtures",fixtures.count,"passes",passes,"actions",actions,"simulated callbacks",callbacks,"errors",failed)
        if failed != 0 { exit(1) }
    }
}
