import Cocoa
import WebKit
let app = NSApplication.shared
app.setActivationPolicy(.prohibited)
let cfg = WKWebViewConfiguration()
cfg.mediaTypesRequiringUserActionForPlayback = []
let frame = NSRect(x: 0, y: 0, width: 1300, height: 830)
let win = NSWindow(contentRect: frame,styleMask:.borderless,backing:.buffered,defer:false)
let web = WKWebView(frame: frame, configuration:cfg)
win.contentView = web
win.setFrameOrigin(NSPoint(x:-7000,y:-5000))
win.orderBack(nil)
let dir = URL(fileURLWithPath: CommandLine.arguments[1])
let imageout = URL(fileURLWithPath: CommandLine.arguments[2])
let page = URL(string:dir.appendingPathComponent("index.html").absoluteString+"#more_upload")!
web.loadFileURL(page,allowingReadAccessTo:dir)
var clip=0, state=0, attempts=0, errors:[String]=[]
let js=[
"mode='previous';toggle(false);platform=PLAYLIST<32?'iOS':'Android';select(PLAYLIST%32);true",
"(()=>{if(!ready||a.seeking||b.seeking||a.readyState<2||b.readyState<2)return false;document.body.dispatchEvent(new KeyboardEvent('keydown',{code:'KeyG',key:'g',bubbles:true}));if(jumpBox.hidden)return 'keyboard ignored';jumpBox.value=String(Math.round(n*.51)+1);jumpBox.dispatchEvent(new KeyboardEvent('keydown',{code:'Enter',key:'Enter',bubbles:true}));return jumpBox.hidden})()",
"(()=>{if(!ready||a.seeking||b.seeking||a.readyState<2||b.readyState<2)return false;const f=Math.round(n*.51);return ![a,b].some(v=>!v.videoWidth||!v.videoHeight||Math.abs(v.duration*60-n)>.5||Math.abs(v.currentTime*60-f)>.9)&&position===f?true:JSON.stringify([platform,document.title,a.duration,b.duration,n,a.currentTime,b.currentTime])})()"
]
func tick() {
 web.evaluateJavaScript(js[state].replacingOccurrences(of:"PLAYLIST",with:String(clip))) { result,error in
    if result as? Bool == true { state+=1;attempts=0 }
    else if let issue=result as? String {errors.append(issue);state=3}
    else {attempts+=1;if attempts>80{errors.append("timeout \(clip) step \(state)");state=3}}
    if state==3 {
       attempts=0;state=0;clip+=1
       if clip%8==0 {print("checked",clip);fflush(stdout)}
       if clip==64 {print("completed",clip,"errors",errors);exit(errors.isEmpty ? 0:1)}
    }
    DispatchQueue.main.asyncAfter(deadline:.now()+0.065){tick()}
 }
}
DispatchQueue.main.asyncAfter(deadline:.now()+1.0){tick()}
DispatchQueue.main.asyncAfter(deadline:.now()+200){exit(1)}
app.run()
