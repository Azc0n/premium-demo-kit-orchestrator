"""Coordinate-based registration for translated channel scrolls.

A movie can play on every display tick even when its enclosing list repeats a
frame. Measure vertical motion of the list independently from the movie.
Render each native exposure exactly once, with a fixed toolbar. Where a
viewport ends, take overscan from adjacent exposures of the same scroll.
"""
from pathlib import Path
import numpy as np
import cv2 as cv

ROOT=Path(__file__).resolve().parents[3]
def exposure(f):
    x=cv.cvtColor(f[:996,28:642],cv.COLOR_RGB2GRAY)
    strip=cv.resize(x,(128,len(x)),interpolation=cv.INTER_AREA)
    return cv.Sobel(strip,cv.CV_32F,0,1,ksize=1).clip(-75,75)

def phase(old,new):
    offset=170
    corr=cv.matchTemplate(new,old[offset:-offset],cv.TM_CCORR_NORMED).ravel()
    peak=int(corr.argmax())
    if corr[peak]<.22:raise ValueError(('scroll registration failed',float(corr[peak])))
    return offset-peak

def trajectory(frames):
    old=exposure(frames[0])
    path=[0]
    for frame in frames[1:]:
        new=exposure(frame)
        path.append(path[-1]+phase(old,new))
        old=new
    return np.asarray(path,'f')

def smooth(pos,s):
    return cv.GaussianBlur(pos.reshape(-1,1),(1,0),s,borderType=cv.BORDER_REPLICATE).ravel()

def registration(pos,ref):
    # Use the measured 13th-edition velocity profile over this language's
    # actual travel, with a small allowance for the native text reflow.
    ref=np.maximum.accumulate(ref)
    local=np.maximum.accumulate(pos)
    shape=.7*smooth(ref,1.35)*(pos[-1]/ref[-1])+.3*smooth(local,1.95)
    shape=(shape-shape[0])*(pos[-1]/(shape[-1]-shape[0]))
    drift=shape-pos
    # Keep the opening/closing holds perfectly stationary.
    drift[np.abs(drift)<.23]=0.
    return drift

def english(platform,first,last):
    import json
    path=Path(__file__).resolve().parents[1]/'bootstrap/channel-motion.json'
    curve=np.asarray(json.loads(path.read_text())[platform][str(first)])
    if len(curve)!=last-first+1:raise ValueError('unexpected scroll length')
    return curve

def adjust(pics,path,idx,d,wall,ios):
    frame=pics[idx]
    if not d:return frame
    h=1036 if ios else 1005
    lower=966 if ios else 982
    # Preserve the scrolling artwork behind the two controls. No fill
    # from a different language or from outside the simulator recording.
    n=int(np.ceil(abs(d)))+2
    if n>166:raise ValueError(('outlying scroll',idx,float(d)))
    if d>0:
        j=int(np.searchsorted(path,path[idx]+n,side='left'))
        j=min(len(path)-1,max(idx+1,j))
    else:
        j=int(np.searchsorted(path,path[idx]-n,side='right'))-1
        j=max(0,min(idx-1,j))
    extra=int(path[j]-path[idx])
    strip=frame[:h]
    # Use only the exposed rows of the adjacent image. In particular a
    # translated label can never be cross-faded with its previous position.
    if d>0 and extra>=n and n>8:
        beyond=pics[j][lower-extra:lower-extra+n+h-lower]
        strip=np.vstack((strip[:lower],beyond))
    elif d<0 and -extra>=n:
        strip=np.vstack((pics[j][-extra-n:-extra],strip))
    else:
        strip=cv.copyMakeBorder(strip,n if d<0 else 0,n if d>0 else 0,0,0,cv.BORDER_REPLICATE)
    shift=-d-(n if d<0 else 0)
    warp=np.float32([[1.,0.,0.],[0.,1.,shift]])
    moved=cv.warpAffine(strip,warp,(780,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    # Keep exposed wallpaper stationary using the actual native frame.
    # Protect text and all boundaries on both sides of the translation.
    difference=cv.absdiff(moved,frame[:h]).max(2)
    mask=cv.dilate(np.uint8(difference>24)*255,np.ones((15,15),'u1'))
    mask=cv.GaussianBlur(mask,(7,7),1.5)
    moved[mask==0]=frame[:h][mask==0]
    feather=(mask>0)&(mask<255)
    a=mask[feather].astype('f')[:,None]/255.
    moved[feather]=np.uint8(.5+moved[feather]*a+frame[:h][feather]*(1.-a))
    # Only the localized, aligned list can cross the lower edge.
    # Reintroducing the original exposure here doubles moving text.
    return np.vstack((moved,frame[h:]))

class RegisteredScroll:
    def __init__(self,platform,effect,log):
        self.platform=platform
        self.wall=effect.wall
        self.effect=effect
        self.log=log
    def render(self,shots,first):
        path=trajectory(shots)
        ref=english(self.platform,first,first+len(shots)-1)
        drift=registration(path,ref)
        peak=float(abs(drift).max())
        print('Channel scroll',self.platform,first,'length',round(path[-1]),'ref',round(ref[-1]),'maximum correction',round(peak,1),flush=True)
        if not .72<path[-1]/ref[-1]<1.34:raise ValueError('unexpected channel scroll distance')
        self.log[str(first)]=[round(path[-1]),round(ref[-1]),round(peak,1)]
        for idx,d in enumerate(drift):
            out=adjust(shots,path,idx,d,self.wall,self.platform=='iOS')
            # Adjacent scroll exposures are safe for static UI only.
            # The embedded movie needs its own time even in overscan.
            tick=first+idx
            if d and tick in self.effect.movies:
                self.effect.game.draw(out,tick,round(self.effect.movies[tick]-d))
            yield out

def channel(reader,effect,n,platform):
    from channel_edge import through_glass
    yield from through_glass(registered_channel(reader,effect,n,platform),effect)

def registered_channel(reader,effect,n,platform):
    history={}
    scroll=RegisteredScroll(platform,effect,history)
    # Samples outside the two list moves include the tap, sticker and
    # bite, which follow their own clock. Never shift these with the list.
    for start,end,moving in ((0,32,False),(32,114,True),(114,225,False),(225,n-1,True)):
        frames=(effect(i,reader.frame(None,i)) for i in range(start,end))
        if start==0:
            home=next(frames)
            yield home
            yield from frames
        elif moving:
            registered=scroll.render(list(frames),start)
            if platform=='Android' and start==225:
                from poll_loop import bring_back
                yield from bring_back(home,list(registered),effect.data)
            else:yield from registered
        else:yield from frames
    effect.data['scroll']=history
    effect.data['gameplay']='registered-60-v5'
