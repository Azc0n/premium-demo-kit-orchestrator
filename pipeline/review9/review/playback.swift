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

// Exercise the shipped UI, including the shared loop. The most reliable
// clock for a background WebView is each player's own timeupdate event.
let run="""
stop()
window.results=[]
window.failures=[]
window.progress=0
window.complete=false
function playNext(){
 const number=window.progress
 if(number>=shows.length){stop();window.complete=true;return}
 mode='both'
 go(number)
 const started=performance.now()
 let done=false,peak=0,count=0,last=0,max=0,restarts=0
 const positions=[0,0], group=[...active]
 function finish(error){
  if(done)return
  done=true
  clearTimeout(timeout)
  const elapsed=(performance.now()-started)/1000
  const detail={id:shows[number].id,position:positions,maxSkew:peak,samples:count,
                elapsed,seconds:frames/fps,restarts}
  if(error)failures.push({...detail,error})
  results.push(detail)
  stop()
  window.progress=number+1
  setTimeout(playNext,20)
 }
 const timeout=setTimeout(()=>finish('playback timeout'),frames*1000/fps+10500)
 group.forEach((v,i)=>{
  v.addEventListener('error',()=>finish('player error'))
  v.addEventListener('timeupdate',()=>{
   if(done)return
   positions[i]=Math.max(positions[i],v.currentTime)
   if(!playing||!group.every(item=>item.readyState>=2&&!item.seeking))return
   const dt=Math.abs(group[1].currentTime-group[0].currentTime)
   if(dt<.5)peak=Math.max(peak,dt)
   count++
   if(v!==leader)return
   const pos=v.currentTime
   if(pos<last-1)restarts++
   last=pos
   max=Math.max(max,pos)
   if(restarts && pos>.12 && pos<1.7){
    if(Math.min(...positions)<frames/fps-.60)finish('short playback')
    else if(count<3)finish('few time samples')
    else finish(null)
   }
  })
 })
}
playNext()
'playing'
"""

var completed=0
func poll(){
 web.evaluateJavaScript("window.progress") {x,e in
  if let err=e {print(err);exit(1)}
  if let n=x as? Int, n>completed {
   let start=completed
   completed=n
   test("JSON.stringify(results.slice(\(start),\(n)))") {
    fflush(stdout)
    later(0.5){poll()}
   }
  }else if completed==32 {
   test("JSON.stringify({played:results.length,failed:failures})"){
    web.evaluateJavaScript("failures.length===0 && results.length===32"){x,e in
     exit(e==nil && x as? Bool==true ? 0:1)
    }
   }
  }else{later(1.0){poll()}}
 }
}
later(1.5){test(run){poll()}}
later(740){print("timeout");exit(1)}
app.run()
