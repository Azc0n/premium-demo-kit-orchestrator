"""Keep the incoming channel preview clear of Show Original."""
import numpy as np
import cv2 as cv
from export import smooth

# The native leading avatar's center and diameter through the spring.
path=((253,200,109),(233,220,113),(214,237,119),(197,252,121),(181,265,123),
      (167,275,127),(155,285,127),(144,291,127),(135,297,126),(128,300,125),
      (121,302,125),(115,304,124),(111,304,124),(108,303,123),(105,302,121),
      (103,300,121),(102,299,119),(101,297,119),(101,295,118),(101,293,118),
      (102,290,117),(103,287,119),(103,285,119),(105,284,117),(105,282,117),
      (107,281,118),(108,279,118),(112,274,116),(123,256,109),(138,233,95),
      (158,203,83),(182,170,69))

def ramp(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)

def banner(e,i,f):
    cx,cy,h=path[i-213]
    k=smooth((i-213)/4.)*smooth((244-i)/4.)
    if k<=0.:return f
    # As the preview settles the top and bottom clearance is 2 pt.
    half=round(h*.808)
    oy=cy-half
    left=max(0,round((cx-101)*1.20))
    right=1206-left
    height=2*half
    width=right-left
    top=round(oy+(158.+(cy-287)*.16-oy)*k)
    new_h=round(height*(1.-.061*k))
    original=f[oy:oy+height,left:right].copy()
    src=original.astype('f')
    y,x=np.ogrid[:height,:width]
    r=59.
    bound=np.hypot(np.maximum(0.,r-np.minimum(x,width-x-1)),np.maximum(0.,r-np.minimum(y,height-y-1)))
    # Normalize the low-frequency color behind the real native glyphs.
    # Do not include the flag, title or message in the new blur kernel.
    inside=ramp((r-4.-bound)/6.).astype('f')
    intensity=src.mean(2)
    ink=ramp((202.-intensity)/58.)
    icon=ramp((.55*h-np.hypot(x+left-cx,y-half))/5.).astype('f')
    field=inside*(1.-np.maximum(ink,icon))
    reduced=cv.resize(np.dstack((src*field[...,None],field)),(width//8,height//8),interpolation=cv.INTER_AREA)
    layer=cv.resize(cv.GaussianBlur(reduced,(0,0),5.8),(width,height))
    pigment=np.clip(layer[...,:3]/np.maximum(layer[...,3:],.001),0.,255.)
    matte=inside*(1.-np.maximum(ink,icon))
    src=np.rint(src+(pigment-src)*matte[...,None]*k).astype('u1')
    aperture=ramp((r-bound)/3.).astype('f')
    mask=cv.resize(aperture,(width,new_h),interpolation=cv.INTER_LINEAR)
    layer=cv.resize(src,(width,new_h),interpolation=cv.INTER_AREA)
    # Recover the underlying app state from immediately before the alert.
    y=np.arange(142,455,dtype='f')
    area=f[142:455]
    old=e.still(201)[142:455]
    clean=old.copy()
    start=max(0,142-top)
    mask=mask[start:]
    layer=layer[start:]
    slot=clean[top+start-142:top-142+new_h,left:right]
    cv.blendLinear(layer,slot,mask,1.-mask,slot)
    t=ramp((y-142.)/11.)*ramp((455.-y)/13.)*k
    area[:]=np.rint(area+(clean.astype('f')-area)*t[:,None,None]).astype('u1')
    return f
