"""Separate the recorded list, chat and portrait into independent navigation and video clocks."""
from native import *
from review import script
from locale_polish import sm
from returns import status_alpha
import cv2 as cv,numpy as np

def video(lang):
    # The list's last full exposure is the bubble-blowing shot of Skye,
    # and the chat resumes the smile on exposure 177. These anchors belong
    # to the supplied 480-frame reel, not to the language or tap log.
    # Decode a single contiguous run. Matching an arbitrary bright bubble
    # by image error could rewind the EN movie by 25 ticks at take-off.
    src=I/'prep'/lang/'animated_userpics/ios/skye-8.mp4'
    movie=cv.VideoCapture(str(src),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    movie.set(1,139)
    try:
        shots=[]
        for j in range(38):
            ok,frame=movie.read()
            if not ok:raise ValueError('Avatar movie ended early')
            shots.append(cv.cvtColor(cv.resize(frame,(168,168),interpolation=cv.INTER_AREA),cv.COLOR_BGR2RGB))
        return shots
    finally:
        movie.release()

def wash(f):
    clean=f.copy()
    # The system areas stay at their real fixed positions in both views.
    for a,b in [(88,194),(284,497),(524,722)]:
        region=clean[6:103,a:b]
        ink=np.uint8(region.max(2)<84)
        if not ink.any():continue
        mask=cv.dilate(ink,np.ones((5,5),'u1'))
        if a==284:
            # A native gradient runs through the black island.
            left=clean[6:103,281:284].mean(1,keepdims=True)
            right=clean[6:103,497:500].mean(1,keepdims=True)
            baseline=np.float32(np.linspace(0,1,b-a))[None,:,None]
            art=left+baseline*(right-left)
            region[mask>0]=np.uint8(art[mask>0])
        else:region[:]=cv.inpaint(region,mask,6,cv.INPAINT_NS)
    return clean

def socket(seq):
    # The navigation button belongs to the fixed bar, independently of
    # the incoming message sheet. Its interior is exposed before landing,
    # but the final glass rim is only at its resting radius afterwards.
    area=np.s_[119:215,659:755]
    y,x=np.ogrid[-48:48,-48:48]
    radius=np.hypot(x+.5,y+.5)
    interior=radius<38.5
    rim=(radius>39.) & (radius<41.)
    empty=[]
    seated=[]
    for j in range(133,166):
        crop=seq[j][area]
        core=crop[interior].astype('f')
        # Tiny crescents of the incoming movie can occupy under 1 % of
        # the well and still pass an average contrast threshold. Screen
        # the full interior for individual outliers before using the glass.
        if core.std(axis=0).max()<6. and np.ptp(core.mean(1))<18.:
            empty.append((core.mean(),j))
        if 147<=j and 120.<core.mean()<161.:
            ring=crop[rim].mean(axis=1)
            coverage=float((ring>200.).mean())
            if coverage>.9:
                seated.append((abs(j-160),-coverage,j))
    if not empty or not seated:
        raise ValueError(('Incomplete native avatar push','No clean avatar socket'))
    blank=max(empty)[1]
    settled=min(seated)[2]
    # Align the empty native glass to the film's settled rim. Tint differs
    # slightly in early exposures as the wallpaper slides underneath it.
    tile=seq[blank][area].astype('f')
    target=seq[settled][area]
    shift=np.median(target[rim],axis=0)-np.median(tile[interior],axis=0)
    fill=np.clip(tile+shift,0,255).astype('u1')
    matte=np.float32(sm((40.25-radius)/1.65))
    print('Avatar socket',blank,'to',settled,flush=True)
    return settled,area,cv.blendLinear(fill,target,matte,1.-matte)


def flight(stream,root):
    src=iter(stream)
    seq=[next(src) for _ in range(169)]
    # The actual recording supplies all text, messages and chat controls.
    # Use the same embedded movie at each presentation timestamp rather
    # than bending the list and the text with the avatar.
    track=script('review13/motion/flights.py').curve()*np.float32(780./1206.)
    sequence=video(root.parent.name)
    # The original curve was measured on a different header. Ease its
    # terminal pose onto the centre of the current 44pt native button.
    landing=np.float32([706.5,166.5,37.4])
    track+=np.float32(sm((np.arange(len(track))-16.)/15.))[:,None]*(landing-track[-1])
    settled,well,glass=socket(seq)
    chat=seq[settled]
    rows=wash(seq[0]);rows[600:758,4:162]=rows[600:758,160:161]
    bg=wash(chat)
    bg[well]=glass
    # Restore the uncovered viewport corners before the outer bezel.
    for col in (slice(None,79),slice(-79,None)):
        area=bg[:94,col]
        holes=np.uint8(area.max(2)>243)
        if holes.any():area[:]=cv.inpaint(area,holes,5,cv.INPAINT_NS)
    matte=status_alpha(seq[0])[:104]
    for j in range(121):yield seq[j]
    split_curve=script('review10/material/portrait_flight.py').CHAT
    for n,(x,y,r) in enumerate(track):
        edge=round(split_curve[n]*780/1206.)
        shift=round(.3*(780.-edge))
        f=np.empty_like(rows)
        if edge:
            d=1.-.14*(1.-edge/780.)
            f[:,:edge]=cv.convertScaleAbs(rows[:,shift:shift+edge],alpha=d)
        if edge<780:
            f[:,edge:]=bg[:,:780-edge]
            # Match the chat translation from its native leading edge.
            # Keep the lower card and its video as one untorn surface.
            j=max(149,min(159,round(135+n*.68)))
            tile=seq[j]
            split=np.flatnonzero(((tile[220:640,:,0].astype('i')-tile[220:640,:,1])>28).mean(0)>.37)
            delta=min(20,int(split[0]) if len(split) else 0)
            data=tile[535:,delta:]
            if delta:data=cv.copyMakeBorder(data,0,0,0,delta,cv.BORDER_REPLICATE)
            f[535:,edge:]=data[:,:780-edge]
            if edge:
                start=max(0,edge-47)
                q=np.arange(start,edge)[None,:,None]
                shade=1.-.10*np.exp((q-edge)/15.)
                f[:,start:edge]=np.uint8(f[:,start:edge]*shade)
        f[:104]=np.rint(f[:104]*(1.-matte[...,None])).astype('u1')
        l,t=max(0,int(x-r)-52),max(0,int(y-r)-41)
        u,b=min(780,int(x+r)+52),min(1170,int(y+r)+62)
        layer=f[t:b,l:u]
        yy,xx=np.ogrid[t:b,l:u]
        s=r/84.
        patch=cv.warpAffine(sequence[n],np.float32([[s,0.,x-l-r],[0.,s,y-t-r]]),(u-l,b-t),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        depth=np.hypot(xx-x,yy-y-8.)-r
        opacity=(.14*(1.-sm((n-15.)/16.))+.035)*np.exp(-np.maximum(0.,depth/21.)**2)
        layer[:]=np.rint(layer*(1.-opacity[...,None])).astype('u1')
        mask=np.float32(sm((r+.2-np.hypot(xx-x+.5,yy-y+.5))/1.2))
        layer[:]=cv.blendLinear(patch,layer,mask,1.-mask)
        yield seq[121] if n==0 else f
    for n in range(153,169):
        g=seq[n]
        if n<settled:
            f=chat.copy()
            f[530:]=g[530:]
            g=f
        # Continue one live image through contact. Hand off on the
        # matching smile, without a second copy or a crossfade.
        if n<159:
            body=g[well]
            yy,xx=np.ogrid[-48:48,-48:48]
            blend=np.float32(sm((37.7-np.hypot(xx+.5,yy+.5))/1.25))
            patch=body.copy()
            patch[10:86,10:86]=cv.resize(sequence[n-121],(76,76),interpolation=cv.INTER_AREA)
            body[:]=cv.blendLinear(patch,body,blend,1.-blend)
        yield g
    yield from src

def opening(stream):
    # The native profile commits on a display callback after the avatar
    # tap. Compilation of the first profile frame can move that callback
    # across several ticks even when the tap is exactly on time. Measure
    # the actual start of the push, then place that whole live movement
    # on the same clock as the tap ring. Only the preceding hold changes.
    source=iter(stream)
    first,target=228,242
    for _ in range(first):yield next(source)
    window=[next(source) for _ in range(34)]
    small=np.stack([cv.resize(f,(78,117),interpolation=cv.INTER_AREA) for f in window])
    diff=np.abs(np.diff(small.astype('i2'),axis=0)).mean((1,2,3))
    active=np.flatnonzero(diff>1.5)
    if not len(active):raise ValueError('No native profile transition')
    start=int(active[0]+1)
    # The native sheet is visible to the right of the moving chat before
    # the video covers it. Reject a blocked main thread that delivered
    # the portrait already expanded, even if the tap itself was on time.
    tile=small[start:start+12,34:40,74:76].astype('i2')
    sheet=((tile.max(3)-tile.min(3)<19)&(tile.min(3)>180)).mean((1,2))
    poses=int((sheet>.61).sum())
    shift=target-(first+start)
    if poses<5 or abs(shift)>8 or diff[start-1:start+8].max()>20.:
        raise ValueError(('Incomplete native avatar push',first+start,poses,
                          round(float(diff[start-1:start+8].max()),1)))
    print('Profile push',first+start,'to',target,'phases',poses,flush=True)
    for i in np.rint(np.linspace(0,start-1,target-first)).astype(int):
        yield window[i].copy()
    yield from window[start:]
    yield from source

def closing(stream,root):
    # Native profile pop stops the avatar video on a snapshot on the first
    # drag event. Continue the very same embedded movie until the profile
    # has passed the right edge, independently from the Settings controls.
    from profile_buttons import position
    source=position(opening(stream),I/'prep'/root.parent.name/'animated_userpics/ios/skye-8.mp4')
    for _ in range(444):yield next(source)
    seq=list(source)
    upper=seq[0]
    restored=seq[-1]
    listview=wash(restored)
    movie=cv.VideoCapture(str(I/'prep'/root.parent.name/'animated_userpics/ios/skye-8.mp4'),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    movie.set(1,451)
    frames=[]
    for n in range(451,480):
        ok,g=movie.read()
        if not ok:raise ValueError('Incomplete profile source')
        frames.append(cv.cvtColor(cv.resize(g,(780,780)),cv.COLOR_BGR2RGB))
    movie.release()
    crop=np.s_[242:515:2,132:634:2,:]
    err=[cv.absdiff(g[crop],upper[crop]).mean() for g in frames]
    start=int(np.argmin(err))
    print('profile close source',451+start,round(err[start],3),flush=True)
    if err[start]>12:raise ValueError('Profile movie not registered')
    base=frames[start]
    y,x=np.ogrid[:780,:780]
    mask=np.float32(sm((727.-y)/125.)*(.48+.52*sm(y/312.)))
    # Exclude the back button, segmented progress and localized Edit item.
    mask[110:250]=0.
    mask[103:110]*=np.float32(sm((110.-np.arange(103,110)[:,None])/7.))
    mask[250:264]*=np.float32(sm((np.arange(250,264)[:,None]-250.)/14.))
    delta=np.float32(upper[:780])-base
    # Recover the real photo behind the island and status symbols from
    # the time-matched frame using adjacent undisturbed samples.
    # Remove all of the clock's last digit through column 188. Only
    # replace pixels near fixed symbols. That keeps the rounded story
    # corners intact and avoids a hard edge across the moving hairline.
    alpha=status_alpha(restored)
    distance=cv.distanceTransform(np.uint8(alpha<.03),cv.DIST_L2,5)
    feather=np.float32(sm((12.-distance)/9.))
    for l,r,t,b in [(105,201,33,98),(284,498,7,106),(523,719,33,98)]:
        left=np.median(delta[t:b,l-9:l,:],axis=1)[:,None,:]
        right=np.median(delta[t:b,r:r+9,:],axis=1)[:,None,:]
        a=np.linspace(0.,1.,r-l,dtype='f')[None,:,None]
        mix=feather[t:b,l:r,None]
        delta[t:b,l:r,:]=(1.-mix)*delta[t:b,l:r,:]+mix*((1.-a)*left+a*right)
    # Match the stationary system chrome from the native list with the
    # sequential white-to-black change of the original Review 13 pop.
    ink=alpha[:104]
    edge=[0,0,1,5,106,219,307,393,472,538,587,626,655,678,700,719,731,740,748,755,760,765,769,772,775,777,778,779,780]
    # Closing starts on its own clock. The original final list is still
    # used even when the native push started a few presentations early.
    for k in range(36):
        if k>=len(edge) or k==0:yield seq[min(k,len(seq)-1)];continue
        if edge[k]>=780:yield restored.copy();continue
        a=frames[min(len(frames)-1,start+k)]
        overlay=upper.copy()
        overlay[:780]=np.rint(np.clip(np.float32(base)+delta+mask[...,None]*(np.float32(a)-base),0,255)).astype('u1')
        f=listview.copy()
        x=edge[k]
        dx=round((780-x)*.3*float(sm((22-k)/10.)))
        if x:
            f[:,:x]=cv.convertScaleAbs(listview[:,dx:dx+x],alpha=1.-.12*(1.-x/780.))
        h,w=np.ogrid[:1170,:780-x]
        corner=122.-np.sqrt(np.maximum(0.,122.**2-np.maximum(0.,122.-h)**2))
        weight=np.float32(sm((w-corner+1.2)/2.1))
        patch=f[:,x:]
        patch[:]=cv.blendLinear(overlay[:,:780-x],patch,weight,1.-weight)
        white=np.zeros(780,'f')
        for lo,hi,threshold in [(90,195,449),(524,584,453),(584,640,455),(640,726,457)]:
            white[lo:hi]=254.*(1.-sm((444.+k-threshold+1.7)/2.4))
        f[:104]=np.rint(f[:104]*(1.-ink[...,None])+white[None,:,None]*ink[...,None]).astype('u1')
        if k==1:f=cv.addWeighted(f,.55,upper,.45,0.)
        yield f

def conversation(stream):
    # The chat message contains the supplied, 60 Hz avatar conversation
    # sticker. Reset the sticker's own phase clock after the navigation
    # commit without changing the live portrait, text or chat position.
    from rlottie_python import LottieAnimation
    src=R/'pipeline/clips/animated_userpics/assets/promo4/avatar-conversation.tgs'
    anim=LottieAnimation.from_tgs(str(src))
    for i,f in enumerate(stream):
        if i==151:
            gray=cv.cvtColor(f[:,370:768],cv.COLOR_RGB2GRAY)
            best=(-1.,)
            for pose in range(29,40,2):
                tile=np.asarray(anim.render_pillow_frame(pose,width=349,height=349))
                ink=cv.cvtColor(tile,cv.COLOR_RGBA2GRAY)
                _,score,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(gray[441:],ink[10:-10,10:-10],cv.TM_CCOEFF_NORMED))
                best=max(best,(score,360+x,431+y))
            score,x0,y0=best
            if score<.72 or not 380<x0<411 or y0+349>1170:
                raise ValueError('No matching localized avatar sticker '+str(best))
            print('Conversation sticker',x0,y0,round(score,3),flush=True)
        if 151<=i<=227:
            tile=np.asarray(anim.render_pillow_frame(i-118,width=698,height=698))
            art=cv.resize(tile,(349,349),interpolation=cv.INTER_AREA)
            crop=f[y0:y0+349,x0:x0+349]
            w=np.clip((art[:,:,3].astype('f')-217.)/38.,0.,1.)
            w*=np.float32(sm((i-151.)/3.)*sm((228.-i)/4.))
            crop[:]=cv.blendLinear(art[:,:,:3],crop,w,1.-w)
        yield f
