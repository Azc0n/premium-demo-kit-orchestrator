"""Apply R13's curved glass reveal to the exact localized photo and table."""
import numpy as np,cv2 as cv
from functools import lru_cache
import r8article as lens
from android_ink import protect

def blocks(f):
    gray=cv.cvtColor(f,cv.COLOR_RGB2GRAY)
    solid=cv.morphologyEx(np.uint8(gray<250),cv.MORPH_CLOSE,np.ones((3,3),'u1'))
    return [(int(x),int(y),int(w),int(h)) for x,y,w,h,n in cv.connectedComponentsWithStats(solid)[2][1:] if h>110 and w>580 and y>205]

@lru_cache(2)
def sample(e,table):
    for n in ((410,420,429,440,450,460,470) if table else (340,341,339,342,338,343)):
        frame=e.still(n)
        for x,y,w,h in blocks(frame):
            if table and 689<w<720 and 260<h<490 and y+h<1031:
                return frame[y-1:y+h+1,x-1:x+w+1].copy()
            if not table and w>770 and 538<h<552 and y+h<1020:
                return frame[y:y+h].copy()
    return None

def draw(e,i,f):
    if 32<=i<=97:
        if not hasattr(e,'composer_track'):e.composer_track=ComposerTrack(e)
        return e.composer_track.draw(i,protect(f, light=False))
    if 119<=i<138:return lens.enter(e,i)
    if 405<=i<709:
        if not hasattr(e,'paper'):e.paper=LocalPaper(e)
        return e.paper.expose(i,f)
    if 719<=i<741:return lens.fix(e,i,f)
    if i<119 or i>=741:return protect(f, light=False)
    if not (302<=i<=330 or 366<=i<=400):return f
    table=i>=366
    item=sample(e,table)
    if item is None:return f
    end=34 if table else 28
    t=i-(366 if table else 302)
    height,width=item.shape[:2]
    y0=1170
    for x,y,w,h in blocks(f):
        if y<390:continue
        if w>645:y0=min(y0,y)
    # A small press ripple is drawn on the native toolbar. Keep it, plus
    # labels and controls. Only the area where the new object is born moves.
    out=f.copy()
    out[max(383,y0-2):]=255
    if table:
        z=lens.curve((t-10.)/24.)
        target=(1.-z)*np.interp(t,[0,9,16,25],[1110,930,872,830])+(y0-1+height/2.)*z
        if y0<1007:
            top=np.interp(t,[0,3,7,12,18,24,29,34],[40,118,203,253,276,282,282,282])*height/564.
            target=max(target,y0+top-1)
        lens.unfold(out,t,[0,3,7,12,18,24,29,34],
            [40,113,245,396,565,658,693,width],np.array([40,118,203,253,276,282,282,282])*height/282.,
            [428,427,424,417,405,397,391,390],[target]*8,[20,54,94,110,72,34,24,19],item,(14,135,-7),34)
    else:
        z=lens.curve((t-9.)/19.)
        target=(1.-z)*np.interp(t,[0,6,12,19,28],[1112,1007,936,875,790])+(y0+height/2.)*z
        lens.unfold(out,t,[0,3,7,12,18,23,26,28],
            [45,111,213,383,587,714,765,width],[44,110,203,337,473,529,544,height],
            [585,566,498,439,402,393,390,390],[target]*8,[22,56,105,153,114,61,23,0],item,(10,28,-24),28)
    zone=out[1002:]
    zone[:]=lens.blend(zone,lens.defocus(zone,10.),lens.smooth((np.arange(168)-5)/97.)[:,None])
    _,bot=lens.chrome()
    out[1028:]=lens.blend(out[1028:],f[1028:],bot)
    return lens.blend(out,f,lens.curve((t-end+4.)/4.))

class LocalPaper:
    """Read the real native page once, keeping the original motion clock.

    Every photograph and paragraph is registered from this AVD run. The
    different row heights in each locale are measured in device pixels.
    """
    start=405
    stop=685
    def __init__(self,e):
        self.top,self.bottom=lens.chrome()
        self.first=e.still(299).copy()
        self.end=e.still(self.stop).copy()
        self.source=e.src.frames(e.geo.crop,self.start,self.stop-self.start+1)
        self.paper=None
        prev=None
        sections=[]
        y=0;fits=[]
        for j,f in enumerate(self.source):
            if j%5:continue
            g=cv.cvtColor(f,cv.COLOR_RGB2GRAY)
            if prev is None:
                canvas=f.copy()
                full=[(0,canvas)]
            else:
                # Compare the same 446-row interior strip, clear of toolbar
                # effects, faded edges, the caret and the scroll indicator.
                fit=cv.matchTemplate(g[241:964,39:733],prev[501:947,39:733],cv.TM_CCOEFF_NORMED)
                _,strength,_,(_,at)=cv.minMaxLoc(fit)
                step=260-at
                fits.append(strength)
                if not -.1<=step<239 or strength<.80:
                    print('DOCUMENT UNREGISTERED',self.start+j,step,round(strength,3),flush=True)
                    return
                y+=step
                if y-full[-1][0]>=236 or j==self.stop-self.start:
                    full.append((y,f.copy()))
            prev=g
        if len(full)<4 or y<575:return
        height=1170+y
        paper=np.empty((height,780,3),'u1')
        left=0
        # Cut each overlap at its least busy row. Never average text ink.
        # Width-wise colour distance also handles full-bleed photos.
        for i,(offset,frame) in enumerate(full):
            right=height
            if i+1<len(full):
                x,nxt=full[i+1]
                a=max(x+306,offset+452,left)
                b=min(offset+907,x+728)
                if a>=b:return
                s=frame[a-offset:b-offset]
                t=nxt[a-x:b-x]
                ink=255.-np.minimum(s,t).mean((1,2))
                mismatch=cv.absdiff(s,t).mean((1,2))
                cost=mismatch+ink*.028
                smooth=cv.blur(np.float32(cost).reshape(-1,1),(1,9)).ravel()
                right=a+int(np.argmin(smooth))
            paper[left:right]=frame[left-offset:right-offset]
            left=right
        self.paper=paper
        self.distance=y
        print('DOCUMENT',len(full),y,round(min(fits),3),flush=True)

    def expose(self,i,f):
        if self.paper is None:return f
        p=min(1.,max(0.,(i-self.start)/15.))
        # End the table insertion at rest then join the 13th revision's
        # monotone scroll. All languages reach their native final row at 709.
        elapsed=(i-self.start)*p*(2.-p)
        begin=lens.position(self.start)
        mark=self.start+elapsed
        where=self.distance*(lens.position(mark)-begin)/(lens.position(709)-begin)
        where=min(self.distance,max(0.,where))
        left=round(where)
        frame=self.paper[left:left+1170].copy()
        frac=where-left
        if abs(frac)>.001:
            frame=cv.warpAffine(frame,np.float32([[1.,0.,0.],[0.,1.,-frac]]),(780,1170),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        # The chrome is anchored to the real capture while the paper moves
        # beneath it. Preserve the original controls in the native coordinates.
        for band,weight in ((frame[:240],lens.smooth((226.-np.arange(240))/105.)),(frame[1002:],lens.smooth((np.arange(168)-5)/97.))):
            band[:]=lens.blend(band,lens.defocus(band,10.),np.float32(weight[:,None]))
        lens.panel(frame[:240],self.first[:240],self.top)
        lens.panel(frame[1028:],self.end[1028:],self.bottom)
        if i<413 or i>701:
            v=lens.curve(min(i-self.start,709-i)/8.)
            # Only transition the stationary glass. Body glyphs remain a
            # single source throughout, including the first and last steps.
            for zone in (slice(None,224),slice(1024,None)):
                frame[zone]=lens.blend(f[zone],frame[zone],v)
        return frame

class ComposerTrack:
    """A translated paragraph can require more lines than the reference.
    Register the moving lower edge on this take before applying its spring.
    """
    def __init__(self,e):
        raw=[]
        for frame in e.src.frames(e.geo.crop,32,66):
            # Native lower bubble has opaque white material. The translucent
            # editor at the bottom of the chat is several shades darker.
            # Incoming bubbles remain on the left on this Android build,
            # even in RTL. Sample the broad opaque area above their tail.
            xs=np.s_[98:143]
            ends=np.flatnonzero((frame[277:1090,xs].max(2)>251).sum(1)>33)
            raw.append(277+int(ends[-1]) if len(ends) else 0)
        raw=np.array(raw,dtype='f')
        # A clipped or unavailable witness must never move a different view.
        if min(raw)<401 or max(raw)-min(raw)<122 or max(np.abs(np.diff(raw)))>50.:
            print('COMPOSER NO WITNESS',raw[::5].tolist(),flush=True)
            self.delta=None
            return
        smoothed=np.convolve(np.pad(raw,(6,6),mode='edge'),cv.getGaussianKernel(13,1.69)[:,0],mode='valid')
        self.delta=smoothed-raw
        top,x=np.mgrid[:1170,:780]
        self.y=top.astype('f')
        self.x=x.astype('f')
        side=np.clip(np.minimum((x-85.)/18.,(690.-x)/20.),0,1)
        self.strength=(np.clip((top-205.)/24.,0,1)*np.clip((1150.-top)/45.,0,1)*(1.-np.clip((top-1023.)/32.,0,1)*(1-side))).astype('f')
        print('COMPOSER',raw[0],raw[-1],np.max(np.abs(self.delta)),flush=True)
    def draw(self,i,f):
        if self.delta is None:return f
        dy=float(self.delta[i-32])
        if abs(dy)<.015:return f
        return cv.remap(f,self.x,self.y-dy*self.strength,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
