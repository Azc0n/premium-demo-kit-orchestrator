import Foundation
import UIKit
import Display
import TelegramCore
import ChatEmptyNode

/// The generic clip script of the offline demo mode (`--demo-script <abs path to script.json>`, outputs to
/// `--demo-script-out <abs dir>`): the platform-neutral `script.json` of the Premium paywall clips
/// (`pipeline/docs/script-schema.md`), played by `OfflineDemoScriptRunner` on the real screens with synthesized
/// touches, so that a clip is a data file instead of bespoke Swift. Times are clip seconds counted from the first
/// frame of the delivered clip (t = 0 is the start state, already on screen).
struct OfflineDemoScript: Decodable {
    /// A beat's finger position: a dotted target name resolved live (`OfflineDemoTargets`), or a point in points of
    /// the full screen (`"x,y"`, `[x, y]` or `{"x":…, "y":…}`).
    enum Point: Decodable, CustomStringConvertible {
        case target(String)
        case point(CGPoint)

        init(from decoder: Decoder) throws {
            let container = try decoder.singleValueContainer()
            if let string = try? container.decode(String.self) {
                let parts = string.split(separator: ",").map { $0.trimmingCharacters(in: .whitespaces) }
                if parts.count == 2, let x = Double(parts[0]), let y = Double(parts[1]) {
                    self = .point(CGPoint(x: x, y: y))
                } else {
                    self = .target(string.trimmingCharacters(in: .whitespaces))
                }
                return
            }
            if let numbers = try? container.decode([Double].self), numbers.count == 2 {
                self = .point(CGPoint(x: numbers[0], y: numbers[1]))
                return
            }
            if let object = try? container.decode([String: JSONValue].self) {
                if let x = object["x"]?.doubleValue, let y = object["y"]?.doubleValue {
                    self = .point(CGPoint(x: x, y: y))
                    return
                }
                if let target = object["target"]?.stringValue {
                    self = .target(target)
                    return
                }
            }
            throw DecodingError.dataCorruptedError(in: container, debugDescription: "a target name or a point")
        }

        var description: String {
            switch self {
            case let .target(name):
                return name
            case let .point(point):
                return "\(point.x),\(point.y)"
            }
        }
    }

    /// An untyped JSON value (`params` of commands and effects).
    enum JSONValue: Decodable {
        case string(String)
        case number(Double)
        case bool(Bool)
        case null
        case array([JSONValue])
        case object([String: JSONValue])

        init(from decoder: Decoder) throws {
            let container = try decoder.singleValueContainer()
            if container.decodeNil() {
                self = .null
            } else if let value = try? container.decode(Bool.self) {
                self = .bool(value)
            } else if let value = try? container.decode(Double.self) {
                self = .number(value)
            } else if let value = try? container.decode(String.self) {
                self = .string(value)
            } else if let value = try? container.decode([JSONValue].self) {
                self = .array(value)
            } else if let value = try? container.decode([String: JSONValue].self) {
                self = .object(value)
            } else {
                throw DecodingError.dataCorruptedError(in: container, debugDescription: "a JSON value")
            }
        }

        var stringValue: String? {
            switch self {
            case let .string(value):
                return value
            case let .number(value):
                return value == value.rounded() ? String(Int(value)) : String(value)
            case let .bool(value):
                return value ? "true" : "false"
            default:
                return nil
            }
        }

        var doubleValue: Double? {
            switch self {
            case let .number(value):
                return value
            case let .string(value):
                return Double(value)
            case let .bool(value):
                return value ? 1.0 : 0.0
            default:
                return nil
            }
        }

        var boolValue: Bool? {
            switch self {
            case let .bool(value):
                return value
            case let .number(value):
                return value != 0.0
            case let .string(value):
                switch value.lowercased() {
                case "true", "yes", "1", "on":
                    return true
                case "false", "no", "0", "off":
                    return false
                default:
                    return nil
                }
            default:
                return nil
            }
        }

        var arrayValue: [JSONValue]? {
            if case let .array(value) = self {
                return value
            }
            return nil
        }

        /// A plain description for the log.
        var logDescription: String {
            switch self {
            case let .string(value):
                return "\"\(value)\""
            case let .number(value):
                return value == value.rounded() ? String(Int(value)) : String(value)
            case let .bool(value):
                return value ? "true" : "false"
            case .null:
                return "null"
            case let .array(values):
                return "[" + values.map { $0.logDescription }.joined(separator: ", ") + "]"
            case let .object(values):
                return "{" + values.keys.sorted().map { "\($0): \(values[$0]!.logDescription)" }.joined(separator: ", ") + "}"
            }
        }
    }

    /// The scroll of the start state: a named preset (`"infoBlockUnderNavBar"`, `"top"`, `"bottom"`) or an offset
    /// in points from the top.
    enum Scroll: Decodable {
        case named(String)
        case points(Double)

        init(from decoder: Decoder) throws {
            let container = try decoder.singleValueContainer()
            if let value = try? container.decode(Double.self) {
                self = .points(value)
            } else {
                self = .named(try container.decode(String.self))
            }
        }
    }

    struct Start: Decodable {
        /// `chatList`, `chat`, `profile`, `myProfile`, `settings`.
        var screen: String
        /// A peer by name (chat, profile).
        var peer: String?
        /// A folder by name (chat list); `All` is the first tab.
        var folder: String?
        var scroll: Scroll?
        /// Row titles tapped (unrecorded) one after another from the start screen, for a settings sub-page.
        var path: [String]?
        var params: [String: JSONValue]?
    }

    struct Beat: Decodable {
        var t: Double?
        var cue: OfflineDemoTimeline.Cue?
        var motion: OfflineDemoMotion?

        // Apply timing to both the runner and the dependency graph before
        // either pass starts. With no override the catalog stays untouched.
        mutating func applyMotion() {
            guard let motion else { return }
            if self.action == "effect" {
                var params = self.params ?? [:]
                if let value = motion.zoomIn { params["in"] = .number(value.duration) }
                if let value = motion.zoomOut { params["out"] = .number(value.duration) }
                if let value = motion.scale { params["scale"] = .number(value) }
                if let value = motion.hold { params["hold"] = .number(value) }
                self.params = params
            } else if let hold = motion.hold {
                self.hold = hold
            }
            if let move = motion.move {
                self.duration = move.duration
            }
        }

        var timelineDuration: Double {
            if self.action == "tap" { return self.hold ?? 0.033 }
            if ["longPress", "press", "hold"].contains(self.action) { return self.hold ?? 0.6 }
            if self.action == "drag" || self.action == "swipe" {
                return (self.motion?.settle ?? 0.05) + (self.duration ?? 0.4) + (self.motion?.release ?? 0.05)
            }
            if self.action == "effect", let params = self.params {
                return ["in", "hold", "out"].reduce(0.0) { $0 + (params[$1]?.doubleValue ?? 0.0) }
            }
            return self.duration ?? 0.0
        }

        var action: String
        var target: Point?
        var x: Double?
        var y: Double?
        var hold: Double?
        var from: Point?
        var to: Point?
        var duration: Double?
        var easing: String?
        var by: Double?
        var text: String?
        var rollIn: Bool?
        var stagger: Double?
        var screen: String?
        var peer: String?
        var folder: String?
        var params: [String: JSONValue]?
        var name: String?
        var until: Double?
        var hidden: Bool?
        /// iOS extension: `false` on a `tap` logs the ring (the control's live centre at the beat's time) without
        /// sending the touch — the typing's touch on the composer, which for real would focus it.
        var touch: Bool?
        /// `false`: the warm-up pass skips the beat (translations: a translation toggled in the warm-up would leave its
        /// stored texts, and the take would show them at once, with no translating shimmer).
        var warmup: Bool?
        /// `true`: only the warm-up pass runs the beat (saved_tags: the menu closed instead of tagging).
        var warmupOnly: Bool?
        var note: String?

        /// The finger position: `target`, or `x`/`y`.
        var point: Point? {
            if let target = self.target {
                return target
            }
            if let x = self.x, let y = self.y {
                return .point(CGPoint(x: x, y: y))
            }
            return nil
        }

        var targetDescription: String {
            if let point = self.point {
                return point.description
            }
            if let from = self.from, let to = self.to {
                return "\(from.description) -> \(to.description)"
            }
            if let name = self.name {
                return name
            }
            if let screen = self.screen {
                return [screen, self.peer, self.folder].compactMap { $0 }.joined(separator: ":")
            }
            return self.text ?? ""
        }
    }

    var feature: String?
    /// `top` | `bottom`: which 603 pt window of the screen the clip keeps (the finisher's concern).
    var region: String?
    var duration: Double
    var theme: String?
    var language: String?
    var start: Start
    /// Seconds of static hold before t = 0 (recorded, cut away by the finisher).
    var lead: Double
    /// Seconds of static hold after `duration` before the recording stops.
    var tail: Double
    /// Play the whole path once unrecorded, then reset to the start.
    var warmup: Bool
    /// A chat lays out as if a keyboard filled the screen below this height (pt), so its composer sits on the clip
    /// window's bottom edge (the old clips' short-window layout; `layoutWithKeyboardSpace`).
    var usefulHeight: Double?
    /// faster_download: no scroll-to-bottom button in the chat (the clip starts scrolled up).
    var hidePagedown: Bool?
    /// The chat's wallpaper keeps its gradient position: no `animateEvent` on a send, a list transition or a layout
    /// change (the Android autopilot's key of the same name), so a looping clip's first and last frames share one
    /// background and a second 60 Hz animator never interleaves with the greeting sticker's frames.
    var stillBackground: Bool?
    /// todo: the attachment sheet is laid out inside `usefulHeight` (`TelegramOfflineDemo.attachmentSheetHeight`).
    /// ai_compose: the AI editor sheet (TextProcessingScreen); pm_noforwards (stage 2): the Disable Sharing sheet, in a
    /// compact demo layout with its button 10 pt above that line (PeerCopyProtectionInfoScreen).
    var sheetInCrop: Bool?
    /// rich_formatting: the article editor's toolbar on the crop line (`usefulHeight`), as over a keyboard.
    var editorInCrop: Bool?
    /// wallpapers: the main window is this tall (pt, from the screen's top), so sheets and modal screens land in the clip.
    var windowHeight: Double?
    /// Stage 3 (2026-11-25, ported from Nov Demos): the app's animations at most at this rate (Hz), as on a 60 Hz phone
    /// (`offlineDemoInstallFrameRateCap`): the simulator's mixed 90/120 Hz cadences read as holds at 60 fps.
    var maxFrameRate: Double?
    /// todo: a deletion's dust takes the service pills too (`TelegramOfflineDemo.dustServiceMessages`).
    var dustServiceMessages: Bool?
    /// todo: the deletion dust runs this much faster (`DustEffectLayer.demoTimeScale`).
    var dustSpeed: Double?
    // Sampled tracks are already scaled by the compiler. This factor only
    // applies to transitions whose durations are owned by the native client.
    let nativeDurationScale: Double
    // One timing function for the native bubble and its history displacement.
    let textSend: OfflineDemoMotion.Track?
    // Native list insertion when there is no separate bubble morph.
    let historySend: OfflineDemoMotion.Track?
    /// todo: the attachment card's resting top inset, pt (`TelegramOfflineDemo.attachmentSheetTopInset`).
    var sheetTopInset: Double?
    /// saved_tags: a message's context menu ends above this line (pt from the top).
    var menuBottom: Double?
    /// saved_tags: the search field opens without focus (no keyboard, no caret), a tag filter lands on the newest messages
    /// instead of keeping the top visible message.
    var tagSearchUnfocused: Bool?
    /// more_upload: a single tap on a "Recently Sent Files" row sends the file with the composer's draft as its caption
    /// and empties the composer (the 2022 behaviour; 13.2 sends it without a caption and keeps the draft).
    var draftAsCaption: Bool?
    /// more_upload: list file rows show the size without the date (`TelegramOfflineDemo.fileRowsSizeOnly`).
    var fileRowsSizeOnly: Bool?
    /// away_message (stage 2): the empty chat's card with a plain fill (`TelegramOfflineDemo.plainEmptyChatCard`).
    var plainGreetingCard: Bool?
    /// advanced_chat_management (stage 2): the demo tab drag (`command dragTab`) selects the tab dropped onto.
    var selectTabOnDrag: Bool?
    /// The plain card's fill, "#RRGGBB" or "#RRGGBBAA" (`ChatEmptyNode.offlineDemoPlainCardColor`).
    var greetingCardColor: String?
    /// away_message (stage 2): the chat list is clipped at this screen line (pt from the top; the input capsule's top
    /// edge), so a bubble sliding in rises from that edge and nothing shows through the glass panel or beside it.
    var listClipBottom: Double?
    /// business_location (stage 2, DECISIONS 26): the Location screen grows out of the profile's map thumbnail and
    /// shrinks back into it (`OfflineDemoLocationZoom`). Every field is optional: `duration` (s, 0.333), `curve`
    /// (cubic bezier, [0.35, 0.05, 0, 1]), `dim` (black over the profile at the end, 0.295), `fromScale` (the screen's
    /// scale inside the thumbnail-sized card, 0.2), `thumbFade` (the thumbnail's picture is gone from this progress
    /// on, 0.06), `thumbRadius` (pt, 8), `cornerRadius` (the card's radius at the end, pt, 0), `peakRadius` (pt, 0 = none).
    struct ZoomTransition: Decodable {
        var duration: Double?
        var curve: [Double]?
        var dim: Double?
        var fromScale: Double?
        var thumbFade: Double?
        var thumbRadius: Double?
        var cornerRadius: Double?
        var peakRadius: Double?
    }
    var zoomTransition: ZoomTransition?
    var beats: [Beat]
    // Keep historical takes using the captured keyboard on their original path.
    var switchesLiveKeyboard: Bool {
        return self.beats.contains { $0.name == "openKeyboard" }
            && self.beats.contains { $0.targetDescription == "composer.emoji" }
            && !self.beats.contains { $0.name == "keyboardSlide" }
    }

    private enum CodingKeys: String, CodingKey {
        case feature, region, duration, theme, language, start, lead, tail, warmup, usefulHeight, editorInCrop, windowHeight, menuBottom, tagSearchUnfocused, stillBackground, sheetInCrop, dustServiceMessages, dustSpeed, nativeDurationScale, textSend, historySend, sheetTopInset, hidePagedown, draftAsCaption, fileRowsSizeOnly, plainGreetingCard, greetingCardColor, selectTabOnDrag, listClipBottom, zoomTransition, maxFrameRate, beats
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        self.feature = try container.decodeIfPresent(String.self, forKey: .feature)
        self.region = try container.decodeIfPresent(String.self, forKey: .region)
        self.duration = try container.decode(Double.self, forKey: .duration)
        self.theme = try container.decodeIfPresent(String.self, forKey: .theme)
        self.language = try container.decodeIfPresent(String.self, forKey: .language)
        self.start = try container.decode(Start.self, forKey: .start)
        self.lead = try container.decodeIfPresent(Double.self, forKey: .lead) ?? 0.5
        self.tail = try container.decodeIfPresent(Double.self, forKey: .tail) ?? 0.5
        self.warmup = try container.decodeIfPresent(Bool.self, forKey: .warmup) ?? false
        self.usefulHeight = try container.decodeIfPresent(Double.self, forKey: .usefulHeight)
        self.hidePagedown = try container.decodeIfPresent(Bool.self, forKey: .hidePagedown)
        self.stillBackground = try container.decodeIfPresent(Bool.self, forKey: .stillBackground)
        self.sheetInCrop = try container.decodeIfPresent(Bool.self, forKey: .sheetInCrop)
        self.editorInCrop = try container.decodeIfPresent(Bool.self, forKey: .editorInCrop)
        self.windowHeight = try container.decodeIfPresent(Double.self, forKey: .windowHeight)
        self.dustServiceMessages = try container.decodeIfPresent(Bool.self, forKey: .dustServiceMessages)
        self.dustSpeed = try container.decodeIfPresent(Double.self, forKey: .dustSpeed)
        self.nativeDurationScale = try container.decodeIfPresent(Double.self, forKey: .nativeDurationScale) ?? 1
        self.textSend = try container.decodeIfPresent(OfflineDemoMotion.Track.self, forKey: .textSend)
        if let textSend = self.textSend, textSend.bezier == nil {
            throw DecodingError.dataCorruptedError(forKey: .textSend, in: container, debugDescription: "Native text send requires a cubic Bezier")
        }
        self.historySend = try container.decodeIfPresent(OfflineDemoMotion.Track.self, forKey: .historySend)
        if let historySend = self.historySend, historySend.bezier == nil {
            throw DecodingError.dataCorruptedError(forKey: .historySend, in: container, debugDescription: "Native history insertion requires a cubic Bezier")
        }
        guard (0.25 ... 4.0).contains(self.nativeDurationScale) else {
            throw DecodingError.dataCorruptedError(forKey: .nativeDurationScale, in: container, debugDescription: "Invalid native duration scale")
        }
        self.sheetTopInset = try container.decodeIfPresent(Double.self, forKey: .sheetTopInset)
        self.menuBottom = try container.decodeIfPresent(Double.self, forKey: .menuBottom)
        self.tagSearchUnfocused = try container.decodeIfPresent(Bool.self, forKey: .tagSearchUnfocused)
        self.draftAsCaption = try container.decodeIfPresent(Bool.self, forKey: .draftAsCaption)
        self.fileRowsSizeOnly = try container.decodeIfPresent(Bool.self, forKey: .fileRowsSizeOnly)
        self.plainGreetingCard = try container.decodeIfPresent(Bool.self, forKey: .plainGreetingCard)
        self.greetingCardColor = try container.decodeIfPresent(String.self, forKey: .greetingCardColor)
        self.listClipBottom = try container.decodeIfPresent(Double.self, forKey: .listClipBottom)
        self.selectTabOnDrag = try container.decodeIfPresent(Bool.self, forKey: .selectTabOnDrag)
        self.zoomTransition = try container.decodeIfPresent(ZoomTransition.self, forKey: .zoomTransition)
        self.maxFrameRate = try container.decodeIfPresent(Double.self, forKey: .maxFrameRate)
        self.beats = try container.decodeIfPresent([Beat].self, forKey: .beats) ?? []
        for i in self.beats.indices {
            self.beats[i].applyMotion()
        }
    }

    /// The script named by `--demo-script`, decoded once; nil without the argument or on a decoding error (logged).
    static let current: OfflineDemoScript? = {
        guard TelegramOfflineDemo.isEnabled, let path = launchArgumentValue("--demo-script") else {
            return nil
        }
        do {
            let data = try Data(contentsOf: URL(fileURLWithPath: path))
            let script = try JSONDecoder().decode(OfflineDemoScript.self, from: data)
            TelegramOfflineDemo.plainEmptyChatCard = script.plainGreetingCard ?? false
            if let maxFrameRate = script.maxFrameRate, maxFrameRate > 0.0 {
                offlineDemoInstallFrameRateCap(Float(maxFrameRate))
            }
            if let zoom = script.zoomTransition {
                var config = OfflineDemoLocationZoom.Config()
                if let value = zoom.duration, value > 0.0 {
                    config.duration = value
                }
                if let value = zoom.curve, value.count == 4 {
                    config.curve = [max(0.0, min(1.0, value[0])), value[1], max(0.0, min(1.0, value[2])), value[3]]
                }
                if let value = zoom.dim {
                    config.dim = CGFloat(max(0.0, min(1.0, value)))
                }
                if let value = zoom.fromScale {
                    config.fromScale = CGFloat(max(0.02, min(1.0, value)))
                }
                if let value = zoom.thumbFade {
                    config.thumbFade = CGFloat(value)
                }
                if let value = zoom.thumbRadius {
                    config.thumbRadius = CGFloat(value)
                }
                if let value = zoom.cornerRadius {
                    config.cornerRadius = CGFloat(value)
                }
                if let value = zoom.peakRadius {
                    config.peakRadius = CGFloat(value)
                }
                OfflineDemoLocationZoom.config = config
            }
            if let hex = script.greetingCardColor?.trimmingCharacters(in: CharacterSet(charactersIn: "# ")), let value = UInt32(hex, radix: 16) {
                if hex.count == 8 {
                    ChatEmptyNode.offlineDemoPlainCardColor = UIColor(red: CGFloat((value >> 24) & 0xff) / 255.0, green: CGFloat((value >> 16) & 0xff) / 255.0, blue: CGFloat((value >> 8) & 0xff) / 255.0, alpha: CGFloat(value & 0xff) / 255.0)
                } else {
                    ChatEmptyNode.offlineDemoPlainCardColor = UIColor(red: CGFloat((value >> 16) & 0xff) / 255.0, green: CGFloat((value >> 8) & 0xff) / 255.0, blue: CGFloat(value & 0xff) / 255.0, alpha: 1.0)
                }
            }
            return script
        } catch {
            NSLog("ScriptDemo: could not load the script at %@: %@", path, "\(error)")
            Logger.shared.log("OfflineDemo", "could not load the script at \(path): \(error)")
            return nil
        }
    }()

    /// The directory of the script file (`--demo-script`): a command's files are named relative to it.
    static let scriptDirectory: URL? = {
        guard TelegramOfflineDemo.isEnabled, let path = launchArgumentValue("--demo-script") else {
            return nil
        }
        return URL(fileURLWithPath: path).deletingLastPathComponent()
    }()

    /// `--demo-script-out`: where `autopilot.log` and `taps.json` go (the script's directory without it).
    static let outputDirectory: String? = {
        guard TelegramOfflineDemo.isEnabled else {
            return nil
        }
        if let value = launchArgumentValue("--demo-script-out") {
            return value
        }
        if let path = launchArgumentValue("--demo-script") {
            return (path as NSString).deletingLastPathComponent
        }
        return nil
    }()

    static var isEnabled: Bool {
        return TelegramOfflineDemo.isEnabled && OfflineDemoScript.current != nil
    }

    /// `draftAsCaption` (more_upload).
    static var sendsDraftAsCaption: Bool {
        return OfflineDemoScript.isEnabled && (OfflineDemoScript.current?.draftAsCaption ?? false)
    }

    /// A line for `autopilot.log` from code that has no runner at hand (set by the runner when it starts).
    static var debugLog: ((String) -> Void)?

    /// The mask of the chat list's demo clip (`listClipBottom`), kept across layout passes.
    static var listClipMaskLayer: CALayer?

    /// `listClipBottom` (away_message stage 2): the screen line the chat list is clipped at, nil = no clip.
    static var listClipBottom: CGFloat? {
        guard OfflineDemoScript.isEnabled, let value = OfflineDemoScript.current?.listClipBottom else {
            return nil
        }
        return CGFloat(value)
    }

    /// `stillBackground`: the chat wallpaper's gradient never animates while this script plays.
    static var keepsBackgroundStill: Bool {
        return OfflineDemoScript.isEnabled && (OfflineDemoScript.current?.stillBackground ?? false)
    }

    /// The chat's layout for a cropped clip (`usefulHeight`): a keyboard's worth of space below the useful area, as
    /// the quote clip's `OfflineDemoQuoteScript.layoutWithKeyboardSpace`. Nil when there is nothing to change, so
    /// applying it twice is harmless.
    static func layoutWithKeyboardSpace(_ layout: ContainerViewLayout) -> ContainerViewLayout? {
        guard OfflineDemoScript.isEnabled, let script = OfflineDemoScript.current, let usefulHeight = script.usefulHeight else {
            return nil
        }
        // A continuous take can open a taller chat from a cropped settings
        // window. Lay the chat out at its own catalog height before the push.
        // The window still crops the bottom, as it did in the separate take.
        if let windowHeight = script.windowHeight, usefulHeight > windowHeight,
           abs(layout.size.height - CGFloat(windowHeight)) < 0.5 {
            return layout.withUpdatedSize(CGSize(width: layout.size.width, height: CGFloat(usefulHeight)))
        }
        guard layout.size.height > CGFloat(usefulHeight) else { return nil }
        // a modal card (business_links' preset editor) is laid out shorter than the screen and starts that far down:
        // its useful area ends at the same screen line as a full-screen chat's
        let modalOffset = max(0.0, UIScreen.main.bounds.height - layout.size.height)
        let keyboardHeight = layout.size.height - (CGFloat(usefulHeight) - modalOffset)
        if let inputHeight = layout.inputHeight, inputHeight >= keyboardHeight {
            return nil
        }
        return layout.withUpdatedInputHeight(keyboardHeight)
    }

    private static func launchArgumentValue(_ name: String) -> String? {
        let arguments = CommandLine.arguments
        guard let index = arguments.firstIndex(of: name), index + 1 < arguments.count else {
            return nil
        }
        return arguments[index + 1]
    }
}
