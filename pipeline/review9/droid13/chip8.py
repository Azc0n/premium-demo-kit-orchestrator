"""Keep the small native reaction counters legible against the blue buttons."""
import cv2 as cv
import numpy as np
from edits import ease,lead
from anchor8 import EXPAND


def tone(out,left,top,right,amount=1.):
    # Isolate the client's blue accent and its anti-aliased pixels. The
    # gradients on the skins, stickers and light button tint stay unchanged.
    start=max(202,int(top)-6)
    end=min(1170,int(top)+56)
    if start>=end or amount<=0.:return
    section=out[start:end,left:right]
    f=section.astype('f')
    r,g,b=cv.split(f)
    chroma=b-r
    k=ease((31.-np.abs(g-r-.578*chroma))/23.)
    k*=np.clip((chroma-32.)/167.,0.,1.)*amount
    section[:]=np.clip(.5+f-k[...,None]*np.float32([20.,29.,12.]),0.,255.).astype('u1')


def row(frame,y,amount=1.):
    for x in (193,308):
        tone(frame,x,y,x+38,amount)


def apply(i,f):
    # Register the active rows to the same camera paths as anchor8.
    if i<=441:height=0.
    elif i<=480:height=784.52*(.5-.5*np.cos((i-441.)/39.*np.pi))
    elif i<960:height=784.52
    else:height=784.52-842.72*lead((i-960.)/59.)+58.2*ease((i-1001.)/14.)
    if 345<=i<=460:
        y=504.-height+np.interp(i,[345,350,356],[45.,14.,0.])
        tone(f,128,y,230,ease((i-344.)/5.))
    y=1144.-height
    amount=1.-ease((i-495.)/11.)*ease((800.-i)/8.)
    row(f,y,amount)
    row(f,y+272.,amount)
    if i>=793:
        a=ease((i-793.)/7.)
        tone(f,358,y+272.,474,a)
        tone(f,528,y+272.,569,a)
        tone(f,629,y+272.,671,a)
        if i>=855:row(f,y+330.,a)
    if i>464:
        # Michael's independent row progresses by the height of the two
        # reply lines. Restrict the grade to the counter area throughout.
        offset=float(EXPAND[0]-EXPAND[max(0,min(i-829,len(EXPAND)-1))])
        row(f,y+488.+offset)
    return f
