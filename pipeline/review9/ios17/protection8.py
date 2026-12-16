"""Keep the profile bio diffused under the moving iOS sharing menu."""
import numpy as np
import cv2 as cv
from export import smooth

def ramp(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)

def remove_bio(edit,i,f):
    # Native glass on the transitioning profile temporarily exposes the
    # earlier bio. Recover its contribution from the unoccluded bio itself.
    sample={95:(743,65),96:(666,42),97:(604,27),98:(558,19),99:(514,12),
            100:(506,10),101:(490,6),177:(457,8),178:(461,17),
            179:(484,46),180:(484,46)}
    if i not in sample:return f
    x,density=sample[i]
    box=np.s_[1542:1599,x:1040]
    area=f[box]
    src=edit.still(80)[box].astype('f')
    dark=np.clip((251.-src)/251.,0.,1.)
    y,xx=np.ogrid[1542:1599,x:1040]
    padding=np.maximum(y-1551.,0.)*1.76 if i==95 else 0.
    gate=ramp((xx-x-padding)/2.5)*ramp((1599.-y)/5.)
    if i==95:gate*=ramp((1060.-xx-(y-1542.)*.43)/4.)
    attenuation=ramp((area[...,1].astype('f')-68)/111.)
    gain=density*gate*attenuation
    area[:]=np.minimum(255.,np.rint(area+dark*gain[...,None])).astype('u1')
    return f

def sheet(edit,i,f):
    if not 306<=i<=309:return f
    # Continue the photographed lip to the end of its measured ease-out.
    # Native snapshot removal happens at y=1447, with 120 pt still visible.
    y=(1585,1693,1765,1800)[i-306]
    h=1809-y
    at=edit.still(305)[1447:1447+h]
    yy,x=np.ogrid[:h,:1206]
    edge=np.hypot(np.maximum(0.,96.-np.minimum(x,1205-x)),np.maximum(0.,96.-yy))
    weight=ramp((96.-edge)/2.7).astype('f')
    # The sheet's darkening mask and the timing of its release must agree.
    attenuation=(.092,.047,.017,.004)[i-306]
    f[:]=np.rint(f.astype('f')*(1.-attenuation)).astype('u1')
    region=f[y:]
    region[:]=np.rint(region+(at.astype('f')-region)*weight[...,None]).astype('u1')
    return f

def polish(edit,i,f):
    if 306<=i<=309:return sheet(edit,i,f)
    if i==179:return close_mid(edit,f)
    return remove_bio(edit,i,f)

def close_mid(e,f):
    # One duplicate animation step in just the menu layer. Follow the rows
    # independently of the continuous profile and the rising sheet.
    from glass import soften
    y,x=np.ogrid[901:1809,398:1182]
    inside=np.hypot(np.maximum(0.,np.abs(x-802.)-238.),np.maximum(0.,1089.-y))
    alpha=ramp((94.-inside)/3.).astype('f')
    crop=e.still(176)[954:1809,456:1134]
    part=cv.resize(crop,(664,843),interpolation=cv.INTER_AREA)
    mat=np.float32([[1.,0.,-72.],[0.,1.,-94.]])
    front=cv.warpAffine(part,mat,(784,908),flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP,borderMode=cv.BORDER_REPLICATE)
    foreground=soften(front,2.5)
    front=foreground.astype('f')
    backing=f[901:1809,398:1182]
    backing[:]=np.rint(backing+(front-backing)*alpha[...,None]).astype('u1')
    return f
