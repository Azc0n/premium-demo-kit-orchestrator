"""Keep the Android translation notification on the approved page clock.

The history and the animated fish continue on every real display update.
Only the horizontal origin of the newly arriving page is registered. The
outgoing (stationary) text, notification and both headers belong to this
same localized recording.
"""
import cv2 as cv
import numpy as np

# Native navigation edges measured on the 780px English film, frame 247
# onwards. Keep the terminal subpixel part smooth over its full duration.
ONSET=247
POSITIONS=(716,654,632,612,554,518,482,448,398,326,286,264,220,184,148,126,
           96,80,62,50,39,30,24,20,18,18,16,14,14,12,12,10,10,10,10,8,
           8,6,6,6,4,4,4,2,2,2,2,2,0)
END=ONSET+len(POSITIONS)-1

def ease(v):
    v=np.clip(v,0.,1.)
    return v*v*(3.-2.*v)

def wall(f):
    r,g=f[389:939:3,:,:2].astype('i2').transpose(2,0,1)
    x=np.flatnonzero(((r-g>46)&(r>128)).mean(0)>.46)
    return int(x[0]) if len(x) else 780

def backdrop(f):
    # Separate white, screen-fixed signal marks and time from the wall.
    ink=np.zeros((93,780),'u1')
    for x in (38,656):
        ink[21:76,x:x+106]=np.uint8(f[21:76,x:x+106].min(2)>203)*255
    ink=cv.dilate(ink,np.ones((5,5),'u1'))
    plate=cv.inpaint(f[:93],ink,4,cv.INPAINT_TELEA)
    lum=f[:93].astype('f').mean(2)
    base=plate.astype('f').mean(2)
    alpha=np.clip((lum-base)/np.maximum(255.-base,1.),0.,1.)*(ink>0)
    return plate,alpha[:,:,None]

class Push:
    def __init__(self,clean,notification,arrived):
        self.old=notification.copy()
        self.old[:281]=clean[:281]
        self.old[:93],self.alpha=backdrop(clean)
        self.new=arrived[:281].copy()
        self.new[:93],_=backdrop(arrived)
        self.toast=notification[:303].copy()
        self.toast[:93],_=backdrop(notification)
        if wall(notification)<776 or wall(arrived)>4:
            raise ValueError('Unregistered incoming translation page')

    def render(self,i,live):
        x=780 if i<ONSET else POSITIONS[i-ONSET]
        out=self.old.copy()
        if x<780:
            start=wall(live)
            # The wallpaper is subsampled at the video chroma period.
            # Refine its coordinate with the real fixed header glyphs.
            if 1<start<753 and i>=253:
                width=min(462,774-start)
                tpl=self.new[112:202,:width]
                start=min(range(start-2,start+3),key=lambda z:
                    cv.absdiff(tpl,live[112:202,z:z+width]).mean())
            if start>x+5:raise ValueError(('Late translation page',i,start,x))
            width=min(780-x,780-start)
            out[:,x:x+width]=live[:,start:start+width]
            if x+width<780:out[:,x+width:]=live[:,-1:]
            # The old toast may still cover the native title. Use the
            # clean incoming header, including the localized translate
            # control. Keep live content beneath the control.
            out[:281,x:]=self.new[:,:780-x]
        if i<248:
            weight=float(ease((i-241.)/7.))
            out[:303]=cv.addWeighted(self.toast,1.-weight,out[:303],weight,0.)
        out[:93]=np.rint(out[:93]+self.alpha*(255.-out[:93])).astype('u1')
        return out

def apply(e,i,f):
    # The navigator can expose the next chat as early as f236. f234 is
    # the verified, fully visible notification from this same capture.
    if i<235 or i>END:return f
    if i==235:
        e.prefetch([192,234,247,255,263,END])
        match=all(abs(wall(e.still(k))-POSITIONS[k-ONSET])<=4 for k in (247,255,263))
        e.translation_push=None if match else Push(e.still(192),e.still(234),e.still(END))
    return e.translation_push.render(i,f) if e.translation_push else f
