import Foundation

/// Optional motion on one scripted beat. All times are in clip seconds.
/// The same curve drives native layers, list offsets and synthetic fingers.
struct OfflineDemoMotion: Decodable {
    let hold: Double?
    let scale: Double?
    let zoomIn: Track?
    let zoomOut: Track?
    let sheet: Track?
    let bounce: Bounce?
    let flight: Flight?
    let move: Track?
    let settle: Double?
    let release: Double?
    let stickers: [String: Sticker]?

    struct Sticker: Decodable {
        let phase: Double
        let rate: Double

        // Phase refers to exported frame zero, independent of pre-roll or
        // when a recycled sticker cell becomes visible.
        func frame(at time: Double, count: Int) -> Int {
            let frame = Int((phase * Double(count) + time * 60.0 * rate).rounded())
            return (frame % count + count) % count
        }
    }

    struct Bounce: Decodable {
        let distance: Double
        let rebound: Double?
        let down: Track
        let up: Track

        var duration: Double { down.duration + up.duration }

        var offsets: [Double] {
            OfflineDemoMotion.samples(duration) { time in
                if time <= down.duration { return distance * down.value(time / down.duration) }
                let t = (time - down.duration) / up.duration
                // A short counter-movement with zero velocity at both ends.
                let envelope = 4 * t * (1 - t)
                return distance * (1.0 - up.value(t) - (rebound ?? 0) * envelope * envelope)
            }
        }
    }

    struct Flight: Decodable {
        let x: Track
        let y: Track
        let reveal: Track?
        var duration: Double { max(x.duration, y.duration) }
    }

    static func samples<Value>(_ duration: Double, evaluate: (Double) -> Value) -> [Value] {
        let count = max(1, Int(ceil(duration * 120.0)))
        return (0 ... count).map { evaluate(duration * Double($0) / Double(count)) }
    }

    // Sample the same motion the client uses. A slider starts immediately,
    // while a synthetic touch rests at each end of its path.
    static func dragProgress(duration: Double, settle: Double, release: Double, curve: (Double) -> Double) -> [Double] {
        let travel = max(duration, 1.0 / 60.0)
        let last = Int(((settle + travel + release) * 60.0).rounded())
        return (0 ... last).map { frame in
            let t = (Double(frame) / 60.0 - settle) / travel
            return frame == last ? 1.0 : curve(max(0.0, min(1.0, t)))
        }
    }

    struct Track: Decodable {
        let duration: Double
        let bezier: [Double]?
        let spring: Spring?
        let quint: Double?

        init(duration: Double, bezier: [Double]) {
            self.duration = duration
            self.bezier = bezier
            self.quint = nil
            self.spring = nil
        }

        init(duration: Double, peak: Double) {
            self.duration = duration
            self.quint = peak
            self.bezier = nil
            self.spring = nil
        }

        enum Keys: String, CodingKey { case duration, bezier, spring, quint }

        init(from decoder: Decoder) throws {
            let fields = try decoder.container(keyedBy: Keys.self)
            duration = try fields.decode(Double.self, forKey: .duration)
            bezier = try fields.decodeIfPresent([Double].self, forKey: .bezier)
            spring = try fields.decodeIfPresent(Spring.self, forKey: .spring)
            quint = try fields.decodeIfPresent(Double.self, forKey: .quint)
            guard (1.0 / 120.0 ... 30.0).contains(duration),
                  [bezier != nil, spring != nil, quint != nil].filter({ $0 }).count == 1,
                  quint.map({ $0 > 0 && $0 < 1 }) ?? true,
                  bezier.map({ $0.count == 4 && (0 ... 1).contains($0[0]) && (0 ... 1).contains($0[2]) }) ?? true,
                  spring?.isValid ?? true else {
                throw DecodingError.dataCorrupted(.init(codingPath: decoder.codingPath, debugDescription: "Expected a duration and one valid Bezier, spring or asymmetric quintic"))
            }
        }

        func value(_ t: Double) -> Double {
            if t <= 0 { return 0 }
            if t >= 1 { return 1 }
            if let peak = quint {
                // Allocate distance in proportion to phase length. Both halves
                // meet at (peak, peak) with slope 5, even for an early peak.
                let rising = t < peak
                let span = rising ? peak : 1 - peak
                let u = (rising ? t : 1 - t) / span
                let displacement = span * u * u * u * u * u
                return rising ? displacement : 1 - displacement
            }
            if let b = bezier {
                // Invert the x coordinate. The curve parameter is not time.
                func cubic(_ u: Double, _ a: Double, _ b: Double) -> Double {
                    let v = 1.0 - u
                    return u * (3 * v * v * a + u * (3 * v * b + u))
                }
                var lo = 0.0, hi = 1.0
                for _ in 0 ..< 20 {
                    let u = (lo + hi) * 0.5
                    if cubic(u, b[0], b[2]) < t { lo = u } else { hi = u }
                }
                return cubic((lo + hi) * 0.5, b[1], b[3])
            }
            guard let spring else { return t }
            // Let the spring run in real seconds. Smoothly remove any residual
            // displacement at the end so a finite track cannot snap to rest.
            let tail = max(0, (t - 0.75) * 4.0)
            return 1 - spring.remaining(t * duration) * (1 - tail * tail * (3 - 2 * tail))
        }

        var values: [Double] {
            OfflineDemoMotion.samples(duration) { value($0 / duration) }
        }
    }

    struct Spring: Decodable {
        let mass: Double
        let stiffness: Double
        let damping: Double
        let velocity: Double?

        var isValid: Bool {
            (0.01 ... 100).contains(mass) && (0.01 ... 10000).contains(stiffness)
                && (0 ... 1000).contains(damping) && abs(velocity ?? 0) <= 100
        }

        /// Solution of m*x'' + c*x' + k*x = 0 for unit initial displacement.
        func remaining(_ time: Double) -> Double {
            let a = damping / (2 * mass)
            let delta = stiffness / mass - a * a
            let b = a - (velocity ?? 0)
            if abs(delta) < 1e-8 { return exp(-a * time) * (1 + b * time) }
            let w = sqrt(abs(delta))
            if delta > 0 {
                return exp(-a * time) * (cos(w * time) + b / w * sin(w * time))
            }
            return 0.5 * ((1 + b / w) * exp((-a + w) * time) + (1 - b / w) * exp((-a - w) * time))
        }
    }
}
