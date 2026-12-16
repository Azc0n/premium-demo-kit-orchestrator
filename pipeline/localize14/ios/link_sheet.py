"""Keep the originating settings page until the native browser handoff."""
from pathlib import Path
import cv2 as cv
import numpy as np

def ease(x):
    x=np.clip(x,0.,1.)
    return x*x*(3.-2.*x)

def lip(frame):
    r,g,b=frame[:,:280:3].astype('i2').transpose(2,0,1)
    rows=np.flatnonzero(((r[:,25:]-g[:,25:]>22)&(r[:,25:]>202)&(b[:,25:]-g[:,25:]>8)).mean(1)>.68)
    return int(rows.min(initial=len(frame)))

def material(frame,top):
    # Same Gaming wallpaper, clipped to the modal's native photo offsets.
    # Calibrate the source colour space on the two unoccluded gutters.
    texture=Path(__file__).resolve().parents[3]/'pipeline/clips/no_ads/assets/bg4/Gaming.png'
    image=cv.resize(cv.imread(str(texture)),(780,1691),interpolation=cv.INTER_AREA)[:,:,::-1]
    ref=image[60:390]
    tgt=frame[top:top+330]
    good=np.abs(ref.astype('i2')-tgt).max(2)<24
    good[:205]=False
    good[309:]=False
    if good.sum()<9000:raise ValueError('Link editor wallpaper not registered')
    model=np.c_[ref[good],np.ones(good.sum())]
    matrix=np.linalg.lstsq(model,tgt[good],rcond=None)[0]
    return cv.transform(ref,matrix.T.astype('f'))

def clean(stream):
    from itertools import islice
    source=iter(stream)
    yield from islice(source,60)
    start=list(islice(source,63))
    y=lip(start[-1])
    if not 118<=y<=131:raise ValueError(('Unexpected link sheet:',y))
    fill=material(start[-1],y)
    prev=start[33].copy()
    # Retain the native rounded second sheet. Only restore the sliver of
    # its dimmed page above the editor and behind the two shoulders.
    band=prev[88:209]
    shade=ease((band.min(2).astype('f')-83.)/32.)*ease((207.-band.max(2).astype('f'))/15.)
    # The luminance key leaves a gap at the antialiased boundary where
    # both sheets meet. Carry that narrow join from the last intact native
    # exposure, including the two curved shoulders, until Safari opens.
    x=np.arange(780,dtype='f')[None,:]
    y=np.arange(88,209,dtype='f')[:,None]
    join=ease((y-118.)/4.)*ease((135.-y)/4.)*ease((np.minimum(x,779.-x)-39.)/9.)
    shade=np.maximum(shade,join)
    from itertools import chain
    for i,frame in enumerate(chain(start,source),60):
        if i<=220:
            top=lip(frame)
            if top<1042:
                a,b=124,min(235,len(frame)-top)
                yy=np.arange(a,b,dtype='f')[:,None]
                alpha=np.broadcast_to(ease((yy-124.)/9.)*ease((235.-yy)/12.),(b-a,780)).copy()
                slot=frame[top+a:top+b]
                slot[:]=cv.blendLinear(fill[a:b],slot,alpha,1.-alpha)
            if 94<=i<214:
                mix=shade*float(ease((214.-i)/7.))
                behind=frame[88:209]
                behind[:]=cv.blendLinear(band,behind,mix,1.-mix)
        yield frame

def _link_plate(rgb):
    # Sample each scanline from unobscured native glass or the rising
    # bubble. Follow both its moving bottom lip and its cyan gradient.
    a=rgb[1074:1154,537:677].astype('f')
    keep=a[:,:,1]>224
    keep[:,73:125]=False
    # Normalize along each horizontal ray, ignoring text and buttons.
    def band(x,y):
        w=keep[:,x:y,None].astype('f')
        colors=cv.GaussianBlur((a[:,x:y]*w).sum(1),(1,5),.75)
        totals=cv.GaussianBlur(w.sum(1),(1,5),.75).reshape(-1,1)
        return colors / np.maximum(.01,totals)
    p,q=band(0,73),band(125,140)
    drift=np.clip(q-p,-9.,9.)/96.
    xs=np.arange(607,768,dtype='f')-573.
    return p[:,None,:]+xs[None,:,None]*drift[:,None,:]

def _uncover(rgb,ref,phase):
    crop=rgb[1074:1154,607:768]
    base=_link_plate(rgb)
    # Locate the native blue button through its dismissal transform.
    r,g,b=crop.astype('f').transpose(2,0,1)
    y,x=np.mgrid[1074:1154,607:768].astype('f')
    mask=(x>668)&(b-g>28)&(b-r>112)&(b>219)
    brush=np.zeros(mask.shape,'u1')
    if mask.any():
        cv.fillConvexPoly(brush,cv.convexHull(cv.findNonZero(mask.astype('u1'))),1)
    # Complete the partly occluded capsule as it begins to shrink.
    if phase==2:
        brush=np.maximum(brush,(np.hypot(x-719.,(y-1116.)*1.13)<35.).astype('u1'))
    send=cv.GaussianBlur(cv.dilate(brush,np.ones((9,9),'u1')).astype('f'),(7,7),1.2)
    if phase>=3:
        cx=711.-6.*min(phase-3,6)
        send=ease((37.-2.9*min(phase-3,5)-np.hypot(x-cx,(y-1116.)*1.12))/5.)
    sticker=ease((25.-np.hypot(y-1116.,x-639.))/4.)*ease((6.-phase)/3.5)
    fade=float(ease((phase+5.)/5.))
    matte=(np.maximum(send,sticker)*fade).astype('f')
    ink=np.zeros_like(matte)
    if 0<=phase<=4:
        def dark(a):return np.clip((231.-a.astype('f'))/228.,0.,1.)
        # Align the same undisturbed final text using just its left half.
        sample=dark(rgb[1080:1145,451:601,1])
        area=dark(ref[976:1160,421:631,1])
        _,score,_,(u,v)=cv.minMaxLoc(cv.matchTemplate(area,sample,cv.TM_CCOEFF_NORMED))
        if score<.9 and phase<=2:raise ValueError(('native link message registration',score))
        if score>=.9:
            i,j=976+v-6,607+u-30
            glyph=dark(ref[i:i+80,j:j+161,1])
            # Exclude the newly revealed timestamp and the edges of the
            # settled message in the guide. Reuse the native glyph samples.
            core=cv.dilate((np.maximum(g,b)<98).astype('u1'),np.ones((5,5),'u1'))
            ink=core*glyph
    # Retain the moving perimeter and its shadows outside of the button.
    edge=ease((g-200.)/28.)
    interior=cv.dilate(brush,np.ones((5,5),'u1')).astype('f')
    matte*=np.maximum.reduce([edge,interior,cv.dilate(ink,np.ones((3,3),'u1')),sticker])
    if phase>=3:
        matte*=np.where(x>665,ease((11.-phase)/2.4),1.)
        # Once the bubble clears the controls, reveal the native clock,
        # sticker button, and the glass outline moving in from the right.
        top=np.flatnonzero(base[:,0,1]-base[:,0,2]>1.)
        if top.size:
            lip=1074+top[-1]
            if phase==3:
                matte=np.maximum(matte,ease((lip+1.-y)/3.)*ease((x-616.)/11.)*ease((751.-x)/11.)*ease((y-lip+37.)/7.))
            else:
                matte*=ease((y-lip+1.9)/1.6)*np.maximum(sticker,ease((b-213.)/18.))
        matte=matte.astype('f')
    value=base*(1.-ink[:,:,None])
    crop[:]=cv.blendLinear(value.clip(0,255).astype('u1'),crop,matte,1.-matte)

def uncover_send(stream):
    """Fade controls before a long native draft expands across them.

    After rewrapping, UIKit paints the outgoing last line over the
    still-dismissing buttons. Register the lift from actual black glyphs.
    Leave the send gesture, flight positions, and all later frames intact.
    """
    from itertools import islice
    source=iter(stream)
    yield from islice(source,413)
    block=list(islice(source,21))
    event=next((t for t,f in enumerate(block) if (f[1098:1139,614:758].max(2)<55).sum()>100),None)
    if event is None or not 6<=event<=12:raise ValueError(('link send timestamp',event))
    guide=block[17].copy()
    for i,rgb in enumerate(block):
        if -4<=i-event<11:_uncover(rgb,guide,i-event)
        yield rgb
    yield from source
