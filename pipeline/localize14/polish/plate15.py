"""Patch a missed picker scroll tick from a second recording of that picker.

The auxiliary take is a capture of the same localized open panel without
champagne in front. It scrolls in 1.5 seconds, so each position can be
measured on the real panel twice as often. The foreground effect stays on
the main take's clock. Only the panel is eligible for a replacement.
"""
import json
import cv2 as cv
import numpy as np

def positions(take):
    folder=take.raw.parent/'plate/effects'
    samples=folder/'samples.json'
    if samples.is_file():return samples
    slots=folder/'slots.json'
    if (folder/'ok.json').is_file() and slots.is_file():return slots
    return None

def plate_frames(take,indices):
    from ios.accelerate import decode
    folder=take.raw.parent/'plate/effects'
    samples=json.loads(positions(take).read_text())['mapping']
    keys=sorted({j for i in indices for j in range(2*i-388,2*i-376)})
    plan=[samples[j] for j in keys]
    source=folder/'take.raw.mp4'
    for j,f in zip(keys,decode(source,plan,'top')):
        yield j,f

def travel(a,b):
    # Horizontal decimation leaves the full vertical sampling resolution.
    corr=cv.matchTemplate(b,a[106:335],cv.TM_CCOEFF_NORMED)
    return 106-int(corr.argmax()),float(corr.max())

def register_rows(lo,hi,up,down,top,bottom):
    # In the rare case where the second capture also missed its central
    # tick, register the two live neighboring strips by whole rows. Join
    # on unoccupied glass and keep the fixed outline of the picker.
    a=lo[top+up:bottom+up,57:747]
    b=hi[top-down:bottom-down,57:747]
    error=cv.absdiff(a,b).mean(axis=(1,2))
    seam=int(np.argmin(np.convolve(error,np.ones(5),'same')[100:470]))+100
    shifted=np.concatenate((a[:seam],b[seam:]))
    y,x=np.indices(shifted.shape[:2])
    distance=np.maximum(abs(x-345)-300,0)**2+np.maximum(abs(y-291)-246,0)**2
    keep=distance>38**2
    shifted[keep]=lo[top:bottom,57:747][keep]
    patch=lo.copy()
    patch[top:bottom,57:747]=shifted
    return patch

def match(current,recorded,indices,top=179,bottom=761):
    # Each plate must bisect measured travel on the genuine exposures.
    best={}
    pairs={i:{} for i in indices}
    def crop(f):return cv.cvtColor(f[170:519,81:689:3],cv.COLOR_RGB2GRAY)
    regions={j:crop(current[j]) for i in indices for j in (i-1,i+1)}
    for j,frame in recorded:
        p=crop(frame)
        for i in indices:
            if abs(j-(2*i-382))>5:continue
            left,l=travel(regions[i-1],p)
            if l<.59 or left<1:continue
            right,r=travel(p,regions[i+1])
            if r<.59 or right<1 or not 7<=left+right<=68:continue
            score=abs(left-right)+.4*(2.-r-l)
            movement=round((left+right)/2)
            if abs(left-right)>max(2,.06*(left+right)):
                side='early' if left<right else 'late'
                if side not in pairs[i] or pairs[i][side][0]>score:
                    pairs[i][side]=(score,j,frame,movement-left,movement)
            elif i not in best or best[i][0]>score:
                best[i]=(score,j,frame,left)
    for i,q in pairs.items():
        if i in best or len(q)<2:continue
        _,j,f,up,move=q['early']
        _,k,g,neg,other=q['late']
        if not 0<up<=18 or not 0<-neg<=18 or abs(move-other)>1:continue
        best[i]=(99,[j,k],register_rows(f,g,up,-neg,top,bottom),move)
    return best

def register(effect,frame,i):
    # Register the original TGS against the actual foreground over the
    # message and menu. Its playback phase varies between simulator takes.
    def sample(step):
        a=np.asarray(effect.render_pillow_frame(step,width=737,height=737))[:642,:725]
        mask=a[::5,::5,3]>251
        if mask.sum()<180:return 999.
        diff=cv.absdiff(a[::5,::5,:3],frame[528::5,55::5])
        return float(np.minimum(diff[mask],90).mean())
    score,step=min((sample(k),k) for k in range(i-324,i-290))
    if score>17.:return
    rgba=np.asarray(effect.render_pillow_frame(step,width=737,height=737)).astype('f')
    return step,cv.GaussianBlur(rgba,(7,7),.92)

def compose(original,clean,dy,top,bottom,rgba):
    # Keep the exact animated emoji poses where the main exposure sees
    # them. The second capture supplies newly uncovered rows and cells that
    # would otherwise contain a copy of an occluding champagne particle.
    base=clean[top:bottom,57:747]
    src=original[top:bottom,57:747]
    y,x=np.indices(src.shape[:2])
    mask=np.maximum(abs(x-345)-300,0)**2+np.maximum(abs(y-291)-246,0)**2
    alpha=np.zeros(src.shape[:2],'f')
    alpha[528-top:]=rgba[:bottom-528,2:692,3]/255.
    invalid=(alpha>.01)|(mask>38**2)
    invalid=np.roll(invalid,-dy,axis=0)
    invalid[-dy:]=True
    invalid[mask>39**2]=True
    shifted=np.roll(src,-dy,axis=0)
    # Use a single exposure for each occluded glyph. Blend only over the
    # flat glass between glyphs, never over two different animated poses.
    error=cv.absdiff(shifted,base).max(2)
    areas=cv.dilate(np.uint8(error>29),np.ones((7,7),'u1'))
    _,labels=cv.connectedComponents(areas)
    bad=np.unique(labels[invalid])
    invalid |= np.isin(labels,bad[bad!=0])
    invalid=cv.dilate(invalid.astype('u1'),np.ones((5,5),'u1'))
    weight=cv.GaussianBlur((1-invalid).astype('f'),(7,7),1.3)
    weight*=np.clip((error.astype('f')-5.)/14.,0.,1.)
    weight=weight[...,None]
    out=base*(1-weight)+shifted*weight
    # The source TGS is premultiplied. Preserve original opaque particles.
    out*=1-alpha[...,None]
    out[528-top:]+=rgba[:bottom-528,2:692,:3]
    opaque=np.clip((alpha[...,None]-.77)/.2,0.,1.)
    out=out*(1.-opaque)+src*opaque
    return np.uint8(np.clip(out+.5,0,255))

def select(take,ids,current,top,bottom):
    if not positions(take):return {}
    best=match(current,plate_frames(take,ids),ids,top,bottom)
    if len(best)!=len(ids):return {}
    from rlottie_python import LottieAnimation
    from pathlib import Path
    tgs=Path(__file__).resolve().parents[2]/'clips/effects/assets/emoji/22/effect.tgs'
    effect=LottieAnimation.from_tgs(str(tgs))
    out={}
    for i,(_,j,bg,dy) in best.items():
        original=current[i]
        if not (85<=top<=225 and bottom-top==582):return {}
        data=register(effect,original,i)
        if data is None:return {}
        pose,rgba=data
        replacement=compose(original,bg,dy,top,bottom,rgba)
        out[i]=(replacement,('native plate',j,'TGS',pose))
    return out
