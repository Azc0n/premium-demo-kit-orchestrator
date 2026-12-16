import Foundation
import UIKit
import SwiftSignalKit
import TelegramCore
import TelegramPresentationData
import TelegramUIPreferences
import WebPBinding

/// The `"reportDemo"` object of a `--demo-profile` JSON (the "report a message" promo,
/// `tools/promo-demo/report/profile.json`). Paths are relative to the JSON file.
///
/// {"reportDemo": {
///    "channel": {"title", "username", "subscribers", "avatarPath" | "emoji" + "colors",
///                "post": {"photoPath", "caption", "views", "time": "09:41", "reactions": [{"emoji", "count"}]},
///                "sticker": {"path": "unicorn.tgs", "emoji": "🦄", "delay": 60}},
///    "reactions": ["👍", "😁", {"emoji": "💩", "path": "poop.tgs"}]}}
///
/// A reaction given as a bare emoji is drawn with the system emoji font (a static WebP sticker);
/// a `path` supplies a TGS or WebP used for every animation of that reaction.
private struct OfflineDemoReportProfileFile: Decodable {
    struct ReportDemo: Decodable {
        struct Channel: Decodable {
            struct Post: Decodable {
                struct Reaction: Decodable {
                    var emoji: String
                    var count: Int32
                }
                var photoPath: String
                /// Centre-crop the photo to this width:height ratio (e.g. 1.3) to make the card shorter.
                var photoAspectRatio: Double?
                var caption: String
                var views: Int32?
                var time: String?
                var reactions: [Reaction]?
            }
            struct Sticker: Decodable {
                var path: String
                var emoji: String?
                var delay: Int32?
                var views: Int32?
                /// Send as an animated-emoji text message (smaller than a sticker).
                var asEmoji: Bool?
            }
            var title: String
            var username: String?
            var subscribers: Int32?
            var avatarPath: String?
            var emoji: String?
            var colors: [String]?
            var directMessages: Bool?
            var post: Post
            var sticker: Sticker?
        }
        enum ReactionEntry: Decodable {
            case emoji(String)
            case file(emoji: String, path: String)

            private struct Object: Decodable {
                var emoji: String
                var path: String?
            }

            init(from decoder: Decoder) throws {
                let container = try decoder.singleValueContainer()
                if let string = try? container.decode(String.self) {
                    self = .emoji(string)
                } else {
                    let object = try container.decode(Object.self)
                    if let path = object.path {
                        self = .file(emoji: object.emoji, path: path)
                    } else {
                        self = .emoji(object.emoji)
                    }
                }
            }
        }
        var channel: Channel?
        var reactions: [ReactionEntry]?
        /// A folder of Telegram reaction packs, one folder per emoji (its name starts with the emoji) holding
        /// the pack's TGS files by role: "Появление" (appear), "Подергивание" (select/idle), "Реакция MINI"
        /// (center, in the count pill), "Нажатие" (activate), "SUPER" (effect/around) and the emoji itself.
        /// A bare emoji in `reactions` is resolved from it.
        var reactionPack: String?
    }
    var reportDemo: ReportDemo?
}

private func offlineDemoNormalizedEmoji(_ string: String) -> String {
    return string.replacingOccurrences(of: "\u{FE0F}", with: "")
}

/// A reaction's still icon on the canvas the reaction UI expects: the count pill draws a builtin reaction
/// at twice its slot because the server's centre animations keep half of their canvas as padding, so the
/// pack's edge-to-edge MINI WebP is centred at half size on a transparent 512×512 canvas.
private func offlineDemoPaddedReactionIcon(webpData: Data) -> Data? {
    guard let image = WebP.convert(fromWebP: webpData) else {
        return nil
    }
    let size = CGSize(width: 512.0, height: 512.0)
    let format = UIGraphicsImageRendererFormat()
    format.scale = 1.0
    format.opaque = false
    let padded = UIGraphicsImageRenderer(size: size, format: format).image { _ in
        image.draw(in: CGRect(x: 128.0, y: 128.0, width: 256.0, height: 256.0))
    }
    return try? WebP.convert(toWebP: padded, quality: 95.0)
}

/// Resolves one emoji of a reaction pack folder (see `reactionPack`) into the per-role TGS files.
private func offlineDemoPackReaction(emoji: String, packPath: String) -> OfflineDemoReportDemo.ReactionAsset? {
    let fileManager = FileManager.default
    guard let folders = try? fileManager.contentsOfDirectory(atPath: packPath) else {
        Logger.shared.log("OfflineDemo", "reaction pack not found at \(packPath)")
        return nil
    }
    let wanted = offlineDemoNormalizedEmoji(emoji)
    guard let folder = folders.first(where: { offlineDemoNormalizedEmoji($0).hasPrefix(wanted) }) else {
        Logger.shared.log("OfflineDemo", "no reaction folder for \(emoji) in \(packPath)")
        return nil
    }
    let root = (packPath as NSString).appendingPathComponent(folder)
    var files: [String] = []
    if let enumerator = fileManager.enumerator(atPath: root) {
        for case let path as String in enumerator where path.lowercased().hasSuffix(".tgs") {
            files.append(path)
        }
    }
    var webps: [String] = []
    if let enumerator = fileManager.enumerator(atPath: root) {
        for case let path as String in enumerator where path.lowercased().hasSuffix(".webp") {
            webps.append(path)
        }
    }
    func load(_ relative: String?) -> OfflineDemoReportDemo.Sticker? {
        guard let relative, var data = fileManager.contents(atPath: (root as NSString).appendingPathComponent(relative)) else {
            return nil
        }
        let isAnimated = relative.lowercased().hasSuffix(".tgs")
        if !isAnimated, let padded = offlineDemoPaddedReactionIcon(webpData: data) {
            data = padded
        }
        return OfflineDemoReportDemo.Sticker(data: data, isAnimated: isAnimated, emoji: emoji)
    }
    func find(_ keywords: [String], in subset: [String]? = nil) -> String? {
        let candidates = subset ?? files
        return candidates.first(where: { path in
            let name = (path as NSString).lastPathComponent.lowercased()
            return keywords.contains(where: { name.contains($0.lowercased()) })
        })
    }
    let bigAndMini = files.filter { $0.lowercased().contains("mini") || $0.lowercased().contains("big") }
    let appear = find(["Появление", "Появлен"], in: bigAndMini) ?? find(["Появление"])
    let select = find(["Подергивание", "Подёргивание", "Подерг", "Подёрг"], in: bigAndMini) ?? find(["Подерг", "Подёрг"])
    let mini = files.filter { $0.lowercased().contains("mini") }
    let center = find(["Реакция", "Reaction"], in: mini)
    let activate = find(["Нажатие"], in: mini) ?? find(["Нажатие"])
    let effect = find(["SUPER"])
    // The MINI WebP is the still icon: the static icon and what the count pill draws.
    let still = webps.first(where: { $0.lowercased().contains("mini") }) ?? webps.first
    let base = still ?? files.first(where: { path in
        let lower = path.lowercased()
        return !lower.contains("mini") && !lower.contains("big") && !lower.contains("super")
    }) ?? center ?? select
    guard let sticker = load(base) else {
        Logger.shared.log("OfflineDemo", "no emoji file for \(emoji) in \(root)")
        return nil
    }
    var roles: [OfflineDemoReportDemo.ReactionAsset.Role: OfflineDemoReportDemo.Sticker] = [:]
    roles[.appear] = load(appear)
    roles[.select] = load(select)
    roles[.center] = still != nil ? load(still) : load(center)
    roles[.activate] = load(activate)
    roles[.effect] = load(effect)
    roles[.around] = load(effect)
    return OfflineDemoReportDemo.ReactionAsset(emoji: emoji, sticker: sticker, roles: roles)
}

private func offlineDemoResolve(_ path: String, relativeTo profilePath: String) -> String {
    if path.hasPrefix("/") {
        return path
    }
    return ((profilePath as NSString).deletingLastPathComponent as NSString).appendingPathComponent(path)
}

private func offlineDemoSquareJpeg(image: UIImage, side: CGFloat) -> Data? {
    let size = CGSize(width: side, height: side)
    let scale = max(size.width / image.size.width, size.height / image.size.height)
    let drawSize = CGSize(width: image.size.width * scale, height: image.size.height * scale)
    let format = UIGraphicsImageRendererFormat()
    format.scale = 1.0
    let rendered = UIGraphicsImageRenderer(size: size, format: format).image { _ in
        image.draw(in: CGRect(origin: CGPoint(x: (size.width - drawSize.width) * 0.5, y: (size.height - drawSize.height) * 0.5), size: drawSize))
    }
    return rendered.jpegData(compressionQuality: 0.92)
}

private func offlineDemoEmojiAvatar(emoji: String, colors: [String]?) -> Data? {
    let hexes = (colors ?? []).compactMap { UInt32($0.trimmingCharacters(in: CharacterSet(charactersIn: "#")), radix: 16) }
    func color(_ rgb: UInt32) -> UIColor {
        return UIColor(red: CGFloat((rgb >> 16) & 0xff) / 255.0, green: CGFloat((rgb >> 8) & 0xff) / 255.0, blue: CGFloat(rgb & 0xff) / 255.0, alpha: 1.0)
    }
    let from = color(hexes.first ?? 0xe0c3fc), to = color(hexes.count > 1 ? hexes[1] : 0x8ec5fc)
    let size = CGSize(width: 640.0, height: 640.0)
    let format = UIGraphicsImageRendererFormat()
    format.scale = 1.0
    let image = UIGraphicsImageRenderer(size: size, format: format).image { context in
        let cgContext = context.cgContext
        if let gradient = CGGradient(colorsSpace: CGColorSpaceCreateDeviceRGB(), colors: [from.cgColor, to.cgColor] as CFArray, locations: [0.0, 1.0]) {
            cgContext.drawLinearGradient(gradient, start: CGPoint(), end: CGPoint(x: size.width, y: size.height), options: [])
        }
        let string = NSAttributedString(string: emoji, attributes: [.font: UIFont.systemFont(ofSize: 380.0)])
        let bounds = string.boundingRect(with: size, options: [.usesLineFragmentOrigin], context: nil)
        string.draw(at: CGPoint(x: floor((size.width - bounds.width) / 2.0), y: floor((size.height - bounds.height) / 2.0) + 6.0))
    }
    return image.jpegData(compressionQuality: 0.92)
}

/// A static 512×512 WebP sticker showing the emoji in the system font (the placeholder for a reaction
/// whose Telegram animation is not supplied).
private func offlineDemoEmojiSticker(emoji: String) -> Data? {
    let size = CGSize(width: 512.0, height: 512.0)
    let format = UIGraphicsImageRendererFormat()
    format.scale = 1.0
    format.opaque = false
    let image = UIGraphicsImageRenderer(size: size, format: format).image { _ in
        // Half the canvas, like `offlineDemoPaddedReactionIcon`: the count pill draws a builtin
        // reaction at twice its slot, so an edge-to-edge glyph renders at double size.
        let string = NSAttributedString(string: emoji, attributes: [.font: UIFont.systemFont(ofSize: 200.0)])
        let bounds = string.boundingRect(with: CGSize(width: 2000.0, height: 2000.0), options: [.usesLineFragmentOrigin], context: nil)
        string.draw(at: CGPoint(x: floor((size.width - bounds.width) / 2.0), y: floor((size.height - bounds.height) / 2.0)))
    }
    return try? WebP.convert(toWebP: image, quality: 95.0)
}

private func offlineDemoSticker(path: String, emoji: String, relativeTo profilePath: String, asEmoji: Bool = false) -> OfflineDemoReportDemo.Sticker? {
    let resolved = offlineDemoResolve(path, relativeTo: profilePath)
    guard let data = FileManager.default.contents(atPath: resolved) else {
        Logger.shared.log("OfflineDemo", "could not load sticker from \(resolved)")
        return nil
    }
    let isAnimated = (resolved as NSString).pathExtension.lowercased() == "tgs"
    return OfflineDemoReportDemo.Sticker(data: data, isAnimated: isAnimated, emoji: emoji, asEmoji: asEmoji)
}

/// Today's timestamp for an "HH:mm" string (the post time shown in the bubble), or now.
private func offlineDemoTimestamp(time: String?) -> Int32 {
    let now = Date()
    guard let time, let hour = Int(time.split(separator: ":").first ?? ""), let minute = Int(time.split(separator: ":").last ?? "") else {
        return Int32(now.timeIntervalSince1970) - 120
    }
    var components = Calendar.current.dateComponents([.year, .month, .day], from: now)
    components.hour = hour
    components.minute = minute
    components.second = 0
    return Int32((Calendar.current.date(from: components) ?? now).timeIntervalSince1970)
}

/// Reads the `"reportDemo"` object of `--demo-profile` into `OfflineDemoReportDemo` (a no-op without
/// it), so that `bootstrapOfflineDemoAccount` seeds the report demo's channel and reactions.
func offlineDemoLoadReportDemo() {
    guard TelegramOfflineDemo.isEnabled,
          let index = CommandLine.arguments.firstIndex(of: "--demo-profile"), index + 1 < CommandLine.arguments.count else {
        return
    }
    let path = CommandLine.arguments[index + 1]
    guard let data = FileManager.default.contents(atPath: path),
          let file = try? JSONDecoder().decode(OfflineDemoReportProfileFile.self, from: data),
          let demo = file.reportDemo else {
        return
    }

    if let channel = demo.channel {
        let photoPath = offlineDemoResolve(channel.post.photoPath, relativeTo: path)
        if let image = UIImage(contentsOfFile: photoPath) {
            var sourceSize = image.size
            if let ratio = channel.post.photoAspectRatio, ratio > 0.0 {
                if sourceSize.width / sourceSize.height < CGFloat(ratio) {
                    sourceSize.height = floor(sourceSize.width / CGFloat(ratio))
                } else {
                    sourceSize.width = floor(sourceSize.height * CGFloat(ratio))
                }
            }
            let maxSide: CGFloat = 1280.0
            let scale = min(1.0, maxSide / max(sourceSize.width, sourceSize.height))
            let size = CGSize(width: floor(sourceSize.width * scale), height: floor(sourceSize.height * scale))
            let format = UIGraphicsImageRendererFormat()
            format.scale = 1.0
            let rendered = UIGraphicsImageRenderer(size: size, format: format).image { _ in
                // Centre crop, then scale.
                let drawSize = CGSize(width: image.size.width * scale, height: image.size.height * scale)
                image.draw(in: CGRect(origin: CGPoint(x: (size.width - drawSize.width) * 0.5, y: (size.height - drawSize.height) * 0.5), size: drawSize))
            }
            if let jpeg = rendered.jpegData(compressionQuality: 0.9) {
                let avatar: Data?
                if let avatarPath = channel.avatarPath, let avatarImage = UIImage(contentsOfFile: offlineDemoResolve(avatarPath, relativeTo: path)) {
                    avatar = offlineDemoSquareJpeg(image: avatarImage, side: 640.0)
                } else {
                    avatar = offlineDemoEmojiAvatar(emoji: channel.emoji ?? "📣", colors: channel.colors)
                }
                OfflineDemoReportDemo.channel = OfflineDemoReportDemo.Channel(
                    title: channel.title,
                    username: channel.username,
                    subscriberCount: channel.subscribers ?? 1000,
                    avatar: avatar,
                    photo: jpeg,
                    photoWidth: Int32(size.width),
                    photoHeight: Int32(size.height),
                    caption: channel.post.caption,
                    views: channel.post.views ?? 0,
                    reactions: (channel.post.reactions ?? []).map { .init(emoji: $0.emoji, count: $0.count) },
                    postTimestamp: offlineDemoTimestamp(time: channel.post.time),
                    sticker: channel.sticker.flatMap { offlineDemoSticker(path: $0.path, emoji: $0.emoji ?? "🙂", relativeTo: path, asEmoji: $0.asEmoji ?? false) },
                    stickerDelay: channel.sticker?.delay ?? 20,
                    stickerViews: channel.sticker?.views ?? 0,
                    hasDirectMessages: channel.directMessages ?? false
                )
            }
        } else {
            Logger.shared.log("OfflineDemo", "could not load post photo from \(photoPath)")
        }
    }

    var assets: [OfflineDemoReportDemo.ReactionAsset] = []
    let packPath = demo.reactionPack.map { offlineDemoResolve($0, relativeTo: path) }
    for entry in demo.reactions ?? [] {
        switch entry {
        case let .emoji(emoji):
            if let packPath, let asset = offlineDemoPackReaction(emoji: emoji, packPath: packPath) {
                assets.append(asset)
            } else if let data = offlineDemoEmojiSticker(emoji: emoji) {
                assets.append(.init(emoji: emoji, sticker: .init(data: data, isAnimated: false, emoji: emoji)))
            }
        case let .file(emoji, stickerPath):
            if let sticker = offlineDemoSticker(path: stickerPath, emoji: emoji, relativeTo: path) {
                assets.append(.init(emoji: emoji, sticker: sticker))
            }
        }
    }
    OfflineDemoReportDemo.reactionAssets = assets
}

// MARK: - Localization and theme defaults for the demo

/// A localization entry for the demo. A fresh account has none, and without one the app formats
/// numbers through `defaultPresentationStrings`, whose grouping separator is empty ("45394 subscribers");
/// a signed-in device always has the server's pack. An empty "en" pack falls back to the bundle strings.
func offlineDemoDefaultLocalizationSettings() -> LocalizationSettings {
    return LocalizationSettings(
        primaryComponent: LocalizationComponent(languageCode: "en", localizedName: "English", localization: Localization(version: 0, entries: []), customPluralizationCode: nil),
        secondaryComponent: nil
    )
}

private struct OfflineDemoThemeProfileFile: Decodable {
    /// `{"colors": ["#rrggbb" ×1–4], "intensity", "rotation"}`: the shape of a contact's `wallpaper` and of Android's
    /// `wallpaper` (its `patternPath` is ignored: the pattern is the bundled one).
    struct PatternWallpaper: Decodable {
        var colors: [String]?
        var intensity: Int32?
        var rotation: Int32?
    }
    var accentColor: String?
    /// A chat wallpaper image next to the profile, used instead of the preset's pattern.
    var wallpaperPath: String?
    /// todo (stage 2, DECISIONS 41): the app's bundled doodle over this gradient instead of the preset's pattern, a
    /// server file that never loads offline (only its gradient showed); `wallpaperPath` wins.
    var wallpaper: PatternWallpaper?
}

/// The day theme's colour presets (the ones Appearance ▸ Color offers), by the name a profile uses in
/// `"accentColor"`. Each carries the accent, the bubble colour and the pattern wallpaper of the preset.
private let offlineDemoAccentPresets: [String: PresentationThemeAccentColor] = [
    "purple": PresentationThemeAccentColor(index: 101, baseColor: .preset, accentColor: 0xFF7E5FE5, bubbleColors: [0xFFF5e2FF], wallpaper: defaultBuiltinWallpaper(data: .variant14, colors: [0xe4b2ea, 0x8376c2, 0xeab9d9, 0xb493e6], intensity: 50, rotation: nil)),
    "pink": PresentationThemeAccentColor(index: 102, baseColor: .preset, accentColor: 0xFFFF5FA9, bubbleColors: [0xFFFFF4D7], wallpaper: defaultBuiltinWallpaper(data: .variant12, colors: [0xeaa36e, 0xf0e486, 0xf29ebf, 0xe8c06e], intensity: 50, rotation: nil)),
    "green": PresentationThemeAccentColor(index: 104, baseColor: .preset, accentColor: 0xFF5A9E29, bubbleColors: [0xffFFF8DF], wallpaper: defaultBuiltinWallpaper(data: .variant13, colors: [0x7fc289, 0xe4d573, 0xafd677, 0xf0c07a], intensity: 50, rotation: nil)),
    "mint": PresentationThemeAccentColor(index: 103, baseColor: .preset, accentColor: 0xFF199972, bubbleColors: [0xFFFFFEC7], wallpaper: defaultBuiltinWallpaper(data: .variant3, colors: [0xdceb92, 0x8fe1d6, 0x67a3f2, 0x85d685], intensity: 50, rotation: nil)),
]

/// Wallpaper media is registered in the shared box before any chat or
/// carousel opens. Day and night variants use the same resource when their
/// paths coincide, so a theme switch never waits for a generated thumbnail.
private var offlineDemoThemeImages: [String: (TelegramWallpaper, LocalFileMediaResource, Data)] = [:]

// Chat backgrounds use the largest representation in the shared media
// box. The native theme carousel reads the first representation from the
// account box. Prepare both before the first take and keep their IDs distinct.
private var offlineDemoThemeThumbnails: [(LocalFileMediaResource, Data)] = []

func offlineDemoInstallThemeThumbnails(_ engine: TelegramEngine) {
    for (resource, bytes) in offlineDemoThemeThumbnails {
        engine.resources.storeResourceData(id: EngineMediaResource.Id(resource.id), data: bytes, synchronous: true)
    }
    offlineDemoThemeThumbnails.removeAll()
}

func offlineDemoThemeImage(_ path: String) -> TelegramWallpaper? {
    if let cached = offlineDemoThemeImages[path] {
        return cached.0
    }
    guard let bytes = FileManager.default.contents(atPath: path), let image = UIImage(data: bytes) else {
        Logger.shared.log("OfflineDemo", "could not read wallpaper \(path)")
        return nil
    }
    let resource = LocalFileMediaResource(fileId: Int64.random(in: Int64.min ... Int64.max), size: Int64(bytes.count))
    let dimensions = PixelDimensions(width: Int32(image.size.width * image.scale), height: Int32(image.size.height * image.scale))
    let representation = TelegramMediaImageRepresentation(dimensions: dimensions, resource: resource, progressiveSizes: [], immediateThumbnailData: nil)
    var representations: [TelegramMediaImageRepresentation] = [representation]
    if OfflineDemoScript.current?.feature == "wallpapers", image.size.width > 270.0 {
        let size = CGSize(width: 270.0, height: (270.0 * image.size.height / image.size.width).rounded())
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1.0
        format.opaque = true
        let preview = UIGraphicsImageRenderer(size: size, format: format).image { context in
            context.cgContext.interpolationQuality = .high
            image.draw(in: CGRect(origin: .zero, size: size))
        }
        if let thumbData = preview.pngData() {
            let small = LocalFileMediaResource(fileId: Int64.random(in: Int64.min ... Int64.max), size: Int64(thumbData.count))
            let thumbnail = TelegramMediaImageRepresentation(dimensions: PixelDimensions(width: Int32(size.width), height: Int32(size.height)), resource: small, progressiveSizes: [], immediateThumbnailData: nil)
            offlineDemoThemeThumbnails.append((small, thumbData))
            representations.insert(thumbnail, at: 0)
        }
    }
    let imageWallpaper = TelegramWallpaper.image(representations, WallpaperSettings())
    offlineDemoThemeImages[path] = (imageWallpaper, resource, bytes)
    return imageWallpaper
}

func offlineDemoStoreThemeImages(_ accountManager: AccountManager<TelegramAccountManagerTypes>) {
    if !offlineDemoThemeImages.isEmpty {
        for (resource, bytes) in offlineDemoThemeThumbnails {
            accountManager.mediaBox.storeResourceData(resource.id, data: bytes, synchronous: true)
        }
    }
    for (_, resource, bytes) in offlineDemoThemeImages.values {
        accountManager.mediaBox.storeResourceData(resource.id, data: bytes, synchronous: true)
    }
    offlineDemoThemeImages.removeAll()
}

/// A supplied wallpaper need not change the app's accent or bubble colours.
func offlineDemoApplyProfileTheme(accountManager: AccountManager<TelegramAccountManagerTypes>) -> Signal<Void, NoError> {
    guard let index = CommandLine.arguments.firstIndex(of: "--demo-profile"), index + 1 < CommandLine.arguments.count,
          let data = FileManager.default.contents(atPath: CommandLine.arguments[index + 1]),
          let file = try? JSONDecoder().decode(OfflineDemoThemeProfileFile.self, from: data) else {
        return .single(Void())
    }
    let bakeryNight = TelegramOfflineDemo.isEnabled && CommandLine.arguments[index + 1].contains("/away_message/")
    var preset = file.accentColor.flatMap { offlineDemoAccentPresets[$0.lowercased()] }
    if TelegramOfflineDemo.isEnabled {
        // Preserve each profile's image wallpaper. Set the outgoing fill with the
        // accent so the native theme derives matching timestamp and check colours.
        let path = CommandLine.arguments[index + 1]
        if bakeryNight {
            preset = PresentationThemeAccentColor(index: 183, baseColor: .preset, accentColor: 0xFF2BAFDA, bubbleColors: [0xFF28ACDA])
        } else if file.accentColor == nil && (TelegramOfflineDemo.aiComposeEnabled || path.contains("/ai_compose/")) {
            preset = PresentationThemeAccentColor(index: 181, baseColor: .preset, accentColor: 0xFF5278DF, bubbleColors: [0xFFF9FBDD])
        } else if file.accentColor?.lowercased() == "purple" && (path.contains("/animated_emoji/") || path.contains("/voice_to_text/")) {
            preset = PresentationThemeAccentColor(index: 182, baseColor: .preset, accentColor: 0xFF8758C5, bubbleColors: [0xFFF1DCF8], wallpaper: preset?.wallpaper)
        }
    }
    var imageWallpaper: TelegramWallpaper?
    if let path = file.wallpaperPath {
        imageWallpaper = offlineDemoThemeImage(offlineDemoResolve(path, relativeTo: CommandLine.arguments[index + 1]))
        if let imageWallpaper {
            preset?.wallpaper = imageWallpaper
        }
    } else if let pattern = file.wallpaper {
        let colors = (pattern.colors ?? []).compactMap { UInt32(($0.hasPrefix("#") ? String($0.dropFirst()) : $0), radix: 16) }
        if !colors.isEmpty {
            preset?.wallpaper = defaultBuiltinWallpaper(data: .default, colors: colors, intensity: pattern.intensity ?? 50, rotation: pattern.rotation)
        }
    }
    offlineDemoStoreThemeImages(accountManager)
    guard preset != nil || imageWallpaper != nil else {
        return .single(Void())
    }
    return updatePresentationThemeSettingsInteractively(accountManager: accountManager, { settings in
        var accentColors = settings.themeSpecificAccentColors
        if let preset {
            accentColors[settings.theme.index] = preset
            if bakeryNight {
                // The capture follows the device's dark appearance. This uses
                // its automatic night theme independently of the daytime preset.
                accentColors[settings.automaticThemeSwitchSetting.theme.index] = preset
            }
        }
        var wallpapers = settings.themeSpecificChatWallpapers
        if let wallpaper = imageWallpaper ?? preset?.wallpaper {
            let accent = accentColors[settings.theme.index]
            wallpapers[coloredThemeIndex(reference: settings.theme, accentColor: accent)] = wallpaper
            if imageWallpaper != nil {
                wallpapers[settings.theme.index] = wallpaper
            }
        }
        return settings.withUpdatedThemeSpecificAccentColors(accentColors).withUpdatedThemeSpecificChatWallpapers(wallpapers)
    })
}
