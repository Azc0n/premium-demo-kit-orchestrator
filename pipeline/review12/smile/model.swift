// SceneKit version of the native round composer smile. Light rig shared with Transcribe.
import AppKit
import Metal
import SceneKit

let dst = URL(fileURLWithPath:CommandLine.arguments[1], isDirectory:true)
let scene = SCNScene()
scene.background.contents = NSColor.clear
let camera = SCNNode()
camera.camera = SCNCamera()
camera.camera!.fieldOfView = 13.5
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
float3 face=mix(float3(0.205,0.042,0.68),float3(0.62,0.31,1.0),g);
float3 wall=mix(float3(0.097,0.021,0.42),float3(0.38,0.11,0.89),g);
float light=0.68+0.32*max(-0.88,dot(normalize(float3(-0.52,0.73,0.64)),N));
float3 base=mix(wall,face,smoothstep(0.25,0.92,front))*light;
float glint=pow(max(0.,dot(normalize(float3(-0.16,0.62,0.84)),R)),15.);
float edge=exp(-25.0*pow(abs(R.x-0.29*R.y-0.64),2.0));
float shine=exp(-24.0*pow(abs(p.x+0.36*p.y-beam),2.0));
float rim=pow(1.-min(1.,front),3.);
float l=0.38*glint+0.24*edge+0.32*rim+0.36*shine*front;
_output.color=float4(base+float3(0.86,0.85,1.)*l,1.);
"""]
let ring=CGMutablePath()
ring.addEllipse(in:CGRect(x:-44,y:-44,width:88,height:88))
let arc=CGMutablePath()
arc.move(to:CGPoint(x:-19,y:-10.3))
arc.addCurve(to:CGPoint(x:19,y:-10.3),
             control1:CGPoint(x:-10,y:-24.8),control2:CGPoint(x:10,y:-24.8))
func eye(_ x:CGFloat)->CGPath {
    CGPath(roundedRect:CGRect(x:x-5.2,y:2,width:10.4,height:13.1),cornerWidth:5.2,cornerHeight:5.2,transform:nil)
}
func outline(_ path:CGPath, _ w:CGFloat)->CGPath {
    path.copy(strokingWithWidth:w,lineCap:.round,lineJoin:.round,miterLimit:3)
}
let holder=SCNNode()
scene.rootNode.addChildNode(holder)
for path in [outline(ring,9.2),eye(-14),eye(14),outline(arc,8.7)] {
    let text=NSBezierPath(cgPath:path)
    text.flatness=0.048
    text.windingRule = .evenOdd
    let shape=SCNShape(path:text,extrusionDepth:12.2)
    shape.chamferMode = .both
    shape.chamferRadius=2.25
    shape.materials=[material]
    holder.addChildNode(SCNNode(geometry:shape))
}
func ease(_ u:Double) -> Double {
    let t=min(1,max(0,u))
    return t*t*(3-2*t)
}
// Three shutter samples. Ease away from the circular outline, unfold
// toward the camera, then settle the face before returning to the input.
for i in 0...54 {
    for k in -1...1 {
        try autoreleasepool {
            let t=(Double(i)+0.235*Double(k))/54.0
            let lift=ease(t/0.38)*ease((1.0-t)/0.43)
            let turn=ease((t-0.025)/0.842)
            let yaw=Double.pi*2*turn
            let pitch=lift*(0.19-0.09*cos(2*Double.pi*t))
            let roll=lift*(0.19*sin(2.0*Double.pi*t-0.55))
            SCNTransaction.begin()
            SCNTransaction.disableActions=true
            holder.eulerAngles=SCNVector3(pitch,yaw,roll)
            material.setValue(NSNumber(value:Float(-1.6+3.2*ease((t-0.24)/0.61))),forKey:"beam")
            SCNTransaction.commit()
            let image=renderer.snapshot(atTime:0,with:CGSize(width:576,height:576),antialiasingMode:.multisampling4X)
            let bitmap=NSBitmapImageRep(cgImage:image.cgImage(forProposedRect:nil,context:nil,hints:nil)!)
            let file=dst.appendingPathComponent(String(format:"%03d-%d.png",i,k+1))
            try bitmap.representation(using:.png,properties:[:])!.write(to:file)
        }
    }
}
