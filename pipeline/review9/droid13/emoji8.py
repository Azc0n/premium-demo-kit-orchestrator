"""Clearance for the oversized DuckEmoji and native frosted picker controls."""
from pathlib import Path
import cv2 as cv
import numpy as np
from rlottie_python import LottieAnimation
from edits import ease, mix


def assets(e):
    src=Path(e.src.path).parent
    if src.name=='out':src=src.parent
    return src/'assets'


def init(e):
    root=assets(e)
    # The display area is a bottom crop. This matches the captured pattern
    # within one RGB level and restores its hidden part underneath the sticker.
    base=cv.cvtColor(cv.imread(str(root/'review-bg/Unicorn.png')),cv.COLOR_BGR2RGB)
    e.unicorn=cv.resize(base,(782,1695),interpolation=cv.INTER_LINEAR)[525:1045,1:781].copy()
    tg=next((root/'telemoji').glob('32_*.tgs'))
    e.duck=LottieAnimation.from_tgs(str(tg))
    e.duckCache={}
    # Preserve the original gesture indicator. Its own opacity is sampled
    # from the unobstructed keyboard, independently from the sliding picker.
    strip=e.still(0)[1138:1155,275:504].astype('f')
    e.handle=np.minimum(strip/np.maximum(1.,strip[0:1]),1.)
    e.handle[:4]=e.handle[13:]=1.
    e.handle[:,:9]=e.handle[:,221:]=1.


def duck(e,f,frame,top,start,stop):
    # The original 180-frame animation runs 1:1. Add 36px of breathing
    # room so that the point of the sunglasses stays within the viewport.
    start=max(0,min(500,int(start)))
    stop=max(0,min(500,int(stop)))
    if stop<=start:return
    idx=frame%180
    x=25
    l,r=14,274
    f[start:stop,l:r]=e.unicorn[start:stop,l:r]
    size=236
    y=round(top)
    a,b=max(start,y),min(stop,y+size)
    if b<=a:return
    if idx not in e.duckCache:
        pic=e.duck.render_pillow_frame(idx,width=size*2,height=size*2)
        rgba=cv.resize(np.asarray(pic),(size,size),interpolation=cv.INTER_AREA)
        e.duckCache[idx]=rgba
    rgba=e.duckCache[idx][a-y:b-y].astype('f')
    field=f[a:b,x:x+size]
    field[:]=np.uint8(.5+field+(rgba[:,:,:3]-field)*(rgba[:,:,3:]/255.))


def frost(e,i,f):
    # Retain the native labels while the software keyboard moves over
    # the picker. The last four source frames lose their sampled blur.
    if 416<=i<=419:
        y,x=np.ogrid[1023:1117,:780]
        rr=np.hypot(np.maximum(abs(x-389.5)-166.,0.),y-1076.)
        xx=np.hypot(x-728.5,y-1076.)
        mask=ease((34.-np.minimum(rr,xx))/2.)
        r=np.s_[1023:1117,:780]
        f[r]=np.uint8(.5+f[r]+(e.still(415)[r].astype('f')-f[r])*mask[:,:,None])
    # Taper the blur over the area underneath Android's navigation handle.
    alpha=ease((i-145.)/8.)*ease((420.-i)/3.)
    alpha*=1.-ease((i-235.)/4.)*ease((248.-i)/5.)
    if alpha<=0:return
    source=f[1100:].copy()
    source[38:55,275:504]=np.uint8(.5+np.clip(source[38:55,275:504]/np.maximum(e.handle,.30),0.,255.))
    small=cv.resize(source,(156,14),interpolation=cv.INTER_AREA)
    soft=cv.resize(cv.GaussianBlur(small,(0,0),3.3),(780,70),interpolation=cv.INTER_CUBIC)
    soft=np.uint8(.5+soft*.54+np.array([252,245,248],dtype='f')*.46)
    soft[38:55,275:504]=np.uint8(.5+soft[38:55,275:504]*e.handle)
    w=(alpha*ease((np.arange(70)-8.)/42.)*.97)[:,None,None]
    f[1100:]=np.uint8(.5+f[1100:]+(soft.astype('f')-f[1100:])*w)


def apply(e,i,f):
    if not hasattr(e,'unicorn'):init(e)
    out=f.copy()
    if i<435:
        # Native displacement of the first message, in display pixels.
        y=292
        if 339<=i<354:
            y=(291,286,277,267,257,249,242,235,231,227,223,220,219,217,216)[i-339]
        if 354<=i<424:y=216
        if i>=424:y=(215,211,203,192,173,153,129,101,75,42,13)[i-424]
        duck(e,out,i+30,y-258,0,y-6)
        # During reset a date marker was exposed in the 12px gap between
        # the same two bubbles. Restore just the recorded wallpaper there.
        if 424<=i<=430:
            y0=y+187
            r=np.s_[y0:y0+13,332:450]
            out[r]=e.unicorn[r]
    if i>=424:
        # The source restarted DuckEmoji while its glasses were visible
        # on the way back in. Enter with the phase that joins frame zero.
        t=max(0,min(i-425,22))
        top=(552,549,535,517,494,466,436,402,366,331,294,258,222,196,169,134,108,83,68,56,47,40,34)[t]
        bottom=(402,398,390,378,360,340,316,288,262,229,200,157,126,83,49,21,0)[min(i-424,16)]
        limit=(487,453,427,392,366,341,326,314,304,298,292)[max(0,t-12)] if t>=12 else 505
        duck(e,out,i-449+30,top,bottom+4 if bottom else 0,limit-5)
    if 61<=i<=67:
        # Gboard switches every key cap to lower case on one tick. Keep
        # the keyboard's own exact typography, softening the change of
        # ink and the outgoing placeholder over the first typed glyph.
        old=e.still(60)
        new=e.still(68)
        phase=ease((i-61.)/5.)
        out[606:]=mix(old[606:],new[606:],phase)
        blend=4.*phase*(1.-phase)
        if blend>0:
            area=out[621:1020]
            active=cv.absdiff(old[621:1020],new[621:1020]).max(-1)
            matte=cv.GaussianBlur(cv.dilate(np.float32(active>10),np.ones((7,7),np.uint8)),(7,7),1.25)
            soft=cv.GaussianBlur(area,(0,0),1.95*blend)
            area[:]=np.uint8(.5+area+(soft.astype('f')-area)*matte[...,None])
        if i<65:
            rg=np.s_[515:571,102:274]
            out[rg]=mix(old[rg],e.still(65)[rg],ease((i-60.)/5.))
    if 182<=i<=197 or 294<=i<=309:arrive(e,i,out)
    if 231<=i<=260:scroll(out,i)
    if 145<=i<=423:frost(e,i,out)
    return out


def scroll(out,i):
    # Displacement measured on the content only, excluding both native toolbars.
    # Correct the two uneven steps and approximate a short vertical shutter
    # in the middle of the swipe. No blur is applied at either tap.
    travel=(0,1,9,13,22,30,38,46,51,68,52,67,71,73,77,76,76,76,75,76,76,71,56,62,55,48,40,32,27,12,6,0)
    x=np.cumsum(travel,dtype='f')
    plan=np.convolve(np.pad(x,(2,2),mode='edge'),[.075,.24,.37,.24,.075],mode='valid')
    j=i-230
    dx=x[j]-plan[j]
    speed=(plan[j+1]-plan[j-1])/2.
    if speed<3.:return
    y=np.arange(670,1170,dtype='f')
    floor=1031.+91.*ease((i-235.)/6.)
    active=ease((y-674.)/24.)*ease((floor+19.-y)/29.)
    xx=np.broadcast_to(np.arange(780,dtype='f'),(len(y),780))
    yy=np.broadcast_to((y-dx*active).astype('f')[:,None],xx.shape)
    moved=cv.remap(out,xx,yy,cv.INTER_CUBIC)
    sigma=max(.45,speed*.054)
    kernel=2*int(np.ceil(2.8*sigma))+1
    blurred=cv.GaussianBlur(moved,(1,kernel),sigma,sigmaY=sigma)
    out[670:]=np.uint8(.5+moved+(blurred.astype('f')-moved)*active[:,None,None])


def arrive(e,i,f):
    # AVD jumps directly to the next cursor position. Retain the live text
    # field and let its original TGS travel from the selected cell like the
    # corresponding Android reference. Pose indices are phase-matched to the
    # actual 48px glyphs at the two landings, with no restart on contact.
    from edits import lead
    if i<220:
        at,start,end=181,(57.25,781.),(372.,543.)
        key,phase=assets(e)/'telemoji/01_😀.tgs',i-132
        cursor=348
    else:
        at,start,end=293,(722.75,860.5),(419.,543.)
        key,phase=assets(e)/'packs6/FredThePug/16_🎉.tgs',i-283
        cursor=396
    n=i-at
    if n==1:
        e.flying=LottieAnimation.from_tgs(str(key))
        patch=e.still(at)[515:570,cursor-3:cursor+55].copy().astype('f')
        band=np.linspace(0.,1.,10,dtype='f')[None,:,None]
        base=patch[:,:1]*(1.-band)+patch[:,9:10]*band
        e.caret=patch[:,:10]-base
        patch[:,:10]=base
        e.empty=patch
    clip=f[515:570,cursor-3:cursor+55]
    shift=np.float32([[1,0,48.*ease((n-9.)/7.)],[0,1,0]])
    old=clip.copy()
    clip[:]=np.clip(.5+e.empty+cv.warpAffine(e.caret,shift,(58,55),
                                  flags=cv.INTER_CUBIC),0.,255.).astype('u1')
    p=lead(n/(14.5 if i<220 else 17.))
    bend=np.sin(np.pi*p)
    x=start[0]+(end[0]-start[0])*p
    v=lead(n/17.)
    y=start[1]+(end[1]-start[1])*v+(15. if i<220 else -22.)*np.sin(np.pi*v)
    w=round(84.-36.*p+55.*bend)
    rgba=np.asarray(e.flying.render_pillow_frame(phase,width=256,height=256)).astype('f')
    rgba[:,:,:3]*=rgba[...,3:]/255.
    tile=cv.resize(rgba,(w,w),interpolation=cv.INTER_AREA)
    l,t=int(x-w/2)-2,int(y-w/2)-2
    mat=np.float32([[1,0,x-l-w/2],[0,1,y-t-w/2]])
    tile=cv.warpAffine(tile,mat,(w+4,w+4),flags=cv.INTER_LINEAR)
    area=f[t:t+w+4,l:l+w+4]
    h,b=area.shape[:2]
    tile=tile[:h,:b]
    alpha=ease(n/1.4)
    area[:]=np.uint8(.5+area+(tile[:,:,:3]-area*(tile[...,3:]/255.))*alpha)
    if n>=15:clip[:]=mix(clip,old,ease((n-14.)/3.))
