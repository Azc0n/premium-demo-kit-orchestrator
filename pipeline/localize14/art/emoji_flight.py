"""Fly the two live AVD cells to their measured positions in the composer."""
import json
import hashlib
from rlottie_python import LottieAnimation
from scene_spec import FLIGHT_ASSETS
import cv2 as cv
import numpy as np


def smooth(u):
    u = np.clip(u, 0., 1.)
    return u*u*(3.-2.*u)


def caret(rgb):
    r,g,b = cv.split(rgb[517:567,105:688].astype('i2'))
    ink = ((b-r > 78) & (g-r > 31) & (b > 176)).sum(0)
    xs = np.flatnonzero(ink > 25)
    if not len(xs) or np.ptp(xs)>6:
        raise ValueError(('Composer caret not isolated', xs))
    return float(xs.mean()+105.5)


def resting_caret(capture, last):
    """Position of the blinking caret before a tap, from its latest visible phase."""
    for i in range(last,last-45,-1):
        try:
            return caret(capture.frame(None,i))
        except ValueError as error:
            missing=error
    raise missing


def vector_frames(asset, native):
    """Register the original sticker to the poses recorded on the Android keyboard."""
    anim = LottieAnimation.from_tgs(str(asset))
    count = anim.lottie_animation_get_totalframe()
    # Raw BGRA pixels from rlottie are premultiplied. Preserve the real alpha
    # channel, including near-white glints which would be lost to a colour key.
    def pose(i, side):
        return np.asarray(anim.render_pillow_frame(int(i),width=side,height=side))

    # Fit a single coherent timeline. The keyboard's animation can hold
    # between ticks, and some frames look almost identical around a blink.
    small = np.stack([pose(i, 42) for i in range(count)])
    bg = np.median(native[:,:2],axis=(0,1,2)).astype('f')
    keys = small[:,:,:,:3].astype('f')+bg*(1.-small[:,:,:,3:]/255.)
    obs = np.stack([cv.resize(im,(42,42),interpolation=cv.INTER_AREA) for im in native])
    def descriptors(seq):
        return np.stack([cv.GaussianBlur(v.astype('f'),(5,5),.95) for v in seq]).reshape(len(seq),-1)
    x, y = descriptors(obs), descriptors(keys)
    cost = np.stack([np.mean((y-row)**2,axis=1) for row in x])
    scores = cost[0]
    previous = []
    for row in cost[1:]:
        choices = np.stack([np.roll(scores,d)+(d-1)**2*2. for d in range(4)])
        previous.append(choices.argmin(axis=0))
        scores = choices.min(axis=0)+row
    idx = [int(scores.argmin())]
    for back in reversed(previous):
        idx.append(int((idx[-1]-back[idx[-1]])%count))
    idx.reverse()
    errors = np.sqrt(cost[np.arange(len(native)),idx])
    if max(errors)>32:
        raise ValueError(('Unexpected keyboard sticker', asset.name, errors))
    # Twice the largest flight size. Render each unique pose only once,
    # then downsample at subpixel precision along the original trajectory.
    rendered = {}
    for i in set(idx):
        layer = pose(i,252).astype('f')
        layer[:,:,3] /= 255.
        rendered[i] = layer
    return [rendered[i] for i in idx],dict(sha256=hashlib.sha256(asset.read_bytes()).hexdigest(),
        poses=idx, rms=round(float(max(errors)),2))


class Flights:
    def __init__(self, folder, capture):
        info=json.loads((folder/'touches.json').read_text())
        scale=780/info['screen_width_pt']
        self.paths=[]
        self.frames={}
        self.stickers=[]
        assets=folder.parent/'assets'
        files=[assets/path for path in FLIGHT_ASSETS]
        for n,which in enumerate((1,3)):
            tap=info['taps'][which]
            start=round(tap['t']*60)
            sx,sy=(round(tap[k]*scale) for k in ('x','y'))
            old=resting_caret(capture,start-4)
            new=caret(capture.frame(None,start+20))
            if not 43<=abs(new-old)<=53:
                raise ValueError(('Unexpected insertion width',old,new))
            sign=1 if new>old else -1
            dx=(old+new)*.5-2*sign
            dy=543.
            # The composer background is stationary. Move its caret along
            # the native writing direction while the glyph approaches.
            left=round(min(new,old))-3
            right=round(max(new,old))+3
            self.paths.append([start,sx,sy,dx,dy])
            native = np.stack([capture.frame(None, i)[sy-42:sy+42,sx-42:sx+42]
                               for i in range(start,start+22)])
            cells, track = vector_frames(files[n],native)
            self.stickers.append(track)
            for tick, art in enumerate(cells):
                i=start+tick
                u=tick/21.
                ease=1-(1-u)**3
                travel=smooth(u*1.27)*.68+ease*.32
                x=sx+(dx-sx)*travel
                y=sy+(dy-sy)*ease-36.*np.sin(np.pi*u)**2
                side=(84.-30.*ease)+62.*np.sin(np.pi*(u**.70))**2
                self.frames[i]=(art, x, y, side, left, right, old, new, tick)

    def paint(self,i,out):
        if i not in self.frames:return
        art,x,y,side,left,right,old,new,tick=self.frames[i]
        area=out[516:570,left:right]
        original=area.copy()
        handoff=float(smooth((tick-16.)/5.))
        if tick==21:return
        # Copy the native background only inside the newly inserted range.
        # The neighbouring letter, previous emoji and all other pixels stay live.
        direction=1 if new>old else -1
        a=right+1 if direction>0 else left-8
        bg=np.median(out[516:570,a:a+7],axis=1,keepdims=True)
        fill=np.broadcast_to(bg,area.shape).copy()
        pos=round(old+(new-old)*float(smooth((tick-2.)/13.)))-left
        source=round(old if tick<=0 else new)
        # Independently measure the first native frame with the new cursor.
        for col in [source,round(old),round(new)]:
            piece=out[521:565,col-2:col+2].astype('i2')
            if ((piece[...,2]-piece[...,0])>75).sum()>39:
                fill[5:49,pos-2:pos+2]=piece
                break
        if tick:
            area[:]=np.rint(fill)
        # Subpixel resampling retains the original rotation inside the cell.
        r=int(np.ceil(side/2))+2
        l,b=round(x)-r,round(y)-r
        x0,y0=max(l,0),max(0,b)
        x1,y1=min(780,l+2*r),min(1170,b+2*r)
        s=2.*side/len(art)
        mid=.5*(len(art)-1)
        mat=np.float32([[s,0,2*(x-x0)-.5-mid*s],[0,s,2*(y-y0)-.5-mid*s]])
        tile=cv.warpAffine(art,mat,(2*(x1-x0),2*(y1-y0)),flags=cv.INTER_LINEAR)
        tile=cv.resize(tile,(x1-x0,y1-y0),interpolation=cv.INTER_AREA)
        alpha=tile[:,:,3:]
        q=float(smooth(tick/3.))
        region=out[y0:y1,x0:x1]
        region[:]=np.rint(np.clip(region*(1.-q*alpha)+tile[:,:,:3]*q,0,255))
        if handoff:
            area[:]=cv.addWeighted(original,handoff,area,1.-handoff,0.)
