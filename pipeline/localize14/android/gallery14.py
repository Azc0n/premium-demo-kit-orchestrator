"""Follow the mobile wallpaper controls at their own localized extents."""
import cv2 as cv,numpy as np
from functools import lru_cache
from layers import smooth,over
import wallpaper as glass, r8walls as native

@lru_cache(1)
def bubble(e):
    # Measure the entire green reply in the daylight view. Use its own
    # localized glyph coverage in both palettes, including edge antialias.
    ref=e.still(316)
    region=ref[611:860,23:773].astype('f')
    r,g,b=region.transpose(2,0,1)
    paper=np.uint8((g>227)&(g>b+20)&(g>r+14))
    contours=cv.findContours(paper,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
    candidates=[c for c in contours if cv.contourArea(c)>4400 and cv.boundingRect(c)[3]>=46]
    if not candidates:return None
    mask=cv.drawContours(np.zeros_like(paper),[max(candidates,key=cv.contourArea)],0,255,-1)
    alpha=cv.GaussianBlur(mask.astype('f')/255,(3,3),.63)
    intensity=np.clip((254.-g)/253.,0.,1.)[...,None]
    night=np.float32([89.,120.,233.])
    return alpha,night+(255.-night)*intensity

def preview(e,i,f):
    if i>=347 and i<605:
        mask=bubble(e)
        if mask:
            alpha,layer=mask
            over(f[611:860,23:773],layer,alpha*smooth((i-346.)/3.))
        stamp=e.still(319)[:77]
        m=np.clip((250.-stamp.astype('f'))/166.,0.,1.)
        f[:77]=np.uint8(np.clip(f[:77]+225.*m*smooth((i-347)/4.),0.,255.))
    return f

# Pixel displacements of the round gallery thumbnail, measured against
# frame 681 of Review 13. The card can be one or two text rows taller now.
PHOTO_TRAVEL=(0,5,20,44,76,113,153,190,220,244,263,278,290,299,305,308,309)

def travel(e,i,f,top):
    # The native notification scroll occasionally misses a RecyclerView
    # update. Keep the current live sticker poses. Resolve only their y
    # position against the clean photo, leaving all system UI at rest.
    if not 691<=i<711:return top
    expected=e.post_top-PHOTO_TRAVEL[min(i-691,len(PHOTO_TRAVEL)-1)]
    correction=expected-top
    if abs(correction)>67:raise RuntimeError(('wallpaper offset',i,top,expected))
    if correction==0:return top
    base=glass.photo()
    # Wallpaper is registered to better than one pixel. Exclude its tiny
    # sampling residuals, then expand by one pixel to cover antialiasing.
    alpha=smooth((np.abs(f-base).max(2)-9.)/15.).astype('f')
    alpha=cv.dilate(alpha,np.ones((3,3),'u1'))
    y,x=np.ogrid[:1170,:780]
    margin=max(34.,abs(correction)*2.)
    body=smooth((y-201.)/margin)*smooth((1062.-y)/margin)
    offset=body*correction
    coord=np.broadcast_to(y-offset,alpha.shape).astype('f')
    cols=np.broadcast_to(x,alpha.shape).astype('f')
    moving=cv.remap(f,cols,coord,cv.INTER_LINEAR)
    newalpha=cv.remap(alpha,cols,coord,cv.INTER_LINEAR)
    active=np.minimum(1.,np.abs(offset)*2.)
    anchor=alpha[...,None]*active[...,None]
    canvas=f+(base-f)*anchor
    mix=(active*newalpha)[...,None]
    f[:]=np.uint8(np.clip(.5+canvas+(moving-canvas)*mix,0.,255.))
    return expected

def card(e,i,f):
    if not hasattr(e,'cardRef'):
        sample=e.still(681)
        # Determine card extent from the actual material over the photo.
        # The extra translation lines grow upward in 32-px increments.
        daylight=glass.photo()[520:1048,237:547]
        ratio=((sample[520:1048,237:547]+10.)/(daylight+10.)).mean(2)
        dark=np.flatnonzero((ratio<.78).sum(1)>260)+520
        e.post_top=next((int(y)for y in dark if 561<y<747),704)
        y=e.post_top
        e.cardRef=sample[y+57:y+127,348:433,1].copy()
        loading=np.flatnonzero(e.still(632)[528:1070,227,0]<48)+528
        e.pre_top=int(loading[0]) if len(loading) and 520<loading[0]<774 else y
        print("WALL CARD",e.pre_top,e.post_top,flush=True)
    if i<=650:
        ys=np.flatnonzero(f[528:1050,227,0]<48)
        y=528+int(ys[0]) if len(ys) else e.pre_top
        if i>=619 and abs(y-e.pre_top)>22:y=e.pre_top
    elif i<692:y=e.post_top
    else:
        match=cv.matchTemplate(f[227:,348:433,1],e.cardRef,cv.TM_CCOEFF_NORMED)
        if match.max()<.52:return
        y=int(match.argmax())+227-57
    if not 225<y<1067:return
    y=travel(e,i,f,y)
    height=1043-(e.pre_top if i<651 else e.post_top)
    end=min(1067,y+height)
    h=end-y
    box=np.s_[y:end,181:599]
    plane=f[box]
    a,b=glass.material()
    ratio=glass.amount(i)
    yy,xx=np.ogrid[:h,:418]
    xx=xx.astype('f')+.5;yy=yy.astype('f')+.5
    edge=39.-np.hypot(np.maximum(0.,abs(xx-209.)-170.),np.maximum(0.,abs(yy-height*.5)-(height*.5-39.)))
    aperture=smooth((np.hypot(xx-209.,yy-106.7)-74.75)/1.1)
    weight=np.clip(edge+.6,0.,1.)*aperture
    layer=a[box]+(b[box]-a[box])*ratio
    source=plane.astype('f')
    if i<651:
        if i>=644:source=e.still(643)[box].astype('f')
        ink=np.clip((source.min(2)-7.)/245.,0.,1.)*(1.-smooth((i-646.)/5.))
        ink[:201]=0
        ink[height-31:]=0
    else:
        # Use the motion-aligned title rows of the full resolution card,
        # with the registered background behind them. Row lengths differ
        # among languages, but line wrapping remains native.
        letters=np.s_[e.post_top:e.post_top+h,181:599]
        source=e.still(681)[letters].astype('f')
        old=glass.photo()[letters]*.6
        ink=np.clip(((source-old)/(255.-old)).mean(2)-.018,0.,1.)*smooth((i-651.)/6.)
        ink[:201]=0
        ink[height-31:]=0
        if i>=709 and i<839:
            particles=np.max(cv.absdiff(plane,e.still(716)[box]),2).astype('f')
            weight*=1.-smooth((particles-5.)/17.)
    over(plane,layer+(255.-layer)*ink[...,None],weight)

def lift_gallery(edit, i):
    from wallpaper_presets import GALLERY, SETTLED
    from android_ink import protect
    frame = protect(edit.still(GALLERY).copy(), light=False)
    sheet = native.gallery(edit)
    progress = edit.wall.descent((i-GALLERY)/(SETTLED-GALLERY))
    y = round(1170.*progress)
    out = cv.convertScaleAbs(frame, alpha=1.-.11*(1.-progress))
    status = cv.addWeighted(out[:84], progress, sheet[:84], 1.-progress, 0.)
    out[y:] = sheet[:1170-y]
    out[y:min(y+84,1170)] = sheet[84:85]
    out[:84] = status
    return out


def live_header(edit, i, frame):
    # This AVD caches the green wallpaper tint above the header long
    # after the user has chosen a photo. Correct the wallpaper term only.
    # Keep each frame's actual bubbles, text and sticker in the gaps.
    from android_ink import protect
    amount = glass.amount(i)
    if amount:
        a, b, gaps, paper, portrait = glass.header_mattes(edit)
        area = frame[:200]
        y = np.arange(200, dtype='f')[:,None]
        cast = (1.-smooth((y-83.)/108.))*gaps*amount
        area[:] = np.uint8(np.clip(area + (b-a)*cast[...,None] + .5, 0., 255.))
        if 652 <= i <= 850:
            band = frame[110:200]
            keep = smooth((band.min(2).astype('f')-182.)/42.)*portrait
            mix = keep*(1.-gaps[110:200])*amount*smooth((850.-i)/8.)
            over(band, 255.*.862+paper*.138, mix)
    protect(frame, light=False)


def finish(e,i,f):
    if i<604:return preview(e,i,f)
    if i<618:
        out=e.still(618).copy() if i<613 else f
        live_header(e,i,out)
        card(e,i,out)
        return native.leave(e,i,out)
    live_header(e,i,f)
    if i<840:card(e,i,f)
    if 619<=i<=649:
        if not hasattr(e,'synchronized_sticker'):e.synchronized_sticker=sticker_witness(e)
        if i in e.synchronized_sticker:
            y,x,pose=e.synchronized_sticker[i]
            f[y,x]=pose
    if i>852:
        src=e.still(0).copy()
        live_header(e,0,src)
        native.composite(f,src,native.ease((i-853.)/16.))
    return f

def sticker_witness(e):
    # The user's sticker runs a scripted 60 Hz sequence on each AVD. A
    # native texture upload during network setup can miss one of its poses.
    # Recover only such a pose from the *same* synchronized Android playback,
    # after proving the poses immediately before and after line up.
    origin=e.out.parents[2]/'de'/'wallpapers'/'out'/'wallpapers.android.en.cut.mov'
    if e.code=='de' or not origin.is_file():return {}
    dy=e.post_top-671
    if abs(dy)>95:return {}
    first=619;last=649
    film=cv.VideoCapture(str(origin),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    film.set(cv.CAP_PROP_POS_FRAMES,first)
    x,y=337,249
    xs=slice(x,761)
    ys=slice(y,663)
    dst=slice(y+dy,663+dy)
    ref=glass.wallpaper('wallpapers','Default',238)
    background=ref[ys,xs]
    local=ref[dst,xs]
    candidates={};matches=[]
    try:
        for k,f in enumerate(e.src.frames(e.geo.crop,first,last-first+1),start=first):
            ok,source=film.read()
            if not ok:return {}
            photo=source[ys,xs,::-1].copy()
            live=f[dst,xs]
            strength=np.max(cv.absdiff(photo,live),axis=2)
            if np.mean(strength>40.)<.004:
                matches.append(k)
                continue
            # Keep localized ink and wallpaper intact. Restrict to the
            # moving, colorful body and its antialiased boundary.
            ink=smooth((np.max(np.abs(photo-background),axis=2)-8.)/14.)
            old=smooth((np.max(np.abs(live-local),axis=2)-8.)/14.)
            if not (.12<ink.mean()<.64 and .12<old.mean()<.64):continue
            mask=cv.dilate(ink,np.ones((3,3),'u1'))
            erase=cv.dilate(old,np.ones((3,3),'u1'))
            plate=live+(local-live)*erase[...,None]
            candidates[k]=np.uint8(np.clip(.5+plate+(photo-plate)*mask[...,None],0.,255.))
    finally:film.release()
    poses={k:(dst,xs,candidates[k])for a,b in zip(matches,matches[1:]) if 1<b-a<=6 for k in range(a+1,b)if k in candidates}
    if poses:print('STICKER AVD',e.code,sorted(poses),dy,flush=True)
    return poses
