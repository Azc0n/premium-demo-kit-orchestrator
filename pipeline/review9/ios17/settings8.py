"""Settings title contrast and motion surgery on native iOS scroll captures."""
import cv2 as cv
import numpy as np
from functools import lru_cache

def ease(a):
    a=np.clip(a,0,1)
    return a*a*(3-2*a)

@lru_cache(1)
def list_strip(tl):
    # Three native views of the same continuous list. Recover the exact 3x
    # displacement by matching a 190 pt column of rows through the scroll.
    raw=[tl.still(0,i) for i in (167,177,189)]
    strip=raw[0].copy()
    for frame in raw[1:]:
        template=frame[429:696,85:1125,1]
        _,quality,_,(_,y)=cv.minMaxLoc(cv.matchTemplate(strip[:,85:1125,1],template,cv.TM_CCOEFF_NORMED))
        assert quality>.978,quality
        dy=y-429
        assert len(strip)-dy>750
        t=round((len(strip)-dy+412)*.5)
        strip=np.vstack([strip[:dy+t],frame[t:]])
    assert abs(len(strip)-1809-3*635)<2
    return strip

def list_scroll(timeline,i):
    strip=list_strip(timeline)
    # Accommodate the full 635 pt scroll between the existing taps. The native
    # system transition travelled in 18 steps and came to rest in one frame.
    t=np.clip((i-150.)/69.,0.,1.)
    z=(1.-np.cos(t*np.pi))*.5
    z=z+.062*np.sin(t*np.pi)**3
    dy=(len(strip)-1809)*z
    y=int(dy)
    if y==len(strip)-1809:return strip[-1809:].copy()
    return cv.addWeighted(strip[y:y+1809],1.-(dy-y),strip[y+1:y+1810],dy-y,0.)

def settle_flip(timeline):
    # Settle the leading edge before perspective becomes steep. Retain the
    # original horizontal hinge path and both native screen projections.
    original=timeline.effect._curve
    def curve(keys,t):
        if keys[0][0]==0:
            edge={6:1.5,8:2.,10:.9,12:-2.6,14:-8.8}
            keys=[(n,x1,x2,left,edge.get(n,right)) for n,x1,x2,left,right in keys]
        return original(keys,t)
    timeline.effect._curve=curve

def polish(e,i,f):
    old=e.key=='message_privacy_legacy'
    tl=e.timeline
    if old and i in [50,290]:
        import motion
        f=motion.between(tl.still(0,i-1),tl.still(0,i+1))
    start,end,src=(46,107,46)if old else(41,97,41)
    if start<i<end+4:
        # The list scrolls underneath the fixed header. Keep its glass titles
        # opaque enough that the text from the row below cannot double them.
        r=tl.still(0,src)
        x,y=np.arange(145,710,dtype='f')[None,:],np.arange(77,355,dtype='f')[:,None]
        keep=ease((x-153)/28)*ease((708.-x)/22)*ease((y-88)/48)*ease((355.-y)/61)
        amt=ease((i-start)/3)*ease((end+4-i)/4)
        zone=np.s_[77:355,145:710]
        # Keep the live text behind the material visible at both sides
        # of the fixed title. The photographed tint is needed only
        # directly behind the few glyphs where the two baselines overlap.
        core=ease((x-333.)/66.)*ease((y-168.)/35.)*ease((336.-y)/45.)
        t=(amt*keep*(.16+.62*core))[...,None]
        f[zone]=np.rint(f[zone]*(1-t)+r[zone]*t).astype('u1')
    offset=10 if old else 0
    n=i-offset
    if 90<=n<=97:
        # Ramp the native selected-row material into the press. Let UIKit
        # continue the slide as soon as the navigation begins.
        a=tl.still(0,93+offset)
        b=tl.still(0,95+offset)
        y=783 if old else 546
        part=np.s_[y:y+186,:]
        u=ease((n-90)/7.)
        f[part]=cv.addWeighted(a[part],1.-u,b[part],u,0)
    if 123<n<128 and not old:
        a=tl.still(0,123)
        b=tl.still(0,128)
        t=1.-((128.-n)/5.)**2.
        f=cv.addWeighted(a,1.-t,b,t,0)
    if 214<i<219 and not old:
        a,b=tl.still(0,214),tl.still(0,219)
        t=1.-((219.-i)/5.)**1.85
        f=cv.addWeighted(a,1.-t,b,t,0)
    if 124<n<128 and old:
        # At the last pixel the system settles to a physical pixel twice,
        # 1 px apart. Ease over that last pixel continuously.
        a=tl.still(0,124+offset)
        b=tl.still(0,128+offset)
        t=1.-((128.-n)/4.)**2.
        f=cv.addWeighted(a,1.-t,b,t,0)
    if old and 150<i<270:
        if i<220:f=list_scroll(tl,i)
        region=np.s_[:354,:]
        r=tl.still(0,150)[region]
        alpha=ease((354.-np.arange(354,dtype='f'))/52)[:,None,None]
        if i>=219:alpha=alpha*.98*ease((270-i)/5)
        f[region]=np.rint(f[region]*(1-alpha)+r*alpha).astype('u1')
    if not old and 330<i<455:
        x,y=np.arange(139,751,dtype='f')[None,:],np.arange(128,352,dtype='f')[:,None]
        mask=ease((i-330.)/8.)*ease((455-i)/8)*ease((x-147)/53)*ease((751.-x)/50)*ease((y-130)/44)*ease((352.-y)/52.)
        region=np.s_[128:352,139:751]
        if i<449:r=tl.still(0,329)[region]
        else:
            # Follow the camera out, blurring the moving title along with its sheet.
            local=f[region]
            r=cv.morphologyEx(local,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(51,51)))
            mask*=ease((464.-x)/33)
        centre=ease((x-349.)/95.)*ease((y-145.)/45.)*ease((351.-y)/45.)
        t=((.18+.55*centre)*mask)[...,None]
        f[region]=np.rint(f[region]*(1.-t)+r*t).astype('u1')
    if not old and (i<100 or i>=977):f=tabbar(i,f)
    if not old and 269<i<295:f=visibility(tl,i,f)
    return f

def visibility(timeline,i,f):
    # Nobody replaces Never Share With by Always Share With. On the native
    # transition the outgoing label travels directly through its own caption.
    # Keep that caption and Add Users stationary on their real backgrounds.
    a=timeline.still(0,269)
    b=timeline.still(0,295)
    checks=np.s_[517:931,77:183]
    u=ease((i-269)/8.)
    f[checks]=cv.addWeighted(a[checks],1.-u,b[checks],u,0.)
    section=np.s_[1223:1614,:]
    f[section]=a[section]
    lhs=np.s_[1399:1509,82:647]
    label=a[lhs] if i<279 else b[lhs]
    cover=ease(abs(i-279)/7.)
    u=1.-cover
    clear=cv.resize(label[:,:8],label.shape[1::-1])
    if u>.01:label=cv.GaussianBlur(label,(0,0),5.*u)
    f[lhs]=cv.addWeighted(label,cover,clear,u,0.)
    # The second control becomes visible after the exception label changes.
    area=np.s_[1614:,:]
    u=ease((i-275.)/18.)
    dy=round(31.*(1.-u))
    view=b[1614-dy:len(b)-dy].copy()
    view[:31]=b[1614:1645]
    f[area]=cv.addWeighted(a[area],1.-u,view,u,0.)
    return f

@lru_cache(1)
def tabs():
    y,x=np.ogrid[1557:1749,56:1150]
    distance=np.hypot(np.maximum(abs(x-603.)-450.,0.),y-1653.)
    # Keep the selected Settings capsule and both native contour lines.
    return (ease((92.-distance)/5.)*ease((841.-x)/19.)).astype('f')

def tabbar(i,f):
    # The tab bar rises over a moving list. A dim line of fully sharp
    # text remains in the stock glass. Rebuild its diffuse part while
    # preserving the original colour tint, icons and contrast.
    if i>=977:u=ease((i-977)/5.)
    else:u=ease((100-i)/3.)
    tile=f[1557:1749,56:1150]
    tone=tile.astype('f')
    # Measure coverage in the source material using its grey level.
    white=ease((tone[...,1]-189.)/41.)
    weight=white*tabs()
    blurred=cv.resize(np.dstack((tone*weight[...,None],weight)),(137,24),interpolation=cv.INTER_AREA)
    blurred=cv.resize(cv.GaussianBlur(blurred,(0,0),3.6),tile.shape[1::-1])
    matte=np.clip(blurred[...,:3]/np.maximum(blurred[...,3:],.0001),0.,255.)
    alpha=(weight*.962*u)[...,None]
    tile[:]=np.rint(tone+(matte-tone)*alpha).astype('u1')
    return f
