// render_star_flight.swift <star2.scn> <texture.jpg> <out dir> <spec.json>
// Studio-grade PBR SceneKit renderer for profile_badge's 3D Premium star flight.
// Fixes the flat matte output of the earlier version by setting low roughness, metallic bevel sheen,
// a synthetic studio reflection environment map, crisp key/rim/fill lighting, specular diagonal shine,
// rich Telegram Premium gradient (cyan -> blue -> violet -> magenta), and subtle 3D pitch/roll tilt.
import AppKit
import Foundation
import Metal
import SceneKit

struct FrameSpec: Decodable {
    let file: String
    let side: Int
    let yaw: Double
    let pitch: Double?
    let roll: Double?
    let blue: Double
    let purple: Double
    let shine: Double?
}

struct Spec: Decodable {
    let scale: Double
    let frames: [FrameSpec]
}

func srgb(_ hex: String, alpha: CGFloat = 1.0) -> CGColor {
    let value = UInt32(hex, radix: 16) ?? 0
    return CGColor(
        srgbRed: CGFloat((value >> 16) & 0xff) / 255.0,
        green: CGFloat((value >> 8) & 0xff) / 255.0,
        blue: CGFloat(value & 0xff) / 255.0,
        alpha: alpha
    )
}

// Vivid saturated Telegram Premium jewel gradient (electric cyan-blue -> royal indigo -> amethyst -> luminous rose-magenta)
let premiumStops = ["1488FF", "4E5BFF", "8F46FA", "EC48C8"].map { srgb($0) }
let blueStops = ["0072FF", "2492FF", "66BDFF"].map { srgb($0) }
let purpleStops = ["603EE0", "8554F4", "B67AFF"].map { srgb($0) }

func makeGradientImage(stops: [CGColor], side: Int = 512) -> CGImage {
    let space = CGColorSpace(name: CGColorSpace.sRGB)!
    let ctx = CGContext(data: nil, width: side, height: side, bitsPerComponent: 8, bytesPerRow: 0, space: space, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    var locs: [CGFloat] = stops.indices.map { CGFloat($0) / CGFloat(max(1, stops.count - 1)) }
    let grad = CGGradient(colorsSpace: space, colors: stops as CFArray, locations: &locs)!
    ctx.drawLinearGradient(grad, start: CGPoint(x: 0, y: 0), end: CGPoint(x: side, y: side), options: [.drawsBeforeStartLocation, .drawsAfterEndLocation])
    return ctx.makeImage()!
}

let premiumBase = makeGradientImage(stops: premiumStops)

func makeDiffuseTexture(blue: Double, purple: Double) -> NSImage {
    let side = 512
    let space = CGColorSpace(name: CGColorSpace.sRGB)!
    let ctx = CGContext(data: nil, width: side, height: side, bitsPerComponent: 8, bytesPerRow: 0, space: space, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    let rect = CGRect(x: 0, y: 0, width: side, height: side)
    ctx.draw(premiumBase, in: rect)
    for (stops, alpha) in [(blueStops, blue), (purpleStops, purple)] where alpha > 0.001 {
        var locs: [CGFloat] = stops.indices.map { CGFloat($0) / CGFloat(stops.count - 1) }
        let grad = CGGradient(colorsSpace: space, colors: stops as CFArray, locations: &locs)!
        ctx.saveGState()
        ctx.setAlpha(CGFloat(min(1.0, alpha)))
        ctx.beginTransparencyLayer(auxiliaryInfo: nil)
        ctx.drawLinearGradient(grad, start: CGPoint(x: 0, y: 0), end: CGPoint(x: side, y: side), options: [])
        ctx.endTransparencyLayer()
        ctx.restoreGState()
    }
    return NSImage(cgImage: ctx.makeImage()!, size: NSSize(width: side, height: side))
}

/// Synthetic equirectangular studio softbox HDRI reflection map so metallic bevels catch crisp white-lavender glints.
func makeStudioEnvironment() -> NSImage {
    let w = 512, h = 256
    let space = CGColorSpace(name: CGColorSpace.sRGB)!
    let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0, space: space, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    // Deep indigo-violet studio base gradient (creates crisp dark bevel contrast against bright glints)
    let bgStops = [srgb("1B1838"), srgb("383270"), srgb("7C78C8"), srgb("D8DCFF")]
    var bgLocs: [CGFloat] = [0.0, 0.38, 0.72, 1.0]
    let bg = CGGradient(colorsSpace: space, colors: bgStops as CFArray, locations: &bgLocs)!
    ctx.drawLinearGradient(bg, start: CGPoint(x: 0, y: 0), end: CGPoint(x: 0, y: h), options: [])

    // Three studio softboxes for specular highlights across the spinning star's facets
    let boxes: [(CGPoint, CGFloat, CGColor)] = [
        (CGPoint(x: 140, y: 195), 95, srgb("FFFFFF", alpha: 0.98)),
        (CGPoint(x: 380, y: 170), 85, srgb("E8ECFF", alpha: 0.90)),
        (CGPoint(x: 260, y: 70),  70, srgb("C6A8FF", alpha: 0.65)),
    ]
    for (center, radius, col) in boxes {
        let g = CGGradient(colorsSpace: space, colors: [col, srgb("FFFFFF", alpha: 0.0)] as CFArray, locations: [0.0, 1.0])!
        ctx.drawRadialGradient(g, startCenter: center, startRadius: 0, endCenter: center, endRadius: radius, options: [])
    }
    return NSImage(cgImage: ctx.makeImage()!, size: NSSize(width: w, height: h))
}

/// Subtle diagonal specular shine band for emission sweep during spin.
func makeShineImage() -> NSImage {
    let side = 256
    let space = CGColorSpace(name: CGColorSpace.sRGB)!
    let ctx = CGContext(data: nil, width: side, height: side, bitsPerComponent: 8, bytesPerRow: 0, space: space, bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)!
    ctx.setFillColor(srgb("000000", alpha: 1.0))
    ctx.fill(CGRect(x: 0, y: 0, width: side, height: side))
    let stops = [srgb("000000"), srgb("4A3E78"), srgb("FFFFFF"), srgb("4A3E78"), srgb("000000")]
    var locs: [CGFloat] = [0.0, 0.36, 0.50, 0.64, 1.0]
    let grad = CGGradient(colorsSpace: space, colors: stops as CFArray, locations: &locs)!
    ctx.drawLinearGradient(grad, start: CGPoint(x: 0, y: 0), end: CGPoint(x: side, y: side), options: [])
    return NSImage(cgImage: ctx.makeImage()!, size: NSSize(width: side, height: side))
}

let args = CommandLine.arguments
guard args.count >= 5 else {
    print("usage: render_star_flight.swift <star2.scn> <texture.jpg> <out dir> <spec.json>")
    exit(1)
}
guard let scene = try? SCNScene(url: URL(fileURLWithPath: args[1]), options: nil),
      let star = scene.rootNode.childNode(withName: "star", recursively: false) else {
    print("cannot load the scene")
    exit(1)
}
let outDir = URL(fileURLWithPath: args[3])
let spec = try JSONDecoder().decode(Spec.self, from: Data(contentsOf: URL(fileURLWithPath: args[4])))

// Hide particle/coin nodes and replace flat scene lights with studio lighting
for node in scene.rootNode.childNodes {
    if let name = node.name, name.hasPrefix("particles") || name.hasPrefix("coins") || name == "ambient" || name == "top" || name == "frontal" || name == "rightside" {
        node.isHidden = true
    }
}

// Studio reflection environment
scene.lightingEnvironment.contents = makeStudioEnvironment()
scene.lightingEnvironment.intensity = 1.38
scene.background.contents = NSColor.clear

// Studio 3-point directional lighting rig (crisp jewel bevel highlights, rich depth, zero point-light dot)
func addLight(type: SCNLight.LightType, color: NSColor, intensity: CGFloat, pos: SCNVector3, lookAtZero: Bool = false) {
    let n = SCNNode()
    let l = SCNLight()
    l.type = type
    l.color = color
    l.intensity = intensity
    n.light = l
    n.position = pos
    if lookAtZero {
        n.look(at: SCNVector3(0, 0, 0))
    }
    scene.rootNode.addChildNode(n)
}
addLight(type: .ambient, color: NSColor(calibratedRed: 0.68, green: 0.72, blue: 0.98, alpha: 1.0), intensity: 290, pos: SCNVector3(0, 0, 0))
addLight(type: .directional, color: NSColor(calibratedRed: 1.0, green: 0.99, blue: 1.0, alpha: 1.0), intensity: 1350, pos: SCNVector3(-9, 13, 14), lookAtZero: true)
addLight(type: .directional, color: NSColor(calibratedRed: 0.56, green: 0.86, blue: 1.0, alpha: 1.0), intensity: 980, pos: SCNVector3(12, 7, 8), lookAtZero: true)
addLight(type: .directional, color: NSColor(calibratedRed: 1.0, green: 0.58, blue: 1.0, alpha: 1.0), intensity: 580, pos: SCNVector3(0, -10, 9), lookAtZero: true)

let shineImg = makeShineImage()
if let mat = star.geometry?.materials.first {
    mat.lightingModel = .physicallyBased
    mat.metalness.contents = NSNumber(value: 0.56)
    mat.roughness.contents = NSNumber(value: 0.14)
    mat.clearCoat.contents = NSNumber(value: 1.0)
    mat.clearCoatRoughness.contents = NSNumber(value: 0.08)
    mat.fresnelExponent = 2.8
    mat.emission.contents = shineImg
    mat.emission.intensity = 0.34
    mat.emission.wrapS = .clamp
    mat.emission.wrapT = .clamp
}

let renderer = SCNRenderer(device: MTLCreateSystemDefaultDevice()!, options: nil)
renderer.scene = scene
renderer.pointOfView = scene.rootNode.childNode(withName: "camera", recursively: false)
renderer.autoenablesDefaultLighting = false

let scale = CGFloat(spec.scale)
star.scale = SCNVector3(scale, scale, scale)

var written = 0
for frame in spec.frames {
    if let mat = star.geometry?.materials.first {
        mat.diffuse.contents = makeDiffuseTexture(blue: frame.blue, purple: frame.purple)
        let s = CGFloat(frame.shine ?? 0.0)
        mat.emission.contentsTransform = SCNMatrix4MakeTranslation(s * 1.4 - 0.7, 0, 0)
        mat.emission.intensity = 0.20
    }
    let pitch = CGFloat((frame.pitch ?? 0.0) * Double.pi / 180.0)
    let yaw = CGFloat(frame.yaw * Double.pi / 180.0)
    let roll = CGFloat((frame.roll ?? 0.0) * Double.pi / 180.0)
    star.eulerAngles = SCNVector3(pitch, yaw, roll)
    let image = renderer.snapshot(atTime: 0.0, with: CGSize(width: frame.side, height: frame.side), antialiasingMode: .multisampling4X)
    guard let tiff = image.tiffRepresentation, let rep = NSBitmapImageRep(data: tiff), let png = rep.representation(using: .png, properties: [:]) else {
        print("no image for \(frame.file)")
        continue
    }
    let url = outDir.appendingPathComponent(frame.file)
    try? FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
    try png.write(to: url)
    written += 1
}
print("rendered \(written) frames into \(outDir.path)")
