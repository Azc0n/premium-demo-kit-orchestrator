"""Play Telegram's checkmark on the timeline of the Saved Messages menu."""
import fcntl
import functools
from pathlib import Path
import subprocess

import cv2 as cv
import numpy as np

from ui.targets import animated_checkmark, menu_checkmark


@functools.lru_cache(None)
def frames():
    # The AVD starts TGS playback asynchronously on preload. By the time
    # the menu expands, a warmed cache can already be holding the last pose.
    # Re-render only this one cell, with the in-tree Telegram renderer.
    pipeline = Path(__file__).resolve().parents[1]
    root = pipeline.parents[1]
    package = pipeline/'art/tgs'
    library = root/'clients/ios/Telegram/WatchApp/Packages/RLottieKit'
    build = root/'.local/locale14/native-tgs'
    build.mkdir(parents=True, exist_ok=True)
    binary = build/'release/NativeTGS'
    with (build/'build.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        newest = max(p.stat().st_mtime_ns for base in (package,library)
                     for p in base.rglob('*') if p.is_file() and '.build' not in p.parts)
        if not binary.exists() or binary.stat().st_mtime_ns < newest:
            subprocess.run(['swift','build','--package-path',str(package),'--scratch-path',
                            str(build),'-j','2','-c','release'],check=True)
        tgs = menu_checkmark(build)
        buf = subprocess.check_output([str(binary),str(tgs),'192','0','80'])
    layers = np.frombuffer(buf,'u1').reshape(80,192,192,4)[:,:,:,[2,1,0,3]]
    # The diagonal has a smooth highlight. Alternating vertical stripes
    # in the green fill signal a faulty gradient implementation.
    sample = layers[20,80:113,48:144,1].astype('i2')
    if np.percentile(np.abs(np.diff(sample,axis=1)),95)>25:
        raise ValueError('Damaged checkmark gradient')
    return layers


def green(frame):
    return cv.inRange(cv.cvtColor(frame,cv.COLOR_RGB2HSV),(40,130,100),(82,255,255))


class Checkmark:
    def __init__(self,e):
        if (e.path/'assets/emoji/doneAnimatedSticker.tgs').read_bytes()!=animated_checkmark().read_bytes():
            raise ValueError('Wrong Saved Messages sticker')
        # Locate the full-size button in the actual translated row. Its
        # horizontal offset and height depend on the message and the locale.
        stats=cv.connectedComponentsWithStats(green(e.still(209)))[2][1:]
        boxes=[(x,y,w,h) for x,y,w,h,n in stats if n>950 and 47<=w<=61 and 47<=h<=61
               and 263<x<421 and 205<y<685]
        if len(boxes)!=1:
            raise ValueError(('Checkmark not isolated',e.code,boxes))
        x,y,w,h=map(int,boxes[0])
        self.x,self.y=round(x+w/2),round(y+h/2)
        self.art=frames()

    def draw(self,i,frame):
        # Preserve the native cascading entrance. The check contracts and
        # returns to white on the same frames, independent of the warmup.
        x,y=self.x,self.y
        tile=frame[y-32:y+32,x-32:x+32]
        a,b,w,h=cv.boundingRect(green(tile))
        if min(w,h)<5:
            return frame
        if abs(w-h)>5 or abs(a+w/2-32)>3 or abs(b+h/2-32)>3:
            raise ValueError(('Checkmark moved',i,a,b,w,h))
        phase=max(14,i-130)
        scale=min(1.,max(w,h)/49.) if i<156 else 1.
        n=round(scale*32)*2
        layer=cv.resize(self.art[phase],(n,n),interpolation=cv.INTER_AREA).astype('f')
        # Reserve a narrow sample of the local translucent material on
        # either side. Adjacent TGS and the rest of the row stay untouched.
        side=np.linspace(0,1,64,dtype='f')[None,:,None]
        left=tile[:,:2].mean(1,keepdims=True)
        right=tile[:,-2:].mean(1,keepdims=True)
        plate=left*(1-side)+right*side
        k=(64-n)//2
        spot=plate[k:k+n,k:k+n]
        spot[:]=layer[:,:,:3]+spot*(1-layer[:,:,3:]/255.)
        mix=np.clip((207-i)/7.,0.,1.)
        tile[:]=np.rint(np.clip(tile*(1.-mix)+plate*mix,0,255))
        return frame
