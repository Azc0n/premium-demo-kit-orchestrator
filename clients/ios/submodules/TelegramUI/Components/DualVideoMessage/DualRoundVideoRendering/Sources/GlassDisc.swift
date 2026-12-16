import CoreImage
import Foundation
import DualRoundVideoModel
import Metal
import simd

/// A circle of video under glass, in one Metal pass inside the Core Image graph (so the preview and the recorded
/// file get the same pixels):
/// - the picture bends only in a thin band at the rim, like the rounded edge of a glass disc — identity inside
///   the band, then pulled in a little more towards the rim (smooth and monotonic: no lens rings, nothing deep
///   inside the circle is distorted);
/// - the edge's thickness darkens the outermost band a touch;
/// - a crisp bright contour runs along the rim, strongest at the top left, with a faint second line just inside
///   it (the far side of the rounded edge) — no soft glow;
/// - the circle itself is antialiased analytically (one pixel).
/// The shader is compiled at runtime, so the app builds without the Metal toolchain.
enum GlassDisc {
    /// Width of the bending band, relative to the radius: only the outermost few points of the picture bend.
    static let band: CGFloat = 0.017
    /// How far the very rim samples inwards, relative to the band (< 0.5 keeps the mapping monotonic).
    static let depth: CGFloat = 0.36

    /// - Parameters:
    ///   - image: the picture, already scaled to fill `rect` (and clamped, so the rim never samples outside it).
    ///   - rect: the circle's square in Core Image coordinates (y up), in output pixels.
    static func apply(image: CIImage, rect: CGRect, alpha: CGFloat, shape: DualRoundVideoShapeProfile = .circle) -> CIImage? {
        let radius = rect.width / 2.0
        guard radius > 1.0 else {
            return nil
        }
        // The shape may reach past the circle.
        let reach = shape.extent
        let bounds = rect.insetBy(dx: -radius * (reach.width - 1.0) - 1.0, dy: -radius * (reach.height - 1.0) - 1.0)
        let arguments: [String: Any] = [
            "center": CIVector(x: rect.midX, y: rect.midY),
            "radius": radius,
            "band": radius * self.band,
            "depth": radius * self.band * self.depth,
            // ~1.5pt on screen, ~2px in the 480px message; never thinner than a pixel.
            "contour": max(1.0, radius * 0.0085),
            "alpha": alpha,
            "shape": shape.radii.withUnsafeBufferPointer { Data(buffer: $0) },
            "source": CIVector(cgRect: bounds)
        ]
        do {
            return try GlassDiscProcessor.apply(withExtent: bounds, inputs: [image], arguments: arguments)
        } catch {
            NSLog("[GlassDisc] render failed: \(error)")
            return nil
        }
    }

    /// Compiles the pipeline off the main thread.
    static func warmUp(device: MTLDevice?) {
        guard let device else {
            return
        }
        DispatchQueue.global(qos: .userInitiated).async {
            _ = try? GlassDiscRenderer.renderer(for: device).pipeline(for: .bgra8Unorm)
        }
    }
}

final class GlassDiscProcessor: CIImageProcessorKernel {
    override class var outputFormat: CIFormat {
        return .BGRA8
    }

    override class func formatForInput(at input: Int32) -> CIFormat {
        return .BGRA8
    }

    override class func roi(forInput input: Int32, arguments: [String: Any]?, outputRect: CGRect) -> CGRect {
        // The rim samples inwards only: the circle's own square is all it needs.
        return (arguments?["source"] as? CIVector)?.cgRectValue ?? outputRect
    }

    override class func process(with inputs: [CIImageProcessorInput]?, arguments: [String: Any]?, output: CIImageProcessorOutput) throws {
        guard let input = inputs?.first, let source = input.metalTexture,
              let commandBuffer = output.metalCommandBuffer, let target = output.metalTexture,
              let arguments,
              let center = arguments["center"] as? CIVector,
              let radius = (arguments["radius"] as? NSNumber)?.floatValue,
              let band = (arguments["band"] as? NSNumber)?.floatValue,
              let depth = (arguments["depth"] as? NSNumber)?.floatValue,
              let contour = (arguments["contour"] as? NSNumber)?.floatValue,
              let alpha = (arguments["alpha"] as? NSNumber)?.floatValue,
              let shape = arguments["shape"] as? Data else {
            throw StickerFlipError.unavailable
        }
        let renderer = try GlassDiscRenderer.renderer(for: commandBuffer.device)
        try renderer.encode(
            commandBuffer: commandBuffer,
            target: target,
            outputRegion: output.region,
            source: source,
            sourceRegion: input.region,
            center: SIMD2(Float(center.x), Float(center.y)),
            radius: radius,
            band: band,
            depth: depth,
            contour: contour,
            alpha: alpha,
            shape: shape
        )
    }
}

/// Layout must match `GlassUniforms` in the shader source (64 bytes).
private struct GlassUniforms {
    var outputRegion: SIMD4<Float> // minX, maxY, width, height (Core Image coordinates)
    var sourceRegion: SIMD4<Float>
    var center: SIMD2<Float>
    var radius: Float
    var band: Float
    var depth: Float
    var contour: Float
    var alpha: Float
    var padding: Float = 0.0
}

final class GlassDiscRenderer {
    private static let lock = NSLock()
    private static var renderers: [ObjectIdentifier: GlassDiscRenderer] = [:]

    static func renderer(for device: MTLDevice) throws -> GlassDiscRenderer {
        self.lock.lock()
        defer { self.lock.unlock() }
        if let renderer = self.renderers[ObjectIdentifier(device)] {
            return renderer
        }
        let renderer = try GlassDiscRenderer(device: device)
        self.renderers[ObjectIdentifier(device)] = renderer
        return renderer
    }

    private let device: MTLDevice
    private let library: MTLLibrary
    private let stateLock = NSLock()
    private var pipelineCache: [MTLPixelFormat: MTLRenderPipelineState] = [:]

    private init(device: MTLDevice) throws {
        self.device = device
        self.library = try device.makeLibrary(source: GlassDiscShaders.source, options: nil)
    }

    func pipeline(for format: MTLPixelFormat) throws -> MTLRenderPipelineState {
        self.stateLock.lock()
        defer { self.stateLock.unlock() }
        if let cached = self.pipelineCache[format] {
            return cached
        }
        let descriptor = MTLRenderPipelineDescriptor()
        descriptor.vertexFunction = self.library.makeFunction(name: "glassVertex")
        descriptor.fragmentFunction = self.library.makeFunction(name: "glassFragment")
        descriptor.colorAttachments[0].pixelFormat = format
        let pipeline = try self.device.makeRenderPipelineState(descriptor: descriptor)
        self.pipelineCache[format] = pipeline
        return pipeline
    }

    func encode(commandBuffer: MTLCommandBuffer, target: MTLTexture, outputRegion: CGRect, source: MTLTexture, sourceRegion: CGRect, center: SIMD2<Float>, radius: Float, band: Float, depth: Float, contour: Float, alpha: Float, shape: Data) throws {
        let pipeline = try self.pipeline(for: target.pixelFormat)
        let pass = MTLRenderPassDescriptor()
        pass.colorAttachments[0].texture = target
        pass.colorAttachments[0].loadAction = .dontCare
        pass.colorAttachments[0].storeAction = .store
        guard let encoder = commandBuffer.makeRenderCommandEncoder(descriptor: pass) else {
            throw StickerFlipError.unavailable
        }
        encoder.label = "GlassDisc"
        var uniforms = GlassUniforms(
            outputRegion: SIMD4(Float(outputRegion.minX), Float(outputRegion.maxY), Float(outputRegion.width), Float(outputRegion.height)),
            sourceRegion: SIMD4(Float(sourceRegion.minX), Float(sourceRegion.maxY), Float(sourceRegion.width), Float(sourceRegion.height)),
            center: center,
            radius: radius,
            band: band,
            depth: depth,
            contour: contour,
            alpha: alpha
        )
        encoder.setRenderPipelineState(pipeline)
        encoder.setFragmentBytes(&uniforms, length: MemoryLayout<GlassUniforms>.stride, index: 0)
        shape.withUnsafeBytes { bytes in
            if let base = bytes.baseAddress {
                encoder.setFragmentBytes(base, length: bytes.count, index: 1)
            }
        }
        encoder.setFragmentTexture(source, index: 0)
        // Output pixels map 1:1 to the region; the shader works in Core Image coordinates from there.
        encoder.setViewport(MTLViewport(originX: 0.0, originY: 0.0, width: Double(target.width), height: Double(target.height), znear: 0.0, zfar: 1.0))
        encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3)
        encoder.endEncoding()
    }
}

enum GlassDiscShaders {
    static let source = #"""
#include <metal_stdlib>
using namespace metal;

struct GlassUniforms {
    float4 outputRegion; // minX, maxY, width, height
    float4 sourceRegion;
    float2 center;
    float radius;
    float band;
    float depth;
    float contour;
    float alpha;
    float padding;
};

struct GlassOut {
    float4 position [[position]];
};

vertex GlassOut glassVertex(uint vid [[vertex_id]]) {
    const float2 corners[3] = { float2(-1.0, -1.0), float2(3.0, -1.0), float2(-1.0, 3.0) };
    GlassOut out;
    out.position = float4(corners[vid], 0.0, 1.0);
    return out;
}

#define SHAPE_SAMPLES 512

static float shapeSample(constant float *shape, int i) {
    return shape[((i % SHAPE_SAMPLES) + SHAPE_SAMPLES) % SHAPE_SAMPLES];
}

// The outline's radius multiplier and its slope (per radian) at `position` (in samples): a uniform cubic
// B-spline over the samples, exactly like `DualRoundVideoShapeProfile.sample(at:)` — smooth down to its
// curvature, no corners anywhere.
static float2 outlineAt(constant float *shape, float position) {
    float base = floor(position);
    float t = position - base;
    int i = int(base);
    float p0 = shapeSample(shape, i - 1);
    float p1 = shapeSample(shape, i);
    float p2 = shapeSample(shape, i + 1);
    float p3 = shapeSample(shape, i + 2);
    float u = 1.0 - t;
    float value = (u * u * u * p0 + (3.0 * t * t * t - 6.0 * t * t + 4.0) * p1 + (-3.0 * t * t * t + 3.0 * t * t + 3.0 * t + 1.0) * p2 + t * t * t * p3) / 6.0;
    float slope = (-u * u * p0 + (3.0 * t * t - 4.0 * t) * p1 + (-3.0 * t * t + 2.0 * t + 1.0) * p2 + t * t * p3) / 2.0 * float(SHAPE_SAMPLES) / 6.2831853;
    return float2(value, slope);
}

fragment float4 glassFragment(GlassOut in [[stage_in]],
                              texture2d<float> source [[texture(0)]],
                              constant GlassUniforms &u [[buffer(0)]],
                              constant float *shape [[buffer(1)]]) {
    constexpr sampler linearSampler(filter::linear, address::clamp_to_edge);
    // Core Image coordinates (y up) of this pixel's centre; the texture's row 0 is the region's top.
    float2 p = float2(u.outputRegion.x + in.position.x, u.outputRegion.y - in.position.y);
    float2 d = p - u.center;
    float r = length(d);
    // The outline at this pixel's direction (screen angles, y down) and its outward normal there; everything
    // below is measured along that normal, so the edge, the rim and the contour keep their width all the way
    // round, also where the outline runs slanted to the ray (a heart's notch, a star's sides).
    float2 screen = float2(d.x, -d.y);
    float angle = atan2(screen.y, screen.x);
    float2 outline = outlineAt(shape, (angle < 0.0 ? angle + 6.2831853 : angle) / 6.2831853 * float(SHAPE_SAMPLES));
    float edge = u.radius * outline.x;
    float edgeSlope = u.radius * outline.y;
    float2 radial = r > 0.0001 ? screen / r : float2(1.0, 0.0);
    float2 tangential = float2(-radial.y, radial.x);
    float2 normalScreen = normalize(edge * radial - edgeSlope * tangential);
    float2 n = float2(normalScreen.x, -normalScreen.y);
    // Distance inside the outline, along its normal (first order: exact at the edge, where it matters).
    float dist = (edge - r) * edge / sqrt(edge * edge + edgeSlope * edgeSlope);
    float coverage = clamp(dist + 0.5, 0.0, 1.0);
    if (coverage <= 0.0) {
        return float4(0.0);
    }

    // Refraction in the rim band only: identity inside it, then pulled in along the normal towards the rim
    // (C¹ at the band's inner edge, monotonic all the way, so no ring and no seam).
    float s = clamp(1.0 - dist / u.band, 0.0, 1.0);
    float2 q = p - n * (u.depth * s * s);
    float2 uv = float2((q.x - u.sourceRegion.x) / u.sourceRegion.z, (u.sourceRegion.y - q.y) / u.sourceRegion.w);
    float4 color = source.sample(linearSampler, uv);

    // The edge's thickness: a touch darker in the outermost part of the band.
    color.rgb *= 1.0 - 0.14 * s * s * s;

    // Light on the rim, from the top left (y up): a crisp contour of constant width with a one-pixel inner edge
    // (the outer edge is the outline's own), and a faint second line just inside it.
    float key = pow(saturate(dot(n, float2(-0.7071, 0.7071))), 1.4);
    float back = pow(saturate(dot(n, float2(0.7071, -0.7071))), 2.0);
    float light = 0.2 + 0.8 * key + 0.28 * back;
    float contour = 1.0 - smoothstep(u.contour, u.contour + 1.0, dist);
    float innerLine = saturate(1.0 - abs(dist - u.contour * 2.4) / max(u.contour * 0.5, 0.7)) * 0.2 * (0.35 + 0.65 * key);
    float highlight = saturate(contour * light * 0.88 + innerLine);
    color.rgb = color.rgb + (color.a - color.rgb) * highlight;
    return color * (coverage * u.alpha);
}
"""#
}
