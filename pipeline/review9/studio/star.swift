// Offline studio lighting for the client's own SCN star on a transparent plane.
import AppKit
import Metal
import SceneKit
struct Pose:Decodable {
    let yaw,tilt,roll,glint,blend,phase: Double
    let name:String
}
let a = CommandLine.arguments
let scene = try SCNScene(url:URL(fileURLWithPath:a[1]))
let dest = URL(fileURLWithPath:a[2], isDirectory:true)
let poses = try JSONDecoder().decode([Pose].self, from:Data(contentsOf:URL(fileURLWithPath:a[3])))
let side=Int(a[4])!
let root=scene.rootNode
let star=root.childNode(withName:"star",recursively:false)!
let camera=root.childNode(withName:"camera",recursively:false)!
for node in root.childNodes where node !== camera && node !== star { node.isHidden=true }
scene.background.contents=NSColor.clear
let renderer=SCNRenderer(device:MTLCreateSystemDefaultDevice()!,options:nil)
renderer.scene=scene
renderer.pointOfView=camera
renderer.autoenablesDefaultLighting=false
star.removeAllAnimations()
star.scale=SCNVector3(0.156,0.156,0.156)
let mat=SCNMaterial()
mat.lightingModel = .constant
mat.diffuse.contents=NSColor.white
star.geometry!.materials=[mat]
mat.shaderModifiers = [.fragment:"""
#pragma arguments
float glint;
float blend;
float phase;
#pragma body
float3 N = normalize(_surface.normal);
float3 V = normalize(_surface.view);
float3 R = reflect(-V,N);
float2 p=(_surface.position.xy)*0.5;

float g=clamp(0.51-0.206*p.x+0.21*p.y-0.136*N.x+0.09*N.y,0.0,1.0);
float3 violet=mix(float3(0.14,0.045,0.93),float3(0.42,0.135,0.99),g);
float3 blue=mix(float3(0.004,0.195,0.85),float3(0.075,0.53,1.00),g);
float3 color=mix(violet,blue,blend);
float3 prism=mix(float3(0.018,0.31,1.00),float3(0.205,0.045,0.93),smoothstep(0.0,0.56,g));
prism=mix(prism,float3(0.83,0.092,0.83),smoothstep(0.50,1.0,g));
color=mix(color,prism,phase);
float ne=clamp(dot(N,V),0.0,1.0);
float rim=pow(1.0-ne,2.4);
float key=clamp(0.8+0.4*dot(N,normalize(float3(-0.48,0.8,0.53))),0.36,1.0);
float spec=pow(max(0.0,dot(R,normalize(float3(-0.23,0.5,0.8)))),10.0);
// Keep the tall softbox narrow on front-facing spans so it never
// lights the entire face during the same display refresh.
float studio=R.x-0.5*R.y-0.72+0.44*p.x-0.18*p.y;
float strip=exp(-18.0*studio*studio);
float narrow=exp(-72.0*studio*studio);
float cobalt=smoothstep(0.1,0.85,1.0-abs(ne));
float arc=p.x+0.43*p.y+0.16*p.y*p.y-glint;
float sweep=exp(-20.0*arc*arc);
float thin=exp(-245.0*(arc-0.2)*(arc-0.2));
float sheen=0.045*max(0.0,p.y+0.5);
float outline=pow(1.0-abs(ne-0.58),9.0);
color*=key*(0.53+0.47*ne);
color+=phase*(0.125*spec+0.105*strip+0.17*narrow*cobalt+(0.18*sweep+0.079*thin+sheen)*ne+0.127*outline)*float3(0.83,0.93,1.0);
color+=float3(0.85,0.88,1.0)*(0.57*rim+0.007);
_output.color=float4(color,1.0);
"""]
for spec in poses {
    try autoreleasepool {
        SCNTransaction.begin()
        SCNTransaction.animationDuration=0
        SCNTransaction.disableActions=true
        star.eulerAngles=SCNVector3(spec.tilt,spec.yaw,spec.roll)
        mat.setValue(NSNumber(value:Float(spec.glint)), forKey:"glint")
        mat.setValue(NSNumber(value:Float(spec.blend)), forKey:"blend")
        mat.setValue(NSNumber(value:Float(spec.phase)), forKey:"phase")
        SCNTransaction.commit()
        let image=renderer.snapshot(atTime:0,with:CGSize(width:side,height:side),antialiasingMode:.multisampling4X)
        let bitmap=NSBitmapImageRep(cgImage:image.cgImage(forProposedRect:nil,context:nil,hints:nil)!)
        try bitmap.representation(using:.png,properties:[:])!.write(to:dest.appendingPathComponent(spec.name+".png"))
    }
}
