import Foundation
import TelegramCore

/// Offline promo demo (ai_compose stage 2, DECISIONS 43): how a scripted AI result reaches the AI Editor's Result text.
/// Filled from the demo profile (`aiEditor.aiResponses[].reveal` / `.steps`, TelegramUI's OfflineDemoProfile); empty
/// (the default, and always outside the demo) = the product: the whole result at once.
public enum TextProcessingOfflineDemo {
    /// A result streamed word by word with the text node's own reveal animation: the stream has reached
    /// n · (1 − (1 − u)^exponent) of its n characters at u = (t − delay) / duration (t from the result's arrival), and a
    /// word appears whole once the stream is 60 % into it (the old clip showed words half streamed; the last one then
    /// comes before the curve's slow tail).
    public struct Reveal {
        public var delay: Double
        public var duration: Double
        public var exponent: Double

        public init(delay: Double, duration: Double, exponent: Double) {
            self.delay = delay
            self.duration = duration
            self.exponent = exponent
        }
    }

    /// A Fix result shown correction by correction: at its arrival every diff range is put back to `oldTexts[i]`, then
    /// range i (in order) is corrected `times[i]` s after the arrival, each change cross-faded over `crossfade` s.
    public struct Steps {
        public var oldTexts: [String]
        public var times: [Double]
        public var crossfade: Double

        public init(oldTexts: [String], times: [Double], crossfade: Double) {
            self.oldTexts = oldTexts
            self.times = times
            self.crossfade = crossfade
        }
    }

    /// By the result's plain text.
    public static var reveals: [String: Reveal] = [:]
    public static var steps: [String: Steps] = [:]

    /// The Result text component that next shows exactly `text` arms its reveal (TextProcessingTextComponent).
    static var pendingReveal: (text: ComposedRichMessage, reveal: Reveal)?
    /// The text component whose text changes in the next update lays a still picture of its old text over the new one
    /// and fades it out over this many seconds.
    static var pendingCrossfade: Double?
}
