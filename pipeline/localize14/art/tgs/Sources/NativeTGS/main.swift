import Foundation
import CoreGraphics
import RLottieKit

// Emit tightly packed premultiplied BGRA from the in-tree Telegram renderer.
let args = CommandLine.arguments
guard args.count == 5, let size = Int(args[2]), (1...1024).contains(size),
      let first = Int(args[3]), let end = Int(args[4]), 0 <= first, first < end,
      let animation = LottieAnimation(tgsFileURL: URL(fileURLWithPath: args[1])),
      end <= animation.frameCount else {
    FileHandle.standardError.write(Data("Usage NativeTGS file.tgs size first endExclusive\n".utf8))
    exit(1)
}
for frame in first..<end {
    try autoreleasepool {
        guard let image = animation.renderFrame(index: frame, size: CGSize(width: size, height: size), scale: 1),
              let bytes = image.dataProvider?.data, CFDataGetLength(bytes) == size * size * 4 else {
            throw CocoaError(.fileReadCorruptFile)
        }
        try FileHandle.standardOutput.write(contentsOf: bytes as Data)
    }
}
