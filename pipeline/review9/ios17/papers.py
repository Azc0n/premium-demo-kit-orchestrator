"""Synchronize the frosted controls with the two native wallpaper reveals."""
from functools import lru_cache
import numpy as np
import cv2 as cv
from export import smooth, mix

def ramp(v):
    t=np.clip(v,0.,1.)
    return t*t*(3.-2.*t)

@lru_cache(1)
def bottom_luma():
    # 3x samples of the capture window's 44 pt bottom vignette in a uniform
    # area. The already-frosted controls attenuate this layer independently.
    x=np.arange(1206,dtype='f')[None,:]+.5
    y=np.arange(1662,1809,dtype='f')[:,None]+.5
    a=np.interp(y,[1662,1680,1694,1708,1722,1736,1750,1764,1778,1792,1806,1809],
                 [1.,.997,.995,.989,.978,.956,.912,.842,.763,.65,.524,.499]).astype('f')
    dx=np.minimum(np.minimum(abs(x-84.),abs(x-1122.)),np.maximum(0,abs(x-603.)-381))
    # Keep a soft native contact shadow outside each 40 pt radius control.
    edge=ramp((np.hypot(dx,abs(y-1725.))-58.)/5.5)
    gain=(1./a-1.)*edge*.926+(1.-a)*(1.-edge)*.21
    return gain[...,None]

def correct_bottom(i,f):
    if i<=78:q=smooth((77.-i)/13)
    elif i>=612:q=smooth((i-612.)/4)
    else:return
    area=f[1662:]
    area[:]=np.minimum(255.,np.rint(area.astype('f')*(1.+bottom_luma()*q))).astype('u1')

def soften_plate(f,x,y,w,h,amount):
    # Blur only inside each photographed plate. Reconstruct the colour field
    # with normalized convolution to keep the white SF labels and glyphs sharp.
    x0,y0,width,height=int(x*3),int(y*3),int(w*3),int(h*3)
    r=height/2
    layer=f[y0:y0+height,x0:x0+width]
    X=np.arange(width,dtype='f')[None,:]+.5
    if len(layer)<9:return
    height=len(layer)
    Y=np.arange(height,dtype='f')[:,None]+.5
    dist=np.hypot(np.maximum(0,np.abs(X-width/2)-(width/2-r)),Y-r)
    inside=ramp((r-1.7-dist)/5.)
    px=layer.astype('f')
    white=np.minimum.reduce([px[...,0],px[...,1],px[...,2]])
    ink=ramp((white-133)/86.)
    weight=(1.-ramp((white-109)/80.)*.979)*inside
    channels=np.dstack([px*weight[...,None],weight])
    src=cv.resize(channels,(width//6,height//6),interpolation=cv.INTER_AREA)
    src=cv.GaussianBlur(src,(0,0),5.)
    blurred=cv.resize(src,(width,height),interpolation=cv.INTER_LINEAR)
    glass=np.clip(blurred[...,:3]/np.maximum(.001,blurred[...,3:]),0.,255.)
    mask=inside*(1.-ink)*amount
    layer[:]=np.rint(px+(glass-px)*mask[...,None]).astype('u1')

def correct_preview(i,f):
    if not 287<=i<=604:return
    # Follow the bottom controls right through entry and exit, until their
    # final pixels are below the frame. Measured translations at 3x.
    if i<306:
        dy=(233,171,123,90,65,47,34,24,17,12,9,6,4,3,2,2,1,1,1)[i-287]
    elif i>=601:dy=(10,30,91,197)[i-601]
    else:dy=0
    soften_plate(f,16,481+dy/3.,370,52,.94)
    soften_plate(f,16,541+dy/3.,370,52,.94)
    q=smooth((i-348)/14.)
    if q>0:
        soften_plate(f,89,381+dy/3.,95,30,.69*q)
        soften_plate(f,219,381+dy/3.,95,30,.69*q)

@lru_cache(1)
def vignette():
    y=np.arange(1809,dtype='f')
    return (ramp((370.-y)/56.)+ramp((y-1597.)/58.))[:,None,None]

@lru_cache(4)
def label(e,n):
    text=e.still(n)[268:313,432:774].copy()
    blank=cv.morphologyEx(text,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(25,25)))
    return text.astype('f')-blank.astype('f'),blank

def wipe(e,i,f,n,length,trigger):
    if not n<i<n+length:return
    # The live blur switches immediately. Bring it across in lockstep with
    # the 300 ms wallpaper animation. Follow the actual history underneath.
    u=smooth((i-n)/length)
    a=e.still(n)
    for lo,hi in ((0,370),(1597,1809)):
        part=f[lo:hi]
        weight=vignette()[lo:hi]*(1.-u)
        part[:]=np.rint(part*(1.-weight)+a[lo:hi]*weight).astype('u1')
    # Keep the two presence states distinct through the same transition.
    before,b0=label(e,n)
    after,b1=label(e,n+length)
    field=mix(b0,b1,u)
    layer=before*smooth((trigger-i)/5)+after*smooth((i-trigger)/5)
    patch=f[268:313,432:774]
    mx=ramp((np.minimum(np.arange(342),np.arange(341,-1,-1))-.5)/15)
    my=ramp((np.minimum(np.arange(45),np.arange(44,-1,-1))-.5)/5)
    t=(my[:,None]*mx[None,:])[...,None]
    patch[:]=np.clip(.5+patch*(1.-t)+(field+layer)*t,0,255).astype('u1')

def clean_corners(e,f,i):
    # On dismissal iOS rounds the scaled backing window for 16 frames. A
    # cropped promo has no device bezel. Extend the matching recorded wall.
    if not 605<=i<=631:return
    ref=e.still(632)
    for top,y in ((True,0),(False,len(f)-214)):
        if top and i<611 or not top and i<610:continue
        for right,x in ((False,0),(True,992)):
            area=f[y:y+214,x:x+214]
            before=ref[y:y+214,x:x+214]
            m=np.uint8(area.max(axis=2)<67)
            seed=(213 if right else 0,0 if top else 213)
            if not m[seed[1],seed[0]]:continue
            cv.floodFill(m,None,seed,2,flags=8)
            sel=(m==2).astype('u1')
            if not sel.any():continue
            sel=cv.GaussianBlur(cv.dilate(sel,np.ones((7,7),'u1')).astype('f'),(7,7),1.5)
            fade=smooth((i-610.)/6) if top else smooth((i-610.)/4)
            t=(sel*fade)[...,None]
            area[:]=np.rint(area*(1.-t)+before*t).astype('u1')

def polish(e,i,f,*,vignette=True):
    if 156<=i<=160:
        if i==157:f=profile_rows(e,f)
        return leave_profile(e,i,f)
    if 651<=i<=664:apply_confirmation(e,i,f)
    if 188<=i<=224:
        # Toggling the native carousel momentarily removes the peer title.
        # Keep the app's settled header while preserving the live wallpaper.
        region=np.s_[156:345,:]
        t=smooth((i-188)/5.)*smooth((224-i)/5.)
        y=np.arange(156,345,dtype='f')
        mask=t*ramp((y-156)/21)*ramp((345-y)/18)
        glass=mix(e.still(187)[region],e.still(225)[region],smooth((i-188)/37))
        part=f[region]
        part[:]=np.rint(part+(glass.astype('f')-part)*mask[:,None,None]).astype('u1')
    if 252<=i<=279:color_choice(i,f)
    if i in (430,431,433,434):
        # The physical slider advances every tick but iOS quantizes the
        # dimming filter. Ease the first two brightness steps between the
        # real preview exposures without retiming the slider thumb.
        lo,hi=(429,432) if i<432 else (432,435)
        t={430:.12,431:.46,433:.22,434:.56}[i]
        preview=mix(e.still(lo),e.still(hi),t)
        preview[1253:1380,315:450]=f[1253:1380,315:450]
        f=preview
    correct_preview(i,f)
    clean_corners(e,f,i)
    wipe(e,i,f,652,21,666)
    wipe(e,i,f,838,18,845)
    if vignette:correct_bottom(i,f)
    return f

def color_choice(i,f):
    # Match the top tangent of the 52pt Set a Color as Wallpaper control
    # as it follows the photo grid. The native capture still shows straight
    # thumbnail boundaries through its glass, including along the blue text.
    track=(1755,1718,1690,1668,1650,1637,1626,1617,1611,1606,1602,1599,1597,1595,1594,1593,1592)
    top=track[i-252] if i<=268 else 1590
    bottom=min(top+156,1809)
    if i==279:bottom=1712
    tile=f[top:bottom,75:1131]
    px=tile.astype('f')
    y,x=np.ogrid[:len(tile),:1056]
    dist=np.hypot(np.maximum(np.abs(x-527.5)-450.,0.),y-77.5)
    inside=ramp((76.-dist)/5.).astype('f')
    if i==279:inside*=ramp((bottom-top-y)/15.).astype('f')
    blue=px[...,2]-px[...,0]
    # The capsule itself bounds the effect. Protect the native blue ink
    # throughout it, including long translations and marks above/below
    # the Latin baseline. A second, English-sized crop erases those glyphs.
    text=ramp((blue-12.)/39.)
    weight=(inside*(1.-text)).astype('f')
    field=cv.resize(np.dstack((px*weight[...,None],weight)),(132,max(2,len(tile)//8)),interpolation=cv.INTER_AREA)
    field=cv.resize(cv.GaussianBlur(field,(0,0),4.8),tile.shape[1::-1])
    pigment=np.clip(field[...,:3]/np.maximum(.001,field[...,3:]),0.,255.)
    tile[:]=np.rint(px+(pigment-px)*weight[...,None]*.953).astype('u1')
    return f

def leave_profile(e,i,f):
    # The returning profile reveals Alicia's name underneath the moving
    # Change Wallpaper row. Use its real opaque native pixels and dissolve
    # to the diffuse lower surface only after the text has gone.
    from glass import soften
    x,y,right,bottom,sigma,visibility=[
        (469,538,1132,1752,.7,1.),
        (483,548,1130,1725,1.45,1.),
        (501,563,1128,1683,3.,.94),
        (544,579,1122,1568,6.,.64),
        (595,607,1116,1441,12.,.25)][i-156]
    h=bottom-y
    w=right-x
    region=np.s_[y:bottom,x:right]
    orig=e.still(155)[523:1777,456:1134]
    current=f[region]
    front=soften(cv.resize(orig,(w,h),interpolation=cv.INTER_AREA),sigma)
    if visibility<1.:
        front=mix(soften(current,18.),front,visibility)
    r=93.*w/678.
    v,u=np.ogrid[:h,:w]
    d=np.hypot(np.maximum(0.,r-np.minimum(v,h-1-v)),np.maximum(0.,r-np.minimum(u,w-1-u)))
    alpha=ramp((r-1.-d)/4.).astype('f')
    cv.blendLinear(front,current,alpha,1.-alpha,current)
    return f

def profile_rows(e,f):
    # Only the pane repeats on f157. Its real list has translated exactly
    # 50 px while the cells, labels and value baselines stay 1:1. Solve the
    # midpoint as a rigid move instead of warping each glyph independently.
    x0,y0,hi=5,1038,1680
    before=e.still(156)[y0+25:hi+25,x0:496]
    after=e.still(158)[y0-25:hi-25,x0:496]
    y,x=np.ogrid[y0:hi,x0:496]
    t=np.maximum(ramp((x-457.)/14.),.33*ramp((1585.-y)/90.))
    clean=before+(after.astype('f')-before)*t[...,None]
    gate=ramp((x-7.)/26.)*ramp((y-y0)/32.)*ramp((hi-y)/46.)
    target=f[y0:hi,x0:496]
    target[:]=np.rint(target+(clean-target)*gate[...,None]).astype('u1')
    # Clip the bio once at the advancing edge of the backing page. Below
    # that tangent the already visible native composer remains fixed.
    y,x=np.ogrid[1480:1809,:489]
    edge=np.hypot(np.maximum(0.,208.-x),np.maximum(0.,y-1475.))
    outside=ramp((edge-181.)/4.)*ramp((y-1517.)/68.)*ramp((489.-x)/19.)
    floor=f[1480:1809,:489]
    revealed=e.still(158)[1480:1809,:489]
    floor[:]=np.rint(floor+(revealed.astype('f')-floor)*outside[...,None]).astype('u1')
    return f

def apply_confirmation(e,i,f):
    # Keep the live gallery progress and the actual label of the completed
    # operation apart. UIKit cross-dissolves two white text lines here.
    rect=np.s_[1481:1598,304:903]
    dst=f[rect]
    def separate(frame):
        raw=frame[rect]
        bg=cv.morphologyEx(raw,cv.MORPH_OPEN,cv.getStructuringElement(cv.MORPH_ELLIPSE,(19,19)))
        bg=cv.GaussianBlur(bg,(0,0),3.8)
        coverage=np.clip((raw.astype('f')-bg)/np.maximum(1.,250.-bg.astype('f')),0.,1.)
        return bg,coverage
    _,old=separate(e.still(653))
    _,new=separate(e.still(665))
    ground,_=separate(f)
    y=np.arange(1481,1598)
    weight=ramp((y-1481.)/13.)*ramp((1598.-y)/14.)
    old[59:]*=smooth((656.-i)/4.)
    ink=old*smooth((659.-i)/5.)+new*smooth((i-659.)/6.)
    clean=ground+(250.-ground)*ink
    dst[:]=np.rint(dst+(clean-dst)*weight[:,None,None]).astype('u1')
