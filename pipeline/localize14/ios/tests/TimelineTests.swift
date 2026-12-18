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

        for json in [
            #"[{"id":"a","at":0},{"id":"a","at":1}]"#,
            #"[{"id":"a","after":"a"}]"#,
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
