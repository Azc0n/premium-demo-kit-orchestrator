"""Reconstruct continuous native lists and advance by the Review 13 camera clock."""
import cv2 as cv,numpy as np
from locale_polish import sm

def registered(src,target,lo=282,hi=676):
    marks=target[lo:hi,35:745,1]
    scores=cv.matchTemplate(src[lo:,35:745,1],marks,cv.TM_CCOEFF_NORMED).ravel()
    j=int(np.argmax(scores))
    if not (0<j<len(scores)-1):return float(j),float(scores[j])
    a,b,c=map(float,scores[j-1:j+2])
    return j+.5*(a-c)/min(a-2*b+c,-1e-6),b

def trajectory(frames):
    offsets=[0.]
    for a,b in zip(frames,frames[1:]):
        d,q=registered(a,b)
        if q<.74:
            e,r=registered(a,b,370,530)
            if r>q:d,q=e,r
        if q<.42:raise ValueError(('unregistered row',len(offsets),d,q))
        offsets.append(offsets[-1]+d)
    return offsets

def strip(frames):
    # Choose a native midpoint with enough shared rows on both sides of
    # the gesture. This avoids accumulating small registration errors.
    offsets=trajectory(frames)
    layers=frames[0].copy();height=0
    keep=[0]
    for goal in [370.,750.,1010.]:
        pick=int(np.argmin(np.abs(np.array(offsets)-goal)))
        if offsets[pick]-offsets[keep[-1]]>115. and offsets[-1]-offsets[pick]>105.:keep.append(pick)
    keep.append(len(frames)-1)
    for prev,n in zip(keep,keep[1:]):
        image=frames[n]
        d,q=registered(frames[prev],image,291,539)
        if q<.78 or abs(offsets[n]-offsets[prev]-d)>10:
            d=offsets[n]-offsets[prev]
        y=height+round(d)
        cut=round((height+1170+y+298)/2.)
        assert y+246<cut<height+1170,(y,cut,height)
        layers=np.vstack([layers[:cut],image[cut-y:]])
        height=y
    print('Native Settings scroll',round(offsets[-1],2),height,keep,flush=True)
    assert 470<height<1500
    return layers

def privacy(stream):
    source=iter(stream)
    for _ in range(150):yield next(source)
    frames=[next(source) for _ in range(70)]
    fixed=frames[0][:229]
    alpha=np.float32(sm((229.-np.arange(229)[:,None])/34.))*np.ones((1,780),'f')
    panorama=strip(frames)
    for i in range(150,220):
        t=(i-150.)/69.
        z=.5*(1.-np.cos(t*np.pi))+.062*np.sin(t*np.pi)**3
        a=(len(panorama)-1170)*z
        h=int(a)
        f=panorama[h:h+1170].copy()
        if a>h and h+1170<len(panorama):f=cv.addWeighted(f,1.-(a-h),panorama[h+1:h+1171],a-h,0.)
        f[:229]=cv.blendLinear(fixed,f[:229],alpha,1.-alpha)
        yield f
    for i,f in enumerate(source,220):
        if i<270:
            m=alpha*np.float32(.98*sm((270.-i)/5.))
            f[:229]=cv.blendLinear(fixed,f[:229],m,1.-m)
        yield f
