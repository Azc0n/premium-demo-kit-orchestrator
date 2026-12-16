"""Keep one glass header while the three native business chats crossfade."""
from functools import lru_cache
import cv2 as cv
import numpy as np
from travel import combine,ramp,translate

box=np.s_[151:381,290:922]
title=np.s_[56:117,79:544]

@lru_cache(1)
def rim():
    y,x=np.ogrid[:230,:632]
    return ramp(np.minimum(x,631.-x)/22.)*ramp(np.minimum(y,229.-y)/12.)

def separate(plate):
    # The two unprinted baselines above and below the business name
    # describe the native glass fill. Keep the second line intact.
    f=plate.copy()
    src=plate[title]
    upper=plate[53:56,79:544].mean(axis=0,dtype='f')
    lower=plate[117:119,79:544].mean(axis=0,dtype='f')
    t=(np.arange(61,dtype='f')[:,None,None]+2.)/63.
    fill=cv.GaussianBlur((1.-t)*upper+t*lower,(19,3),4.)
    y,x=np.ogrid[:61,:465]
    inside=ramp(np.minimum(x,464.-x)/7.)*ramp(np.minimum(y,60.-y)/3.)
    clean=combine(np.rint(fill).astype('u1'),src,inside)
    f[title]=clean
    return f,src.astype('f')-clean.astype('f')

@lru_cache(4)
def still(e,index):
    return e.still(index)[box].copy()

def title_at(e,i,f):
    center=next((c for c in (131,312,493) if -17<=i-c<=19),None)
    if center is None:return f
    d=i-center
    before=still(e,center-19)
    after=still(e,center+24)
    # Measure the actual wallpaper transition below the glass, rather
    # than assume a fixed duration or alter the avatar's native timing.
    dark=before[206:].astype('f')
    delta=after[206:]-dark
    w=np.clip(np.sum((f[box][206:]-dark)*delta)/np.sum(delta*delta),0.,1.)
    if center==131:
        # The original animated hand turns as Napoli arrives. Sample
        # that region from the live take until the transition is done.
        after=after.copy()
        hand=f[box] if i>=141 else still(e,141)
        after[53:118,456:542]=hand[53:118,456:542]
    left,old=separate(before)
    right,new=separate(after)
    panel=cv.addWeighted(left,1.-float(w),right,float(w),0.)
    phase=float(ramp(np.clip(abs(d)/11.,0.,1.)))
    field=np.zeros_like(panel,dtype='f')
    field[title]=old if d<0 else new
    if phase<1.:
        amount=(1.-phase)
        field=translate(field,dy=amount*(-6. if d<0 else 6.))
        field=cv.GaussianBlur(field,(15,15),max(.01,amount*3.2))
    exposed=np.clip(np.rint(panel.astype('f')+phase*field),0.,255.).astype('u1')
    opacity=ramp((d+17.)/4.)*ramp((19.-d)/3.)
    f[box]=combine(exposed,f[box],rim()*opacity)
    return f
