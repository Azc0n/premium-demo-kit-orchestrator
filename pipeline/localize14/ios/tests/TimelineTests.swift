import Foundation

@main
struct TimelineTests {
    typealias Timeline = OfflineDemoTimeline

    static func entries(_ json: String) throws -> [Timeline.Entry] {
        let cues = try JSONDecoder().decode([Timeline.Cue].self, from: Data(json.utf8))
        return cues.enumerated().map { Timeline.Entry(index: $0.offset, cue: $0.element, duration: 0.4) }
    }

    static func main() throws {
        let items = try entries("""
        [
          {"id":"a","at":-0.1},
          {"id":"b","after":"a","delay":0.2},
          {"id":"c","overlap":"a","delay":0.1},
          {"id":"d","after":"b","settled":"file","delay":0.1}
        ]
        """)
        let timeline = try Timeline(entries: items, deadline: 2)
        let first = try timeline.release(now: -1) { _ in false }
        precondition(first.count == 1 && first[0].time == -0.1)
        timeline.didStart(items[0], at: 0.1)
        precondition(timeline.loopPhase(from: "missing", at: 8, duration: 6.5) == nil)
        precondition(timeline.loopPhase(from: "a", at: 6, duration: 6.5) == nil)
        precondition(abs(timeline.loopPhase(from: "a", at: 8.6, duration: 6.5)! - 2) < 0.0001)
        let next = try timeline.release(now: 0.1) { _ in false }
        precondition(next.count == 2 && abs(next[0].time - 0.7) < 0.0001 && next[1].time == 0.2)
        timeline.didStart(items[2], at: 0.2)
        timeline.didStart(items[1], at: 0.7)
        for t in [1.12, 1.14, 1.16, 1.18] {
            let waiting = try timeline.release(now: t) { $0 == "file" && t != 1.14 }
            precondition(waiting.isEmpty)
        }
        let last = try timeline.release(now: 1.20) { $0 == "file" }
        precondition(last.count == 1 && last[0].index == 3 && abs(last[0].time - 1.3) < 0.0001)
        let twice = try timeline.release(now: 1.25) { _ in true }
        precondition(twice.isEmpty)

        let glass = try entries("""
        [
          {"id":"button","at":0.0,"native":["glassIn"],"preloadTab":"file"},
          {"id":"tab","when":"button","settled":"files","delay":0.38,"earliest":0.95,"latest":1.4}
        ]
        """)
        let picker = try Timeline(entries: glass, deadline: 2)
        _ = try picker.release(now: 0) { _ in true }
        picker.didStart(glass[0], at: 0)
        let beforeOpening = try picker.release(now: 0.85) { _ in fatalError("Probed before opening") }
        precondition(beforeOpening.isEmpty)
        picker.didComplete("button", at: 0.86)
        // Even after the callback, a transient spring crossing is not enough.
        for t in [0.87, 0.89, 0.91, 0.93] {
            let pending = try picker.release(now: t) { $0 == "files" && t != 0.89 }
            precondition(pending.isEmpty)
        }
        let ready = try picker.release(now: 0.95) { $0 == "files" }
        precondition(ready.count == 1 && abs(ready[0].time - 1.33) < 0.0001)
        let interrupted = try Timeline(entries: glass, deadline: 2)
        _ = try interrupted.release(now: 0) { _ in true }
        interrupted.didStart(glass[0], at: 0)
        do {
            _ = try interrupted.release(now: 1.5) { _ in true }
            fatalError("Missing sheet callback did not fail the pass")
        } catch Timeline.Failure.missedDeadline("tab") {}

        let messages = try entries("""
        [
          {"id":"send","at":0.0,"sends":true},
          {"id":"ack","when":"send","latest":0.8},
          {"id":"rewind","when":"ack","delay":0.1},
          {"id":"delete","after":"rewind"},
          {"id":"end","when":"delete","latest":1.95}
        ]
        """)
        let pass = try Timeline(entries: messages, deadline: 2)
        func released(_ t: Double) throws -> [Int] {
            try pass.release(now: t) { _ in true }.map { $0.index }
        }
        // A callback from before the trigger must not unlock an action.
        pass.didComplete("send", at: -1)
        let trigger = try released(0)
        precondition(trigger == [0])
        pass.didStart(messages[0], at: 0)
        let noReceipt = try released(0.55)
        precondition(noReceipt.isEmpty)
        pass.didComplete("send", at: 0.6)
        let ack = try released(0.6)
        precondition(ack == [1])
        pass.didStart(messages[1], at: 0.6)
        let pending = try released(1.05)
        precondition(pending.isEmpty)
        pass.didComplete("ack", at: 1.1)
        pass.didComplete("ack", at: 1.2)
        let rewind = try pass.release(now: 1.2) { _ in true }
        precondition(rewind.count == 1 && abs(rewind[0].time - 1.2) < 0.0001)
        pass.didStart(messages[2], at: 1.2)
        let deletion = try released(1.6)
        precondition(deletion == [3])
        pass.didStart(messages[3], at: 1.6)
        pass.didComplete("delete", at: 1.8)
        let end = try released(1.8)
        precondition(end == [4] && !pass.hasWaitingCues)
        // The next pass cannot inherit the first pass's completion events.
        let fresh = try Timeline(entries: messages, deadline: 2)
        _ = try fresh.release(now: 0) { _ in true }
        fresh.didStart(messages[0], at: 0)
        do {
            _ = try fresh.release(now: 0.85) { _ in true }
            fatalError("missing enqueue was ignored")
        } catch Timeline.Failure.missedDeadline("ack") { }

        for json in [
            #"[{"id":"a","at":0},{"id":"a","at":1}]"#,
            #"[{"id":"a","after":"a"}]"#,
            #"[{"id":"a","when":"missing"}]"#,
            #"[{"id":"a","at":0},{"id":"b","when":"a","after":"a"}]"#,
            #"[{"id":"a","after":"b"},{"id":"b","after":"a"}]"#,
            #"[{"id":"a","at":0,"delay":-1}]"#,
            #"[{"id":"a","at":0,"after":"a"}]"#
        ] {
            do {
                _ = try Timeline(entries: entries(json), deadline: 2)
                fatalError("invalid timeline accepted")
            } catch Timeline.Failure.invalidCue { }
        }
        let late = try Timeline(entries: entries(#"[{"id":"x","at":0,"settled":"missing","latest":1}]"#), deadline: 2)
        do {
            _ = try late.release(now: 1.1) { _ in false }
            fatalError("missed deadline")
        } catch Timeline.Failure.missedDeadline { }
        print("Timeline scheduling tests passed")
    }
}
