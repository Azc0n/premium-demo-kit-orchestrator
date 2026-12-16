"""Separate the two native Quick Replies states during a filter and send."""
import numpy as np
import cv2 as cv
from export import smooth

def ramp(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)

def draw(f,top,pane,strength):
    h,w=pane.shape[:2]
    area=f[top:top+h,162:162+w]
    y,x=np.ogrid[:h,:w]
    d=np.hypot(np.maximum(0.,54.-y),np.maximum(0.,54.-np.minimum(x,w-x-1)))
    mask=ramp((53.-d)/3.)*ramp((1663.-top-y)/6.)*strength
    area[:]=np.rint(area+(pane.astype('f')-area)*mask[...,None]).astype('u1')

def filter_list(e,i,f):
    # Measured top tangents. The complete native list first dissolves into
    # clear material. Its selected row appears only after the old ink leaves.
    track=(364,364,407,494,617,748,869,980,1074,1157,1224,1280,1319,1346)
    top=track[i-179]
    h=1663-top
    bar=e.still(202)[1365:1638,162:1182]
    blank=e.still(188)[1476:1555,275:1012]
    clear=cv.resize(blank,(1020,h),interpolation=cv.INTER_LINEAR)
    cell=clear.copy()
    cell[:273]=bar
    strength=smooth((i-178)/5.)*smooth((193-i)/5.)
    if i>182:
        amount=smooth((i-182)/3.)
        clear=cv.addWeighted(clear,1.-amount,cell,amount,0.)
    draw(f,top,clear,strength)
    return f

def slide(e,i,f):
    # Keep each native row at its original width while the glass travels
    # down behind the input. UIKit otherwise leaves two separate right edges.
    if i<400:
        top=(1366,1382,1411,1441,1477,1515,1560,1602,1640,1661)[i-298]
        base,orig=297,1365
    else:
        top=(930,933,970,1026,1090,1166,1248,1343,1435,1508,1570,1613)[i-448]
        base,orig=447,930
    h=1663-top
    if h<=0:return f
    pane=e.still(base)[orig:orig+h,162:1182]
    draw(f,top,pane,smooth(h/38.))
    if i in (305,459):
        # The last pixels slip beneath the translucent top of the composer.
        part=f[1634:1675,317:953]
        blur=cv.GaussianBlur(part,(0,0),6.2)
        y=np.arange(len(part),dtype='f')[:,None,None]
        weight=ramp(y/13.)*ramp((41.-y)/7.)
        part[:]=np.rint(part+(blur.astype('f')-part)*weight).astype('u1')
    return f

def polish(e,i,f):
    if 179<=i<=192:return filter_list(e,i,f)
    if 298<=i<=307 or 448<=i<=459:return slide(e,i,f)
    return f
