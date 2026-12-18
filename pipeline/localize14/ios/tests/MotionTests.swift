import Foundation

@main
struct MotionTests {
    typealias Motion = OfflineDemoMotion

    static func main() throws {
        let path = URL(fileURLWithPath: CommandLine.arguments[1])
        let motion = try JSONDecoder().decode([String: Motion].self, from: Data(contentsOf: path))
        let bounce = motion["files"]!.bounce!
        let offsets = bounce.offsets
        precondition(offsets.first == 0 && abs(offsets.last!) < 1e-8)
        precondition(offsets.max()! > 13.9 && offsets.min()! < 0)

        let duck = motion["stickers"]!.stickers!["🦆"]!
        let whale = motion["stickers"]!.stickers!["🐳"]!
        precondition(duck.frame(at: 0, count: 180) == 108)
        precondition(duck.frame(at: 6.5, count: 180) == 108)
        precondition(whale.frame(at: 0, count: 180) == 54)
        precondition(whale.frame(at: -1, count: 180) == 171)

        let flight = motion["send"]!.flight!
        precondition(flight.duration == flight.x.duration && flight.y.duration < flight.duration)
        precondition(flight.y.value(flight.duration / flight.y.duration) == 1)
        let curve = motion["return"]!.move!
        precondition(curve.values.count == 61)
        precondition(curve.value(-0.2) == 0 && curve.value(1.1) == 1)
        precondition(zip(curve.values, curve.values.dropFirst()).allSatisfy { $0 < $1 })

        func decode(_ text: String) throws -> Motion.Track {
            try JSONDecoder().decode(Motion.Track.self, from: Data(text.utf8))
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
