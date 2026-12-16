"""Sweep across the native iOS read time cell. Measured at output frames 814–876."""
from functools import lru_cache
import numpy as np
import cv2 as cv

def ramp(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)

@lru_cache(1)
def window():
    # Outer radius and bottom divider measured at 3x in the context menu.
    x=np.arange(455,1165,dtype=np.float32)[None,:]+.5
    y=np.arange(753,899,dtype=np.float32)[:,None]+.5
    r=97.
    dx=np.maximum(np.abs(x-810.)-(354.-r),0.)
    dy=np.maximum(755.+r-y,0.)
    corner=ramp((r-np.hypot(dx,dy))/3.)*ramp((899.-y)/2.)
    return corner, x+(y-822.)*.568

def flicker_free_text(f,alpha):
    # Increase the weight of the actual SF glyphs without replacing them.
    row=f[785:860,570:1060]
    amt=np.clip((215.-row[...,1].astype('f'))/155.,0.,1.)
    stroke=cv.dilate(amt,cv.getStructuringElement(cv.MORPH_ELLIPSE,(5,5)))
    stroke=cv.GaussianBlur(stroke,(3,3),.55)*alpha*.59
    row[:]=np.minimum(row,np.rint(247.*(1.-stroke[...,None]))).astype(np.uint8)

def polish(edit,i,f):
    if i==131:
        a,b=(edit.timeline.still(0,n) for n in (130,132))
        return cv.addWeighted(a,.57,b,.43,0)
    if 675<i<688:
        # Contact state on the existing Message button. The down stroke
        # finishes at the tap, just before the real profile transition.
        y,x=np.ogrid[1320:1513,45:258]
        cover=ramp((75.-np.hypot(x-154.,y-1427.))/12.)
        amount=cover*ramp((i-675)/8.)*ramp((688-i)/5.)*.15
        area=f[1320:1513,45:258]
        area[:]=np.rint(area*(1.-amount[...,None])).astype('u1')
    if 698<=i<=722:
        from chat_transition import extend_wall
        return extend_wall(f,edit.timeline.still(1,729))
    if i in (723,724):
        # One dropped TGS tick coincides with the end of the navigation.
        # Only the two sticker fields share the missing step. Retain the
        # actual navigation, wallpaper, read-time label and caption pixels.
        a,b=(edit.timeline.still(1,n) for n in (722,725))
        phase=(i-722)/3.
        for box in (np.s_[341:842,570:1152],np.s_[1007:1517,43:661]):
            f[box]=inbetween(a[box],b[box],phase)
        return f
    if 806<i<882:
        flicker_free_text(f,ramp((i-806)/11)*ramp((882-i)/10))
        # Curved leading edge follows normalized positions from the hand example.
        alpha,axis=window()
        x=np.interp(i,[810,820,825,830,835,840,845,850,855,860,865,870,876],
                    [55,112,126,143,164,192,226,269,311,347,374,397,421])
        cover=ramp((axis-x*3+12)/16)*ramp(((x+65)*3-axis+11)/16)
        sweep=(alpha*cover*ramp((i-811)/7)*ramp((877-i)/5))[...,None]
        row=f[753:899,455:1165]
        row[:]=np.rint(row*(1.-sweep*np.float32([.191,.081,.184]))).astype(np.uint8)
    return f

def inbetween(a,b,phase):
    h,w=a.shape[:2]
    first,second=[cv.cvtColor(cv.resize(t,(w//2,h//2),interpolation=cv.INTER_AREA),cv.COLOR_RGB2GRAY) for t in (a,b)]
    def shift(src,begin,end,step):
        algo=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
        algo.setFinestScale(0)
        field=cv.resize(algo.calc(begin,end,None),(w,h))
        field*=-step*2.
        field[:,:,0]+=np.arange(w,dtype='f')
        field[:,:,1]+=np.arange(h,dtype='f')[:,None]
        return cv.remap(src,field,None,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    return cv.addWeighted(shift(a,first,second,phase),1.-phase,shift(b,second,first,1.-phase),phase,0.)
