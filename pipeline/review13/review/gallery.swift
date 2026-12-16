import AppKit
import WebKit
let app=NSApplication.shared
app.setActivationPolicy(.prohibited)
let args=CommandLine.arguments
let config=WKWebViewConfiguration()
config.mediaTypesRequiringUserActionForPlayback=[]
let web=WKWebView(frame:NSRect(x:0,y:0,width:CGFloat(Int(args[3])!),height:CGFloat(Int(args[4])!)), configuration:config)
let window=NSWindow(contentRect:web.frame,styleMask:[.borderless],backing:.buffered,defer:false)
window.contentView=web
window.setFrameOrigin(NSPoint(x:-4700,y:0))
window.orderFront(nil)
let url=URL(fileURLWithPath:args[1])
web.loadFileURL(url,allowingReadAccessTo:url.deletingLastPathComponent())
DispatchQueue.main.asyncAfter(deadline:.now()+1.3){
 let opts=WKSnapshotConfiguration()
 opts.snapshotWidth=NSNumber(value:min(1000,Int(args[3])!))
 web.takeSnapshot(with:opts){ img,err in
   guard let data=img?.tiffRepresentation,let rep=NSBitmapImageRep(data:data),let jpg=rep.representation(using:.jpeg,properties:[.compressionFactor:0.93]) else{exit(2)}
   try! jpg.write(to:URL(fileURLWithPath:args[2]))
   web.evaluateJavaScript("""
   (()=>{
    const g=document.getElementById('grid')
    const qty=g.children.length
    const imgs=Array.from(document.images)
    const missing=imgs.filter(i=>!i.complete || !i.naturalWidth || i.height<100).length
    const overflow=document.body.scrollWidth>innerWidth+1
    document.querySelector('[data-mode="Android"]').click()
    const android=document.images.length
    document.getElementById('q').value='saved tags';paint()
    if(g.children.length!==1|| !g.querySelector('a').href.includes('saved_tags/Android/new'))throw Error('search')
    if(overflow||missing||!qty||android!==qty||imgs.length!==2*qty) throw Error('bad layout')
    document.getElementById('q').value=''
    document.getElementById('only').click()
    const changed={}
    for(const [mode,expected] of Object.entries({both:16,Android:13,iOS:12})){
     document.querySelector('[data-mode="'+mode+'"]').click()
     changed[mode]=g.children.length
     if(changed[mode]!==expected)throw Error('filter '+mode)
    }
    return JSON.stringify({qty,missing,overflow,android,changed})
   })()
   """){v,e in if let e=e {print(e);exit(1)};print(v!);exit(0)}
 }
}
DispatchQueue.main.asyncAfter(deadline:.now()+20){exit(3)}
app.run()
