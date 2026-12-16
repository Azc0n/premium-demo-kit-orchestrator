"""Native page slides. Measure the leading edge, not the decorative animation."""
from functools import lru_cache
import cv2 as cv
import numpy as np
from travel import combine, ramp, translate

# Measured incoming page positions and the smoothed 60 Hz trajectory.
# UIKit's back page moves by 30% of the foreground displacement.
PUSHES={
    'business_links':(
        362,(1202,1115,1037,935,824,605,513,429,351,235,192,158,105,86,57,47,31,25,21,14),
        (1202,1129,1034,920,789,652,526,419,329,254,193,147,111,82,61,45,33,25,19,14)),
    'last_seen':(
        691,(1199,1055,935,816,610,517,430,300,247,202,138,114,78,64,44,36),
        (1199,1064,926,785,646,520,410,319,246,190,145,110,82,61,45,36)),
    'translations':(
        247,(1200,1108,1000,747,646,489,364,317,222,187,133,113,79,56,47,33,24),
        (1200,1089,950,793,637,498,383,295,229,178,139,107,81,60,44,32,24)),
}


@lru_cache(3)
def sources(e,start,count):
    raw=e.timeline.src[1] if e.key=='last_seen' else e.src
    return list(raw.frames(e.crop,start,count))


@lru_cache(1)
def corner():
    # Distance from the vertical edge in each row of iOS's window radius.
    y=np.arange(347)
    u=[0,1,5,10,20,32,46,63,79,100,120,140,155,182,213,258,308]
    v=[226,199,156,131,103,81,64,47,35,22,15,9,6,3,2,1,0]
    return np.interp(y,u,v).astype('f')[:,None]


@lru_cache(1)
def coverage(e):
    # Original system glyph antialiasing at 3×. A 1 pixel fringe around
    # each glyph also belongs to the ink on these 4:2:0 simulator captures.
    from status8 import masks
    f=e.still(0)
    a=np.zeros((163,1206),np.float32)
    for left,right,amount in masks(e):
        a[69:126,left:right]=amount
    island=f[36:158,455:751].mean(2)
    a[36:158,455:751]=np.clip((124.-island)/106.,0.,1.)
    return a


def background(e,f,old):
    # The clock and Dynamic Island sit above the navigation surfaces.
    # Recover only their hidden pixels, separating colors on either side
    # of the moving seam, then restore the glyphs after registration.
    ink=coverage(e)
    h,w=ink.shape
    x=np.arange(w)[None,:]
    front=x>=old+corner()[:h]
    src=f[:h].copy()
    holes=cv.dilate((ink>.08).astype('u1'),np.ones((3,3),'u1'))>0
    for side in (front,~front):
        weight=(side&~holes).astype('f')
        planes=np.dstack((src.astype('f')*weight[...,None],weight))
        reduced=cv.resize(planes,(201,27),interpolation=cv.INTER_AREA)
        field=cv.resize(cv.GaussianBlur(reduced,(0,0),4.7),(w,h))
        color=field[:,:,:3]/np.maximum(field[:,:,3:],.00001)
        mask=holes&side
        src[mask]=np.clip(color[mask]+.5,0.,255.).astype('u1')
    return src


def header(e,j,f,panel):
    start,old,new=PUSHES[e.key]
    delta=new[j]-old[j]
    web=e.key=='business_links'
    end=177 if web else 347
    y,x=np.ogrid[:end,:1206]
    width=1.78*abs(delta)+6.
    distance=x-new[j]-corner()[:end]
    field=ramp(1.-np.abs(distance)/width)
    xx=x-delta*field
    if e.key=='translations' and j==2:
        # The wallpaper edge brushes the stationary avatar's left tangent.
        # Stop at its outer fringe. The circular glass should never stretch.
        xx[166:]=np.minimum(xx[166:],np.maximum(x,1011.))
    if not web and new[j]<204:
        # The native back arrow remains fixed on both sides of the push.
        zone=np.hypot(x-115.,y-256.)
        xx=x+(xx-x)*ramp((zone-30.)/19.)
    src=f[:end].copy()
    ink=coverage(e)
    src[:len(ink)]=background(e,f,old[j])
    piece=cv.remap(src,xx.astype('f'),np.broadcast_to(y.astype('f'),field.shape),
                   cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    static=cv.dilate((ink>.08).astype('u1'),np.ones((3,3),'u1')).astype('f')
    piece[:len(ink)]=combine(f[:len(ink)],piece[:len(ink)],static)
    if e.key=='translations' and j==7:
        # At the instant the plate is fully over the pink chat, the left
        # glass tangent is visible, unobstructed, in the next exposure.
        adjacent=sources(e,start-1,len(old)+1)[j+2][:end]
        right=ramp((403.-x)/28.)*ramp((x-295.)/7.)
        band=ramp((y-170.)/12.)*ramp((342.-y)/12.)
        piece=combine(adjacent,piece,band*right)
    fade=ramp((y-end+16.)/15.)
    panel[:end]=combine(panel[:end],piece,fade)


def slide(e,i,f):
    start,old,new=PUSHES[e.key]
    j=i-start
    if not (0<j<len(old)-1) or old[j]==new[j]:return f
    images=sources(e,start-1,len(old)+1)
    before=images[0]
    delta=new[j]-old[j]
    front=translate(f,dx=delta)
    y,x=np.ogrid[:1809,:1206]
    if delta<0:
        # An earlier leading edge reveals a narrow strip on the right.
        # The corresponding native cells are already present one tick later.
        side=translate(images[j+2],dx=new[j]-old[j+1])
        front=combine(side,front,ramp((x-1193.-delta)/12.))
    back=translate(before,dx=-round((1206-new[j])*.3))
    shade=1.-.10*(1206.-new[j])/1206.
    back=cv.convertScaleAbs(back,alpha=shade)
    # Preserve the attached shadow from the foreground, with no double titles.
    panel=combine(front,back,ramp((x-new[j]+6.)/6.))
    header(e,j,f,panel)

    return panel


def web(i,f):
    # The web page settles behind the dismissing preview. The latter remains
    # attached to the original touch. The transform is anchored at the bottom.
    dy={219:1.,220:-5.,221:1.,222:-5.,223:3.,224:2.,225:0.}.get(i)
    if not dy:return f
    y,x=np.ogrid[:1809,:1206]
    h={219:916,220:1276,221:1550}.get(i,1780)
    shift=dy*(1.-y/1809.)*ramp((h-y)/66.)*ramp((y-147.)/39.)
    a=np.broadcast_to(x.astype('f'),f.shape[:2])
    b=np.broadcast_to((y-shift).astype('f'),f.shape[:2])
    return cv.remap(f,a,b,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)


def scroll(e,i,f):
    # A partial scroll step at f185. Re-register the unmodified post and
    # its reactions as one unit. Fill the crop edge from the adjacent post
    # with precisely the same baseline, keeping the top glass stationary.
    correction={182:-8.,183:-20.,184:-36.,185:27.,186:13.,187:5.,188:1.5}.get(i)
    if not correction:return f
    frames=sources(e,181,9)
    native=1206./780.
    offset=correction*native
    speed={182:66.,183:75.4,184:85.4,185:8.9,186:107.3,187:119.3,188:131.9,189:145.}
    y,x=np.ogrid[:1809,:1206]
    moved=translate(f,offset)
    if offset<0.:
        extra=translate(frames[i-182],offset+speed[i]*native)
        moved=combine(extra,moved,ramp((y-1630.)/62.))
    else:
        extra=translate(frames[i-180],offset-speed[i+1]*native)
        moved=combine(extra,moved,ramp((672.-y)/62.))
    # The right-hand strip is stationary except for each post's Share
    # control. Suppress displacement of the wallpaper pattern between them.
    rail=np.s_[465:,1024:]
    if not hasattr(e,'rail_clean'):
        e.rail_clean=np.median(np.stack([v[rail] for v in frames[::2]]),axis=0).astype('u1')
    clean=e.rail_clean
    m=cv.absdiff(moved[rail],clean).max(axis=2)
    a=ramp((m.astype('f')-10.)/22.)
    a=cv.GaussianBlur(cv.dilate(a,np.ones((9,9),'u1')),(7,7),1.4)
    moved[rail]=combine(moved[rail],clean,a)
    top=moved[462:540]
    softened=cv.GaussianBlur(top,(0,0),5.)
    moved[462:540]=combine(softened,top,ramp((511.-y[462:540])/36.))
    alpha=ramp((y-467.)/16.)*ramp((x-13.)/12.)
    return combine(moved,f,alpha)


def correct(e,i,f):
    if e.key=='business_links' and 218<=i<=225:return web(i,f)
    if e.key=='translations' and 181<=i<=189:return scroll(e,i,f)
    return slide(e,i,f)
