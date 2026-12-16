import Foundation
import TelegramPresentationData
import DualRoundVideoModel

/// Every user-visible string of the recording screen, read once from the app's strings: Telegram's own where it has
/// one, `DualVideo.*` for the rest.
public struct DualVideoMessageStrings {
    public let slideToCancel: String
    public let cancel: String
    public let switchCamera: String
    public let dualCamera: String
    public let music: String
    public let musicPlaying: String
    public let musicPaused: String
    public let gestureReactions: String
    public let dualCameraMode: String
    public let newBadge: String
    public let flash: String
    public let on: String
    public let off: String
    public let playOnce: String
    public let playOnceEnabled: String
    /// Markdown: the bold part is the button's name.
    public let playOnceHint: String
    public let showSign: String
    public let continueRecording: String
    /// The part kept could not be cut out of the recording: nothing went.
    public let trimFailed: String
    /// The same under "continue recording": the recording did not go on.
    public let trimFailedContinue: String
    public let shapeNames: [DualRoundVideoShape: String]
    /// The front camera's masks, as the dial names them.
    public let maskNames: [DualCameraMask: String]

    public init(strings: PresentationStrings) {
        self.slideToCancel = strings.Conversation_SlideToCancel
        self.cancel = strings.Common_Cancel
        self.switchCamera = strings.VoiceOver_Camera_SwitchCamera
        self.dualCamera = strings.VoiceOver_Camera_DualCamera
        self.music = strings.DualVideo_Music
        self.musicPlaying = strings.DualVideo_MusicPlaying
        self.musicPaused = strings.DualVideo_MusicPaused
        self.gestureReactions = strings.DualVideo_GestureReactions
        self.dualCameraMode = strings.DualVideo_DualCameraMode
        self.newBadge = strings.Settings_New
        self.flash = strings.VoiceOver_Camera_Flash
        self.on = strings.VoiceOver_Common_On
        self.off = strings.VoiceOver_Common_Off
        self.playOnce = strings.DualVideo_PlayOnce
        self.playOnceEnabled = strings.Chat_PlayVideoMessageOnceTooltip
        self.playOnceHint = strings.DualVideo_PlayOnceHint
        self.showSign = strings.DualVideo_ShowSign
        self.continueRecording = strings.DualVideo_ContinueRecording
        self.trimFailed = strings.DualVideo_TrimFailed
        self.trimFailedContinue = strings.DualVideo_TrimFailedContinue
        self.shapeNames = [
            .circle: strings.DualVideo_Shape_Circle,
            .heart: strings.DualVideo_Shape_Heart,
            .hexagon: strings.DualVideo_Shape_Hexagon,
            .squircle: strings.DualVideo_Shape_Squircle
        ]
        self.maskNames = [
            .none: strings.DualVideo_Mask_None,
            .beauty: strings.DualVideo_Mask_Beauty,
            .incognito: strings.DualVideo_Mask_Incognito,
            .meme: strings.DualVideo_Mask_Meme
        ]
    }
}
