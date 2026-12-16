"""Restore contrast of the real profile subtitle on all three chosen colours."""
import cv2 as cv
import numpy as np
from glass8 import status
from edits import ease


def palette(e,i,f):
    # Native transitions cross the largest hue interval in one display
    # tick. Keep the original, individually drawn cards but resample the
    # interval in colour space over the twelve frames following contact.
    for start in (241,295,350):
        if not start<i<start+12:continue
        if i==start+1:
            e.sequence=[v[:650].copy() for v in e.src.frames(e.geo.crop,start,13)]
            samples=np.array([v[82:95,127:165].mean((0,1)) for v in e.sequence])
            delta=samples[-1]-samples[0]
            raw=(samples-samples[0])@delta/(delta@delta)
            e.hues=np.maximum.accumulate(np.clip(raw,0.,1.))
        k=ease((i-start)/12.)
        b=min(12,int(np.searchsorted(e.hues,k)))
        a=max(0,b-1)
        q=(k-e.hues[a])/max(.00001,e.hues[b]-e.hues[a])
        f=f.copy()
        f[:650]=cv.addWeighted(e.sequence[a],1.-q,e.sequence[b],q,0.)
    return f


def wave(e,i,f,offset):
    # The app loads the original Waving Hand after first displaying the
    # profile. Preload that same TGS until live playback reaches its opacity.
    from rlottie_python import LottieAnimation
    from emoji8 import assets
    if offset+458>=780:return
    if not hasattr(e,'wave'):
        e.wave=LottieAnimation.from_tgs(str(assets(e)/'ce/RestrictedEmoji-160.tgs'))
        e.wave_frames={}
    index=max(0,i-241)
    if index not in e.wave_frames:
        obj=e.wave.render_pillow_frame(index,width=208,height=208)
        rgba=np.asarray(obj).astype('f')/255.
        rgba[:,:,:3]*=rgba[:,:,3:4]
        tile=cv.resize(rgba,(52,52),interpolation=cv.INTER_AREA)
        e.wave_frames[index]=cv.GaussianBlur(tile,(5,5),.82)
    dest=f[385:437,458+offset:510+offset]
    source=e.wave_frames[index][:,:dest.shape[1]]
    opacity=1.-ease((i-252.)/2.)
    dest[:]=np.uint8(.5+dest+(255.*source[:,:,:3]-source[:,:,3:4]*dest)*opacity)


def apply(e,i,layer):
    if i<49 or i>=404:
        blend=ease((49.-i)/19.) if i<49 else ease((i-404.)/8.)
        layer=status(e,layer,light=False,strength=blend)
    if not 208<=i<=405:return layer
    phases=e.fix.__globals__
    if i<235:
        x=round(phases['PUSH'][i-207]*780./402.)
    elif i>=379:
        x=round(phases['POP'][i-378]*780./402.)
    else:x=0
    if 0<x<780:layer=header(e,i,layer,x)
    import peer9
    layer=peer9.remove(e,i,palette(e,i,layer),x)
    start=350+x
    if start>=780:return layer
    if not hasattr(e,'subtitle'):
        # This part of the red card has uniform colour. Extract the glyph
        # alpha from its more legible channel, retaining original spacing.
        ref=e.still(267)[438:467,350:431,0].astype('f')
        edge=(ref[:,:2].mean(1)+ref[:,-2:].mean(1))*.5
        mask=np.clip((ref-edge[:,None]-2.)/20.,0.,1.)
        e.subtitle=mask[...,None]*.64
    a=layer.copy()
    if i<=253:wave(e,i,a,x)
    area=a[438:467,start:start+81]
    ink=e.subtitle[:,:area.shape[1]]
    area[:]=np.uint8(.5+area+(255.-area)*ink)
    return a


def header(e,i,f,split):
    # A page slide changes the pair of background colours under individual
    # status icons. Keep the dark and light glyphs on their own sides of
    # the moving page edge. Blending two ink colours over one another
    # makes the time disappear halfway across the display.
    phase=e.fix.__globals__
    a,b=(415,378) if i>=379 else (207,235)
    old,dark=phase['_top'](e,a)
    new,light=phase['_top'](e,b)
    p=1.-split/780.
    offset=round(780.*p*.245)
    width=min(split,21)
    f=f.copy()
    band=f[:len(old)]
    left=old[:,offset:offset+split]*(1.-.29*p)
    if width:
        left[:,-width:]*=1.-.14*np.linspace(0.,1.,width,dtype='f')[None,:,None]**2
    band[:,:split]=np.uint8(.5+left+(18.*p-left)*dark[:,:split])
    right=new[:,:780-split].astype('f')
    band[:,split:]=np.uint8(.5+right+(255.-right)*light[:,split:])
    return f
