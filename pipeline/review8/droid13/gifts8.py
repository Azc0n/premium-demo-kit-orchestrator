"""Full-length native gift upgrade, appearance, collections and resale flow."""
import cv2 as cv
import numpy as np
from android_render import Edit as Legacy
from edits import ease, lead, mix, translate
import pre8


def final_page(e,i,f):
    # Return over the *moving* profile from the previous 53 display ticks.
    # Keep the real resale animations live until their page leaves the crop.
    if i==1139:
        return e.still(0).copy()
    if i==1086:
        e.source_profile=pre8.get(e,53)
        base=e.still(0)[:83].astype('f')
        ground=cv.morphologyEx(base,cv.MORPH_OPEN,np.ones((15,15),np.uint8))
        alpha=np.clip((base-ground)/np.maximum(255.-ground,1.),0.,1.)
        alpha[:29]=alpha[68:]=0.
        alpha[:,134:655]=0.
        alpha[:,:46]=alpha[:,738:]=0.
        e.gmask=alpha
        e.ginpaint=cv.dilate(np.uint8(alpha.mean(-1)>.02),np.ones((5,5),np.uint8))
    live=e.source_profile[i-1086]
    p=lead((i-1086.)/42.)
    if p>=1.:return live.copy()
    back=live.copy()
    back[:83]=cv.inpaint(back[:83],e.ginpaint,3.,cv.INPAINT_TELEA)
    front=f.copy()
    front[:83]=cv.inpaint(front[:83],e.ginpaint,3.,cv.INPAINT_TELEA)
    offset=780.*p
    x=np.arange(780,dtype='f')
    background=translate(back,x=-(1.-p)*780.*.184)
    foreground=translate(front,x=offset)
    shadow=1.-.165*(1.-p)-.102*ease((1.-p)/.1)*np.exp(np.minimum(0.,x-offset)/21.)
    weight=np.clip(offset-x,0.,1.)
    out=np.uint8(.5+foreground+(background*shadow[None,:,None]-foreground)*weight[None,:,None])
    # The icon colours change when their actual background crosses them.
    ink=102.+153.*ease((offset-x+3.)/6.)
    band=out[:83]
    band[:]=np.uint8(.5+band+(ink[None,:,None]-band)*e.gmask)
    if i<1089:return mix(f,out,ease((i-1086)/3.))
    return out


# Register the native item, sheet, action bar and dismiss animation in
# the long Review 8 take. Measurements differ from the prior short capture.
def gift_tile(e,frame):
    if not hasattr(e,'gift_tiles'):
        e.gift_tiles={}
        # Locate the moving lip of the white gift sheet, then crop the
        # original animated parcel into its resting display coordinates.
        tops=(484,394,335,291,263,237,219,204,194,186,182,176,175,173,172,171,171)
        for j,shot in enumerate(e.src.frames(e.geo.crop,170,29),start=170):
            top=tops[j-170] if j<187 else 170
            a=shot[top+6:top+318,234:546]
            e.gift_tiles[j]=cv.resize(a,(151,151),interpolation=cv.INTER_AREA)
    return e.gift_tiles[frame]

def preface_gift(e,i,f,original):
    # The Android seed shows a collectible helmet even before the user
    # upgrades the wrapped gift. The white tile should show the item in
    # the actual Received Gift sheet. Keep the avatar and scarcity ribbon.
    crop=(1152,1130,1109,1091,1069,1054,1037,1022,1009,994,982,970,
          962,953,947,941,937,934,932,931)
    y=crop[min(i,80)-61]-6
    # The tag rocks naturally on a short pendulum path. Only ease the
    # turnarounds, so the highlight never jumps back across the package.
    phase=28-abs(28-(i-61)%56)
    if phase<4:phase=phase*phase*(8.-phase)/16.
    elif phase>24:
        z=28.-phase
        phase=28.-z*z*(8.-z)/16.
    idx=170+int(phase)
    src=gift_tile(e,idx)
    if phase%1.:
        src=mix(src,gift_tile(e,idx+1),phase%1.)
    edge=1170
    opacity=1.
    if i>=165:
        p=lead((i-164)/26.)
        edge=int(max((1170,1030,848,716,602,484,394)[i-165],1170.-1000.*p))
        opacity=1.-.20*p
    out=original(e,i,f).copy()
    end=min(y+151,edge)
    if end>y:
        xx=np.arange(151)[None,:]
        yy=np.arange(end-y)[:,None]
        visible=(xx<111+yy)&((xx>3)|(yy>9))
        area=out[y:end,315:466]
        area[visible]=np.rint(src[:end-y][visible]*opacity).astype('u1')
    return out

def gift_dismiss(e,i,f):
    # Keep the original confetti and helmet in motion. Advance the start
    # of the sheet by three frames to keep the full outgoing crop available
    # until the last part of the live helmet leaves the frame.
    h,w=f.shape[:2]
    progress=ease((i-464)/29.)
    y=85+(h-85)*progress
    j=int(y)
    light_progress=ease((i-464)/39.)
    # The appearance page below the sheet in the capture is initially
    # covered by the old profile. Use its clean, recorded state as the base.
    bg=e.still(503).copy()
    if 487<=i<503:
        dx=(132,97,75,53,37,28,19,14,10,7,4,3,2,1,0,0)[i-487]
        # Registration is measured on the back arrow. Use the moving sparkle
        # beside the name only when it fits behind the recorded edges.
        if dx<=190:
            chip=f[405:490,dx+487:dx+552]
            chip=cv.convertScaleAbs(chip,alpha=bg[412:415,520:538].mean()/max(chip[7:10,33:51].mean(),1.))
            bg[405:490,487:552]=chip
        # Visible models continue animating from the moment the grid clears
        # the sheet. Leave the outer card borders in their unshifted state.
        if i>=487:
            grid=f if i>=491 else e.still(491)
            shift=dx if i>=491 else 37
            for a,b in ((69,214),(300,457),(557,713)):
                chip=grid[1054:,shift+a:shift+b]
                bg[1054:,a:b]=chip
    out=translate(bg,y=19*(1.-light_progress))
    out[:85]=bg[:85]
    light=1.-(1.-light_progress)*.14-.08*np.exp((np.arange(j,dtype=np.float32)-j)/23.)*(1.-ease((i-490)/4.))
    out[:j]=np.rint(out[:j]*light[:,None,None]).astype(np.uint8)
    if i<493:
        src=f if i<=490 else e.still(490)
        edge=85 if i<480 else (102,261,383,498,603,706,803,889,972,1036,1113)[min(i,490)-480]
        assert edge<=j
        shifted=translate(src,y=y-edge)
        out[j:]=shifted[j:]
    if i<471:out[:85]=mix(f[:85],out[:85],ease((i-464)/7.))
    return out

def received(e,i,f):
    if i<165:return f
    top=(1170,1030,848,716,602,484,394,335,291,263,237,219,
         204,194,186,182,176,175,173,172,171,171,170,170,170)[i-165]
    p=lead((i-164.)/26.)
    edge=max(top,1170.-1000.*p)
    out=translate(f,y=edge-top)
    y=int(edge)
    out[:y]=cv.convertScaleAbs(e.still(163)[:y],alpha=1.-.20*p)
    return out


def apply(e,i,f):
    if 32<=i<=61:
        import shop8
        return shop8.apply(e,i,preface_gift(e,i,f,received) if i==61 else f)
    if i>=1086:return final_page(e,i,f)
    if i==686:return mix(e.still(685),e.still(687),.5)
    if 687<=i<=930:return peer_push(e,i,f)
    if 61<=i<=171:return preface_gift(e,i,f,received)
    if 172<=i<190:return received(e,i,f)
    if 406<=i<=464:
        import toast8
        return toast8.apply(e,i,f,Legacy.__call__(e,i,f))
    if 465<=i<503:return gift_dismiss(e,i,f)
    if 240<=i<=389:
        import reels8
        body=Legacy.__call__(e,i,f)
        if i>=245:body=reels8.apply(e,i,body)
        return reels8.carousel(e,i,body)
    if 604<=i<621:
        other=e.still(606) if i<606 else f
        out=f.copy()
        out[:547]=mix(e.still(603)[:547],other[:547],lead((i-603.)/18.))
        return out
    if i<=602:return Legacy.__call__(e,i,f)
    return f


def peer_push(e,i,f):
    # A second live AVD pass, starting on the expanded Snoop Dogg tab,
    # after the profile's action row has scrolled out of view. The two
    # taps are the actual centres returned by Android's ViewPagerFixed.
    import os
    from pathlib import Path
    root=Path(os.environ['ANDROID_PROJECT'])
    if i==687:
        source=root/'.local/review8/droid13/fresh-20261215-000402-5588/gifts-pages/gifts.android.en.cut.mov'
        e.gallery=type(e.src)(str(source))
        e.inserts=iter(e.gallery.frames(e.geo.crop,94,220))
        e.glyphs=e.still(685)[:78].copy()
        e.clock=e.still(917)[:78].copy()
        e.first_page=next(e.inserts)
        e.first_page[:78]=e.clock
    if i<=690:
        out=f.copy()
        out[:78]=e.glyphs
        return out
    page=e.first_page if i<=711 else next(e.inserts)
    page[:78]=e.clock
    if i>=885:
        page=market(e,i,page)
    if i>=926:
        return mix(page,f,ease((i-925.)/6.))
    if i>=715:return page
    # Preserve the moving sparkle and avatar until actually occluded by
    # Jennifer's page. The display clock uses the original locale throughout.
    t=(i-690.)/25.
    p=lead(t)
    speed=780./25.*12.*t*(1.-t)**2
    offset=780.*(1.-p)
    nextpage=translate(page,x=offset)
    if speed>7.:
        nextpage=cv.GaussianBlur(nextpage,(13,1),speed*.06)
    x=np.arange(780,dtype='f')
    shade=1.-.09*ease(p/.1)*np.exp(np.minimum(0.,x-offset)/26.)
    weight=np.clip(offset-x,0.,1.)[None,:,None]
    out=np.uint8(.5+nextpage+(f*shade[None,:,None]-nextpage)*weight)
    bare=page[8:9,260:261]
    out[:78]=np.uint8(.5+bare*(1.-weight)+e.glyphs*weight*shade[None,:,None])
    q=ease((x-offset+1.)/3.)[None,:,None]
    for a,b in ((41,143),(657,739)):
        before=e.glyphs[:,a:b]
        after=e.clock[:,a:b]
        out[:78,a:b]=np.uint8(.5+before+(after.astype('f')-before)*q[:,a:b])
    return out



def market(e,i,profile):
    # Two live portions of the same take. The profile supplies the moving
    # collectibles behind the edge. Sample the Gift Market ahead of the
    # native timing while the panel travels, then rejoin the exact model
    # phase before switching back to the main recording.
    if i>=922:return profile
    if i==885:e.market=list(e.gallery.frames(e.geo.crop,278,28))
    source=(572.14,454.43,351.88,256.09,201.13,149.95,106.05,81.41,57.01,
            41.43,31.35,21.09,15.46,10.69,7.10,4.53,2.85,1.59,.88,.38,.13,.03)
    t=min(1.,(i-884.)/26.)
    target=780.*(1.-lead(t))
    if i>=904:
        tail=(31.8,20.7,13.4,8.6,5.9,4.,2.7,1.8,1.1,.65,.30,.11,.03)
        target=tail[i-904] if i<=916 else 0.
    speed=780./26.*12.*t*(1.-t)**2
    def slide(j):
        dx=target-(source[j] if j<len(source) else 0.)
        if abs(dx)<.018:return e.market[j]
        return cv.warpAffine(e.market[j],np.float32([[1.,0.,dx],[0.,1.,0.]]),
                             (780,1170),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    q=i-885.-10.*ease((i-885.)/37.)
    j=int(q)
    plate=mix(slide(j),slide(j+1),q-j)
    if speed>7.:plate=cv.GaussianBlur(plate,(15,1),speed*.063)
    x=np.arange(780,dtype='f')
    under=np.clip(target-x,0.,1.)[None,:,None]
    shade=1.-.085*ease(t*9.)*np.exp(np.minimum(0.,x-target)/21.)
    out=np.uint8(.5+plate+(profile*shade[None,:,None]-plate)*under)
    out[:78]=e.clock
    if i==921:del e.market
    return out
