import Foundation
import UIKit
import SwiftSignalKit
import TelegramCore
import AccountContext
import MediaResources
import TelegramUniversalVideoContent
import DualRoundVideoModel
import DualRoundVideoPlayback

/// The server's killswitch for dual playback, apart from the recording's (`DualVideoMessageAvailability`): with any
/// value under `killswitchKey` (`false` too, as with the app's other killswitches) a stored dual round video plays plain,
/// its main camera's side in the circle on its canvas (the presentation's fallback), and none of the dual renderer is
/// built: no replay of its inputs, no warp filters (until its first frame the preview is cut to the state the recording
/// opened in). Decided once, from the configuration the app starts with (`latch(appConfiguration:into:)`, when the app's context
/// opens), so that a message never changes how it plays while the app runs: a change takes effect at the next launch.
public enum DualRoundVideoPlaybackSwitch {
    public static let killswitchKey = "ios_killswitch_disable_dual_video_playback"

    public static func isPlaybackEnabled(killswitchValue: Any?) -> Bool {
        return killswitchValue == nil
    }

    /// The first decision, kept.
    public final class Latch: @unchecked Sendable {
        private let lock = NSLock()
        private var decision: Bool?

        public init() {
        }

        /// Decides on the first call; every later one returns that decision.
        @discardableResult
        public func decide(killswitchValue: Any?) -> Bool {
            self.lock.lock()
            defer { self.lock.unlock() }
            if let decision = self.decision {
                return decision
            }
            let decision = DualRoundVideoPlaybackSwitch.isPlaybackEnabled(killswitchValue: killswitchValue)
            self.decision = decision
            return decision
        }

        /// The decision; on until decided.
        public var isPlaybackEnabled: Bool {
            self.lock.lock()
            defer { self.lock.unlock() }
            return self.decision ?? true
        }
    }

    /// The app's decision.
    public static let launch = Latch()

    /// Decides from the app's configuration, the first time the app's context opens (`latch` is the app's, unless a
    /// test gives its own).
    public static func latch(appConfiguration: AppConfiguration, into latch: Latch = DualRoundVideoPlaybackSwitch.launch, log: (String) -> Void = { Logger.shared.log("DualRoundVideo", $0) }) {
        if !latch.decide(killswitchValue: appConfiguration.data?[self.killswitchKey]) {
            log("playback killswitch: dual messages play plain until the next launch")
        }
    }
}

/// A dual round video message's layout entry: nil for a plain round video, and for one whose entry this build cannot
/// read (revision 1, a newer version, garbage) or whose frame fails the sanity check, which then plays plain.
public func dualRoundVideoMetadata(of message: EngineMessage) -> DualRoundVideoMetadata? {
    for attribute in message.attributes {
        if let attribute = attribute as? DerivedDataMessageAttribute, let entry = attribute.data[DualRoundVideoMetadata.derivedDataKey] {
            return DualRoundVideoMetadata.decodeIfSupported(entry.data)
        }
    }
    return nil
}

/// Whether the chat and the floating player draw `message` through the layer renderer (its canvas, no plate).
public func isDualRoundVideoMessage(_ message: EngineMessage) -> Bool {
    return dualRoundVideoMetadata(of: message) != nil
}

/// The presentation factory both players give `NativeVideoContent` for a dual message, nil for any other message.
/// `captureProtected` is the chat's copy protection, as the content gets it.
public func dualRoundVideoPresentationFactory(context: AccountContext, message: EngineMessage, file: TelegramMediaFile, captureProtected: Bool) -> (() -> NativeVideoContentCustomPresentation)? {
    let engine = context.engine
    let fileReference = FileMediaReference.message(message: MessageReference(message._asMessage()), media: file)
    let userLocation: MediaResourceUserLocation = .peer(message.id.peerId)
    return dualRoundVideoPresentationFactory(
        message: message,
        previewImage: dualRoundVideoPreviewImage(engine: engine, fileReference: fileReference, userLocation: userLocation),
        filePath: dualRoundVideoFilePath(engine: engine, file: file),
        captureProtected: captureProtected,
        isPlaybackEnabled: DualRoundVideoPlaybackSwitch.launch.isPlaybackEnabled
    )
}

/// `isPlaybackEnabled` false (the killswitch): the message plays plain from the start.
func dualRoundVideoPresentationFactory(message: EngineMessage, previewImage: Signal<UIImage?, NoError>, filePath: Signal<String?, NoError>, captureProtected: Bool, isPlaybackEnabled: Bool) -> (() -> NativeVideoContentCustomPresentation)? {
    guard let metadata = dualRoundVideoMetadata(of: message) else {
        return nil
    }
    let messageId = message.id
    let stableId = message.stableId
    return {
        let presentation = DualRoundVideoPlaybackPresentation(metadata: metadata, previewImage: previewImage, filePath: filePath, captureProtected: captureProtected, playsPlain: !isPlaybackEnabled)
        presentation.onFailed = {
            Logger.shared.log("DualRoundVideo", "message \(messageId): the side track cannot be read, it plays plain")
        }
        // The overlays over the message (`DualRoundVideoStatusOutline`) draw the shape the video is drawn in.
        let shownLayoutTime = DualRoundVideoShownLayoutTime.of(peerId: messageId.peerId, stableId: stableId)
        let writer = shownLayoutTime.beginWriter()
        presentation.onLayoutTime = { time in
            shownLayoutTime.update(time, writer: writer)
        }
        shownLayoutTime.update(presentation.layoutTime, writer: writer)
        return presentation
    }
}

/// The message drawn at its start: the sender's own copy keeps it as the file's first frame (576 square); any other
/// copy has the thumbnail drawn from it (the largest preview representation), fetched while subscribed.
private func dualRoundVideoPreviewImage(engine: TelegramEngine, fileReference: FileMediaReference, userLocation: MediaResourceUserLocation) -> Signal<UIImage?, NoError> {
    let file = fileReference.media
    let firstFrame = engine.resources.cachedRepresentation(resource: EngineMediaResource(file.resource), representation: CachedVideoFirstFrameRepresentation(), complete: false, fetch: false)
    |> take(1)
    let thumbnail = file.previewRepresentations.max(by: { $0.dimensions.width < $1.dimensions.width })
    return firstFrame
    |> mapToSignal { data -> Signal<UIImage?, NoError> in
        if data.isComplete, let bytes = data.read(), let image = UIImage(data: bytes) {
            return .single(image)
        }
        guard let thumbnail else {
            return .single(nil)
        }
        return Signal { subscriber in
            let fetch = engine.resources.fetch(reference: fileReference.resourceReference(thumbnail.resource), userLocation: userLocation, userContentType: .video).start()
            let data = (engine.resources.data(id: EngineMediaResource.Id(thumbnail.resource.id))
            |> filter { $0.isComplete }
            |> take(1)).start(next: { data in
                subscriber.putNext(data.read().flatMap { UIImage(data: $0) })
                subscriber.putCompletion()
            })
            return ActionDisposable {
                fetch.dispose()
                data.dispose()
            }
        }
    }
}

/// The complete file's plaintext path (the media box may keep it encrypted, and the side track is read with
/// AVFoundation, which wants an `.mp4` name), valid while subscribed; nil when no plaintext can be made of it (the
/// message then plays plain).
private func dualRoundVideoFilePath(engine: TelegramEngine, file: TelegramMediaFile) -> Signal<String?, NoError> {
    return Signal { subscriber in
        // (ended, the lease's release): a lease taken after the end is released at once.
        let state = Atomic<(ended: Bool, release: (() -> Void)?)>(value: (false, nil))
        let disposable = (engine.resources.data(id: EngineMediaResource.Id(file.resource.id))
        |> filter { $0.isComplete }
        |> take(1)).start(next: { data in
            guard let lease = data.lease(fileName: "video.mp4") else {
                subscriber.putNext(nil)
                return
            }
            let isEnded = state.modify { current in
                if current.ended {
                    return current
                }
                return (false, { lease.release() })
            }.ended
            if isEnded {
                lease.release()
                return
            }
            subscriber.putNext(lease.path)
        })
        return ActionDisposable {
            disposable.dispose()
            state.swap((true, nil)).release?()
        }
    }
}
