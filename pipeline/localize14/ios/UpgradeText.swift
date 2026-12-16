import UIKit
import Foundation

// Use the iOS system font and native shaping (including Arabic ligatures).
let rows = Array(CommandLine.arguments.dropFirst())
let scale: CGFloat = 3
let size = CGSize(width: 313, height: 21)
for row in rows {
    var font = UIFont.systemFont(ofSize: 14)
    func measured(_ f: UIFont) -> CGSize {
        (row as NSString).size(withAttributes:[.font: f])
    }
    while measured(font).width > size.width && font.pointSize > 12 {
        font = UIFont.systemFont(ofSize: font.pointSize - 0.25)
    }
    let format = UIGraphicsImageRendererFormat()
    format.opaque = false
    format.scale = scale
    let png = UIGraphicsImageRenderer(size:size, format: format).pngData { renderer in
        let attributes: [NSAttributedString.Key: Any] = [.font: font, .foregroundColor: UIColor.black]
        let y = 0.5 * (size.height - measured(font).height)
        (row as NSString).draw(at: CGPoint(x: 0, y: y), withAttributes: attributes)
    }
    print(png.base64EncodedString())
}
