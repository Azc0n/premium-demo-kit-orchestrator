"""Keep the native heart overlay independent of the arriving chat bubble."""
from functools import lru_cache

import cv2 as cv
import numpy as np

from paper8 import distance
from travel import combine,ramp,translate


@lru_cache(1)
def underlay(e):
    # During the earlier hold the very same letters are visible without
    # the hearts. Use intact samples from this take where a heart moves
    # off a glyph. Suppress the transient rainbow from the previous tap.
    stills=[]
    for i,f in enumerate(e.src.frames(e.crop,779,119),779):
        if i%7==1:stills.append(f[:1280].copy())
    med=np.empty_like(stills[0])
    for y in range(0,1280,80):
        med[y:y+80]=np.median(np.stack([a[y:y+80]for a in stills]),axis=0).astype('u1')
    body=np.stack([a[788:1280,141:915]for a in stills])
    reference=med[788:1280,141:915]
    # Antialiased text on the two bubble fills follows a family of
    # similar colours. Prefer exposed samples closest to these fills.
    color=np.where(np.arange(len(reference))[:,None,None]<235.,
                   np.asarray([225.,252.,207.]),np.asarray([251.,251.,251.])).astype('f')
    normalized=body.astype('f')/color[None]
    error=normalized.max(3)-normalized.min(3)+.072*np.abs(body.astype('f')-reference[None]).mean(3)/255.
    closest=error.argmin(0)
    tile=np.take_along_axis(body,closest[None,...,None],axis=0)[0]
    med[792:1279,141:915]=tile[4:-1]
    return med


def marks(im):
    hsv=cv.cvtColor(im,cv.COLOR_RGB2HSV)
    key=cv.inRange(hsv,(154,117,95),(179,255,255))
    key=cv.morphologyEx(key,cv.MORPH_CLOSE,np.ones((7,7),'u1'))
    contours=cv.findContours(key,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
    out=np.zeros_like(key)
    for c in contours:
        x,y,w,h=cv.boundingRect(c)
        a=cv.contourArea(c)
        if w>24 and h>24 and a>465 and a>w*h*.27:
            cv.drawContours(out,[c],0,1,-1)
    weak=cv.inRange(hsv,(153,70,145),(179,255,255))
    near=cv.dilate(out,np.ones((31,31),'u1'))
    whole=(weak & near)>0
    out[whole]=1
    out=cv.morphologyEx(out,cv.MORPH_CLOSE,np.ones((13,13),'u1'))
    contours=cv.findContours(out,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
    cv.drawContours(out,contours,-1,1,-1)
    return out


def restore(e,f,out,i,dy,paper):
    # End of the white and green bubbles inside the uncorrected chat.
    white=(1272,1238,1194,1112,1043,965,898,778,744,687,632,610,592,579,569,566,556,553,546)[i-899]
    y,x=np.ogrid[:1809,:1206]
    limit=white+max(0,dy)
    static=np.maximum(ramp((x-947.)/7.)*ramp((y-limit+238.)/13.),ramp((x-755.)/10.)*ramp((y-limit-3.)/5.))
    static*=ramp((1198.-y)/24.)
    out=combine(f,out,static)
    if abs(dy)<3 or i in (899,909):return out
    # Restore the capture's overlay at its own clock. When a heart
    # crosses a letter, reveal only the thin, newly uncovered strip.
    med=underlay(e)
    mask=marks(f)
    # Ignore particles which already overlap the circular video itself.
    _,labels,areas,_=cv.connectedComponentsWithStats(mask)
    use=(areas[:,1]>347)&(areas[:,1]+areas[:,3]<white+4)&(areas[:,0]<900)
    mask=use[labels].astype('u1')
    if i in (901,902,903,904,905):
        hue=cv.cvtColor(f,cv.COLOR_RGB2HSV)
        ring=cv.inRange(hue,(154,42,122),(179,255,255))>0
        mask[(x>=912)&(x<1058)&(y>=764)&(y<=912)&ring]=1
    hsv=cv.cvtColor(f,cv.COLOR_RGB2HSV)
    rose=cv.inRange(hsv,(145,100,101),(179,255,255))>0
    gloss=(f[:,:,2]>207)&(f[:,:,1]>174)&(cv.erode(mask,np.ones((22,22),'u1'))>0)
    matte=cv.morphologyEx(((rose|gloss)&(mask>0)).astype('u1'),cv.MORPH_CLOSE,np.ones((3,3),'u1'))
    matte[(x>911)&(mask>0)]=1
    matte=cv.morphologyEx(matte,cv.MORPH_OPEN,np.ones((3,3),'u1'))
    matte=cv.morphologyEx(matte,cv.MORPH_CLOSE,np.ones((11,11),'u1'))
    contours=cv.findContours(matte,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
    for c in contours:
        if cv.boundingRect(c)[0]<903:cv.drawContours(matte,[c],0,1,-1)
    # Discard tiny chroma fringes outside the selected stickers.
    _,labels,areas,_=cv.connectedComponentsWithStats(matte)
    keep=areas[:,4]>360
    keep[0]=False
    matte=keep[labels].astype('u1')
    alpha=cv.GaussianBlur(matte.astype('f'),(5,5),.8)
    erased=cv.GaussianBlur(cv.dilate(mask,np.ones((5,5),'u1')).astype('f'),(7,7),1.)
    clear=translate(erased,dy)*(1.-static)
    y0=1277-white-dy
    guide=paper.copy()
    lo=334
    end=white+dy
    guide[lo:end]=med[lo+y0:end+y0]
    be=distance(guide[lo:end],paper[lo+y0:end+y0])<=23
    guide[lo:end][be]=paper[lo:end][be]
    gap=((y+y0>=1020)&(y+y0<1040))|((x<180)&(y+y0<1040))
    guide[gap]=paper[gap]
    out=combine(guide,out,clear)
    return combine(f,out,alpha)
