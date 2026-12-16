"""Measure each localized moving list before the Review 13 travel pass.

Nearby native exposures determine the absolute content coordinates. Only
the current exposure is positioned on that axis. Stickers, text editing,
status bars, taps and clocks keep their own real capture time.
"""
import cv2 as cv
import numpy as np

def ramp(v):
    u=np.clip(v,0.,1.)
    return u*u*(3.-2.*u)

def estimate(a,b,cols):
    # Work in source pixel rows. The low-pass along x makes the location
    # immune to a change of color encoding between master and RGB sources.
    x0,x1=cols
    score=cv.matchTemplate(b[283:1053,x0:x1:4],a[375:961,x0:x1:4],cv.TM_CCOEFF_NORMED).ravel()
    best=int(np.argmax(score))
    if best==0 or best==len(score)-1:return 0.,0.
    l,y,r=score[best-1:best+2]
    delta=.5*(l-r)/(l+r-2.*y) if l+r-2.*y<-.0001 else 0.
    return best+float(delta)-92.,float(y)

class Scroll:
    def __init__(self,e,spans):
        self.shift={}
        self.name=e.key
        self.star=None
        cap=cv.VideoCapture(str(e.srcpath),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
        try:
            for start,end in spans:
                cap.set(cv.CAP_PROP_POS_FRAMES,start)
                prev=None;move=[];quality=[]
                for i in range(start,end+1):
                    ok,f=cap.read()
                    if not ok:raise ValueError(('frame',i))
                    g=cv.cvtColor(f,cv.COLOR_BGR2GRAY)
                    if prev is not None:
                        step,q=estimate(prev,g,(65,668))
                        if q<.86:
                            # Incoming banner or a typing indicator may
                            # cover one side of a translated chat.
                            for cols in ((106,362),(283,590)):
                                alt,k=estimate(prev,g,cols)
                                if k>q:step,q=alt,k
                        move.append(step);quality.append(q)
                    prev=g
                axis=np.cumsum(np.float32([0.]+move))
                smooth=cv.GaussianBlur(np.pad(axis,(7,7),mode='edge')[None,:],(13,1),1.77)[0,7:-7]
                correction=smooth-axis
                # A transition cutting into the row is not a scroll. Keep
                # its original compositor and avoid an unreliable witness.
                quality=np.float32([1.]+quality)
                strength=cv.erode(quality.reshape(1,-1),np.ones((1,5),'u1'))[0]
                correction*=ramp((strength-.65)/.20)
                correction*=ramp(np.minimum(np.arange(len(axis)),np.arange(len(axis))[::-1])/4.)
                limit=15. if self.name=='translations' else 9.
                for slot,value in enumerate(np.clip(correction,-limit,limit)):
                    self.shift[slot+start]=float(value)
        finally:
            cap.release()
        print('TRAVEL',e.code,self.name,round(max(map(abs,self.shift.values())),2),flush=True)

    def __call__(self,i,f):
        delta=self.shift.get(i,0.)
        if abs(delta)<.085:return f
        y,x=np.ogrid[:1170,:780]
        if self.name=='translations':
            # Keep the patterned paper and floating toolbar stationary.
            # Register only the white chat bubbles and their ink. Grow a
            # mask from the white field to include text and photo borders.
            top=316 if 198<=i<=237 else 281
            light=np.uint8(f.min(2)>236)
            field=cv.morphologyEx(light,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(23,23)))
            spread=cv.GaussianBlur(cv.dilate(field,np.ones((9,9),'u1')).astype('f'),(13,13),3.)
            zone=ramp((y-top)/24.)*ramp((1061-y)/23.)*spread
        elif self.name=='gifts' and 501<=i<=541:
            zone=np.broadcast_to(ramp((y-497.)/51.)*ramp((1170-y)/26.),(1170,780))
        elif self.name=='gifts' and i>900:
            zone=np.broadcast_to(ramp((y-247.)/66.)*ramp((1170-y)/26.),(1170,780))
        elif self.name=='gifts':
            upper=ramp((y-53.)/49.)*ramp((265.-np.abs(x-389.5))/90.)
            zone=np.maximum(upper,ramp((y-197.)/42.))*ramp((1170-y)/26.)
        else:
            zone=np.broadcast_to(ramp((y-197.)/37.)*ramp((1170-y)/22.),(1170,780))
        coord=(y-zone*delta).astype('f')
        grid=np.broadcast_to(x,coord.shape).astype('f')
        return cv.remap(f,grid,coord,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)

def register(e,i,f,spans):
    if not any(a<=i<=b for a,b in spans):return f
    if not hasattr(e,'glide14'):e.glide14=Scroll(e,spans)
    return e.glide14(i,f)
