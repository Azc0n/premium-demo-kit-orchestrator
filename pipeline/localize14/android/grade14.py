"""Review 13 animation passes using glyphs and geometry from the local AVD."""
import sys,os,subprocess,time,math,functools
from stage import *
import cv2 as cv,numpy as np
import process
film=process.film
sys.path[:0]=[str(PIPE/p) for p in ('localize14','review9/droid13','review7/android_polish','current','review5-android/post')]
from approved import publish,master,result,sha
import hours8,location8
sys.path[:0]=[str(PIPE/p) for p in ('review9/droid','review12/glass','review10/android','review11/android','review13/glass')]

cv.setNumThreads(1)
S=780/402
def bound(x):return min(1.,max(0.,x))
def smooth(t):
    q=bound(t)
    return q*q*(3.-2.*q)
def pt(values):return tuple(round(c*S) for c in values)

class Bake:
    def __init__(self,code,key,capture=None):
        self.key=key
        self.code=code
        self.srcpath=capture if capture is not None else master(code,'android',key)
        self.sourcehash=sha(self.srcpath)
        self.path=WORK/'takes'/code/key
        self.out=self.path/'out'
        self.n=RECIPE[key]['and_frames']
        self.touches=read(self.out/'touches.json')
        self.taps=self.touches['taps']
        part=next(iter(profiles(key)))
        self.take=read(self.out/f'{key}.android.en{part}.take.json')
        self.parts=self.take['lines']
        self.start=next((l for l in self.parts if l.get('tag')=='t0'),{})
        self.rtl=code in ('ar','fa','he')
        self.exposures={}
        self.ios=False
        self.pl='Android'
        self.r=26
        self.render=self.srcpath
    @functools.lru_cache(32)
    def still(self,i):
        if i in getattr(self,'samples',{}):return self.samples[i]
        return self.src.frame(self.geo.crop,i)
    def prefetch(self,ids):
        if not hasattr(self,'samples'):self.samples={}
        marks=sorted(set(ids)-self.samples.keys())
        if not marks:return
        if len(marks)<3:
            for k in marks:self.samples[k]=self.still(k)
            return
        # One exact decode for all landmarks requested by this animation.
        # Especially important for perspective composites in FFV1 containers.
        timeline='+'.join('eq(n,%d)'%k for k in marks)
        filt="select='"+timeline+"',"+self.src._vf(self.geo.crop)
        cmd=['ffmpeg','-v','error','-threads','2','-filter_threads','1','-i',str(self.src.path),'-an','-vf',filt,'-frames:v',str(len(marks)),'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-']
        data=subprocess.check_output(cmd)
        frames=np.frombuffer(data,'u1').reshape(len(marks),1170,780,3)
        for i,f in zip(marks,frames):self.samples[i]=f.copy()
    def __call__(self,src,geo,i,f):
        self.src=src
        self.geo=geo
        self.crop=geo.crop
        return self.effect(i,f.copy())
    def hours(self,i,f):
        # Read the measured profile geometry, including reflow of multiline
        # bios and the left aligned disclosure on right-to-left devices.
        src=self.still(0)
        if i<=31 or i>=177:return src.copy()
        dst=self.still(92)
        if not hasattr(self,'arrow'):
            x,y=pt(self.start['profile']['arrow'])
            self.arrow=x,y
            # Align the actual native thumbnail row across the disclosure.
            px,py=pt(self.start['profile']['thumb'])
            ref=src[py-37:py+37,px-37:px+37]
            probe=dst[py+264:,px-37:px+37]
            _,score,_,(_,yy)=cv.minMaxLoc(cv.matchTemplate(probe,ref,cv.TM_CCOEFF_NORMED))
            delta=yy+301
            self.depth=delta if score>.82 and 300<=delta<=490 else 402
        x,y=self.arrow
        u=(hours8.REVEAL[min(15,i-31)] if i<=153 else hours8.FOLD[i-153])/402.
        travel=round(u*self.depth)
        out=src.copy()
        cut=y+39
        edge=cut+travel
        patch=src[y-17:y+18,x-17:x+18]
        mat=cv.getRotationMatrix2D((17.,17.),180*u,1.)
        out[y-17:y+18,x-17:x+18]=cv.warpAffine(patch,mat,(35,35),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        out[edge:]=src[cut:1170-travel]
        depth=np.arange(travel,dtype='f')
        weight=hours8.ease(travel/319.)*hours8.ease((travel-depth)/(100.-64.*hours8.ease(depth/355.)))
        out[cut:edge]=dst[cut:edge]
        area=out[cut:edge,42:738]
        area[:]=np.uint8(255.5-(255.-area)*weight[:,None,None])
        return out
    def location(self,i,f):
        if not hasattr(self,'move'):
            # The opening pin's origin varies both horizontally (RTL) and
            # vertically (address and bio) while the full-screen map is fixed.
            x,y=pt(self.start['profile']['thumb'])
            src=(PIPE/'review9/droid13/location8.py').read_text()
            src=src.replace('597:683,640:726',f'{y-43}:{y+43},{x-43}:{x+43}')
            src=src.replace('l=640.*(1.-u);r=726.+54.*u',f'l={x-43}.*(1.-u);r={x+43}.+{780-x-43}.*u')
            src=src.replace('top=597.*(1.-u);bottom=683.+487.*u',f'top={y-43}.*(1.-u);bottom={y+43}.+{1170-y-43}.*u')
            src=src.replace('x=683.-293.*u',f'x={x}.+(390.-{x}.)*u').replace('y=635.-251.*u',f'y={y-5}.+(384.-{y-5}.)*u')
            scope={}
            exec(src,scope)
            scope['assets']=lambda e:self.path/'assets'
            self.move=scope['apply']
        return self.move(self,i,f)
    def tags(self,i,f):
        import localized_tags
        if not hasattr(self,'tagger'):self.tagger=localized_tags.Pulse(self)
        return self.tagger(i,f)
    def archive(self,i,f):
        import r8archive
        from reorder14 import LocalLift
        if not self.rtl and 101<i<168:
            f=r8archive.fix(self,i,f)
        if 101<i<167 or 214<i<282:
            if not hasattr(self,'lift'):self.lift=LocalLift(self)
            f=self.lift.draw(i,f)
        return f
    def prepare_quick_replies(self):
        for tap,x in zip(self.taps,(104.,96.)):tap['x']=402-x if self.rtl else x
    def prepare_business_links(self):
        self.taps[0]['x']=260 if self.rtl else 142
    def prepare_last_seen(self):
        for j,x in enumerate((148,131,356,345)):
            self.taps[j]['x']=402-x if self.rtl else x
        self.taps[-1]['t']=12.65
        self.taps.append(dict(t=14.633,x=345.,y=469.,kind='tap'))
    def prepare_more_upload(self):
        self.taps[-1]['x']=280 if self.rtl else 122
    def native(self,i,f):
        if self.key=='ai_compose' and 709<=i<=723:
            import ai_transition
            f=ai_transition.draw(self,i,f)
        if self.key in ('greeting_message','away_message','animated_userpics','ai_compose'):
            import refine
            return getattr(refine,{'greeting_message':'reply','away_message':'reply','animated_userpics':'userpics'}.get(self.key,self.key))(self,i,f)

        if self.key in ('last_seen','more_upload'):
            import refine
            return getattr(refine,'upload' if self.key=='more_upload' else self.key)(self,i,f)

        if self.key=='business_intro':
            import r8intro
            return r8intro.fix(self,i,f)
        if self.key=='quick_replies':
            import quick14
            if 170<=i<220 or 383<=i<=388:
                if not hasattr(self,'reply_clock'):
                    sys.path.insert(0,str(PIPE/'localize14/polish'))
                    try:
                        import replyclock
                    finally:
                        sys.path.pop(0)
                    self.reply_clock=replyclock.FilterClock(self)
                    self.reply_menu=replyclock.refresh_menu
                    self.note+=f' Native slash filter aligned ({self.reply_clock.shift:+d} frames). Registered menu glyphs.'
                if i<220:
                    f=self.reply_clock.draw(i,f)
                    if i==219:
                        for n in self.reply_clock.raw:self.samples.pop(n,None)
                        self.reply_clock=None
                    return f
                return self.reply_menu(self,i,f)
            # Keep the same live status layer while the command panel
            # closes. The historical quick-reply pass frosts this strip.
            from android_ink import protect
            live = f[:110].copy() if i >= 300 else None
            frame = quick14.finish(self,i,f)
            if live is not None:
                frame[:110] = live
                protect(frame, light=False)
            return frame
        if self.key=='business_links':
            import business
            return business.links(self,i,f)
        if self.key=='business_bots':
            import business
            return business.bots(self,i,f)
        raise ValueError(self.key)
    def reviewed(self,i,f):
        import scenes
        return scenes.apply(self,i,f)
    def finish(self,render_only=None):
        key=self.key
        if key=='wallpapers' and render_only is None:
            from wallpaper_motion import publish_master
            return publish_master(self, process, publish)
        self.effect=getattr(self,PROFILES[key][0])
        self.note=PROFILES[key][1]
        if key=='ai_compose':
            import tonecheck
            row=tonecheck.witness(self.path)
            measure=tonecheck.check(self.srcpath)
            if not tonecheck.valid(row) or measure['status']!='ok':
                raise ValueError(('AI tone row check',row,measure))
            self.note='Six native tones. Separate Style and Fix pages with fixed card edges. '+self.note
        if key=='gifts':
            import giftcheck
            layout=giftcheck.witness(self.path)
            if not giftcheck.valid(layout):raise ValueError(('Gift sheet geometry',layout))
            self.note+=' Synchronized reel. 88dp and 44dp sheet anchors.'
        if key=='translations':
            import bannercheck
            stamp=bannercheck.witness(self.path)
            if not bannercheck.valid(stamp):raise ValueError(('Native timestamp',stamp))
            self.note+=' Native ShortNow banner.'
        if len(profiles(key))>1:
            if not (self.out/'composed.mkv').is_file():
                process.inputs_for(self.path,key,self.code)
            self.render=self.out/'composed.mkv'
        elif key not in ('business_hours','business_location','folder_tags','advanced_chat_management'):
            raw=self.out/(key+'.android.en.cut.mov')
            if not raw.exists():process.normalize(self.out/(key+'.android.en.take.json'))
            self.render=raw
        if key in ('business_hours','business_location'):
            for tab,t in zip(self.taps,(.5,2.484) if key=='business_hours' else (.467,2.467)):tab['t']=t
        if PROFILES[key][0]=='reviewed':
            import scenes
            scenes.prepare(self)
        if hasattr(self,'prepare_'+key):getattr(self,'prepare_'+key)()
        path=render_only or self.out/'graded.mp4'
        taps=self.out/'graded.taps.json'
        save(taps,self.touches)
        n=len(read(PIPE/'review13/review/touches.json')['Android/'+key+'.mp4']['taps'])
        if key=='wallpapers':n=8  # two theme taps plus Choose from Gallery
        if n!=len(self.taps):raise ValueError(f'{len(self.taps)} touches instead of {n}')
        args=film.build_parser().parse_args(['finish','--in',str(self.render),'--out',str(path),'--region','top','--taps',str(taps),'--frames',str(self.n),'--preset','veryfast','--crf','12','--seam','force','--allow-seam','--dissolve-to-start',str(RECIPE[self.key].get('dissolve',0))])
        if key=='wallpapers':
            from wallpaper_motion import encode
            encode(film,args,self)
            return
        args.edit_frame=self
        film.cmd_finish(args)
        publish(self.code,'Android',key,path,self.note,expected=self.sourcehash)
        if self.render.name=='composed.mkv':self.render.unlink()
        print('APPROVED',self.code,self.key,self.note,flush=True)

PROFILES=dict(
 message_privacy=('reviewed','Review 13 localized payment alert, registered checkbox and checkout, two star flights and live AVD sticker'),
 message_privacy_legacy=('reviewed','Localized privacy settings plus live second-account chat. Registered native flip and lock press'),
 infinite_reactions=('reviewed','Live dual pickers, original TGS assets and localized message geometry. No camera in source'),
 translations=('reviewed','Native moving history and localized language transition under the header. Language targets resolved by Android locale'),
 saved_tags=('reviewed','Localized workout markdown and native reaction check. Menu close glass. Search strip in delivery.'),
 gifts=('reviewed','Ruby before upgrade. Original Papakha, fixed winning pattern, status and tabs. Localized gallery, native AVD collection switches'),
 emoji_status=('reviewed','Clean timer surface. Native timer popup, emoji assets preloaded, R13 call status ink'),
 rich_formatting=('reviewed','Native localized article. R13 curved reveal measured from photo and table blocks'),
 todo=("reviewed","Localized native checklist title, typed items, thumbnail and service blur"),
 wallpapers=('reviewed','Two native wallpaper previews. Localized sheet and gallery, two native previews, action-aligned clock, no dimming indicators.'),
 ai_compose=("native","Review 9 sheet and glint, original localized button and text reflow"),
 away_message=("native","Review 9 status continuity, localized two-message exit and night emoji"),
 greeting_message=("native","Review 9 status continuity, localized two-message exit and cake emoji"),
 animated_userpics=("native","Review 9 native portrait video handoff, blue list and pink chat"),
 last_seen=("native","Review 13 settings scroll on device, native read row and localized shimmer"),
 more_upload=("native","Review 9 scaled wheel, Review 11 blue outgoing, original full bottom navigation"),
 advanced_chat_management=('archive','Review 12 glass reorder, measured original tabs, localized glyphs'),
 business_intro=('native','Review 9 native restaurant intro card transitions and theme continuity'),
 quick_replies=('native','Review 9 command sheet glass, status glyphs and reply transition'),
 business_bots=('native','Review 9 scrolling, chat header and search result'),
 business_links=('native','Review 9 transition, browser chrome and status layer. Localized date glass with paired wallpaper tint.'),
 business_hours=('hours','Review 9 hours8 v4 spring, disclosure and address from the localized AVD profile'),
 business_location=('location','Review 9 location8 flight registered to the measured localized map pin'),
 folder_tags=('tags','Review 10 neutral tab header and spring on native localized glyphs'),
)
if __name__=='__main__':Bake(*sys.argv[1:]).finish()
