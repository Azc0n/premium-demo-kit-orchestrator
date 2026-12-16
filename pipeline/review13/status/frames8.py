"""Keep native SelectStatusDurationDialog and its live heading together."""
from pathlib import Path
import sys,importlib.util
import numpy as np
import cv2 as cv
ROOT=Path(__file__).resolve().parents[3]
BASE=ROOT/'pipeline/review9/droid13'
sys.path.insert(0,str(BASE))
spec=importlib.util.spec_from_file_location('source8',BASE/'frames8.py')
legacy=importlib.util.module_from_spec(spec)
spec.loader.exec_module(legacy)
from edits import ease,mix
import glass8
SOURCE=ROOT/'.local/create13/status/avd/emoji_status/out/emoji_status.android.en.cut.mov'

from status8 import defocus
import timer8

def glass(frame):
    # On the AVD the first material tile clamps its last texels into a
    # narrow stripe. Re-sample the unobstructed glass above and below it.
    # Neither row's lettering, press state, shadow nor edge is rescaled.
    dst=frame[548:658,200:580]
    y,x=np.ogrid[548:658,200:580]
    t=np.float32(ease((y-548.)/105.))
    top=frame[534:543,277:500].mean((0,1))
    bottom=frame[647:652,280:550].mean((0,1))
    clean=top+(bottom-top)*t[...,None]
    alpha=ease((y-548.)/14.)*ease((658.-y)/11.)
    alpha=alpha*ease((x-200.)/4.)*ease((579.-x)/4.)
    shade=dst.min(2)
    glyph=(y>560)&(y<598)&(x>=229)&(x<=429)
    alpha=alpha*np.where(glyph,ease((shade.astype('f')-156.)/85.),1.)
    dst[:]=np.uint8(.5+dst+(clean-dst)*alpha[:,:,None])
    side=frame[625:985,201:235]
    taper=ease((np.arange(625,985,dtype='f')[:,None]-625.)/26.)*ease((985.-np.arange(625,985,dtype='f')[:,None])/29.)
    taper=taper*ease((np.arange(201,235,dtype='f')[None,:]-201.)/4.)*ease((235.-np.arange(201,235,dtype='f')[None,:])/6.)
    taper*=ease((side.min(2).astype('f')-180.)/53.)
    side[:]=np.uint8(.5+side+(bottom-side)*taper[:,:,None])
    # A narrow compositor margin on the last four columns of the raw
    # Android dialog lies outside the useful screen. Extend its real blur.
    frame[:,774:]=frame[:,773:774]

def card(out,plate,p):
    # Animate the filmed popup separately from the app's much taller picker
    # so the long press does not expose a menu half-way across the first row.
    if p<=0:return
    y,x=np.ogrid[488:1043,165:615]
    a=ease((54.-abs(x-390.)+186.)/34.)*ease((y-489.)/26.)*ease((1040.-y)/26.)
    area=out[488:1043,165:615]
    src=plate[488:1043,165:615]
    if p<1:
        scale=.78+.22*p
        transform=np.float32([[scale,0.,225*(1.-scale)],[0.,scale,55*(1.-scale)]])
        src=cv.warpAffine(src,transform,(450,555),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        a*=ease((224.*scale-np.abs(x-390.))/29.)*ease((544.*scale+493.-y)/20.)
    area[:]=np.uint8(.5+area+(src.astype('f')-area)*(p*a[:,:,None]))

class Frames(legacy.Frames):
    def __call__(self,i,f):
        if i==440:
            self.shot=type(self.src)(str(SOURCE)).frames(self.geo.crop,441,73)
        if not 441<=i<=525:return super().__call__(i,f)
        if i<=513:
            live=next(self.shot)
            if i==441:
                sample=type(self.src)(str(SOURCE)).frame(self.geo.crop,479)
                glass(sample)
                self.plate=sample
            if i>=458:
                glass(live)
                if i>=461:return live
            d=i-440
            b=ease(d/20.)
            blur=defocus(self.under,33.*b)
            out=mix(blur,self.exit,b)
            card(out,self.plate,ease((d-1.)/13.))
            cx,cy,size=timer8.GO[min(d-1,18)]
            # Same duck and display ticks as the original pass. Its new
            # resting centre leaves the hat fully outside the camera zone.
            # Meet the captured books and cap at their measured positions.
            # Crossfade only the surroundings, with one duck on each tick.
            cy=round(cy+147*ease((d-1.)/18.)-19*ease((d-11.)/8.))
            pose=(cx,cy,size)
            if i>=457:
                pose=((409,343,292),(405,338,296),(401,332,300),(398,328,303))[i-457]
            timer8.duck(self,out,i,pose)
            if i>=458:
                y,x=np.ogrid[:out.shape[0],:out.shape[1]]
                outside=ease((np.maximum(abs(x-405),abs(y-333))-155.)/32.)
                blend=outside*ease((i-457.)/4.)
                out[:]=np.uint8(.5+out+(live.astype('f')-out)*blend[...,None])
        else:
            d=i-513
            q=ease((d-.7)/12.)
            out=mix(self.exit,self.profile,q)
            qname=ease((d-8.)/5.)
            out[371:475,258:555]=mix(self.exit[371:475,258:555],self.profile[371:475,258:555],qname)
            card(out,self.plate,1.-ease(d/10.))
            cx,cy,size=timer8.BACK[d-1]
            cy=round(cy+147*(1.-ease(d/12.)))
            timer8.duck(self,out,i,(cx,cy,size))
            out=mix(out,f,ease((d-9.)/4.))
        z=ease((np.arange(110)-72.)/37.)[:,None,None]
        # Retain only the system glyphs from the original status strip.
        # The old cap occupied the middle of the strip during dismissal.
        for x in [slice(None,165),slice(615,None)]:
            src=f[:110,x]
            out[:110,x]=np.uint8(.5+src+(out[:110,x].astype('f')-src)*z)
        return glass8.change_ink(self,i,out)
