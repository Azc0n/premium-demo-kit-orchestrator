"""Lock the native symbol positions to the winning Premium backdrop."""
from stage import *
import numpy as np,cv2 as cv
from functools import lru_cache
@lru_cache(maxsize=1)
def pattern():
    # An actual frame from the winning state preserves every halo, rotation
    # and relative opacity, without redrawing Telegram's TGS assets.
    from inspect14 import probe
    src=probe(reference('gifts'),[396])[0][85:563]
    lum=cv.cvtColor(src,cv.COLOR_BGR2GRAY).astype('f')
    out=np.zeros_like(lum,dtype='f')
    for x,y,w,h in [(165,49,17,22),(301,48,19,29),(393,13,16,20),
        (479,48,19,29),(615,49,17,22),(234,107,16,22),(546,107,16,22),
        (151,151,16,22),(650,151,16,22),(230,197,20,29),(552,219,20,28),
        (181,279,16,22),(621,279,16,22),(257,317,20,28),(523,317,20,28),
        (390,338,20,28),(171,363,16,22),(632,363,16,22)]:
        x0=x-w;x1=x+w;y0=max(0,y-h);y1=y+h
        line=lum[y0:y1,x0:x1].copy()
        base=line[:,:2].mean(1,keepdims=True)
        right=line[:,-2:].mean(1,keepdims=True)
        line-=base+(right-base)*np.linspace(0,1,x1-x0)
        out[y0:y1,x0:x1]=cv.GaussianBlur(np.clip(line-1.5,0.,28.),(3,3),.54)
    return out
def lock(frame,amount=1.):
    roi=frame[85:563]
    lum=cv.cvtColor(roi,cv.COLOR_RGB2GRAY)
    # Reveal the fixed texture only behind the passing gift silhouettes.
    diff=cv.absdiff(cv.GaussianBlur(lum,(17,17),4.),lum)
    edge=cv.dilate(diff,cv.getStructuringElement(cv.MORPH_ELLIPSE,(19,19)))
    safe=cv.GaussianBlur(np.clip(1.-edge.astype('f')/12.,0.,1.),(17,17),4.)
    alpha=(amount*safe*pattern())[...,None]
    roi[:]=np.uint8(np.clip(roi.astype('f')+alpha+.5,0.,255.))
    return frame
