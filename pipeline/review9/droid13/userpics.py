"""Move the captured profile into place as one continuous portrait."""
import cv2 as cv
import numpy as np
from edits import ease, mix


def feather(t):
    u = np.clip(t, 0., 1.)
    return u*u*u*(10.+u*(-15.+6.*u))


def setup(e):
    # The shared portrait is already running in the avatar. Keep its exact
    # phase during the brief interval in which the client's fullscreen
    # player is still obscured. Preserve the real controls and profile.
    from emoji8 import assets
    stream=cv.VideoCapture(str(assets(e)/'skye-8.mp4'),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
    offset=18
    for _ in range(226+offset):
        if not stream.grab():raise ValueError('Portrait ended before handoff')
    e.live={}
    e.photo={}
    overlay=e.still(247)
    weight=feather((np.arange(780)-564.)/87.).astype('f')[:,None,None]
    ok,next_frame=stream.read()
    if not ok:raise ValueError('Missing first handoff image')
    for i in range(226,249):
        current=next_frame
        ok,next_frame=stream.read()
        if not ok:raise ValueError('Portrait ended during handoff')
        x=mix(next_frame,current,ease((i-226.)/16.))
        x=cv.resize(cv.cvtColor(x,cv.COLOR_BGR2RGB),(780,780),interpolation=cv.INTER_CUBIC)
        e.photo[i]=x
        frame=overlay.copy()
        frame[:780]=np.uint8(.5+x+(frame[:780].astype('f')-x)*weight)
        e.live[i]=frame
    stream.release()
    e.bg = e.still(225)
    clean = e.bg[:85].astype('f')
    ground = cv.morphologyEx(clean,cv.MORPH_OPEN,np.ones((13,13),np.uint8))
    e.glyphs = np.clip((clean-ground)/np.maximum(255.-ground,1.),0.,1.)
    e.glyphs[:28] = 0.
    e.glyphs[69:] = 0.
    e.glyphs[:,135:660] = 0.
    e.glyphs[:,:46] = 0.
    e.glyphs[:,732:] = 0.
    e.bg = e.bg.copy()
    e.bg[:85] = np.uint8(.5+ground)
    e.shadow = cv.GaussianBlur(cv.resize(e.bg,(156,234),interpolation=cv.INTER_AREA),(0,0),4.)
    e.shadow = cv.resize(e.shadow,(780,1170),interpolation=cv.INTER_LINEAR)
    e.grid = np.ogrid[:924,:780]


def no_chrome(e,i):
    # Native Android extends the square video with a frosted backdrop.
    # Defocus the actual image progressively under the arriving controls.
    photo=e.photo[min(248,i)]
    backdrop=cv.copyMakeBorder(photo,0,144,0,0,cv.BORDER_REFLECT_101)
    part=backdrop[370:]
    tex=cv.resize(part,(156,111),interpolation=cv.INTER_AREA)
    small=cv.GaussianBlur(tex,(0,0),3.)
    big=cv.GaussianBlur(tex,(0,0),10.)
    layers=[cv.resize(x,(780,len(part)),interpolation=cv.INTER_CUBIC).astype('f') for x in (small,big)]
    y=np.arange(370,924,dtype='f')[:,None,None]
    medium=feather((y-602.)/169.)
    near=feather((y-545.)/165.)
    shadow=1.-.2*feather((y-550.)/337.)
    soft=layers[0]+medium*(layers[1]-layers[0])
    part[:]=np.uint8(.5+shadow*(part+(soft-part)*near))
    return backdrop


def reveal(e,i,f):
    if not hasattr(e,'live'):
        setup(e)
    t = i-225
    # No old label is removed before contact. Fade it while the live
    # portrait begins its expansion and the wallpaper goes out of focus.
    if t<=0:
        f = f.copy()
        f[115:193,275:560] = e.still(216)[115:193,275:560]
        return f
    q = ease(t/20.)
    q = 1.-(1.-q)**1.42
    header = ease((t-15.)/8.)
    body = ease((t-9.)/12.)
    chrome = ease((t-11.)/12.)
    if t<=23:
        raw = e.live[i]
        if t>=18:
            raw = mix(raw,f,ease((t-18.)/5.))
    else:
        raw = f
    clean = no_chrome(e,i)
    clean[104:223] = mix(clean[104:223],raw[104:223],header)
    clean[99:110] = mix(clean[99:110],f[99:110],header)
    clean[558:] = mix(clean[558:],raw[558:924],chrome)
    # Profile card arrives independently of the image. Keep the
    # transition edge continuous with the portrait's actual lower edge.
    bg = mix(e.bg,e.shadow,ease(t/10.))
    if t<7:
        roi = np.s_[115:193,275:560]
        bg[roi] = mix(e.still(216)[roi],bg[roi],ease(t/7.))
    if body>0:
        base = raw[924:]
        plane = np.broadcast_to(base[-5:-4,0:1],base.shape)
        dy = 21.*(1.-ease((t-13.)/12.))
        card = cv.warpAffine(base,np.float32([[1,0,0],[0,1,dy]]),(780,246),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        plate = mix(np.ascontiguousarray(plane),card,ease((t-13.)/12.))
        bg[924:] = mix(bg[924:],plate,body)
        bg[312:924] = mix(bg[312:924],np.full_like(bg[312:924],242),body)
    x0 = 58.4*(1.-q)
    y0 = 106.7*(1.-q)
    width = 209.5+570.5*q
    height = 209.5+714.5*q
    radius = 104.7*(1.-q)
    ratio = width/780.
    first = cv.warpAffine(clean,np.float32([[ratio,0,x0],[0,ratio,y0]]),(780,924),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    yy,xx = e.grid
    dx = np.maximum(radius-np.minimum(xx+.5-x0,x0+width-xx-.5),0.)
    dy = np.maximum(radius-np.minimum(yy+.5-y0,y0+height-yy-.5),0.)
    mask = np.clip(radius+.5-np.hypot(dx,dy),0.,1.).astype('f')
    if radius<.5:mask[:]=1.
    if t<20:
        shadow=cv.GaussianBlur(cv.resize(mask,(156,185)),(0,0),3.)
        shadow=cv.resize(shadow,(780,924),interpolation=cv.INTER_LINEAR)
        bg[:924]=np.rint(bg[:924]*(1.-.145*shadow[:,:,None])).astype('u1')
    bg[:924] = np.uint8(.5+bg[:924]+(first.astype('f')-bg[:924])*mask[...,None])
    bg[:85] = np.uint8(.5+bg[:85]+(255.-bg[:85])*e.glyphs)
    if t>=20:
        bg[:98] = mix(bg[:98],f[:98],ease((t-20.)/4.))
    if t>=23:
        bg = mix(bg,f,ease((t-23.)/3.))
    return bg



def status(e,i,f):
    # Preserve the contrast of the clock on each side of the travelling
    # page edge. Android otherwise fades it to white over a white screen.
    if not hasattr(e,'bar_ink'):
        e.bar_ink = e.still(0)[:89].copy()
        e.bar_alpha = np.clip((255.-e.bar_ink.astype('f')) / 155.,0.,1.)
        e.bar_alpha[:31]=0.
        e.bar_alpha[66:]=0.
        e.bar_alpha[:,132:665]=0.
    edge = np.flatnonzero(np.min(f[17:23].mean(0),axis=-1) < 242)
    edge = edge[0] if edge.size else 780
    out = f.copy()
    band = out[:89]
    # The left page has a plain white background. The moving right page
    # can have the portrait, the wallpaper or the avatar behind the icons.
    phase = ease((np.arange(780)-edge+2.)/4.)[None,:,None].astype('f')
    if i<120:
        band[:] = np.maximum(band,np.uint8(.5+255.*e.bar_alpha*phase))
    else:
        clean = band.copy()
        for sl in (np.s_[30:67,46:137],np.s_[30:67,658:737]):
            mask = cv.dilate(np.uint8(e.bar_alpha[sl].mean(-1)>.035),np.ones((3,3),np.uint8))
            clean[sl] = cv.inpaint(band[sl],mask,2.8,cv.INPAINT_TELEA)
        card = clean+(255.-clean)*e.bar_alpha
        # Full replacement only on the glyphs and their antialiasing halo.
        coverage = cv.dilate(np.float32(e.bar_alpha.mean(-1)>.035),np.ones((3,3),np.uint8))
        band[:] = np.uint8(.5+band+(card-band)*coverage[...,None])
    band[:] = np.uint8(.5+e.bar_ink+(band.astype('f')-e.bar_ink)*phase)
    return out


def apply(e,i,f):
    from portrait8 import avatar, profile, conversation
    if i<=224:f=avatar(e,i,f)
    if 126<=i<225:f=conversation(e,i,f)
    if 102<=i<=119 or 447<=i<=463:
        return status(e,i,f)
    if i==469:
        # The first two display ticks after the return use one decoded frame.
        return mix(e.still(468),e.still(470),.5)
    if 218<=i<251:
        return reveal(e,i,f)
    if 251<=i<=446:
        return profile(e,i,f)
    return f
