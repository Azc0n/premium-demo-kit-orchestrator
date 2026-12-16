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
let js=["(()=>{const m=moments[PLAYLIST];if(document.querySelector('#review').open)return false;openSheet();document.querySelectorAll('[data-clip]')[PLAYLIST].click();toggle(false);return true})()", "(()=>{if(!ready||a.seeking||b.seeking||a.readyState<2||b.readyState<2)return false;const m=moments[PLAYLIST];if(m[0]!==platform||m[1]!==clips[idx].key||m[2]!==position||m[3]>=n||a.playbackRate!==1||b.playbackRate!==1)return JSON.stringify(['source',platform,clips[idx].key,position,n,a.playbackRate]);seek(m[3]+1);return true})()", "(()=>{if(a.seeking||b.seeking)return false;playing=true;let ok=atEdge();playing=false;return ok?true:JSON.stringify(['range',position])})()", "(()=>{if(a.seeking||b.seeking)return false;const m=moments[PLAYLIST];if(Math.abs(m[2]-a.currentTime*60)>.8||Math.abs(m[2]-b.currentTime*60)>.8)return JSON.stringify(['seek',m[2],a.currentTime*60,b.currentTime*60]);leaveSegment();return a.playbackRate===1&&b.playbackRate===1&&excerpt===null?true:'restore'})()"]
func tick() {
 web.evaluateJavaScript(js[state].replacingOccurrences(of:"PLAYLIST",with:String(clip))) { result,error in
    if result as? Bool == true { state+=1;attempts=0 }
    else if let issue=result as? String {errors.append(issue);state=4}
    else {attempts+=1;if attempts>80{errors.append("timeout \(clip) step \(state)");state=4}}
    if state==4 {
       attempts=0;state=0;clip+=1
       if clip%5==0 {print("checked",clip);fflush(stdout)}
       if clip==130 {print("completed",clip,"errors",errors);exit(errors.isEmpty ? 0:1)}
    }
    DispatchQueue.main.asyncAfter(deadline:.now()+0.065){tick()}
 }
}
DispatchQueue.main.asyncAfter(deadline:.now()+1.0){tick()}
DispatchQueue.main.asyncAfter(deadline:.now()+200){exit(1)}
app.run()
