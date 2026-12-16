"""Present the two native reaction popovers without the Android dimmer jump."""
import cv2 as cv
import numpy as np
from edits import ease, mix
from frost8 import popup_surfaces
from glass8 import status
import picker8, anchor8, frost8, withdraw8, chip8


def opening(e,i,f,start,offset):
    t=i-start
    if t==0:
        e.backplate=f.copy()
        return f
    old=e.backplate
    # The two messages lie at slightly different heights under the chat header.
    positions=((58,188+offset,259,476+offset,13,(171,192+offset),0,.31),
               (18,130+offset,322,179+offset,25,(169,156+offset),0,.45))
    phase=min(t/19.,1.)
    p=1.+(phase-1.)**2*(2.1*(phase-1.)+1.1)
    dim=1.-.174*ease(t/10.)
    work=cv.convertScaleAbs(old,alpha=dim)
    # The lower sticker and message continue playing through the reveal.
    y,x=np.ogrid[:1170,:780]
    low=(480.+offset)*780./402.
    free=ease((y-low)/35.)
    old_level=float(old[941:984,739:773].mean())
    level=float(f[941:984,739:773].mean())
    gain=old_level/max(level,1.)*dim
    l=int(low)
    cut=work[l:]
    below=f[l:].astype('f')*gain
    cut[:]=np.clip(.5+cut+(below-cut)*free[l:,:,None],0.,255.).astype('u1')
    popup_surfaces(work,e.still(start+28),780./402.,t,p,positions)
    return mix(work,f,ease((t-12.)/7.))


def apply(e,i,f):
    f=picker8.apply(e,i,f)
    f=anchor8.apply(e,i,f)
    f=frost8.menu(e,i,f)
    if 342<=i<=356 or 792<=i<=804:f=withdraw8.apply(e,i,f)
    if 35<=i<54:f=opening(e,i,f,35,-24.4)
    if 495<=i<514:f=opening(e,i,f,495,0.)
    # Expanded palettes extend into the clock band. Keep their actual
    # tab icons sharp, while retaining frost everywhere above that edge.
    f=chip8.apply(i,f)
    cover=ease((i-119.)/10.)*ease((353.-i)/12.)+ease((i-620.)/16.)*ease((810.-i)/16.)
    glass=status(e,f,light=False)
    if cover>0:return frost8.rail(f,glass,cover)
    return glass
