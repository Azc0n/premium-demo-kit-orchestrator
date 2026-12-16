"""Register four AVD passes before the native profile moves under the next page."""
import importlib.util
from pathlib import Path
import sys
import cv2 as cv
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
CAPTURE=ROOT/'.local/create13/gifts'
OLD=ROOT/'pipeline/review12/gifts'
sys.path.insert(0,str(OLD))
spec=importlib.util.spec_from_file_location('gifts12',OLD/'frames8.py')
r12=importlib.util.module_from_spec(spec)
spec.loader.exec_module(r12)
from edits import ease,mix
r12.TAKE=CAPTURE/'aligned/gifts'
r12.samples=lambda: {}

def path(key):
    return str(CAPTURE/key/'gifts/out/gifts.android.en.cut.mov')

class Tabs:
    def __init__(self,src,crop):
        self.cap=src(path('cap')).frame(crop,120)[576:613,201:387]
        self.pepe=src(path('pepe')).frame(crop,120)[576:613,201:383]
        self.label=src(path('aligned')).frame(crop,83)[949:983,51:160]
    def add(self,take):
        # Register the glyphs of My Gifts instead of predicting scroll speed.
        scores=cv.matchTemplate(take[567:1000,51:160],self.label,cv.TM_CCOEFF_NORMED)
        strength,_,y=cv.minMaxLoc(scores)[1:]
        if strength<.82:return
        top=567+y[1]-2
        for item,x in ((self.pepe,366),(self.cap,558)):
            dst=take[top:top+37,x:x+item.shape[1]]
            np.minimum(item,dst,out=dst)
    def integrate(self,base):
        tabs=self
        class Source(base):
            def frame(self,crop,index):
                frame=super().frame(crop,index)
                if self.path==path('aligned'):tabs.add(frame)
                return frame
            def frames(self,crop,start,count):
                for frame in super().frames(crop,start,count):
                    if self.path==path('aligned'):tabs.add(frame)
                    yield frame
        return Source


def clear_camera(frame,i):
    # The AVD's original scroll covers a notch at the very top of the
    # viewport. The review device instead has a centred hole 49 px down.
    y,x=np.ogrid[:170,275:505]
    zone=frame[:170,275:505]
    b=zone.astype('f')
    k=np.linspace(0.,1.,230,dtype='f')[None,:,None]
    ground=b[:,:5].mean(1,keepdims=True)*(1.-k)+b[:,-5:].mean(1,keepdims=True)*k
    w=ease((113.-abs(x-390.))/34.)*ease((107.-y)/42.)*ease((i-36.)/5.)
    w=np.maximum(w,ease((i-45.)/5.)*ease((146.-y)/35.)*ease((99.-abs(x-390.))/28.))
    zone[:]=np.clip(.5+b+(ground-b)*w[:,:,None],0.,255.).astype('u1')


class Frames(r12.Frames):
    def __call__(self,i,f):
        if i==201:
            self.original=self.src
            self.src=type(self.src)(path('roller'))
            self.roll=self.src.frames(self.geo.crop,216,186)
        if 216<=i<402:
            roll=next(self.roll)
            if i>=392:f=mix(roll,f,ease((i-392)/9.))
            else:f=roll
        if i==402:self.src=self.original
        if i==465:
            tabs=Tabs(type(self.src),self.geo.crop)
            self.src=tabs.integrate(type(self.src))(self.src.path)
        out=super().__call__(i,f)
        if 36<=i<=60:clear_camera(out,i)
        return out
