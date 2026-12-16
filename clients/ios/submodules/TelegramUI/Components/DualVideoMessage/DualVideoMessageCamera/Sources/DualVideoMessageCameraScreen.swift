import Foundation
import UIKit
import AsyncDisplayKit
import Display
import SwiftSignalKit
import TelegramCore
import AccountContext
import DualRoundVideoModel

/// The dual round video's recording screen as a Display controller, for the chat to present over itself: it hosts the
/// ported `DualVideoMessageCameraController` (iOS 17 and later; below that it shows nothing and forwards nothing), with
/// the capture's sound through the app's audio session. The chat forwards its hold gesture here, and its input panel
/// returns on `onReleased`.
public final class DualVideoMessageCameraScreen: ViewController {
    /// Where the chat's parts are, in screen coordinates: the screen flies out of the video button, keeps its controls
    /// in the input row (`inputRow(attachButton:field:videoButtonCenter:)`) and over the chat, turns its trash into the attach button (`attachRect`, `attachIcon`), and on
    /// iPhone Duo keeps its control column below `controlColumnTop`.
    public struct Host {
        public var sourceRect: CGRect
        public var inputRow: CGRect
        public var chatArea: CGRect
        public var attachRect: CGRect?
        public var attachIcon: UIImage?
        public var controlColumnTop: CGFloat?

        public init(sourceRect: CGRect, inputRow: CGRect, chatArea: CGRect, attachRect: CGRect?, attachIcon: UIImage?, controlColumnTop: CGFloat?) {
            self.sourceRect = sourceRect
            self.inputRow = inputRow
            self.chatArea = chatArea
            self.attachRect = attachRect
            self.attachIcon = attachIcon
            self.controlColumnTop = controlColumnTop
        }

        /// The attach glyph (`attachIcon`) as the chat draws it, which the screen shows as it is: a template glyph (the
        /// chat's is one, which its button's view tints) in that tint; anything else unchanged. Given as it is, a template
        /// glyph took the screen's inherited tint, the system blue, until the chat's own button took over.
        public static func attachGlyph(_ image: UIImage, tintColor: UIColor) -> UIImage {
            guard image.renderingMode == .alwaysTemplate else {
                return image
            }
            return image.withTintColor(tintColor, renderingMode: .alwaysOriginal)
        }

        /// The input row (`inputRow`) from the chat's input panel's parts, in one coordinate space: from the attach
        /// button's left edge (the field's, without one) to the video button's right, 40 pt high on the video button
        /// (which stays at the bottom of a tall field). Not the panel's frame: that is the window's width, with the
        /// side insets inside it.
        public static func inputRow(attachButton: CGRect?, field: CGRect, videoButtonCenter: CGPoint) -> CGRect {
            let side: CGFloat = 40.0
            let minX = attachButton?.minX ?? field.minX
            let maxX = videoButtonCenter.x + side / 2.0
            return CGRect(x: minX, y: videoButtonCenter.y - side / 2.0, width: maxX - minX, height: side)
        }
    }

    private let context: AccountContext
    private let host: Host
    private let viewOnceAvailable: Bool
    private let completion: (EnqueueMessage?) -> Void
    /// `DualVideoMessageCameraController`, on iOS 17 and later.
    private var cameraController: UIViewController?
    private var didComplete = false
    /// The size of the last layout, which the camera controller's view takes.
    private var layoutSize: CGSize?
    /// The last layout's margins beside a side strip (iPhone Duo), which the circle keeps.
    private var stripMargins: (left: CGFloat, right: CGFloat) = (0.0, 0.0)
    /// The gesture as it came before the camera controller had a size (see `DualVideoMessageGestureQueue`).
    private var gestureQueue = DualVideoMessageGestureQueue()
    private var isLaidOut = false
    /// The file sent, which the screen's preview plays until it has gone; removed then (the message has a copy).
    private var sentFileURL: URL?
    /// The sent message is being made (`DualVideoMessageEnqueue.prepareMessage`).
    private var isPreparingMessage = false
    /// The screen has gone (`onDismissed`).
    private var isGone = false
    /// The app's hold on the idle timer (a counted set, which a call's and the other recorder's holds share): taken when
    /// the screen loads, released when it has gone (`onDismissed`), and by the deinit should it never get there.
    private let idleTimerExtensionDisposable = MetaDisposable()

    /// The screen no longer covers the chat's input row: the chat shows its input panel again.
    public var onReleased: (() -> Void)?
    /// The screen has gone (sent, deleted or cancelled) and removed itself.
    public var onDismissed: (() -> Void)?
    /// A take could not be written and is lost: the chat says so.
    public var onRecordingFailed: ((DualVideoMessageLostTakeReport) -> Void)?

    public init(context: AccountContext, host: Host, viewOnceAvailable: Bool, completion: @escaping (EnqueueMessage?) -> Void) {
        self.context = context
        self.host = host
        self.viewOnceAvailable = viewOnceAvailable
        self.completion = completion

        super.init(navigationBarPresentationData: nil)

        self.statusBar.statusBarStyle = .Ignore
        self.supportedOrientations = ViewControllerSupportedOrientations(regularSize: .all, compactSize: .portrait)
        self.navigationPresentation = .flatModal
    }

    required public init(coder: NSCoder) {
        preconditionFailure()
    }

    deinit {
        self.idleTimerExtensionDisposable.dispose()
    }

    override public func loadDisplayNode() {
        self.displayNode = DualVideoMessagePassThroughNode()
        self.displayNode.backgroundColor = .clear
        self.displayNodeDidLoad()
    }

    override public func displayNodeDidLoad() {
        super.displayNodeDidLoad()

        // The screen stays on while recording (and while the result is looked at), until it has gone.
        self.idleTimerExtensionDisposable.set(self.context.sharedContext.applicationBindings.pushIdleTimerExtension())

        guard #available(iOS 17.0, *) else {
            return
        }
        let audioSessionHost = ManagedDualCameraAudioSessionHost(context: self.context)
        let source = DualCameraSourceFactory.makeDefault(audioSessionHost: audioSessionHost)
        let pipeline = DualRoundVideoPipeline(source: source, state: DualRoundVideoState(mainCamera: .front, isDualEnabled: false))
        let controller = DualVideoMessageCameraController(sourceRect: self.host.sourceRect, pipeline: pipeline, strings: DualVideoMessageStrings(strings: self.context.sharedContext.currentPresentationData.with({ $0 }).strings))
        controller.musicOn = audioSessionHost.initiallyAllowsOtherAudio
        controller.viewOnceAvailable = self.viewOnceAvailable
        controller.inputRow = self.host.inputRow
        controller.chatArea = self.host.chatArea
        controller.attachRect = self.host.attachRect
        controller.attachIcon = self.host.attachIcon
        controller.controlColumnTop = self.host.controlColumnTop
        controller.onReleased = { [weak self] in
            self?.onReleased?()
        }
        controller.onRecordingFailed = { [weak self] report in
            self?.onRecordingFailed?(report)
        }
        controller.onSend = { [weak self] result, _ in
            guard let self else {
                return nil
            }
            // The media box gets a copy: the preview plays the file until the screen has gone.
            self.sentFileURL = result.url
            // The message is made off the main queue (the recorder's file finished, the preview drawn); the screen
            // goes meanwhile, and the message follows it into the chat.
            self.isPreparingMessage = true
            let context = self.context
            let fileURL = result.url
            let isFinished = result.isFinished
            let metadata = result.metadata
            let isViewOnce = result.isViewOnce
            Task {
                let message = await DualVideoMessageEnqueue.prepareMessage(context: context, fileURL: fileURL, isFinished: isFinished, metadata: metadata, isViewOnce: isViewOnce)
                DispatchQueue.main.async {
                    self.isPreparingMessage = false
                    if message == nil {
                        // The file has no video track: the take is lost, and the chat says so (a nil completion alone
                        // would read as a cancel). The report comes first; the completion (nil) only tells the chat nothing
                        // is sent: the screen ends itself through `onDismissed`.
                        Logger.shared.log("DualVideoMessageCamera", "no message made: the recording has no video track")
                        // (Nothing is kept of it.)
                        self.onRecordingFailed?(.lost)
                    }
                    self.complete(message)
                    if self.isGone {
                        self.removeSentFile()
                    }
                }
            }
            // No flight into the chat's bubble yet: the screen fades out.
            return nil
        }
        controller.onDismissed = { [weak self] in
            guard let self else {
                return
            }
            self.isGone = true
            self.idleTimerExtensionDisposable.set(nil)
            // (A message being made keeps the file it reads, and completes the screen itself.)
            if !self.isPreparingMessage {
                self.removeSentFile()
                self.complete(nil)
            }
            self.onDismissed?()
            self.dismiss(animated: false)
        }

        self.addChild(controller)
        controller.view.frame = self.view.bounds
        self.view.addSubview(controller.view)
        controller.didMove(toParent: self)
        self.cameraController = controller
        self.applyLayoutIfPossible()
    }

    // Display presents this controller by calling its appearance methods itself, which UIKit does not pass on to a
    // child: the camera controller would never see `viewDidAppear`, where its recording starts. They are passed on
    // here, once each.
    override public var shouldAutomaticallyForwardAppearanceMethods: Bool {
        return false
    }

    override public func viewWillAppear(_ animated: Bool) {
        super.viewWillAppear(animated)
        self.cameraController?.beginAppearanceTransition(true, animated: animated)
    }

    override public func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        self.cameraController?.endAppearanceTransition()
    }

    override public func viewWillDisappear(_ animated: Bool) {
        super.viewWillDisappear(animated)
        self.cameraController?.beginAppearanceTransition(false, animated: animated)
    }

    override public func viewDidDisappear(_ animated: Bool) {
        super.viewDidDisappear(animated)
        self.cameraController?.endAppearanceTransition()
    }

    override public func containerLayoutUpdated(_ layout: ContainerViewLayout, transition: ContainedViewLayoutTransition) {
        super.containerLayoutUpdated(layout, transition: transition)

        self.layoutSize = layout.size
        // (0 on a side without a strip: elsewhere the circle is laid out as it was.)
        self.stripMargins = layout.listSideMargins(base: 0.0)
        self.applyLayoutIfPossible()
    }

    /// Sizes the camera controller's view, and the first time it has a size hands it the gesture that came before.
    private func applyLayoutIfPossible() {
        guard let layoutSize = self.layoutSize, let controller = self.cameraController else {
            return
        }
        if #available(iOS 17.0, *), let controller = controller as? DualVideoMessageCameraController {
            controller.stripMargins = self.stripMargins
        }
        controller.view.frame = CGRect(origin: CGPoint(), size: layoutSize)
        if !self.isLaidOut {
            self.isLaidOut = true
            for command in self.gestureQueue.drain() {
                self.perform(command)
            }
        }
    }

    private func removeSentFile() {
        if let sentFileURL = self.sentFileURL {
            self.sentFileURL = nil
            try? FileManager.default.removeItem(at: sentFileURL)
        }
    }

    private func complete(_ message: EnqueueMessage?) {
        guard !self.didComplete else {
            return
        }
        self.didComplete = true
        self.completion(message)
    }

    /// The finger's translation since the press, in points (negative: left, up).
    public func updateRecordingGesture(translation: CGPoint) {
        self.perform(.translation(translation))
    }

    /// The finger is lifted: the recording stops into the preview (unless it is locked or was cancelled).
    public func endRecordingGesture() {
        self.perform(.end)
    }

    public func lockRecording() {
        self.perform(.lock)
    }

    /// The chat's button gave the recording up (a slide or flick to the left): it goes only while the finger still
    /// holds it. Once the screen has locked it (at 90 pt up, before the button does at 110), the finger's slides no
    /// longer count.
    public func cancelHeldRecording() {
        self.perform(.cancelHeld)
    }

    private func perform(_ command: DualVideoMessageGestureCommand) {
        guard #available(iOS 17.0, *) else {
            return
        }
        guard self.isLaidOut, let controller = self.cameraController as? DualVideoMessageCameraController else {
            self.gestureQueue.enqueue(command)
            return
        }
        switch command {
        case let .translation(translation):
            controller.updateRecordingGesture(translation: translation)
        case .end:
            controller.endRecordingGesture()
        case .lock:
            controller.lockRecording()
        case .cancelHeld:
            controller.cancelHeldRecording()
        }
    }
}

/// The screen's own view, over the whole window: it takes no touch itself. The camera controller's view, which covers it,
/// takes every touch while the screen stands in the chat's way, and turns itself off at `onReleased`; from then on, while
/// the screen flies away, a touch goes through to the chat (a plain node's view took it until `onDismissed`).
public final class DualVideoMessagePassThroughNode: ASDisplayNode {
    override public init() {
        super.init()
    }

    override public func hitTest(_ point: CGPoint, with event: UIEvent?) -> UIView? {
        let result = super.hitTest(point, with: event)
        if result === self.view {
            return nil
        }
        return result
    }
}
