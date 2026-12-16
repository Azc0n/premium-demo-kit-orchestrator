import AppKit
import WebKit
let app = NSApplication.shared
app.setActivationPolicy(.prohibited)
let config=WKWebViewConfiguration()
config.mediaTypesRequiringUserActionForPlayback=[]
let web=WKWebView(frame: NSRect(x:0, y:0, width:CGFloat(Double(CommandLine.arguments.dropFirst(3).first ?? "1240")!), height:CGFloat(Double(CommandLine.arguments.dropFirst(4).first ?? "920")!)),configuration:config)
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

func mediaReport(_ label:String,_ next:@escaping ()->Void) {
 test("""
 (()=>{
 const times=active.map(v=>[v.readyState,v.currentTime,v.videoWidth])
 const bad=active.filter(v=>v.error||v.readyState<2||!v.videoWidth)
 if(bad.length||$('error').textContent)throw Error('media '+JSON.stringify(times))
 return JSON.stringify(['\(label)',which,mode,os,$('frame').value,times])
 })()
 """,next)
}
func snapshot(_ then:@escaping ()->Void) {
 guard CommandLine.arguments.count>2 else {then();return}
 web.takeSnapshot(with:nil){ image,error in
   guard let buffer=image?.tiffRepresentation,let img=NSBitmapImageRep(data:buffer),
    let bytes=img.representation(using:.png,properties:[:]) else {print("Snapshot failed");exit(1)}
   try! bytes.write(to:URL(fileURLWithPath:CommandLine.arguments[2]))
   then()
 }
}
func links() {
 test("""
 (()=>{
 if(document.body.scrollWidth>innerWidth+1)throw Error('overflow')
 seek(129)
 $('share').click()
 const saved=new URL($('url').value).hash
 if(saved!=='#business_hours/Android/fourth@129'||!$('linkbox').open||playing)throw Error('URL '+saved)
 if($('linkbox').scrollWidth>$('linkbox').clientWidth+1)throw Error('dialog overflow')
 $('dismiss').click()
 location.hash='#saved_tags@0'
 return saved
 })()
 """){
  later(0.6){
   test("""
   if(playing||mode!=='both'||shows[which].id!=='saved_tags'||+$('pos').value!==0)throw Error('frame zero')
   location.hash='#business_hours/Android/fourth@129'
   """){
    later(0.7){
     mediaReport("link"){
      test("""
      if(playing||os!=='Android'||mode!=='fourth'||+$('pos').value!==129||Math.abs(active[0].currentTime-129/60)>.02)throw Error('link')
      frameHash()
      """){exit(0)}
     }
    }
   }
  }
 }
}
func advance() {
 test("""
 (()=>{
 let count=0,index=0
 for (let key of ['gifts','saved_tags','business_hours','business_location','animated_emoji','profile_badge']){
 const s=shows.find(x=>x.id===key)
 if(!s)throw Error('missing '+key)
 for(const os of ['Android','iOS'])if(!s.tracks[os])throw Error(key+' '+os)
 count++
 }
 $('revised').click()
 const changed=shows.filter(s=>['iOS','Android'].some(k=>s.tracks[k].new.sha256!==s.tracks[k].eleventh.sha256))
 if(!$('revised').checked||changed.length!==7||$('list').querySelectorAll('button:not([hidden])').length!==changed.length)throw Error('changed filter')
 $('revised').click()
 if($('list').querySelectorAll('button:not([hidden])').length!==32)throw Error('all scenes')
 $('filter').value='saved tags';side()
 if($('list').querySelectorAll('button:not([hidden])').length!==1)throw Error('filter')
 $('list').querySelector('button:not([hidden])').click()
 $('filter').value='';side()
 if(shows[which].id!=='saved_tags')throw Error('navigation')
 $('frame').value=388;$('frame').onchange()
 if(+$('pos').value!==388||playing)throw Error('numeric')
 return $('count').textContent
 })()
 """){
  later(0.5){
   mediaReport("selected"){
    test("$('history').value='manual';$('history').onchange();mode") {
     later(0.8){
      mediaReport("compare"){
       test("""
       if(+$('pos').value!==388||playing||Math.abs(active[0].currentTime-388/60)>.02)throw Error('lost position')
       $('platform').children[2].click(); $('prev').click(); $('next').click(); $('next').click()
       os
       """){
        later(0.8){
         mediaReport("Android"){
          test("""
          if(+$('pos').value!==389||os!=='Android'||Math.abs(active[0].currentTime-389/60)>.02)throw Error('step failed')
          if(data.edition===12){
           if(!shows[which].tracks[os].eleventh)throw Error('missing v11')
           mode='eleventh';keepTime(); if(!$('history').selectedOptions[0].text.endsWith('11'))throw Error('v11 label')
          }
          $('play').click();playing
          """){
           later(1.2){
            mediaReport("resume"){
             test("""
             (()=>{
              if(!playing||+$('pos').value<=389)throw Error('frozen')
              stop()
              $('zero').click()
              $('later').click()
              if(!stops.length||+$('pos').value!==stops[0])throw Error('gesture')
              $('earlier').click()
              if(+$('pos').value!==stops[stops.length-1])throw Error('wrap')
              $('marks').firstChild.click()
              if(+$('pos').value!==stops[0])throw Error('mark')
              $('rate').value='.5'
              $('rate').onchange()
              if(active.some(v=>v.playbackRate!==.5))throw Error('rate')
              which=shows.findIndex(s=>s.id==='business_hours')
              mode='fourth'
              draw(false)
              if(mode!=='fourth'||active.length!==2)throw Error('business hours v4')
              return 'PASS'
             })()
             """){
              later(0.8){ mediaReport("fourth"){links()} }
             }
            }
           }
          }
         }
        }
       }
      }
     }
    }
   }
  }
 }
}
later(2.2){mediaReport("initial"){snapshot{advance()}}}
later(35){print("timeout");exit(1)}
app.run()
