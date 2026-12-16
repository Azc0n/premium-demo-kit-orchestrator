"""Frost the band above the floating header while preserving the system glyphs."""
import cv2 as cv
import numpy as np
from edits import ease


def status(e,f,light=True,strength=1.,ink=None):
    if strength<=0:return f
    if not hasattr(e,'system_matte'):
        old=e.still(0)[:110].astype('f')
        if not light:old=255.-old
        value=old.mean(-1)
        ground=cv.morphologyEx(value,cv.MORPH_OPEN,np.ones((16,16),np.uint8))
        alpha=np.clip((value-ground-2.)/np.maximum(252.-ground,1.),0.,1.)
        alpha[:32]=alpha[67:]=0.
        alpha[:,133:665]=0.
        alpha[:,:50]=alpha[:,734:]=0.
        e.system_matte=alpha[...,None]
        e.system_valid=1.-cv.dilate(np.float32(alpha>.018),np.ones((5,5),np.uint8))
        k=ease((109.-np.arange(110))/6.)
        e.system_ramp=np.float32(k[:,None,None])
    valid=e.system_valid
    rgba=np.dstack([f[:110].astype('f')*valid[:,:,None],valid])
    small=cv.resize(rgba,(130,18),interpolation=cv.INTER_AREA)
    small=cv.GaussianBlur(small,(0,0),5.25)
    soft=small[:,:,:3]/np.maximum(.001,small[:,:,3:])
    soft=cv.resize(soft,(780,110),interpolation=cv.INTER_CUBIC)
    plate=soft+(float(ink if ink is not None else (255 if light else 0))-soft)*e.system_matte
    out=f.copy()
    dest=out[:110]
    dest[:]=np.clip(.5+dest+(plate-dest)*(strength*e.system_ramp),0.,255.).astype('u1')
    return out


def change_ink(e,i,f):
    # During a change of status bar style, the Android transition animates
    # both the wallpaper exposure and the glyph tint. Preserve the native
    # glyph at the crossover, where the two ramps otherwise cancel out.
    if e.key=='emoji_status':
        spans=((56,58,61,1.),(108,111,114,-1.),(222,224,227,1.),(441,444,446,-1.))
        ref=0
    else:
        spans=((56,58,61,-1.),(465,468,470,1.))
        ref=75
    for start,cross,stop,direction in spans:
        if not start<=i<=stop:continue
        if not hasattr(e,'clock_glyphs'):
            clean=e.still(ref)
            e.clock_glyphs=[]
            for a,b in ((48,132),(662,705),(705,735)):
                roi=clean[32:68,a:b].astype('f').mean(2)
                gray=np.median(roi)
                mask=np.clip((gray-roi-3.)/(gray-99.),0.,1.)
                e.clock_glyphs.append((a,b,mask))
        f=f.copy()
        sign=direction if i>=cross else -direction
        for a,b,mask in e.clock_glyphs:
            piece=f[32:68,a:b]
            y=piece.astype('f').mean(2)
            contrast=np.median(y[mask>.9])-np.median(y[mask<.03])
            delta=max(0.,50.-contrast*sign)*sign
            piece[:]=np.clip(.5+piece+mask[...,None]*delta,0.,255.).astype('u1')
        return f
    return f
