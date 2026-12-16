import Foundation

/// What a stopped take comes to on the recording screen.
public enum DualVideoMessageStopOutcome: Equatable {
    /// Its file, long enough to keep: the preview shows it.
    case kept
    /// Nothing worth keeping (a press let go at once): the screen goes back without a word.
    case discarded
    /// Long enough to keep, but its file could not be written (the writer failed while recording, as it was released,
    /// or as the file was finished): the screen goes back and the chat says the take was lost.
    case lost

    /// The shortest take that is kept.
    public static let minimumDuration = 0.3

    /// `fileWritten`: the stop gave a file; `duration`: how much the take recorded (its frames' span).
    public static func of(fileWritten: Bool, duration: Double) -> DualVideoMessageStopOutcome {
        guard duration > self.minimumDuration else {
            return .discarded
        }
        return fileWritten ? .kept : .lost
    }
}
