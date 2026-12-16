"""Keep the mic, numeric display, reaction, and visible chat on their native clocks."""
from types import SimpleNamespace
from pathlib import Path
import sys
import numpy as np
import cv2 as cv
from common import blit,soft
ROOT=Path(__file__).resolve().parents[3]
sys.path.extend(str(ROOT/'pipeline'/q) for q in ('review9/droid13','review7/android_polish','current'))
import record9

class AndroidVoice:
    def __init__(self,src):
        self.src=SimpleNamespace(frames=lambda crop,i,n:(src.frame(None,j) for j in range(i,i+n)))
        self.geo=SimpleNamespace(crop=None)
        self.still=lambda i:src.frame(None,i)
        from plates import microphone
        self.numbers,self.two=microphone(src)
        # Unread dot travels with the waveform, independently of how
        # many lines the localized transcription occupies.
        sample=self.still(538)
        self.length=sample[918:942,454:532].copy()
        r,g,b=sample[923:936,520:532].astype('i2').transpose(2,0,1)
        self.fixed_label=bool(((r-g)>60).sum()>=45)
        self.xy=(454,918)
        self.previous=0
        self.wave=None
    def __call__(self,i,f):
        from android_ink import protect
        protect(f, light=True)
        # Keep live glass and the passing chat on the same AVD exposure.
        # A still of the idle input also contains the empty wallpaper above it.
        if 304<=i<=398:
            # Native digits restart after the permission callback. A
            # 1.5 s press must progress monotonically through each tenth.
            x=0 if i<391 else (1,6,13,26,40,51,64,71)[i-391]
            area=f[1082:1144,99:268]
            source=self.numbers[i]
            ground=np.broadcast_to(np.median(f[1080:1084,102:116],axis=(0,1)),(169,3))
            if i<313:
                # Use only a single localized hint during the handoff. Its
                # left edge is the chevron of the settled recording state.
                if i==304:self.still_hint=self.still(314)[1082:1144,99:321].copy()
                a=soft((i-304.)/7.)*soft((np.arange(222,dtype='f')[None,:,None]-91.)/10.)
                f[1082:1144,99:321]=np.uint8(.5+ground[0]*(1.-a)+self.still_hint*a)
            if 372<=i<=381:
                # The native rolling second extends outside its text rect.
                f[1071:1082,130:166]=np.uint8(.5+ground[0])
                f[1144:1150,130:166]=np.uint8(.5+ground[0])
            light=np.median(source[:2],axis=(0,1))
            time=np.clip(ground+(source-light),0.,255.)
            width=min(169,95+x)
            blit(area[:,:width],time[:,:width],soft((i-303.)/4.))
        if i==316:
            # Measure the actual purple halo from this localized take.
            record9.setup(self)
            reference=self.still(316)
            self.hint=reference[1088:1134,365:413].copy()
            self.text=reference[1094:1126,273:395].copy()
        if 320<=i<=392:
            # Locate the whole hint in this language. The chevron's
            # resting x depends on both text width and writing direction.
            similarity=cv.matchTemplate(f[1094:1126,233:435],self.text,cv.TM_CCOEFF_NORMED).ravel()
            best=int(similarity.argmax())
            if similarity[best]>.55:self.previous=best-40
            record9.halo(self,i,f,hint_shift=self.previous)
        if self.fixed_label and 404<=i<=615:
            low=104 if i>=600 else 710
            score=cv.matchTemplate(f[low:1075,454:532],self.length,cv.TM_CCOEFF_NORMED).ravel()
            if score.max()>.76:
                y=low+int(score.argmax())
                f[y:y+24,502:516]=self.two
        return f

def track_thumb(frame,stable,x,y):
    # Track the little peer avatar beside the thumb as the last message
    # scrolls away. Stop drawing as soon as the bubble goes behind the bar.
    template=stable[y-13:y+14,x-17:x+51]
    low=max(0,y-1010)
    region=frame[low:y+42,x-17:x+51]
    score=cv.matchTemplate(region,template,cv.TM_CCOEFF_NORMED).ravel()
    j=int(score.argmax())
    if score[j]<.72:return None
    return low+j+13
