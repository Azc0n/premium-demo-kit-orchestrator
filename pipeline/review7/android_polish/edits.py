"""Per-frame edits for recorded Android Premium videos, applied before touch rings."""
import hashlib
from pathlib import Path
import subprocess

import cv2 as cv
import numpy as np

from android_render import Edit as OriginalEdit

def recorded_headers(e):
    """The 80 real frames before the first selected one, at 60 Hz of app time."""
    # The original Android capture uses timeScale=7. These are the nearest
    # raw frames to t0 + j*7/60. Last ID is included to verify the alignment.
    picks=[867, 874, 880, 886, 893, 899, 905, 911, 918, 924, 930, 936, 943, 949, 956, 962, 969, 975, 982, 988, 994, 1000, 1007, 1013, 1019, 1026, 1032, 1038, 1045, 1051, 1057, 1064, 1070, 1077, 1083, 1089, 1096, 1102, 1108, 1115, 1121, 1128, 1134, 1140, 1147, 1153, 1159, 1166, 1172, 1178, 1184, 1191, 1197, 1203, 1210, 1216, 1223, 1229, 1236, 1242, 1249, 1255, 1261, 1268, 1274, 1280, 1287, 1293, 1300, 1306, 1312, 1318, 1324, 1331, 1337, 1343, 1349, 1356, 1362, 1369, 1375]
    return recorded_frames(e,picks,'94d3868d7290d7587a9307eb43f1d29bf047802e0c95e95bef125bf11b740b17')

def recorded_frames(e,picks,expected):
    path=Path(e.src.path).with_name(e.key+'.android.en.raw.webm')
    digest=hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda:handle.read(2**20),b''):
            digest.update(chunk)
    if digest.hexdigest()!=expected:
        raise ValueError('Unexpected raw emulator recording for '+e.key)
    expr='+'.join(f'eq(n,{n})' for n in picks)
    vf=(f"select='{expr}',crop=1206:1809:0:0:exact=1,"
        "scale=780:1170:in_color_matrix=bt601:in_range=tv:"
        "flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=rgb24,settb=1/60,setpts=N")
    cmd=['ffmpeg','-v','error','-threads','3','-filter_threads','2','-i',path,'-an',
         '-vf',vf,'-frames:v',str(len(picks)),'-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
        for j in range(len(picks)):
            b=proc.stdout.read(1170*780*3)
            img=np.frombuffer(b,np.uint8).reshape(1170,780,3)
            if j==len(picks)-1:
                if not np.array_equal(img,e.still(0)):
                    raise ValueError('Pre-roll does not join frame 0')
            yield img
        if proc.wait():
            raise IOError('Could not select the emulator pre-roll')

def ease(t):
    u=np.clip(t,0.,1.)
    return u*u*(3.-2.*u)

def lead(t):
    u=np.clip(t,0.,1.)
    return 1.-(1.-u)**3*(1.+3.*u)

def mix(a,b,p):
    return cv.addWeighted(a,1.-p,b,p,0.)

def translate(a,x=0.,y=0.):
    return cv.warpAffine(a,np.float32([[1,0,x],[0,1,y]]),
                         (a.shape[1],a.shape[0]),borderMode=cv.BORDER_REPLICATE)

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
        dx=(191,149,111,85,61,45,32,23,16,11,8,5,3,2,1,0)[i-487]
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
            shift=dx if i>=491 else 61
            for a,b in ((69,214),(300,457),(557,713)):
                chip=grid[1054:,shift+a:shift+b]
                bg[1054:,a:b]=chip
    out=translate(bg,y=19*(1.-light_progress))
    out[:85]=bg[:85]
    light=1.-(1.-light_progress)*.14-.08*np.exp((np.arange(j,dtype=np.float32)-j)/23.)*(1.-ease((i-490)/4.))
    out[:j]=np.rint(out[:j]*light[:,None,None]).astype(np.uint8)
    if i<493:
        src=f if i<=490 else e.still(490)
        edge=85 if i<480 else (102,283,397,512,634,736,842,915,996,1058,1132)[min(i,490)-480]
        assert edge<=j
        shifted=translate(src,y=y-edge)
        out[j:]=shifted[j:]
    if i<471:out[:85]=mix(f[:85],out[:85],ease((i-464)/7.))
    return out

def gift_back(e,i,f):
    # The old profile is hidden below the pinwheel of its own navigation
    # in the native take. Reveal the same profile from the live pre-roll.
    if i==689:return e.still(0).copy()
    if i==609:e.headers=recorded_headers(e)
    prev=next(e.headers)
    if i==688:
        next(e.headers)
        if next(e.headers,None) is not None:
            raise ValueError('Wrong length of pre-roll')
        return prev.copy()
    h,w=f.shape[:2]
    p=lead((i-608)/45.)
    if p>=1.:return prev.copy()
    dx=w*p
    j=int(dx)
    # Measured from the arrow tip on the actual green page as it recedes.
    # Once only the blank strip at the left edge remains visible there are
    # no live models left to sample.
    off=0 if i<637 else (22,164,268,396,474,549,607,657,685,710)[min(i,646)-637]
    old=f if i<=646 else e.still(636)
    if i>646:off=0
    assert j>=off
    out=translate(old,x=dx-off)
    bg=translate(prev,x=-.18*w*(1.-p))
    light=1.-(1.-p)*.16-.10*(1.-ease((i-643)/10.))*np.exp((np.arange(j,dtype=np.float32)-dx)/22.)
    out[:,:j]=np.rint(bg[:,:j]*light[None,:,None]).astype(np.uint8)
    # Keep the native system bar glyphs fixed. Restore the unaltered
    # system bar as the contact shadow leaves the frame.
    out[:73,:j]=out[73:74,:j]
    out[:73,j:]=out[73:74,j:]
    bar=e.still(632)
    glyphs=np.clip(((bar[:73].astype('f')-bar[73:74])/np.maximum(255.-bar[73:74],1.)).mean(2),0.,1.)
    out[:73]=np.rint(out[:73]+(255.-out[:73])*glyphs[:,:,None]).astype('u1')
    return out

def frog_phase(e,f):
    # No frame of the WebM contains the intermediate pose at tick 177.
    # It does exist on the previous native 144-frame sticker cycle.
    # The two keyboard lines move the entire sticker up by exactly 77 px.
    a,b=e.still(32),e.still(33)
    out=f.copy()
    patch=out[200:509,355:746]
    old=a[277:586,355:746]
    new=b[277:586,355:746]
    # Preserve all unchanged wallpaper and the foreground header.
    active=np.uint8(cv.absdiff(new,old).max(2)>13)*255
    active=cv.GaussianBlur(cv.dilate(active,np.ones((5,5),np.uint8)),(5,5),1.)
    coef=active.astype('f')[:,:,None]/255.
    patch[:]=np.rint(patch+(new.astype('f')-patch)*coef).astype('u1')
    return out

def panel_height(i,f):
    # Track toolbar and content independently. The scaler quantizes them
    # differently near the end of each height change. Keep the app's exact
    # reveal of each word and only correct vertical displacement.
    if i<346:
        base=317
        source=(-76.97,-75.02,-72.42,-68.57,-63.36,-60.13,-55.64,-52.35,-49.15,-46.60,-44.67,-42.73,
                -41.37,-40.08,-39.44,-38.14,-38.14,-37.51,-37.50,-36.21,-36.20,-36.20,-35.60,-35.60)
        title={323:-54.98,324:-51.78,334:-36.89,335:-36.89}
        rate=.282
    else:
        base=346
        source=(-35.59,-34.94,-32.31,-29.09,-25.19,-21.31,-18.79,-14.9,-12.95,-9.73,-8.38,-6.46,
                -5.15,-3.90,-3.20,-2.61,-1.95,-1.26,-1.26,-.68,-.68,-.68,0.,0.)
        title={}
        rate=.271
    def spring(t):
        x=rate*t
        return 1.-(1.+x)*np.exp(-x)
    target=source[0]+(source[-1]-source[0])*spring(i-base)/spring(23)
    x=source[i-base]
    d=target-x
    y0=round(186+x)
    r=np.arange(f.shape[0],dtype='f')
    mask=np.clip((r-y0+9)/11,0,1)*np.clip((759-r)/19,0,1)
    dy=(d+(x-title.get(i,x))*np.clip((295+x-r)/18,0,1))*mask
    gx=np.broadcast_to(np.arange(780,dtype='f'),f.shape[:2])
    gy=np.broadcast_to((r-dy.astype('f'))[:,None],f.shape[:2])
    return cv.remap(f,gx,gy,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)

def ai_send(e,i,f):
    # The real app moved the sheet 177 px in one captured frame.
    # Start moving after the send tap, with the live conversation below.
    # The source remains uncovered wherever the new sheet has passed.
    h,w=f.shape[:2]
    p=lead((i-490)/16.)
    y=186+(h-186)*p
    y0=int(y)
    a=e.still(490)[186:].copy()
    # Preserve the live icons while they are in view.
    if i<=498:
        # The last rows of icons exit the old sheet under strong defocus.
        # Sample that defocus continuously instead of returning to a sharp
        # source when only the bottom few pixels remain.
        top=(361,456,621,724)[min(i,494)-491]
        source=f if i<495 else e.still(494)
        weight=ease((i-490)/4.)*.48
        a[282:338]=mix(a[282:338],source[top+282:top+338],weight)
    # Fill the rounding of the clipped source sheet from the same plain
    # surface to permit subpixel repositioning along its outer edge.
    a[:45,:45]=a[:45,46:47]
    a[:45,-45:]=a[:45,-47:-46]
    sheet=translate(a,y=y-y0)[:h-y0]
    # Match the native increase in blur as the sheet is dismissed.
    amount=4.6*p
    if amount>.25:sheet=cv.GaussianBlur(sheet,(0,0),amount)
    out=f.copy()
    # Composite only the true radius of the two leading corners.
    rows,cols=np.ogrid[y0:h,:w]
    radius=45.
    dx=np.maximum(0.,np.abs(cols-(w-1)*.5)-(w*.5-radius))
    dy=np.maximum(0.,y+radius-rows-.5)
    mask=np.clip(.5+radius-np.hypot(dx,dy),0.,1.).astype('f')
    if amount>.25:mask=cv.GaussianBlur(mask,(0,0),amount*.42)
    out[y0:]=np.rint(out[y0:]+(sheet.astype('f')-out[y0:])*mask[...,None]).astype('u1')
    return out

def saved_bar(e,f,orientation,stage=114):
    # The geometry above the circular controls is transparent in this skin.
    # Blur only the native green glass. Exclude status glyphs from the blur.
    if not hasattr(e,'bar_alpha'):
        mono=e.still(0)[:96].mean(2)
        e.bar_alpha=np.clip((255.-mono)/153.,0.,1.).astype('f')[...,None]
        e.blocker=np.ones((110,780),'f')
        e.blocker[:96]=1.-cv.dilate(np.float32(e.bar_alpha[:,:,0]>.03),np.ones((5,5),np.uint8))
    if orientation=='left':
        clean=f.copy()
        clean[:96]=255
        return clean
    weight=e.blocker
    rgb=f[:110].astype('f')*weight[:,:,None]
    small=cv.resize(np.dstack((rgb,weight)),(156,22),interpolation=cv.INTER_AREA)
    small=cv.GaussianBlur(small,(0,0),4.2)
    soft=small[:,:,:3]/np.maximum(small[:,:,3:],.001)
    soft=cv.resize(soft,(780,110),interpolation=cv.INTER_CUBIC)
    out=f.copy()
    out[:110]=np.clip(.975*soft+.5,0,255).astype('u1')
    # Taper into the curved top corners instead of a horizontal seam.
    y,x=np.ogrid[110:154,:780]
    band=out[110:154]
    p=ease((130.-y)/20.)*ease((band[:,:,1].astype('f')-np.maximum(band[:,:,0],band[:,:,2])-17.)/19.)
    # Only green background is affected. Preserve the native glass itself.
    band[:]=np.rint(band+(out[109:110].astype('f')-band)*p[:,:,None]).astype('u1')
    if stage<272:
        # Hide the slivers of the line otherwise visible between the two
        # floating controls. The list below stays live while the tag lands.
        y,x=np.ogrid[110:210,115:718]
        d1=np.hypot(np.maximum(0.,np.maximum(156.-x,x-549.)),y-154.5)
        d2=np.hypot(np.maximum(0.,650.-x),y-154.5)
        rim=ease((np.minimum(d1,d2)-42.5)/1.25)
        gap=ease((x-524.)/18.)*ease((675.-x)/17.)*ease((205.-y)/6.)
        lower=ease((216.-stage)/2.)*ease((y-190.)/7.)*ease((210.-y)/3.)
        coef=rim*np.maximum(gap,lower)
        base=out[110:210,115:718]
        field=out[109:110,115:718].astype('f')
        alpha=ease((y-142.)/70.)[:,:,None]
        wall=np.median(out[198:204,260:533],axis=(0,1))
        shadow=1.-.046*np.exp(-np.square((np.minimum(d1,d2)-44.)/5.))
        clean=(field+(wall-field)*alpha)*shadow[:,:,None]
        base[:]=np.rint(base+(clean-base)*coef[:,:,None]).astype('u1')
    if 272<=stage<=280:
        # Use the moving capsules' own positions from the recorded search
        # animation. Suppress just the lettering behind the transparent gap.
        r=np.s_[109:201,565:718]
        chunk=out[r]
        band=out[104:105,565:718].astype('f')
        gray=chunk[:,:,1].astype('f')
        mask=ease((band[:,:,1]+7.-gray)/14.)
        # Middle rows contain the trailing search icon on its way out.
        if stage<=274:mask[26:77,53:]=0.
        y=np.arange(109,201,dtype='f')[:,None]
        under=band+(np.median(out[199:204,203:510],axis=(0,1))-band)*ease((y-146.)/66.)[:,:,None]
        chunk[:]=np.rint(chunk+(under-chunk)*mask[:,:,None]).astype('u1')
    if orientation=='right':return out
    return saved_clock(e,out,0.)

def saved_clock(e,f,edge):
    # Tint each glyph only as the actual page edge travels under it.
    # This keeps the clock and the status icons locked to the viewport.
    u=ease((np.arange(780,dtype='f')-edge+8.)/16.)
    ink=102.+153.*u[None,:,None]
    f[:96]=np.rint(f[:96]+(ink-f[:96])*e.bar_alpha).astype('u1')
    return f

def saved_slide(e,t,reverse):
    from saved6 import _position
    p=_position(t)
    if reverse:p=1.-p
    if p<=.0001:return e.still(0).copy()
    second=e.still(554 if reverse else 114)
    if p>=.9999:return saved_bar(e,second,'fixed',554 if reverse else 114)
    left=saved_bar(e,e.still(0),'left')
    right=saved_bar(e,second,'right',554 if reverse else 114)
    x=780.*(1.-p)
    m=np.float32([[1,0,-780.*p*.19],[0,1,0]])
    out=cv.warpAffine(left,m,(780,1170),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    col=np.arange(780,dtype='f')
    fade=(1.-.235*p)*(1.-.12*np.clip(1.-(x-col)/25.,0.,1.)**2)
    out=np.uint8(.5+out*fade[None,:,None])
    m[0,2]=x
    moving=cv.warpAffine(right,m,(780,1170),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    mask=np.clip(col+1.-x,0.,1.)
    out=np.uint8(.5+out+(moving.astype('f')-out)*mask[None,:,None])
    return saved_clock(e,out,x)


def saved_search(e,i,f):
    # The native title and old chat text show through the hint and through
    # the row of tags. Dissolve each into the same bare glass separately.
    t=i-271
    out=f.copy()
    before=e.still(271)
    after=e.still(288)
    if t<6:
        q=ease(t/6.)
        text=before[110:200,109:552].copy()
        white=before[110:200,530:551].mean(axis=1,keepdims=True)
        y,x=np.ogrid[110:200,109:552]
        inside=np.clip(45.-np.hypot(np.minimum(0.,x-156),y-154.5),0.,1.)[:,:,None]
        out[110:200,109:552]=np.rint(text+(white-text)*inside*q).astype('u1')
    else:
        q=ease((t-6.)/7.)
        text=after[110:200,109:552].copy()
        white=after[110:200,537:551].mean(axis=1,keepdims=True)
        y,x=np.ogrid[110:200,109:552]
        inside=np.clip(45.-np.hypot(np.minimum(0.,x-156),y-154.5),0.,1.)[:,:,None]
        out[110:200,109:552]=np.rint(text+(white-text)*inside*(1.-q)).astype('u1')
    if t<5:
        # Capture a natural fade of the trailing search and layout glyphs.
        y,x=np.ogrid[127:185,619:758]
        old=before[127:185,619:758]
        mask=(np.clip((220.-old.mean(axis=2))/55.,0.,1.)*(1.-ease(t/3.)))[:,:,None]
        target=out[127:185,619:758]
        target[:]=np.rint(target+(old.astype('f')-target)*mask).astype('u1')
    # The green check mark is measured at x=612.5 on f274 and 648 on
    # f286. Follow a continuous version of the native spring into position.
    roi=np.s_[203:278,:]
    if t<5:
        q=ease(t/5.)
        a=before[roi]
        clean=cv.GaussianBlur(a,(0,0),7.2)
        out[roi]=mix(a,mix(clean,cv.GaussianBlur(after[roi],(0,0),7.2),q),q)
    else:
        q=ease((t-5.)/7.)
        u=max(0.,1.-(t-3.)/11.)**3
        k=1.-.151*u
        affine=np.float32([[k,0.,648*(1.-k)-35.5*u],[0.,k,37.5*(1.-k)-5.*u]])
        bg=after[roi]
        tile=cv.warpAffine(bg,affine,(780,75),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        out[roi]=tile if q==1. else mix(cv.GaussianBlur(bg,(0,0),7.2),tile,q)
    return out


def saved_menu(e,i,f):
    # Spring scale and anchor position share one continuous transform.
    # Rounding the size and origin separately had repeated a whole phase.
    t=i-119
    start=e.still(119)
    expanded=e.still(180)
    scale=f.shape[1]/402.
    dim=ease((t-1)/9.)
    out=cv.convertScaleAbs(start,alpha=1.-.18*dim)
    out[round(541*scale):]=start[round(541*scale):]
    # Place the exact maximum on a single 60 Hz sample so both sides
    # of the spring turn have a distinct position.
    peak=1.-2.*1.45/(3.*2.45)
    u=np.interp(t-1,(0.,12.,19.),(0.,peak,1.))
    phase=1.+(u-1.)**2*(2.45*(u-1.)+1.45)
    regions=((59,298,261,540,19,(226,529),1,.24),(18,219,323,291,27,(256,295),2,.34))
    return popup_surfaces(out,expanded,scale,t,phase,regions)

def popup_surfaces(out,expanded,scale,t,phase,regions):
    for l,top,r,b,rad,anchor,delay,amp in regions:
        a=1.+(phase-1.)*amp
        x0,y0,x1,y1=[round(z*scale) for z in (l,top,r,b)]
        ax,ay=[z*scale for z in anchor]
        src=expanded[y0:y1,x0:x1]
        left=(x0-ax)*a+ax
        right=(x1-ax)*a+ax
        upper=(y0-ay)*a+ay
        bottom=(y1-ay)*a+ay
        x=int(left)-1
        y=int(upper)-1
        w=int(np.ceil(right))-x+1
        h=int(np.ceil(bottom))-y+1
        m=np.float32([[a,0.,left-x+(a-1.)*.5],[0.,a,upper-y+(a-1.)*.5]])
        tile=cv.warpAffine(src,m,(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        rr=scale*rad*a
        rows,cols=np.ogrid[y:y+h,x:x+w]
        dx=np.maximum(0.,rr-np.minimum(cols+.5-left,right-cols-.5))
        dy=np.maximum(0.,rr-np.minimum(rows+.5-upper,bottom-rows-.5))
        weight=(np.clip(rr+.5-np.hypot(dx,dy),0.,1.)*ease((t-delay)/6.)).astype('f')
        chunk=out[y:y+h,x:x+w]
        # Cover the text underneath before resolving the labels. At alpha
        # 0.5 the two sets of words must not be legible at the same time.
        reveal=ease((t-delay-2.)/5.)
        if reveal<1.:
            soft=cv.GaussianBlur(cv.resize(tile,None,fx=.25,fy=.25,interpolation=cv.INTER_AREA),(0,0),3.3)
            tile=mix(cv.resize(soft,(w,h),interpolation=cv.INTER_LINEAR),tile,reveal)
        chunk[:]=np.rint(chunk+(tile.astype('f')-chunk)*weight[...,None]).astype('u1')
    return out

def voice_tail(e,i,f):
    # This take has two irregularities in the final sticker cycle. Use
    # the same animation captured before the script starts. Both joins
    # match exactly, including the chat and its native translucent controls.
    if i==449:return e.still(0).copy()
    if i==427:
        picks=[312, 318, 324, 330, 336, 342, 348, 354, 360, 366, 373, 378, 383, 389, 393, 399, 404, 410, 413, 417, 422, 426, 430, 435]
        e.voice=recorded_frames(e,picks,'6d9eaf05f8dfe75051052c15b4379fe8803b9fad737fe2db34fd90b9db12b682')
        if not np.array_equal(next(e.voice),e.still(426)):
            raise ValueError('Unexpected voice loop start')
    frame=next(e.voice)
    if i==448:
        next(e.voice)
        if next(e.voice,None) is not None:
            raise ValueError('Wrong length of pre-roll')
    return frame.copy()

def profile_video(e,i,f):
    if i in (143,144):
        # The embedded sticker entered its spring one frame early, then
        # held at 145. Restore the same movement as the previous cycle.
        frame=f.copy()
        frame[629:1041,332:753]=e.still(i-1)[629:1041,332:753]
        return frame
    # The avatar loops at 155 in this take, one slot before the previous
    # capture. Keep the fade completely inside the small avatar.
    frame=f.copy()
    r=np.s_[109:201,103:198]
    before=f if i<155 else e.still(154)
    after=f if i>=155 else e.still(155)
    frame[r]=mix(before[r],after[r],ease((i-150)/9.))
    return frame

def reaction_menu(e,i,f):
    # Both surfaces share a continuous spring. Delay individual letters
    # until the old content is obscured by the glass.
    t=i-112
    still=e.still(112)
    out=cv.convertScaleAbs(still,alpha=1.-.174*ease(t/10.))
    u=min(t/17.,1.)
    p=1.+(u-1.)**2*(2.10*(u-1.)+1.10)
    regions=((58,188,259,476,13,(171,192),0,.31),(18,130,322,179,25,(169,156),0,.45))
    popup_surfaces(out,e.still(137),f.shape[1]/402.,t,p,regions)
    # The cat at the bottom keeps moving even while the controls open.
    old=float(still[970:1020,745:775].mean())
    new=float(f[970:1020,745:775].mean())
    ratio=old/max(new,1.)*(1.-.174*ease(t/10.))
    w=np.clip((np.arange(961,1170)-961)/46.,0.,1.)[:,None,None]
    cut=out[961:]
    under=f[961:].astype('f')*ratio
    cut[:]=np.uint8(.5+np.clip(cut+(under-cut)*w,0.,255.))
    return mix(out,f,ease((t-10.)/9.))

def reaction_glass(e,i,f):
    # The picker expands into the status area, so remove the header effect
    # before its first icons arrive. Reapply after the icon row is gone.
    alpha=ease((i-41.)/10.)*(1.-ease((i-222.)/7.))+ease((i-507.)/11.)*(1.-ease((i-686.)/12.))
    if alpha<=0:return f
    if not hasattr(e,'time_mask'):
        clean=e.still(0)[:109].astype('f')
        bg=cv.morphologyEx(clean,cv.MORPH_CLOSE,np.ones((17,17),np.uint8))
        e.time_mask=1.-np.clip((bg-clean)/np.maximum(bg,1.),0.,.9)
        e.time_mask[:33]=1.
        e.time_mask[68:]=1.
        e.time_mask[:,135:660]=1.
        e.time_mask[:,:50]=1.
        e.time_mask[:,733:]=1.
    clear=f[:109]/e.time_mask
    patch=cv.resize(clear,(156,22),interpolation=cv.INTER_AREA)
    patch=cv.GaussianBlur(patch,(0,0),4.25)
    plate=cv.resize(patch,(780,109),interpolation=cv.INTER_CUBIC)
    plate*=e.time_mask
    # Feather to the app's native action bar underneath.
    mixmap=(alpha*ease((109.-np.arange(109))/29.))[:,None,None]
    out=f.copy()
    out[:109]=np.rint(np.clip(f[:109]+(plate-f[:109])*mixmap,0.,255.)).astype('u1')
    return out

def love_row(e,i,f):
    # A monochrome row passes between the Mad Emoji and Telemoji packs.
    # Sample full-colour playing stickers from the actual Telemoji grid
    # earlier in this same recording. Preserve the pack icon, the moving
    # list, the top clipping edge and the fixed Android home indicator.
    phase=i-245
    center=(1160,1076,1015,946,872,791,725,663)[phase]
    source=e.still(208+phase)
    out=f.copy()
    y0=max(674,center-46)
    y1=min(1170,center+46)
    sequence=((247,973),(151,973),(342,973),(247,877),(437,973),(723,973),(627,973))
    for target,(x,y) in zip((151,246,342,437,533,627,723),sequence):
        yoff=y-center
        out[y0:y1,target-48:target+48]=source[y0+yoff:y1+yoff,x-48:x+48]
    if i==245:
        bar=np.s_[1139:1153,277:502]
        clean=e.still(246)
        alpha=clean[bar].astype('f')/np.maximum(1.,clean[1133:1139,277:502].mean(axis=0))
        out[bar]=np.uint8(.5+out[bar]*np.clip(alpha,0.,1.))
    return out

def gift_tile(e,frame):
    if not hasattr(e,'gift_tiles'):
        e.gift_tiles={}
        # Locate the moving lip of the white gift sheet, then crop the
        # original animated parcel into its resting display coordinates.
        tops=(433,357,307,272,244,223,208,198,188,183,179,175,174,172,171,171,171)
        for j,shot in enumerate(e.src.frames(e.geo.crop,170,29),start=170):
            top=tops[j-170] if j<187 else 170
            a=shot[top+6:top+318,234:546]
            e.gift_tiles[j]=cv.resize(a,(151,151),interpolation=cv.INTER_AREA)
    return e.gift_tiles[frame]

def preface_gift(e,i,f,original):
    # The Android seed shows a collectible helmet even before the user
    # upgrades the wrapped gift. The white tile should show the item in
    # the actual Received Gift sheet. Keep the avatar and scarcity ribbon.
    crop=(1152,1130,1109,1089,1071,1053,1036,1018,1006,993,980,971,
          962,954,947,941,937,934,932,931)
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
        edge=int(max((1111,920,734,617,506,433,357)[i-165],1170.-1000.*p))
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

def polish(e,i,f,original):
    if e.key=='away_message':
        from away import violet
        return violet(original(e,i,f),i)
    if e.key=='animated_emoji' and 245<=i<=252:return love_row(e,i,f)
    if e.key=='gifts' and 61<=i<=171:return preface_gift(e,i,f,original)
    if e.key=='infinite_reactions':
        if 113<=i<=131:f=reaction_menu(e,i,f)
        return reaction_glass(e,i,f)
    if e.key=='animated_userpics' and i==226:
        # The title has finished fading and the next frame already has
        # a dimmer. Bring in the first part of the native dimmer here.
        return mix(f,e.still(227),.22)
    if e.key=='animated_userpics' and (i in (143,144) or 151<=i<=159):
        return profile_video(e,i,f)
    if e.key=='voice_to_text' and i>=427:return voice_tail(e,i,f)
    if e.key=='gifts':
        if 465<=i<503:return gift_dismiss(e,i,f)
        if i>=609:return gift_back(e,i,f)
    if e.key=='ai_compose':
        if i==177:return frog_phase(e,f)
        if 318<=i<340 or 347<=i<369:return panel_height(i,f)
        if 491<=i<506:return ai_send(e,i,f)
    if e.key=='saved_tags':
        if 62<=i<=101:return saved_slide(e,i-62,False)
        if 565<=i<600:return saved_slide(e,i-572,True)
        if 102<=i<565:
            layer=saved_menu(e,i,f) if 121<=i<=139 else original(e,i,f)
            if 272<=i<288:layer=saved_search(e,i,layer)
            return saved_bar(e,layer,'fixed',i)
    return original(e,i,f)


class Edit(OriginalEdit):
    def __call__(self, frame_index, pixels):
        return polish(self, frame_index, pixels, OriginalEdit.__call__)
