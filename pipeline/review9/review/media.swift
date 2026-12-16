import AppKit
import WebKit
let app = NSApplication.shared
app.setActivationPolicy(.prohibited)
let config=WKWebViewConfiguration()
config.mediaTypesRequiringUserActionForPlayback=[]
let web=WKWebView(frame: NSRect(x:0, y:0, width:1240, height:920),configuration:config)
let window=NSWindow(contentRect:web.frame,styleMask:[.borderless],backing:.buffered,defer:false)
window.contentView=web
window.setFrameOrigin(NSPoint(x:-4200,y:0))
window.orderFront(nil)
let url=URL(fileURLWithPath:CommandLine.arguments[1])
web.loadFileURL(url,allowingReadAccessTo:url.deletingLastPathComponent())
func test(_ js:String,_ next: @escaping ()->Void) {
 web.evaluateJavaScript(js) { x,err in
   if let e=err{print("JS",e);exit(1)}
   print(x ?? "OK")
   next()
 }
}
func later(_ t:Double,_ work:@escaping ()->Void){DispatchQueue.main.asyncAfter(deadline:.now()+t,execute:work)}


let check="""
stop()
window.failures=[]
window.complete=0
window.waiting=[]
for(const sh of shows)for(const os in sh.tracks)for(const [label,t] of Object.entries(sh.tracks[os])){
 if(label==='origin')continue
 window.waiting.push({file:t.file,seconds:t.seconds,main:label==='new'})
}
window.total=waiting.length
function pump(){
 if(!waiting.length)return
 const t=waiting.shift(),v=document.createElement('video')
 let handled=false
 v.preload='auto';v.muted=true;v.playsInline=true
 const timer=setTimeout(()=>done('timeout'),5500)
 function done(problem){
  if(handled)return
  handled=true
  if(problem)failures.push(t.file+' '+problem)
  clearTimeout(timer)
  v.onerror=null;v.onloadeddata=null;v.onseeked=null;v.removeAttribute('src');v.load()
  complete++
  setTimeout(pump,3)
 }
 v.onerror=()=>done('load error')
 v.onloadeddata=()=>{
  // This one reference has a 9.000 s video track and an extra 23 ms of AAC.
  const duration=t.file==='.compare/manual/Android/faster_download.mp4' ? 9.023 : t.seconds
  if(!v.videoWidth||Math.abs(v.duration-duration)>(t.main ? .001 : .019)) return done('metadata '+v.duration)
  if(t.main&&(v.videoWidth!==780||v.videoHeight!==1170))return done('wrong size')
  v.onseeked=()=>done(null)
  v.currentTime=t.seconds*.61
 }
 v.src=t.file;v.load()
}
for(let i=0;i<3;i++)pump()
total
"""
func poll(){
 web.evaluateJavaScript("window.complete===window.total"){x,e in
  if let err=e {print(err);exit(1)}
  if x as? Bool==true{
   test("JSON.stringify({tested:complete,failed:failures})"){
    web.evaluateJavaScript("failures.length===0 && shows.length===32 && total>=128"){x,e in
     exit(e==nil && x as? Bool==true ? 0:1)
    }
   }
  }else{later(1.0){poll()}}
 }
}
later(1.6){test(check){poll()}}
later(135){print("timeout");exit(1)}
app.run()
