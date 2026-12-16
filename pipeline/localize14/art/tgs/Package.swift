// swift-tools-version:5.9
import PackageDescription

let package = Package(
    name: "NativeTGS",
    platforms: [.macOS(.v14)],
    dependencies: [
        .package(path: "../../../../clients/ios/Telegram/WatchApp/Packages/RLottieKit")
    ],
    targets: [
        .executableTarget(name: "NativeTGS", dependencies: ["RLottieKit"])
    ]
)
