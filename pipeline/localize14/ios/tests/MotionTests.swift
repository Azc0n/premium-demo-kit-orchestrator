import Foundation

@main
struct MotionTests {
    typealias Motion = OfflineDemoMotion

    static func main() throws {
        // Keep curve tests independent of the current scene and art direction.
        // CatalogTests separately decodes and samples real compiled tracks.
        let bounce = try Motion.Bounce(distance: 14, rebound: 0.11,
            down: decode(#"{"duration":0.15,"quint":0.2}"#),
            up: decode(#"{"duration":0.4,"quint":0.2}"#))
        let offsets = bounce.offsets
        precondition(offsets.first == 0 && abs(offsets.last!) < 1e-8)
        precondition(offsets.max()! > 13.9 && offsets.min()! < 0)

        let duck = Motion.Sticker(phase: 0.6, rate: 360.0 / 438)
        precondition(duck.frame(at: 0, count: 180) == 108)
        precondition(duck.frame(at: 7.3, count: 180) == 108)
        precondition(duck.frame(at: -1, count: 180) == 59)

        let flight = try Motion.Flight(x: decode(#"{"duration":0.4,"quint":0.34}"#),
            y: decode(#"{"duration":0.3,"quint":0.34}"#), reveal: nil)
        precondition(abs(bounce.duration - 0.55) < 1e-8)
        precondition(flight.duration == flight.x.duration && flight.y.duration < flight.duration)
        precondition(flight.y.value(flight.duration / flight.y.duration) == 1)
        let drag = Motion.dragProgress(duration: 0.4, settle: 0.05, release: 0.05, curve: flight.x.value)
        precondition(drag.count == 31 && drag[3] == 0 && drag[27] == 1 && drag[30] == 1)
        precondition(abs(drag[15] - flight.x.value(0.5)) < 1e-10)
        let slider = Motion.dragProgress(duration: 0.4, settle: 0, release: 0, curve: flight.x.value)
        precondition(slider.count == 25 && slider[1] > 0 && slider[24] == 1)
        let curve = try decode(#"{"duration":0.5,"bezier":[0.26,0,0.16,1]}"#)
        precondition(curve.values.count == 61)
        precondition(curve.value(-0.2) == 0 && curve.value(1.1) == 1)
        precondition(zip(curve.values, curve.values.dropFirst()).allSatisfy { $0 < $1 })

        func decode(_ text: String) throws -> Motion.Track {
            try JSONDecoder().decode(Motion.Track.self, from: Data(text.utf8))
        }
        for peak in [0.20, 0.26, 0.34, 0.5] {
            let q = try decode(#"{"duration":0.5,"quint":\#(peak)}"#)
            let epsilon = 0.0000001
            precondition(q.value(-1) == 0 && q.value(1) == 1)
            precondition(abs(q.value(peak) - peak) < 1e-12)
            precondition(abs(q.value(peak / 2) - peak / 32) < 1e-12)
            precondition(abs(1 - q.value((1 + peak) / 2) - (1 - peak) / 32) < 1e-12)
            precondition(abs((q.value(peak) - q.value(peak - epsilon)) / epsilon - 5) < 1e-4)
            precondition(abs((q.value(peak + epsilon) - q.value(peak)) / epsilon - 5) < 1e-4)
            precondition(zip(q.values, q.values.dropFirst()).allSatisfy { $0 < $1 })
        }
        let linear = try decode(#"{"duration":0.2,"bezier":[0.05,0.05,0.15,0.15]}"#)
        precondition(abs(linear.value(0.5) - 0.5) < 0.00001)
        let ease = try decode(#"{"duration":0.2,"bezier":[0.42,0,1,1]}"#)
        precondition(abs(ease.value(0.5) - 0.315357) < 0.00001)
        for damping in [8, 20, 35, 1000] {
            let text = #"{"duration":1,"spring":{"mass":1,"stiffness":100,"damping":\#(damping),"velocity":1}}"#
            let track = try decode(text)
            precondition(track.values.first == 0 && track.values.last == 1)
            precondition(track.values.allSatisfy { $0.isFinite })
            precondition((track.values.max()! > 1) == (damping < 20))
        }
        for text in [
            #"{"duration":0.5,"quint":0}"#,
            #"{"duration":0.5,"quint":1}"#,
            #"{"duration":0.5,"quint":0.2,"bezier":[0,0,1,1]}"#,
            #"{"duration":0,"bezier":[0,0,1,1]}"#,
            #"{"duration":0.5,"bezier":[2,0,1,1]}"#,
            #"{"duration":0.5,"bezier":[0,0]}"#,
            #"{"duration":0.5,"spring":{"mass":0,"stiffness":100,"damping":8}}"#,
            #"{"duration":0.5,"bezier":[0,0,1,1],"spring":{"mass":1,"stiffness":100,"damping":8}}"#,
            #"{"duration":0.5}"#
        ] {
            precondition((try? decode(text)) == nil)
        }
        print("Motion checks passed")
    }
}
