"""Anchor the returning channel poll to the original localized poll.

The second copy in the Android history has an extra sender line, and can
receive a fresh autoplay tick as the loop closes. Keep the first copy on
its own registered scroll path, so no glyph dissolves into another glyph.
"""
import cv2 as cv
import numpy as np

def first_row(f):
    return int(np.flatnonzero((f[:185,61:520].min(2)>208).mean(1)>.79)[0])

def smooth(t):
    t=min(1.,max(0.,t))
    return t*t*(3.-2.*t)

def locate(img,first):
    # Register the question and options, ignoring sender and corner radius.
    template=cv.cvtColor(first[81:199,40:526],cv.COLOR_RGB2GRAY)
    area=cv.cvtColor(img[:,40:526],cv.COLOR_RGB2GRAY)
    _,conf,_,(_,y)=cv.minMaxLoc(cv.matchTemplate(area,template,cv.TM_CCOEFF_NORMED))
    if conf<.70:raise ValueError(('poll question',conf))
    pos=y-81
    edge=(img[:,45:572].min(2)>199).mean(1)
    return next(z for z in range(max(0,pos-48),min(1170,pos+48)) if edge[z]>.73)

def layers(home):
    # Use the same supplied wallpaper and screen crop as the emulator,
    # preserving its colour conversion in the translucent gaps.
    from pathlib import Path
    folder=Path(__file__).resolve().parents[3]
    raw=cv.imread(str(folder/'pipeline/clips/no_ads/assets/bg4/Gaming.png'))
    bg=cv.resize(raw,(782,1696),interpolation=cv.INTER_AREA)[526:,1:781,::-1].copy()
    clean=np.zeros((1170,780),bool)
    clean[:18]=True
    clean[:976,748:]=True
    clean[:976,:14]=True
    clean[:420,621:]=True
    x=np.c_[bg[clean],np.ones(clean.sum())]
    y=home[clean]
    valid=np.max(np.abs(x[:,:3]-y),axis=1)<45.
    for tolerance in (15.,8.,6.):
        matrix=np.linalg.lstsq(x[valid],y[valid],rcond=None)[0]
        valid=(abs(np.einsum('ij,jk->ik',x,matrix)-y).max(1)<tolerance)
    if valid.mean()<.50:raise ValueError('unregistered channel wallpaper')
    plate=cv.transform(bg,matrix.T.astype('f'))
    change=cv.absdiff(home,plate).max(2)
    opaque=cv.dilate(np.uint8(change>31),np.ones((5,5),'u1'))
    return plate,cv.GaussianBlur(opaque.astype('f'),(5,5),.8)[:,:,None]

def bring_back(home,frames,local):
    from scroll import trajectory
    path=trajectory(frames)
    anchor=245-225
    top=locate(frames[anchor],home)
    home_y=first_row(home)
    native=top+path[anchor]-path
    span=path[-1]-path[anchor]
    final_y=home_y+(top-home_y)*(path[-1]-path)/span
    # The toolbar is never part of the list. The home indicator and
    # two glass controls are the ones from the opening capture.
    hold=home.copy()
    plate,matte=layers(home)
    for i,frame in enumerate(frames):
        if i<13:yield frame;continue
        offset=max(0,round(final_y[i]-home_y))
        pos=home_y+offset
        if pos>=1008:yield frame;continue
        if i>=len(frames)-5 or pos<=home_y:
            yield hold.copy();continue
        upper=max(0,min(pos-4,round(native[i])-12))
        out=frame.copy()
        # Only the narrow strip around a rounded top edge can expose
        # wallpaper as two different native poll heights are reconciled.
        if upper<pos:
            out[upper:pos]=plate[upper:pos]
        a=matte[home_y:1008-offset]
        out[pos:1008]=np.uint8(.5+home[home_y:1008-offset]*a+plate[pos:1008]*(1-a))
        # Retain material under the controls, then settle into the exact
        # opening still before the next movie tick. Never mix visible type.
        a=smooth((i-22)/20.)
        out[1008:]=cv.addWeighted(frame[1008:],1.-a,home[1008:],a,0.)
        yield out
    local['poll']=[int(top),home_y,round(float(span))]
