"""Mask all five native expiry options to the growing menu, below the live duck."""
import cv2 as cv
import numpy as np
from edits import ease,mix
from emoji8 import assets
from status8 import defocus
from rlottie_python import LottieAnimation


# Pose and size match the captured TGS, measured on the wing and books.
# During entry it moves slightly right and up to clear the first two lines.
GO=((636,669,64),(621,636,82),(606,592,102),(594,535,126),(581,468,154),
    (567,405,174),(551,355,194),(532,321,210),(508,297,230),(481,280,238),
    (457,267,248),(441,255,258),(430,245,270),(422,237,276),(416,230,282),
    (412,222,286),(408,216,292),(403,210,298),(400,203,300))
BACK=((391,186,306),(396,199,292),(402,213,276),(410,233,252),
      (417,252,230),(426,277,204),(433,296,182),(441,312,162),
      (446,327,144),(451,340,130),(454,349,120),(460,361,108))


def init(e):
    e.scholar=LottieAnimation.from_tgs(str(assets(e)/'apacks/DuckEmoji/14-bird-6.tgs'))
    e.timer_card=e.still(465)[384:850,200:580].copy()
    e.under=e.still(440).copy()
    # Extend the live picker underneath the opaque list. This region is only
    # exposed as a defocused plate when the time choices retract.
    plate=e.still(513).copy()
    t=np.linspace(0.,1.,420,dtype='f')[None,:,None]
    plate[370:900,180:600]=np.uint8(plate[370:900,177:178]*(1.-t)+plate[370:900,603:604]*t+.5)
    clear=e.still(530).copy()
    clear[368:450,449:543]=clear[368:450,550:551]
    e.profile=clear
    plate[:372]=defocus(clear[:372],50.)
    e.exit=defocus(plate,13.)
    # The real wallpaper and the selected status are dimmed together.
    e.exit[:366]=defocus(clear[:366],47.)
    e.exit[360:885]=defocus(e.exit[360:885],26.)


def card(e,out,h):
    if h<.001:return
    yy,xx=np.ogrid[:466,:380]
    dx=np.maximum(abs(xx-189.5)-178.,0.)
    dy=np.maximum(abs(yy+.5-h*.5)-h*.5+12.,0.)
    matte=np.clip(12.5-np.hypot(dx,dy),0.,1.).astype('f')
    strength=ease(h/120.)
    # The text of a newly exposed row never straddles two backgrounds.
    ink=e.timer_card.copy()
    for j in range(5):
        a=round(93.2*j)
        b=round(93.2*(j+1))
        mask=ease((h-a-62.)/29.)*ease((h-60.)/156.)
        line=ink[a:b,14:346]
        line[:]=np.uint8(.5+255.-(255.-line)*mask)
    shadow=cv.GaussianBlur(np.pad(matte,((21,27),(24,24))),(0,0),5.)
    span=out[363:877,176:604]
    span[:]=np.uint8(.5+span*(1.-.19*strength*shadow[:,:,None]))
    dst=out[384:850,200:580]
    dst[:]=np.uint8(.5+dst+(ink.astype('f')-dst)*(matte*strength)[:,:,None])


def duck(e,out,i,pose):
    cx,cy,w=pose
    rgba=np.asarray(e.scholar.render_pillow_frame(max(0,i-441),width=480,height=480)).astype('f')
    rgba[:,:,:3]*=rgba[...,3:]/255.
    rgba=cv.resize(rgba,(w,w),interpolation=cv.INTER_AREA)
    l=cx-w//2
    t=cy-w//2
    dst=out[t:t+w,l:l+w]
    dst[:]=np.uint8(.5+rgba[:,:,:3]+dst*(1.-rgba[:,:,3:4]/255.))


def apply(e,i,f):
    if i==440:
        init(e)
        out=f.copy()
        out[640:715,607:674]=e.still(439)[640:715,607:674]
        return out
    if i<500:
        d=i-440
        b=ease(d/20.)
        k=float(np.clip((f[121:134,150:199].mean()-97.)/143.,0.,1.))
        blur=defocus(e.under,33.*b)
        out=mix(blur,e.exit,k)
        if d==1:
            part=out[359:491,179:601]
            y,x=np.ogrid[359:491,179:601]
            w=ease((183.-abs(x-390.))/17.)*ease((51.-abs(y-424.))/13.)
            part[:]=np.uint8(.5+part+(defocus(part,12.).astype('f')-part)*w[:,:,None])
        p=1.-(1.-min(d/11.,1.))**2
        card(e,out,466.*p)
        duck(e,out,i,GO[d-1])
        # Blend back to the native render after the last row is fully
        # revealed and before the hand animation settles.
        weight=ease((d-16.)/4.)
    else:
        d=i-513
        q=ease((d-.7)/12.)
        out=mix(e.exit,e.profile,q)
        qname=ease((d-8.)/5.)
        out[371:475,258:555]=mix(e.exit[371:475,258:555],e.profile[371:475,258:555],qname)
        card(e,out,466.*(1.-ease(d/10.)))
        duck(e,out,i,BACK[d-1])
        weight=ease((d-9.)/4.)
    z=ease((np.arange(110)-72.)/37.)[:,None,None]
    out[:110]=np.uint8(.5+f[:110]+(out[:110].astype('f')-f[:110])*z)
    return mix(out,f,weight)
