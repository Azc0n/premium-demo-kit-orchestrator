"""Preserve the three native instant-video controls until the dust animation."""
import numpy as np
import cv2 as cv
from export import smooth

def ramp(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)

def retain_controls(e,i,f):
    if 1070<i<1079:
        # Type and controls are already on their final pixels. Fade the
        # last traces of dust into the first exposure before the loop.
        t=smooth((i-1070.)/9.)
        return cv.addWeighted(f,1.-t,e.still(0),t,0.)
    if not 1011<=i<1040:return f
    # During snapshot creation the player momentarily changes the remaining
    # time to red, switches the ASR glass and omits the delivery stamp.
    first=e.still(1010)
    # Transfer the same color response to the live dust. Preserve its native
    # velocity, the timer glyphs and the light reflections in the video.
    zone=f[1120:1322,46:259]
    px=zone.astype('f')
    y,x=np.ogrid[1120:1322,46:259]
    fade=smooth((i-1012)/17.)
    red=ramp((px[...,0]-px[...,1]+4.)/74.)*ramp((px[...,0]-px[...,2]+12.)/77.)
    shade=ramp((130.-px[...,1])/73.)*ramp((195.-x)/76.)*ramp((y-1201.+22.*fade)/23.)
    area=ramp((y-1212.+88.*fade)/14.)*ramp((1304.-y)/12.)
    matte=np.maximum(red,shade)*area
    matte*=ramp((249.-x)/19.)*ramp((x-53.)/17.)
    tint=np.median(first[1227:1233,114:192],axis=(0,1)).astype('f')
    zone[:]=np.rint(px+(tint-px)*matte[...,None]).astype('u1')
    # At the snapshot instant all three targets are stationary. Their
    # native silhouette is exact before the first particles are emitted.
    if i<=1016:
        t=smooth((1017.-i)/4.)
        box=np.s_[1222:1280,89:227]
        zone=f[box]
        zone[:]=np.rint(zone+(first[box].astype('f')-zone)*t).astype('u1')
    if i<=1024:
        # The same physical particle field drives the alpha of the adjacent
        # delivery label. Sample the interior of the real ASR button.
        asr=f[1198:1269,669:744].astype('f')
        erosion=ramp((np.abs(asr[...,1]-200.)-5.)/17.)
        erosion=np.hstack((erosion,erosion[:,::-1],erosion))
        for part,is_asr in ((np.s_[1180:1281,655:753],True),(np.s_[1221:1280,768:984],False)):
            img=f[part]
            amount=cv.resize(erosion,img.shape[1::-1],interpolation=cv.INTER_LINEAR)
            s=smooth((i-1013.)/6.)
            gate=(1.-s+s*amount)*smooth((1025.-i)/7.)
            if is_asr:
                gate*=smooth((1021.-i)/6.)
            img[:]=np.rint(img+(first[part].astype('f')-img)*gate[...,None]).astype('u1')
    return f
