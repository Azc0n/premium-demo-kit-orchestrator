import Foundation
import UIKit
import MetalKit
import MetalPerformanceShaders
import Accelerate
import MetalEngine
import CallVideoFilter

private func makeSharpenKernel(device: MTLDevice, sharpeningStrength: Float) -> MPSImageConvolution {
    let centerWeight = 1.0 + 6.0 * sharpeningStrength
    let adjacentWeight = -1.0 * sharpeningStrength
    let diagonalWeight = -0.5 * sharpeningStrength

    let sharpenWeights: [Float] = [
        diagonalWeight, adjacentWeight, diagonalWeight,
        adjacentWeight, centerWeight, adjacentWeight,
        diagonalWeight, adjacentWeight, diagonalWeight
    ]
    let result = MPSImageConvolution(device: device, kernelWidth: 3, kernelHeight: 3, weights: sharpenWeights)
    result.edgeMode = .clamp
    return result
}

/// Whether the app is active, for the upscaler's decision (it never runs in the background or behind Picture in
/// Picture from the background). One pair of observers per process. Main thread only.
private final class CallVideoAppActivity {
    static let shared = CallVideoAppActivity()

    private(set) var isActive: Bool
    private var observers: [NSObjectProtocol] = []

    private init() {
        self.isActive = UIApplication.shared.applicationState == .active
        let center = NotificationCenter.default
        self.observers.append(center.addObserver(forName: UIApplication.didBecomeActiveNotification, object: nil, queue: .main, using: { [weak self] _ in
            self?.isActive = true
        }))
        self.observers.append(center.addObserver(forName: UIApplication.willResignActiveNotification, object: nil, queue: .main, using: { [weak self] _ in
            self?.isActive = false
        }))
    }
}

public final class PrivateCallVideoLayer: MetalEngineSubjectLayer, MetalEngineSubject {
    public var internalData: MetalEngineSubjectInternalData?
    
    public let blurredLayer: MetalEngineSubjectLayer
    
    final class BlurState: ComputeState {
        let computePipelineStateYUVBiPlanarToRGBA: MTLComputePipelineState
        /// The upscaler's output is video range (`CallVideoSuperResolution.metal`).
        let computePipelineStateYUVBiPlanarVideoRangeToRGBA: MTLComputePipelineState
        let computePipelineStateYUVTriPlanarToRGBA: MTLComputePipelineState
        let computePipelineStateHorizontal: MTLComputePipelineState
        let computePipelineStateVertical: MTLComputePipelineState
        let downscaleKernel: MPSImageBilinearScale

        var sharpeningStrength: Float = 0.0
        var sharpenKernel: MPSImageConvolution
        
        required init?(device: MTLDevice) {
            guard let library = metalLibrary(device: device) else {
                return nil
            }
            
            guard let functionVideoBiPlanarToRGBA = library.makeFunction(name: "videoBiPlanarToRGBA") else {
                return nil
            }
            guard let computePipelineStateYUVBiPlanarToRGBA = MetalEngine.shared.pipelineCache.makeComputePipelineState(function: functionVideoBiPlanarToRGBA) else {
                return nil
            }
            self.computePipelineStateYUVBiPlanarToRGBA = computePipelineStateYUVBiPlanarToRGBA

            guard let functionVideoBiPlanarVideoRangeToRGBA = library.makeFunction(name: "callVideoBiPlanarVideoRangeToRGBA") else {
                return nil
            }
            guard let computePipelineStateYUVBiPlanarVideoRangeToRGBA = MetalEngine.shared.pipelineCache.makeComputePipelineState(function: functionVideoBiPlanarVideoRangeToRGBA) else {
                return nil
            }
            self.computePipelineStateYUVBiPlanarVideoRangeToRGBA = computePipelineStateYUVBiPlanarVideoRangeToRGBA

            guard let functionVideoTriPlanarToRGBA = library.makeFunction(name: "videoTriPlanarToRGBA") else {
                return nil
            }
            guard let computePipelineStateYUVTriPlanarToRGBA = MetalEngine.shared.pipelineCache.makeComputePipelineState(function: functionVideoTriPlanarToRGBA) else {
                return nil
            }
            self.computePipelineStateYUVTriPlanarToRGBA = computePipelineStateYUVTriPlanarToRGBA
            
            guard let gaussianBlurHorizontal = library.makeFunction(name: "gaussianBlurHorizontal"), let gaussianBlurVertical = library.makeFunction(name: "gaussianBlurVertical") else {
                return nil
            }
            guard let computePipelineStateHorizontal = MetalEngine.shared.pipelineCache.makeComputePipelineState(function: gaussianBlurHorizontal) else {
                return nil
            }
            self.computePipelineStateHorizontal = computePipelineStateHorizontal
            
            guard let computePipelineStateVertical = MetalEngine.shared.pipelineCache.makeComputePipelineState(function: gaussianBlurVertical) else {
                return nil
            }
            self.computePipelineStateVertical = computePipelineStateVertical
            
            self.downscaleKernel = MPSImageBilinearScale(device: device)

            self.sharpeningStrength = 1.4
            self.sharpenKernel = makeSharpenKernel(device: device, sharpeningStrength: self.sharpeningStrength)
        }

        func updateSharpeningStrength(device: MTLDevice, sharpeningStrength: Float) {
            self.sharpeningStrength = sharpeningStrength
            self.sharpenKernel = makeSharpenKernel(device: device, sharpeningStrength: self.sharpeningStrength)
        }
    }
    
    final class RenderState: RenderToLayerState {
        let pipelineState: MTLRenderPipelineState
        
        required init?(device: MTLDevice) {
            guard let library = metalLibrary(device: device) else {
                return nil
            }
            guard let vertexFunction = library.makeFunction(name: "mainVideoVertex"), let fragmentFunction = library.makeFunction(name: "mainVideoFragment") else {
                return nil
            }
            
            let pipelineDescriptor = MTLRenderPipelineDescriptor()
            pipelineDescriptor.vertexFunction = vertexFunction
            pipelineDescriptor.fragmentFunction = fragmentFunction
            pipelineDescriptor.colorAttachments[0].pixelFormat = .bgra8Unorm
            guard let pipelineState = MetalEngine.shared.pipelineCache.makeRenderPipelineState(descriptor: pipelineDescriptor) else {
                return nil
            }
            self.pipelineState = pipelineState
        }
    }
    
    /// The adaptive filter's pass: the enlarged video drawn at the layer's on-screen pixels (`CallVideoFilter.metal`).
    final class AdaptiveRenderState: RenderToLayerState {
        let pipelineState: MTLRenderPipelineState
        
        required init?(device: MTLDevice) {
            guard let library = metalLibrary(device: device) else {
                return nil
            }
            guard let vertexFunction = library.makeFunction(name: "callVideoAdaptiveVertex"), let fragmentFunction = library.makeFunction(name: "callVideoAdaptiveFragment") else {
                return nil
            }
            
            let pipelineDescriptor = MTLRenderPipelineDescriptor()
            pipelineDescriptor.vertexFunction = vertexFunction
            pipelineDescriptor.fragmentFunction = fragmentFunction
            pipelineDescriptor.colorAttachments[0].pixelFormat = .bgra8Unorm
            guard let pipelineState = MetalEngine.shared.pipelineCache.makeRenderPipelineState(descriptor: pipelineDescriptor) else {
                return nil
            }
            self.pipelineState = pipelineState
        }
    }
    
    public var video: VideoSource.Output? {
        didSet {
            if self.video == nil {
                self.stopSuperResolution(reason: "no video")
            }
            self.setNeedsUpdate()
        }
    }

    /// How the video is filtered; live (Debug Settings can change it during a call).
    public var filterSettings: CallVideoFilterSettings = .off {
        didSet {
            if self.filterSettings != oldValue {
                self.updateRenderSpecs()
                self.setNeedsUpdate()
            }
        }
    }
    /// The call's main video: the 1:1 remote video full screen, the group call's expanded participant. With sharpening
    /// Off it decides the render size (`CallVideoFilterSettings.drawsAtScreenResolution`), whenever the host sets it.
    public var isMainVideo: Bool = false {
        didSet {
            if self.isMainVideo != oldValue {
                self.updateRenderSpecs()
                self.setNeedsUpdate()
            }
        }
    }
    /// A group call's screen share.
    public var isScreenShare: Bool = false {
        didSet {
            if self.isScreenShare != oldValue {
                self.updateRenderSpecs()
                self.setNeedsUpdate()
            }
        }
    }
    /// The 1:1 call screen is closed to its Picture in Picture window in the app: this video is hidden, and the
    /// upscaler stays off.
    public var isPictureInPictureActive: Bool = false
    
    public private(set) var renderSpec: RenderLayerSpec?
    private var blurredRenderSpec: RenderLayerSpec?
    private var legacyRenderSize: CGSize?
    private var displayRenderSize: CGSize?
    /// The screen-resolution render target (Adaptive, or Off where the upscaler may run), kept while the layout stays
    /// within 10% of it; nil while the video is drawn at its legacy size.
    private var adaptiveRenderSize: CGSize?
    
    /// What the filter does now, for the 1:1 call's debug overlay.
    var sharpeningDebugText: String?
    var superResolutionDebugText: String?
    public var debugLine: String? {
        let parts = [self.sharpeningDebugText, self.superResolutionDebugText].compactMap { $0 }
        return parts.isEmpty ? nil : parts.joined(separator: " · ")
    }
    
    /// The call log (TelegramCallsUI sets it).
    public static var log: ((String) -> Void)?

    /// The upscaler (`CallVideoSuperResolutionController`, iOS 26 devices), created on the first frame that would use
    /// it; `AnyObject` because a stored property cannot carry an availability.
    private var superResolutionController: AnyObject?
    /// The factors the device has for the last frame size.
    private var superResolutionFactors: (width: Int, height: Int, factors: [Float])?
    /// Another video took the upscaler while this one wanted it; this one waits until it stops wanting it.
    private var superResolutionYielded = false
    private var superResolutionResignObserver: NSObjectProtocol?
    
    private var rgbaTexture: PooledTexture?
    private var sharpenedTexture: PooledTexture?
    private var downscaledTexture: PooledTexture?
    private var blurredHorizontalTexture: PooledTexture?
    private var blurredVerticalTexture: PooledTexture?
    
    public override init() {
        self.blurredLayer = MetalEngineSubjectLayer()
        
        super.init()
    }
    
    override public init(layer: Any) {
        self.blurredLayer = MetalEngineSubjectLayer()
        
        super.init(layer: layer)
    }
    
    required public init?(coder: NSCoder) {
        fatalError("init(coder:) has not been implemented")
    }

    deinit {
        if let superResolutionResignObserver = self.superResolutionResignObserver {
            NotificationCenter.default.removeObserver(superResolutionResignObserver)
        }
        #if !targetEnvironment(simulator)
        if #available(iOS 26.0, *), let controller = self.superResolutionController as? CallVideoSuperResolutionController {
            let stop = {
                controller.stop(reason: "layer freed")
            }
            if Thread.isMainThread {
                stop()
            } else {
                DispatchQueue.main.async(execute: stop)
            }
        }
        #endif
    }
    
    /// The sizes the host lays the video out at, both in the layer's own space (before its rotation), in pixels:
    /// `legacy` is what Off and Fixed render at (the size this layer always had), `display` its bounds on screen.
    public func setRenderSizes(legacy: CGSize, display: CGSize) {
        self.legacyRenderSize = legacy
        self.displayRenderSize = display
        self.updateRenderSpecs()
    }

    private func updateRenderSpecs() {
        guard let legacyRenderSize = self.legacyRenderSize else {
            return
        }
        let legacySpec = RenderLayerSpec(size: RenderSize(width: Int(legacyRenderSize.width), height: Int(legacyRenderSize.height)), edgeInset: 2)
        self.blurredRenderSpec = legacySpec
        let drawsAtScreenResolution = self.filterSettings.drawsAtScreenResolution(
            isMainVideo: self.isMainVideo,
            isScreenShare: self.isScreenShare,
            isSuperResolutionAvailable: PrivateCallVideoLayer.isSuperResolutionAvailable
        )
        guard drawsAtScreenResolution, let displayRenderSize = self.displayRenderSize else {
            self.adaptiveRenderSize = nil
            self.renderSpec = legacySpec
            return
        }
        let size = CallVideoSharpening.adaptiveRenderSize(displayPixelSize: displayRenderSize, current: self.adaptiveRenderSize)
        self.adaptiveRenderSize = size
        self.renderSpec = RenderLayerSpec(
            size: RenderSize(width: Int(size.width), height: Int(size.height)),
            edgeInset: 2,
            prefersDedicatedSurface: CallVideoSharpening.prefersDedicatedSurface(renderSize: size)
        )
    }

    /// Whether this device and OS have the upscaler at all (never on the simulator).
    private static var isSuperResolutionAvailable: Bool {
        #if targetEnvironment(simulator)
        return false
        #else
        return PrivateCallVideoLayer.isSuperResolutionSupported
        #endif
    }
    
    /// What the YUV to RGBA pass reads: the frame's own planes, or (on a device with the upscaler) planes made from them
    /// earlier in the same command buffer.
    struct CallVideoFrameInput {
        let layout: VideoSourceOutput.TextureLayout
        /// The planes are video range (16-235), which the upscaler's output is; frames from the call are full range.
        let isVideoRange: Bool
        let size: CGSize
        let encodeBeforeConversion: ((MTLCommandBuffer) -> Void)?
    }
    
    private func frameInput(for video: VideoSourceOutput) -> CallVideoFrameInput {
        #if !targetEnvironment(simulator)
        if #available(iOS 26.0, *) {
            let input = self.superResolutionFrameInput(for: video)
            self.publishSuperResolutionStatus(self.superResolutionDebugText ?? "SR unavailable")
            if let input {
                return input
            }
        } else {
            self.superResolutionDebugText = nil
            self.publishSuperResolutionStatus("SR unavailable (iOS 26)")
        }
        #else
        self.superResolutionDebugText = nil
        self.publishSuperResolutionStatus("SR unavailable (simulator)")
        #endif
        return CallVideoFrameInput(layout: video.textureLayout, isVideoRange: false, size: video.resolution, encodeBeforeConversion: nil)
    }

    /// The main video's upscaler state, for the call screens' debug button (`CallVideoSuperResolutionDebug`).
    private func publishSuperResolutionStatus(_ status: String) {
        if self.isMainVideo {
            CallVideoSuperResolutionDebug.shared.status = status
        }
    }

    private func stopSuperResolution(reason: String) {
        #if !targetEnvironment(simulator)
        if #available(iOS 26.0, *), let controller = self.superResolutionController as? CallVideoSuperResolutionController {
            controller.stop(reason: reason)
            CallVideoSuperResolutionClaims.shared.release(self)
        }
        #endif
    }

    #if !targetEnvironment(simulator)
    private static let isSuperResolutionSupported: Bool = {
        if #available(iOS 26.0, *) {
            return CallVideoSuperResolutionSession.isSupported
        } else {
            return false
        }
    }()

    /// The upscaled planes for this frame, or nil when it is drawn without the upscaler (the rule says no, a session
    /// is starting, a pool is dry).
    @available(iOS 26.0, *)
    private func superResolutionFrameInput(for video: VideoSourceOutput) -> CallVideoFrameInput? {
        if !self.filterSettings.mayUseSuperResolution {
            // Fixed or the upscaler's key off: nothing below asks VideoToolbox anything, so the server's keys keep it out
            // of every frame. A session from a moment ago (the mode just changed) ends.
            let isFixed = self.filterSettings.sharpening == .fixed
            let reason: CallVideoSuperResolutionRule.Reason = isFixed ? .fixedKernel : .disabled
            self.stopSuperResolution(reason: reason.rawValue)
            CallVideoSuperResolutionClaims.shared.release(self)
            self.superResolutionYielded = false
            self.superResolutionDebugText = isFixed ? nil : "SR off (\(reason.rawValue))"
            return nil
        }

        let width = Int(video.resolution.width)
        let height = Int(video.resolution.height)
        let renderSize = self.adaptiveRenderSize ?? self.displayRenderSize ?? video.resolution
        let processInfo = ProcessInfo.processInfo
        let decision = CallVideoSuperResolutionRule.decide(CallVideoSuperResolutionRule.Input(
            sharpening: self.filterSettings.sharpening,
            isAvailable: PrivateCallVideoLayer.isSuperResolutionSupported,
            isEnabled: self.filterSettings.superResolution,
            isScreenShare: self.isScreenShare,
            isMainVideo: self.isMainVideo,
            isPictureInPicture: self.isPictureInPictureActive,
            isAppActive: CallVideoAppActivity.shared.isActive,
            isLowPowerMode: processInfo.isLowPowerModeEnabled,
            isThermalSerious: processInfo.thermalState == .serious || processInfo.thermalState == .critical,
            isEnergySaving: self.filterSettings.isEnergySaving,
            enlargement: CallVideoSharpening.enlargement(inputSize: video.resolution, renderSize: renderSize),
            supportedFactors: []
        ), supportedFactors: {
            // A VideoToolbox query, made only once every other reason allows the upscaler, and once per frame size.
            if let cached = self.superResolutionFactors, cached.width == width, cached.height == height {
                return cached.factors
            }
            let factors = CallVideoSuperResolutionSession.supportedFactors(width: width, height: height)
            self.superResolutionFactors = (width, height, factors)
            return factors
        })

        // One upscaler per process: the video that last started wanting it gets it, and one that lost it waits until
        // it stops wanting it (two videos claiming in turn would restart both sessions on every frame).
        if case .upscale = decision {
            if self.superResolutionYielded {
                self.superResolutionDebugText = "SR off (another video has it)"
                return nil
            }
            CallVideoSuperResolutionClaims.shared.claim(self, revoked: { [weak self] in
                guard let self else {
                    return
                }
                self.superResolutionYielded = true
                self.stopSuperResolution(reason: "claimed by another video")
            })
        } else {
            self.superResolutionYielded = false
            CallVideoSuperResolutionClaims.shared.release(self)
        }

        if case .off(.unavailable) = decision {
            // Not this device or OS: nothing to say on the overlay, and no session can have started.
            self.superResolutionDebugText = nil
            return nil
        }

        let controller: CallVideoSuperResolutionController
        if let current = self.superResolutionController as? CallVideoSuperResolutionController {
            controller = current
        } else {
            guard case .upscale = decision else {
                if case let .off(reason) = decision {
                    self.superResolutionDebugText = "SR off (\(reason.rawValue))"
                }
                return nil
            }
            guard let library = metalLibrary(device: MetalEngine.shared.device), let function = library.makeFunction(name: "callVideoNV12ToVideoRange"), let conversion = MetalEngine.shared.pipelineCache.makeComputePipelineState(function: function) else {
                self.superResolutionDebugText = "SR off (no pipeline)"
                return nil
            }
            controller = CallVideoSuperResolutionController(device: MetalEngine.shared.device, conversion: conversion, log: { line in
                PrivateCallVideoLayer.log?(line)
            })
            self.superResolutionController = controller
            self.superResolutionResignObserver = NotificationCenter.default.addObserver(forName: UIApplication.willResignActiveNotification, object: nil, queue: .main, using: { [weak self] _ in
                // No frame comes in the background to tell the controller; the session's memory goes now.
                self?.stopSuperResolution(reason: "inactive")
            })
        }

        guard let pixelBuffer = video.dataBuffer.pixelBuffer else {
            controller.stop(reason: "no pixel buffer")
            self.superResolutionDebugText = controller.debugText
            return nil
        }
        let prepared = controller.prepare(frame: pixelBuffer, decision: decision, isBypassed: CallVideoSuperResolutionDebug.shared.isBypassed)
        self.superResolutionDebugText = controller.debugText
        guard let prepared, let outputY = prepared.outputY, let outputUV = prepared.outputUV else {
            return nil
        }
        return CallVideoFrameInput(
            layout: .biPlanar(VideoSourceOutput.BiPlanarTextureLayout(y: outputY, uv: outputUV)),
            isVideoRange: true,
            size: CGSize(width: outputY.width, height: outputY.height),
            encodeBeforeConversion: { commandBuffer in
                prepared.encode(into: commandBuffer)
            }
        )
    }
    #endif
    
    private static func encodeConversion(commandBuffer: MTLCommandBuffer, blurState: BlurState, input: CallVideoFrameInput, output: MTLTexture) {
        input.encodeBeforeConversion?(commandBuffer)
        
        guard let computeEncoder = commandBuffer.makeComputeCommandEncoder() else {
            return
        }
        
        let threadgroupSize = MTLSize(width: 16, height: 16, depth: 1)
        let threadgroupCount = MTLSize(width: (output.width + threadgroupSize.width - 1) / threadgroupSize.width, height: (output.height + threadgroupSize.height - 1) / threadgroupSize.height, depth: 1)
        
        switch input.layout {
        case let .biPlanar(biPlanar):
            computeEncoder.setComputePipelineState(input.isVideoRange ? blurState.computePipelineStateYUVBiPlanarVideoRangeToRGBA : blurState.computePipelineStateYUVBiPlanarToRGBA)
            computeEncoder.setTexture(biPlanar.y, index: 0)
            computeEncoder.setTexture(biPlanar.uv, index: 1)
            computeEncoder.setTexture(output, index: 2)
        case let .triPlanar(triPlanar):
            computeEncoder.setComputePipelineState(blurState.computePipelineStateYUVTriPlanarToRGBA)
            computeEncoder.setTexture(triPlanar.y, index: 0)
            computeEncoder.setTexture(triPlanar.u, index: 1)
            computeEncoder.setTexture(triPlanar.u, index: 2)
            computeEncoder.setTexture(output, index: 3)
        }
        computeEncoder.dispatchThreadgroups(threadgroupCount, threadsPerThreadgroup: threadgroupSize)
        
        computeEncoder.endEncoding()
    }
    
    public func update(context: MetalEngineSubjectContext) {
        if self.isHidden {
            return
        }
        guard let renderSpec = self.renderSpec, let blurredRenderSpec = self.blurredRenderSpec else {
            return
        }
        guard let videoTextures = self.video else {
            return
        }
        
        let input = self.frameInput(for: videoTextures)
        
        switch self.filterSettings.sharpening {
        case .off:
            // At screen resolution, replaced with the parameters below.
            self.sharpeningDebugText = "off"
        case .fixed:
            self.sharpeningDebugText = "fixed"
        case .adaptive:
            // Set with the parameters, below.
            break
        }
        
        let rgbaTextureSpec = TextureSpec(width: Int(input.size.width), height: Int(input.size.height), pixelFormat: .rgba8UnsignedNormalized)
        if self.rgbaTexture == nil || self.rgbaTexture?.spec != rgbaTextureSpec {
            self.rgbaTexture = MetalEngine.shared.pooledTexture(spec: rgbaTextureSpec)
        }
        if self.sharpenedTexture == nil || self.sharpenedTexture?.spec != rgbaTextureSpec {
            self.sharpenedTexture = MetalEngine.shared.pooledTexture(spec: rgbaTextureSpec)
        }
        if self.downscaledTexture == nil {
            self.downscaledTexture = MetalEngine.shared.pooledTexture(spec: TextureSpec(width: 128, height: 128, pixelFormat: .rgba8UnsignedNormalized))
        }
        if self.blurredHorizontalTexture == nil {
            self.blurredHorizontalTexture = MetalEngine.shared.pooledTexture(spec: TextureSpec(width: 128, height: 128, pixelFormat: .rgba8UnsignedNormalized))
        }
        if self.blurredVerticalTexture == nil {
            self.blurredVerticalTexture = MetalEngine.shared.pooledTexture(spec: TextureSpec(width: 128, height: 128, pixelFormat: .rgba8UnsignedNormalized))
        }
        
        guard let rgbaTexture = self.rgbaTexture?.get(context: context) else {
            return
        }

        var outputTexture = rgbaTexture

        var sharpenedTexture: TexturePlaceholder?
        if self.filterSettings.sharpening == .fixed && rgbaTextureSpec.width * rgbaTextureSpec.height >= 800 * 480 {
            sharpenedTexture = self.sharpenedTexture?.get(context: context)
            if let sharpenedTexture {
                outputTexture = sharpenedTexture
            }
        }
        
        if let sharpenedTexture {
            let _ = context.compute(state: BlurState.self, inputs: rgbaTexture.placeholer, sharpenedTexture.placeholer, commands: { commandBuffer, blurState, rgbaTexture, sharpenedTexture in
                guard let rgbaTexture, let sharpenedTexture else {
                    return
                }
                PrivateCallVideoLayer.encodeConversion(commandBuffer: commandBuffer, blurState: blurState, input: input, output: rgbaTexture)
                blurState.sharpenKernel.encode(commandBuffer: commandBuffer, sourceTexture: rgbaTexture, destinationTexture: sharpenedTexture)
            })
        } else {
            let _ = context.compute(state: BlurState.self, inputs: rgbaTexture.placeholer, commands: { commandBuffer, blurState, rgbaTexture in
                guard let rgbaTexture else {
                    return
                }
                PrivateCallVideoLayer.encodeConversion(commandBuffer: commandBuffer, blurState: blurState, input: input, output: rgbaTexture)
            })
        }
        
        if !self.blurredLayer.isHidden {
            guard let downscaledTexture = self.downscaledTexture?.get(context: context), let blurredHorizontalTexture = self.blurredHorizontalTexture?.get(context: context), let blurredVerticalTexture = self.blurredVerticalTexture?.get(context: context) else {
                return
            }
            
            let blurredTexture = context.compute(state: BlurState.self, inputs: rgbaTexture.placeholer, downscaledTexture.placeholer, blurredHorizontalTexture.placeholer, blurredVerticalTexture.placeholer, commands: { commandBuffer, blurState, rgbaTexture, downscaledTexture, blurredHorizontalTexture, blurredVerticalTexture -> MTLTexture? in
                guard let rgbaTexture, let downscaledTexture, let blurredHorizontalTexture, let blurredVerticalTexture else {
                    return nil
                }
                
                blurState.downscaleKernel.encode(commandBuffer: commandBuffer, sourceTexture: rgbaTexture, destinationTexture: downscaledTexture)
                
                do {
                    guard let computeEncoder = commandBuffer.makeComputeCommandEncoder() else {
                        return nil
                    }
                    
                    let threadgroupSize = MTLSize(width: 16, height: 16, depth: 1)
                    let threadgroupCount = MTLSize(width: (downscaledTexture.width + threadgroupSize.width - 1) / threadgroupSize.width, height: (downscaledTexture.height + threadgroupSize.height - 1) / threadgroupSize.height, depth: 1)
                    
                    computeEncoder.setComputePipelineState(blurState.computePipelineStateHorizontal)
                    computeEncoder.setTexture(downscaledTexture, index: 0)
                    computeEncoder.setTexture(blurredHorizontalTexture, index: 1)
                    computeEncoder.dispatchThreadgroups(threadgroupCount, threadsPerThreadgroup: threadgroupSize)
                    
                    computeEncoder.setComputePipelineState(blurState.computePipelineStateVertical)
                    computeEncoder.setTexture(blurredHorizontalTexture, index: 0)
                    computeEncoder.setTexture(blurredVerticalTexture, index: 1)
                    computeEncoder.dispatchThreadgroups(threadgroupCount, threadsPerThreadgroup: threadgroupSize)
                    
                    computeEncoder.endEncoding()
                }
                
                return blurredVerticalTexture
            })
            
            context.renderToLayer(spec: blurredRenderSpec, state: RenderState.self, layer: self.blurredLayer, inputs: blurredTexture, commands: { encoder, placement, blurredTexture in
                guard let blurredTexture else {
                    return
                }
                let effectiveRect = placement.effectiveRect
                
                var rect = SIMD4<Float>(Float(effectiveRect.minX), Float(effectiveRect.minY), Float(effectiveRect.width), Float(effectiveRect.height))
                encoder.setVertexBytes(&rect, length: 4 * 4, index: 0)
                
                var mirror = SIMD2<UInt32>(
                    videoTextures.mirrorDirection.contains(.horizontal) ? 1 : 0,
                    videoTextures.mirrorDirection.contains(.vertical) ? 1 : 0
                )
                encoder.setVertexBytes(&mirror, length: 2 * 4, index: 1)
                
                encoder.setFragmentTexture(blurredTexture, index: 0)
                
                var brightness: Float = 0.7
                var saturation: Float = 1.3
                var overlay: SIMD4<Float> = SIMD4<Float>(1.0, 1.0, 1.0, 0.2)
                encoder.setFragmentBytes(&brightness, length: 4, index: 0)
                encoder.setFragmentBytes(&saturation, length: 4, index: 1)
                encoder.setFragmentBytes(&overlay, length: 4 * 4, index: 2)
                
                encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 6)
            })
        }
    
        // Adaptive, or Off for a main video the upscaler may enlarge (unsharpened: the shader's bilinear resample).
        if self.adaptiveRenderSize != nil {
            let sharpens = self.filterSettings.sharpening == .adaptive
            let parameters = CallVideoSharpening.parameters(
                transmittedSize: videoTextures.resolution,
                inputSize: input.size,
                renderSize: CGSize(width: renderSpec.size.width, height: renderSpec.size.height),
                isScreenShare: self.isScreenShare,
                strengthMultiplier: self.filterSettings.strengthMultiplier,
                sharpens: sharpens
            )
            if sharpens {
                self.sharpeningDebugText = String(format: "adaptive e %.1f s %.2f k %.2f", parameters.enlargement, parameters.strength, parameters.knob)
            } else {
                // The render target's size tells this path from the legacy one, which draws at the video's size.
                self.sharpeningDebugText = String(format: "off e %.1f", parameters.enlargement) + " at \(renderSpec.size.width)×\(renderSpec.size.height)"
            }
            let uniforms = CallVideoFilterUniforms(parameters, inputSize: input.size)
            
            context.renderToLayer(spec: renderSpec, state: AdaptiveRenderState.self, layer: self, inputs: outputTexture.placeholer, commands: { encoder, placement, outputTexture in
                guard let outputTexture else {
                    return
                }
                
                let effectiveRect = placement.effectiveRect
                
                var rect = SIMD4<Float>(Float(effectiveRect.minX), Float(effectiveRect.minY), Float(effectiveRect.width), Float(effectiveRect.height))
                encoder.setVertexBytes(&rect, length: 4 * 4, index: 0)
                
                var mirror = SIMD2<UInt32>(
                    videoTextures.mirrorDirection.contains(.horizontal) ? 1 : 0,
                    videoTextures.mirrorDirection.contains(.vertical) ? 1 : 0
                )
                encoder.setVertexBytes(&mirror, length: 2 * 4, index: 1)
                
                encoder.setFragmentTexture(outputTexture, index: 0)
                
                var fragmentUniforms = uniforms
                encoder.setFragmentBytes(&fragmentUniforms, length: MemoryLayout<CallVideoFilterUniforms>.stride, index: 0)
                
                encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 6)
            })
            return
        }
        
        context.renderToLayer(spec: renderSpec, state: RenderState.self, layer: self, inputs: outputTexture.placeholer, commands: { encoder, placement, outputTexture in
            guard let outputTexture else {
                return
            }
            
            let effectiveRect = placement.effectiveRect
            
            var rect = SIMD4<Float>(Float(effectiveRect.minX), Float(effectiveRect.minY), Float(effectiveRect.width), Float(effectiveRect.height))
            encoder.setVertexBytes(&rect, length: 4 * 4, index: 0)
            
            var mirror = SIMD2<UInt32>(
                videoTextures.mirrorDirection.contains(.horizontal) ? 1 : 0,
                videoTextures.mirrorDirection.contains(.vertical) ? 1 : 0
            )
            encoder.setVertexBytes(&mirror, length: 2 * 4, index: 1)
            
            encoder.setFragmentTexture(outputTexture, index: 0)
            
            var brightness: Float = 1.0
            var saturation: Float = 1.0
            var overlay: SIMD4<Float> = SIMD4<Float>()
            encoder.setFragmentBytes(&brightness, length: 4, index: 0)
            encoder.setFragmentBytes(&saturation, length: 4, index: 1)
            encoder.setFragmentBytes(&overlay, length: 4 * 4, index: 2)
            
            encoder.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 6)
        })
    }
}
