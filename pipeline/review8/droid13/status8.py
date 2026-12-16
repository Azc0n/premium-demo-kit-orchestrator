"""Show the populated native status picker on both openings."""
import cv2 as cv
import numpy as np
from edits import ease,mix
import call8


def panel(e,i,f,a):
    t=i-a
    if t==0:
        e.base_profile=f.copy()
        if a==53:
            e.loaded=[r[413:997,171:758].copy() for r in e.src.frames(e.geo.crop,247,25)]
            # Preserve the current star and first two status tiles from
            # the first opening. The second opening promotes the selected
            # desktop duck to the leading slot in the recently used row.
            e.initial=e.still(100)[609:760,182:324].copy()
            y,x=np.ogrid[413:997,171:758]
            edge=np.hypot(np.maximum(abs(x-465.)-268.,0.),np.maximum(abs(y-717.)-252.,0.))
            shape=np.clip(23.3-edge,0.,1.)
            shape=np.maximum(shape,np.clip(6.85-np.hypot(x-502.5,y-422.6),0.,1.))
            e.panel_matte=np.maximum(shape,np.clip(13.4-np.hypot(x-521.3,y-440.5),0.,1.)).astype('f')
        return f
    q=min(1.,t/20.)
    p=1.+(q-1.)**2*(2.1*(q-1.)+1.1)
    # The native profile dimmer has a measured transmission of .40.
    k=ease(t/10.)
    base=cv.convertScaleAbs(e.base_profile,alpha=1.-k*.599)
    base[:82]=mix(e.base_profile[:82],e.still(75 if a==53 else 251)[:82],k)
    if a==53:
        tile=e.loaded[max(0,min(24,t-22))].copy()
        tile[196:347,11:153]=e.initial
    else:tile=e.loaded[0]
    s=.47+.53*p
    mat=np.float32([[s,0.,465.-294.*s],[0.,s,415.-2.*s]])
    card=cv.warpAffine(tile,mat,(780,1170),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    mask=cv.warpAffine(e.panel_matte,mat,(780,1170),flags=cv.INTER_LINEAR)*ease(t/6.)
    if t<6:
        bg=defocus(base,18.)
        s=ease(t/2.)*cv.warpAffine(e.panel_matte,mat,(780,1170),flags=cv.INTER_LINEAR)
        base=np.uint8(.5+base+(bg.astype('f')-base)*s[:,:,None])
    result=np.uint8(.5+base+(card.astype('f')-base)*mask[:,:,None])
    if a==53:
        if i>=100:
            u=ease((i-99.)/3.)
            result=mix(result,f,u)
            result[570:806,182:324]=f[570:806,182:324]
    elif t>=23:
        result=mix(result,f,ease((t-23.)/5.))
    return result


def smoothfx(e,i,f,start,end):
    # Only resample a display interval if the application has repeated the
    # burst frame. Keep the intervening name text and call layout untouched.
    if i==start:
        source=e.status_source if start>=call8.CUT else e.src
        e.effect_frames=iter(source.frames(e.geo.crop,start+2,end-start))
        e.prev_burst=f
        return f
    after=next(e.effect_frames)
    prev=e.prev_burst
    e.prev_burst=f
    if i==end:del e.effect_frames
    d0=float(cv.mean(cv.absdiff(prev,f))[0])
    d1=float(cv.mean(cv.absdiff(f,after))[0])
    if (d0<.16*d1 and d1>.15) or i in (552,578,582,1015):
        out=mix(prev,after,.5)
        out[:76]=f[:76]
        return out
    return f


def apply(e,i,f):
    if 53<=i<=101:return panel(e,i,f,53)
    if 219<=i<=246:return panel(e,i,f,219)
    if 106<=i<=115:return close(e,i,f)
    if i==257:return mix(e.still(256),e.still(258),.5)
    if 440<=i<=459 or 514<=i<=525:
        import timer8
        return timer8.apply(e,i,f)
    if 607<=i<634:return show_list(e,i,f)
    if call8.CUT<=i<1169:f=call8.recording(e,i,f)
    if 888<=i<=904:f=call_entry(e,i,f)
    if 904<=i<=1162:f=call_bar(e,i,f)
    for lo,hi in ((122,193),(533,598),(664,759),(927,1121)):
        if lo<=i<=hi:return smoothfx(e,i,f,lo,hi)
    return f


def call_bar(e,i,f):
    # Android keeps its dark glyph style when the voice panel crosses the
    # clock. Sample the real glyph coverage in the team profile instead.
    if not hasattr(e,'call_glyph'):
        g=e.still(0)[:76].astype('f').mean(2)
        mask=np.clip((238.-g)/166.,0.,1.)
        mask[:32]=mask[67:]=0.
        mask[:,:42]=mask[:,141:659]=mask[:,737:]=0.
        e.call_glyph=mask[:,:,None]
    band=f[:76]
    weight=ease((92.-band.astype('f').mean(2))/72.)[:,:,None]
    p=ease((i-903.)/6.)*ease((1163.-i)/6.)*weight
    band[:]=np.uint8(.5+band+(250.-band)*p*e.call_glyph)
    return f


def show_list(e,i,f):
    # The profile and the list have different origins; derive both from
    # actual settled pages, leaving the Android status strip in place.
    right=e.still(608)
    left=e.still(633)
    phase=np.clip((i-607.)/27.,0.,1.)
    p=1.-(1.-phase)**3*(1.+3.*phase)
    speed=780./27.*12.*phase*(1.-phase)**2
    dx=p*780.
    a=cv.warpAffine(left,np.float32([[1.,0.,-.22*(780.-dx)],[0.,1.,0.]]),(780,1170),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    b=cv.warpAffine(right,np.float32([[1.,0.,dx],[0.,1.,0.]]),(780,1170),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    if speed>6.:
        b=cv.GaussianBlur(b,(15,1),speed*.075)
        a=cv.GaussianBlur(a,(7,1),speed*.023)
    x=np.arange(780,dtype='f')
    shadow=1.-.13*(1.-p)-.105*ease((1.-p)/.11)*np.exp(np.minimum(0.,x-dx)/22.)
    alpha=np.clip((dx-x+.5),0.,1.)
    out=np.uint8(.5+b+(a*shadow[None,:,None]-b)*alpha[None,:,None])
    out[:83]=mix(right[:83],left[:83],p)
    return out


def defocus(image,radius):
    h,w=image.shape[:2]
    if radius<.22:return image
    if radius<=3.:
        return cv.GaussianBlur(image,(0,0),radius)
    small=cv.resize(image,(w//5,h//5),interpolation=cv.INTER_AREA)
    soft=cv.GaussianBlur(small,(0,0),radius/5.)
    return cv.resize(soft,(w,h),interpolation=cv.INTER_CUBIC)


def close(e,i,f):
    # Retire the picker as one rounded surface. The profile underneath
    # is sampled only after its controls have become unobstructed.
    t=(i-105.)/11.
    p=ease(t)
    prev=e.still(105)
    clean=e.still(116)
    base=cv.convertScaleAbs(clean,alpha=.4+.6*p)
    # Native dimming exits in a single vsync at f108. Correct only its
    # transmission, without mixing two positions of the animated status.
    luminance=clean[230:250,110:130].mean()/f[230:250,110:130].mean()
    base[:428]=cv.convertScaleAbs(f[:428],alpha=luminance*(.4+.6*p))
    base[:74]=mix(prev[:74],clean[:74],p)
    scale=1.-.108*p
    mat=np.float32([[scale,0.,465.-294.*scale],[0.,scale,415.-2.*scale]])
    sprite=prev[413:997,171:758].copy()
    sprite[:56,242:392]=e.loaded[2][:56,242:392]
    sprite=defocus(sprite,4.5*ease((t-.21)/.55))
    card=cv.warpAffine(sprite,mat,(780,1170),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    shape=cv.warpAffine(e.panel_matte,mat,(780,1170),flags=cv.INTER_LINEAR)
    frost=defocus(base,25.*(1.-p))
    opacity=(ease((.995-t)/.36)*shape)[:,:,None]
    plate=np.uint8(.5+base+(frost.astype('f')-base)*opacity)
    return np.uint8(.5+plate+(card.astype('f')-plate)*((1.-p)*shape)[:,:,None])


# Vertical edge of the live Android group call and its title offset. The
# emulator occasionally left only half of one display step at the upper edge.
NATIVE=(1074,1007,938,829,739,664,564,502,427,376,319,279,237,200,165,136,113,96,73,58)
TITLE=(22,19,15,11,9,7,4,3,2,2,1,0,0,0,0,0,0,0,0,1)
TARGET=(1074,1007,925,835,742,652,569,493,426,368,317,272,232,197,165,138,115,94,75,58)


def call_entry(e,i,f):
    if i==888:
        e.room=list(e.status_source.frames(e.geo.crop,886,len(NATIVE)))
    k=i-886
    y=NATIVE[k]
    goal=TARGET[k]
    delta=goal-y
    if not delta:return call8.banner(e,i,f,goal)
    out=f.copy()
    # Advance the backdrop's native dimming without moving the wallpaper,
    # duck or inset header. Only the group call travels in display space.
    gain=1.+.00027*delta
    if delta>0:
        old=e.room[k-1]
        top=cv.convertScaleAbs(old[:goal],alpha=1.+.00027*(goal-NATIVE[k-1]))
        out[:goal]=top
        out[:y-2]=cv.convertScaleAbs(f[:y-2],alpha=gain)
    else:
        out[:goal]=cv.convertScaleAbs(f[:goal],alpha=gain)
    # Keep the speaker indicator, names and meters from this tick.
    end=min(1170+delta,1170)
    out[goal-1:end]=f[y-1:end-delta]
    if end<1170:
        # Newly uncovered pixels along the lower edge come from the next
        # actual step. Register against the call title, not the status bar.
        ny=NATIVE[k+1]+TITLE[k+1]-TITLE[k]
        offset=goal-ny
        out[end:]=e.room[k+1][end-offset:1170-offset]
    out=call8.banner(e,i,out,goal)
    if i==904:del e.room
    return out
