"""Android send preview and real IME from the corresponding localized AVD take."""
import sys
import cv2 as cv
import numpy as np
from overlay import ROOT,engine

sys.path.insert(0,str(ROOT/'pipeline/review9/droid'))
from android_ink import protect
import composer15

def ease(x):
    x=max(0.,min(1.,x))
    return x*x*(3.-2*x)

class Preview:
    key='effects'
    def __init__(self,t,offset):
        # The heart capsule is unobscured at 122. The two thumb cells
        # may still be loading then. Their native full poses are exposed
        # after the tap ring has faded, before the first particle arrives.
        self.samples={i:t.frame(i) for i in (0,56,122,169,617,834,937)}
        self.lift=composer15.corrections(t)
        self.menu=self.samples[122].copy()
        region=np.s_[236+offset:320+offset,90:246]
        self.menu[region]=self.samples[169][region]
        for x in (139,216):
            r,g,b=cv.split(self.menu[251+offset:307+offset,x-26:x+26].astype('i2'))
            if np.count_nonzero((r-b>92)&(g-b>50))<490:
                raise ValueError('Native effect thumb was not fully loaded')
        self.tap=engine.Overlay([engine.Tap(1,'tap',150,151.,144.+offset*402/780)],
                         engine.RING,780/402,0,780,1170,log=lambda *args:None)
        # Translated drafts can extend to the lower edge of the emoji tray.
        # Locate the bubble, plus the left edge of the widest menu item.
        r,g,b=cv.split(self.menu)
        active=np.flatnonzero(((r>205)&(g>230)&(b<220)).sum(1)[330:432]>215)
        join=max(330+offset,330+int(active[0])-6 if active.size else 330)
        cols=np.flatnonzero(((r>213)&(b>212))[515:741].sum(0)>135)
        left=max(6,int(cols[0])-16) if cols.size else 94
        self.parts=((3,join,777,476,0.),(68,179,752,join,2.),(left,476,700,801,3.))
        # This is the last shared, fully pressed native state. The AVD can
        # temporarily clear the composer on 57 and lift its text twice on 59.
        # Keep the finger down while the blur ramps up to the menu reveal.
        self.under=self.samples[56]
        # Match review9/droid/r8effects.py, adapting only the regions.
        self.flat=cv.resize(cv.resize(self.under,(18,27),interpolation=cv.INTER_AREA),
                            (780,1170),interpolation=cv.INTER_CUBIC)
        back=self.menu.copy()
        back[167:809]=cv.resize(np.vstack([back[166:167],back[809:810]]),(780,642))
        self.depth=cv.GaussianBlur(back,(0,0),2.8*780/402.)
        # Android shifts by one physical dp after the IME handoff. Register
        # only the moving chat and composer; the header and Gboard stay put.
        a=t.frame(1076)[242:851].mean(2).astype('f')
        b=self.samples[0][242:851].mean(2).astype('f')
        (_,dy),score=cv.phaseCorrelate(a,b)
        self.dy=(-780/402. if -2.35<dy<-1.55 else dy) if score>.58 and abs(dy)<3.5 else 0.
        self.y=round(466*780/402)
        self.lower=self.samples[0][self.y:]
        self.upper=self.samples[617][self.y:]
        self.blank=self.samples[937][self.y:]
        # Every white key carries dark typography. A delayed dismissal is
        # harmless, but a blank reference would be visible through confetti.
        if np.count_nonzero(self.upper[10:199].min(2)<96)<1050:
            for j in (614,612,610,620):
                trial=t.frame(j)[self.y:]
                if np.count_nonzero(trial[10:199].min(2)<96)>1050:
                    self.upper=trial;break
            else:raise ValueError('Missing Android keyboard after send')
        if np.count_nonzero(self.blank[36:].min(2)<112)>40:
            self.blank=np.median([t.frame(j)[self.y:] for j in (911,925,937,943,963)],0).astype('u1')
        if np.count_nonzero(self.blank[36:].min(2)<112)>40:raise ValueError('Missing Android keyboard backing')
    def still(self,i):return self.samples[i]

    def reveal(self,i):
        # Same spring, reveal order, and depth timing as the approved preview.
        t=i-60
        if t<1:
            strength=.21+.255*(i-56)
            return cv.GaussianBlur(self.under,(7,7),strength)
        if t>=22:
            f=self.menu.copy()
            self.tap.apply(i,f)
            return f
        u=ease(t/6.2)
        under=cv.addWeighted(self.under,1-u,self.flat,u,0.)
        if t<7:under=cv.GaussianBlur(under,(0,0),max(.01,t*780/402*.83))
        out=cv.addWeighted(under,1-u,self.depth,u,0.)
        for k,(x,y,r,b,delay) in enumerate(self.parts):
            p=np.clip((t-delay)/15.,0.,1.)
            v=1.+(p-1)**2*(2.28*(p-1)+1.28)
            if k==0:
                z=1.-.065*(1.-v)
                dx,dy=0.,355*(1-v)
            else:
                z=1.-.28*(1.-v)
                dx=(640-x)*(1-z);dy=(417-y)*(1-z)+229*(1-v)
            w=round((r-x)*z);h=round((b-y)*z)
            left=max(0,min(780-w,x+round(dx)))
            top=max(0,min(1170-h,y+round(dy)))
            area=out[top:top+h,left:left+w]
            src=cv.resize(self.menu[y:b,x:r],(w,h),interpolation=cv.INTER_CUBIC)
            yy,xx=np.ogrid[:h,:w]
            border=np.minimum(np.minimum(xx+.5,w-xx-.5),np.minimum(yy+.5,h-yy-.5))
            alpha=ease((t-delay)/6.)*np.clip(border.astype('f')/7.76,0.,1.)
            area[:]=np.rint(area+(src.astype('f')-area)*alpha[...,None])
        mix=ease((t-14)/7.)
        return cv.addWeighted(out,1-mix,self.menu,mix,0.)

    def keyboard(self,i,f):
        area=f[self.y:]
        # During the IME switch the number row briefly replaces QWERTY.
        # Keep the real colored particles moving across the native keycaps.
        if i<633:
            chroma=np.ptp(area.astype('f'),axis=2)
            alpha=cv.GaussianBlur(np.clip((chroma-20.)/19.,0.,1.),(5,5),.76)
        else:
            delta=cv.absdiff(area,self.blank).max(2).astype('f')
            alpha=np.clip((delta-8.)/27.,0.,1.)
            alpha=cv.GaussianBlur(cv.dilate(alpha,np.ones((3,3),'u1')),(0,0),.97)
        u=ease((i-1058)/4.)
        keys=cv.addWeighted(self.upper,1.-u,self.lower,u,0.) if u>0 else self.upper
        if i>=1050:alpha[:12]=0.
        if i>=1069:alpha[:]=0.
        area[:]=np.rint(keys+(area.astype('f')-keys)*alpha[...,None])

    def apply(self,i,f):
        if 57<=i<144:f=self.reveal(i)
        if i in self.lift:f=composer15.adjust(f,self.lift[i])
        if i>=1050 and self.dy:
            dy=self.dy*min(1.,(i-1050.)/17.)
            side=f[239:self.y+6]
            shifted=cv.warpAffine(side,np.float32([[1.,0.,0.],[0.,1.,dy]]),(780,len(side)),
                                  flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
            f[239:self.y]=shifted[:-6]
        if 619<=i:self.keyboard(i,f)
        if i>1072:
            u=ease((i-1072)/7.)
            f=cv.addWeighted(f,1.-u,self.samples[0],u,0.)
        # The native dimmer still attenuates white status ink through f650.
        # Leave the entire fade intact, then ease in the local contrast.
        u=1.-ease((i-56)/3.) if i<300 else ease((i-652)/8.)
        if u>0:
            protect(f, light=True, strength=u)
        return f
