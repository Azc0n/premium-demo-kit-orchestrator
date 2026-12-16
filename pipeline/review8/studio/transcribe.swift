// The demo button's arrow and A, extruded with a rounded bevel.
import AppKit
import Metal
import SceneKit

let dst = URL(fileURLWithPath:CommandLine.arguments[1], isDirectory:true)
let scene = SCNScene()
scene.background.contents = NSColor.clear
let camera = SCNNode()
camera.camera = SCNCamera()
camera.camera!.fieldOfView = 11.0
camera.camera!.projectionDirection = .vertical
camera.camera!.zNear = 50
camera.camera!.zFar = 900
camera.position = SCNVector3(0,0,516)
scene.rootNode.addChildNode(camera)
let renderer=SCNRenderer(device:MTLCreateSystemDefaultDevice()!,options:nil)
renderer.scene=scene
renderer.pointOfView=camera
renderer.autoenablesDefaultLighting=false
let material = SCNMaterial()
material.lightingModel = .constant
material.diffuse.contents = NSColor.white
material.isDoubleSided = true
material.shaderModifiers=[.fragment:"""
#pragma arguments
float beam;
#pragma body
float3 N=normalize(_surface.normal);
float3 V=normalize(_surface.view);
float2 p=_surface.position.xy/55.0;
float3 R=reflect(-V,N);
float front=abs(dot(N,V));
float g=clamp(0.55-0.34*p.x+0.43*p.y+0.11*N.y,0.0,1.0);
float3 face=mix(float3(0.28,0.046,0.74),float3(0.62,0.29,1.0),g);
float3 wall=mix(float3(0.097,0.021,0.42),float3(0.38,0.11,0.89),g);
float light=0.68+0.32*max(-0.88,dot(normalize(float3(-0.52,0.73,0.64)),N));
float3 base=mix(wall,face,smoothstep(0.25,0.92,front))*light;
float glint=pow(max(0.,dot(normalize(float3(-0.16,0.62,0.84)),R)),15.);
float edge=exp(-25.0*pow(abs(R.x-0.29*R.y-0.64),2.0));
float shine=exp(-24.0*pow(abs(p.x+0.36*p.y-beam),2.0));
float rim=pow(1.-min(1.,front),3.);
float l=0.38*glint+0.32*edge+0.32*rim+0.26*shine*front;
_output.color=float4(base+float3(0.86,0.85,1.)*l,1.);
"""]
func stroke(_ points: [(CGFloat,CGFloat)],width: CGFloat) -> CGPath {
    let p=CGMutablePath()
    p.addLines(between:points.map {CGPoint(x:$0.0,y:$0.1)})
    return p.copy(strokingWithWidth:width,lineCap:.round,lineJoin:.round,miterLimit:2.0)
}
let arrow=stroke([(-53,-2),(-9,-2)],width:10.6).union(stroke([(-28,18),(-8,-2),(-28,-22)],width:10.6))
let a=stroke([(7,-30),(27,29),(31,29),(52,-30)],width:11.5).union(stroke([(14,-10),(45,-10)],width:10.3))
let holder=SCNNode()
scene.rootNode.addChildNode(holder)
for path in [arrow,a] {
    let text=NSBezierPath(cgPath:path)
    text.flatness=0.08
    let shape=SCNShape(path:text,extrusionDepth:13.4)
    shape.chamferMode = .both
    shape.chamferRadius=2.1
    shape.materials=[material]
    let node=SCNNode(geometry:shape)
    holder.addChildNode(node)
}
func ease(_ u:Double) -> Double {
    let t=min(1,max(0,u))
    return t*t*(3-2*t)
}
for i in 0...62 {
    try autoreleasepool {
        let t=Double(i)/62.0
        let lift=ease(t/0.33)*ease((1.0-t)/0.39)
        let turn=ease((t+0.015)/0.82)
        let yy=Double.pi*2*turn
        let pitch=lift*(0.15-0.09*cos(2.0*Double.pi*t))
        let roll=lift*(0.10*sin(2.0*Double.pi*t))
        SCNTransaction.begin()
        SCNTransaction.disableActions=true
        holder.eulerAngles=SCNVector3(pitch,yy,roll)
        material.setValue(NSNumber(value:Float(-1.4+2.8*ease((t-0.25)/0.56))),forKey:"beam")
        SCNTransaction.commit()
        let image=renderer.snapshot(atTime:0,with:CGSize(width:720,height:480),antialiasingMode:.multisampling4X)
        let bitmap=NSBitmapImageRep(cgImage:image.cgImage(forProposedRect:nil,context:nil,hints:nil)!)
        let file=dst.appendingPathComponent(String(format:"%03d.png",i))
        try bitmap.representation(using:.png,properties:[:])!.write(to:file)
    }
}
