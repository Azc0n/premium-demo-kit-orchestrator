"""Keep both page translations in the measured Review 13 timing.

On some AVD runs the first reported horizontal offset is already >160 px.
Re-register the two actual, unobstructed page recordings at the original
offsets. No interpolation of text, avatars or reaction artwork is needed.
"""
import json
import cv2 as cv
import numpy as np
from overlay import engine

# Leading edge positions measured with the avatar, the action bar and a
# swatch in the original chat. The background parallax is 24.5 percent.
ENTER=(768,744,710,664,594,512,432,364,308,256,218,182,156,128,
       110,90,74,58,48,40,28,24,16,12,8,4,2,0)
LEAVE=(2,12,32,62,110,172,248,322,392,454,504,548,582,618,
       640,668,686,702,718,730,744,752,760,766,772,776,778,780)
STATUS=(np.s_[29:73,43:134],np.s_[29:73,652:737])

def clean(f):
    frame=f.copy()
    for sl in STATUS:
        rect=frame[sl]
        x=np.empty_like(rect)
        # Use a row of the same native wallpaper, behind the system glyphs.
        top,bottom=rect[:4].mean((0,1)),rect[-4:].mean((0,1))
        w=np.linspace(0.,1.,len(rect))[:,None,None]
        x[:]=np.rint(top+(bottom-top)*w)
        mask=(cv.absdiff(rect,x).max(2)>15).astype('u1')
        mask=cv.dilate(mask,np.ones((5,5),'u1'))
        rect[:]=cv.inpaint(rect,mask,3,cv.INPAINT_TELEA)
    return frame

class Slide:
    def __init__(self,t,e,shots):
        # Poses supplies the outgoing name page with the same emoji and
        # avatar as the last stationary frame, before the single tap overlay.
        self.chat=clean(t.frame(0))
        profile=shots[241].copy()
        profile[e.profile.wave]=e.profile.surfaces[0][e.profile.wave]
        for j,(roi,pressed) in e.profile.rings.items():
            profile[roi]=pressed if j==0 else e.profile.clear[roi]
        self.inpage=profile
        self.start=clean(self.inpage)
        self.alpha=[]
        for sl in STATUS:
            old=self.inpage[sl].astype('f')
            base=self.start[sl].astype('f')
            a=np.clip((old-base)/np.maximum(32.,252.-base),0.,1.).mean(2)
            a*=np.clip((a-.03)*16,0.,1.)
            self.alpha.append(a[...,None])
        self.palette=e.profile
        self.palette.graded_motion=True
        self.transition=shots[371].copy()
        # Early AVD takes placed the back tap twelve exposures early.
        # Two unobscured native exposures of the same stationary button
        # carry the inner and outer parts of its original background.
        # Use them before timing a single ring to the new page movement.
        q=np.s_[:362,:266]
        projected=shots[371].copy()
        meta=t.raw/'out/master.json'
        info=json.loads(meta.read_text()) if meta.is_file() else {}
        if info.get('sha256')!=t.ref or any(abs(tap['t']*60-378.)<1 for tap in info.get('taps',())):
            inside,outside=t.frame(367),t.frame(376)
            if e.material:
                inside,outside=e.material.clean(inside),e.material.clean(outside)
            if max(cv.absdiff(f[:320,242:],projected[:320,242:]).mean() for f in (inside,outside))>3.:
                raise ValueError('Unregistered native back button')
            y,x=np.ogrid[:362,:266]
            radius=np.hypot(y-155.,x-56.)
            mix=np.clip((radius-78.)/13.,0.,1.)[...,None]
            alpha=np.clip(np.minimum(radius-56.,147.-radius)/10.,0.,1.)[...,None]
            clean_button=inside[q]*(1.-mix)+outside[q]*mix
            projected[q]=np.rint(projected[q]*(1.-alpha)+clean_button*alpha)
        e.profile.surfaces[14][q]=e.profile.exit_surface(projected,0)[q]
        e.profile.surfaces[13][q]=projected[q]
        pink=shots[371].copy()
        e.profile.apply(pink,375)
        # The source has a tap baked at a different time and radius. Restore
        # the clean native back region before playing exactly one new ring.
        pink[:275,:199]=e.profile.surfaces[14][:275,:199]
        self.end=clean(pink)
        # Localized line wrapping moves the lifted avatar and its tap target.
        ax,ay=e.lift.avatar
        self.finger=engine.Overlay([engine.Tap(0,'tap',205,ax*402/780,ay*402/780),engine.Tap(1,'tap',390,29.,80.)],
                                   engine.RING,780/402,0,780,1170,log=lambda *args:None)
        # A tap has to land at the exact native centre on its down frame.
        s=self.finger.states
        s[389]=[tuple(a*.43+b*.57 for a,b in zip(s[388][0],s[390][0]))]
    def composite(self,bg,fg,x):
        out=np.empty_like(fg)
        dx=round((780-x)*.245)
        gain=.697+.303*x/780.
        if x:
            out[:,:x]=cv.convertScaleAbs(bg[:,dx:dx+x],alpha=gain)
            width=min(x,13)
            shade=1.-np.linspace(0.,1.,width,dtype='f')**1.65*.13
            strip=out[:,x-width:x]
            strip[:]=np.rint(strip*shade[None,:,None])
        out[:,x:]=fg[:,:780-x]
        # Draw the original status glyphs once, fixed to the screen, changing
        # colour as each edge of the action bar passes underneath.
        for sl,m in zip(STATUS,self.alpha):
            rect=out[sl]
            k=np.arange(sl[1].start,sl[1].stop)[None,:,None]
            target=np.where(k<x,rect.astype('f')*.285,254.)
            rect[:]=np.rint(rect+(target-rect)*m)
        return out
    def __call__(self,i):
        if 208<=i<=235:
            f=self.composite(self.name,self.start,ENTER[i-208])
        elif 236<=i<251:
            return self.inpage.copy()
        elif 363<=i<375:
            f=self.transition.copy()
            self.palette.apply(f,i)
        elif 375<=i<=418:
            x=0 if i<391 else LEAVE[i-391]
            f=self.composite(self.chat,self.end,x)
        else:return
        self.finger.apply(i,f)
        return f
