"""Register Review 9 motion to the actual Android pane and live WebView."""
from stage import *
import numpy as np,cv2 as cv
from functools import lru_cache

def firstFull(e):
    if hasattr(e,'land'):return e.land
    bots=e.key=='business_bots'
    cap=cv.VideoCapture(str(e.render),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    start,last=(98,171) if bots else (65,122)
    cap.set(cv.CAP_PROP_POS_FRAMES,start)
    arrived=[]
    for n in range(start,last):
        ok,frame=cap.read()
        if not ok:raise RuntimeError('missing native chat')
        rgb=frame[412:632:6,1:8]
        if (rgb.max(2)-rgb.min(2)>21).mean()>.63:
            arrived.append(n)
            if len(arrived)>=2:break
        else:arrived.clear()
    cap.release()
    if not arrived:raise RuntimeError('incomplete chat slide')
    if bots:
        # The slide uses a single landing frame for the incoming chat.
        # A late Android layout can already contain part of the moving
        # bouquet. Holding that frame would freeze and skip its entrance.
        delivery=next(q for q in e.parts if q.get('name')=='deliver')
        first_photo=round(delivery['actual']*60)
        if arrived[-1]>first_photo:
            raise ValueError(('retake business_bots before first photo',arrived[-1],first_photo))
    # A fast load must not shorten the registered slide. The last
    # reference position is a full chat, before the first delivery.
    e.land=max(123,arrived[-1]) if bots and e.code=='ms' else arrived[-1]
    e.depart=95 if bots else 60
    return e.land

def slide(e,i,f):
    import r8glide
    landing=firstFull(e)
    if i>=landing:return f
    start,_,positions=r8glide.slides[e.key]
    if i<e.depart:return f
    left=e.still(e.depart)
    right=e.still(landing)
    # Hold the actual button long enough to preserve its pulse. The entrance
    # speed comes from the manual pass, independent of per-language load time.
    index=i-start
    if index<=0:return left.copy()
    if index>=len(positions)-1:return right.copy()
    seam=positions[index]
    out=left.copy()
    out[85:,seam:]=right[85:,:780-seam]
    k=1.-seam/780.
    out[:85]=cv.addWeighted(left[:85],1.-k,right[:85],k,0.)
    return out

def bots(e,i,f):
    if i<=94:return f
    if i<171:return slide(e,i,f)
    # The localized row can be one or two lines tall. Leave the native
    # reply and the glass at both ends on the same RecyclerView exposure.
    from android_ink import protect
    return protect(f, light=False)

@lru_cache(1)
def browser():
    import r8browser
    src=Path(r8browser.__file__).read_text()
    src=src[:src.index(' f=r8glide.scroll')]+src[src.index(' if not 220<='):]
    src=src.replace('page=self.still(245)','page=self.still(self.firstSite) if i<self.firstSite else f')
    src=src.replace('under=cv.convertScaleAbs(self.still(220)','under=cv.convertScaleAbs(self.still(211)')
    scope={}
    exec(src,scope)
    return scope['fix']

def ease(t):
    t=min(1.,max(0.,t))
    return t*t*(3.-2.*t)

def start_rocket(e):
    # Only the animated sticker itself is common to all languages. Its
    # position relative to the card bottom is fixed, while a wrapped
    # translation changes both width and height of the glass material.
    ref=WORK/'masters/en/business_links.mp4'
    v=cv.VideoCapture(str(ref),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    e.rocket_frames={}
    try:
        v.set(1,370)
        captured={}
        for tick in range(370,425):
            ok,g=v.read()
            if not ok:raise RuntimeError('incomplete English Pixel rocket recording')
            captured[tick]=g
    finally:v.release()
    clean=captured[390]
    d=clean[:,283:470].mean((1,2))-clean[:,:90].mean((1,2))
    edges=np.flatnonzero((d<-15.)&(np.arange(1170)>792)&(np.arange(1170)<910))
    if not len(edges):raise ValueError('cannot locate English Pixel rocket card')
    top=int(edges[-1])-322
    # Android dims the whole chat while the website slides away. Remove
    # that exposure change from the sticker once. The localized WebView
    # pass applies its own dimmer in sync with its measured travel.
    base=float(clean[264:460,56:125].mean())
    for tick in range(424,369,-1):
        g=captured[tick]
        ink=g[top:top+315,230:550,::-1].copy()
        if tick<390:
            gain=base/max(1.,float(g[264:460,56:125].mean()))
            if 1.005<gain<1.8:ink=cv.convertScaleAbs(ink,alpha=gain)
        if tick<380:
            bar=np.flatnonzero((g[top:top+319,:,1]>235).sum(1)>650)
            if len(bar):
                # Only obscured rows use the first unobstructed AVD exposure.
                start=max(int(bar[0])-7,0)
                ink[start:]=e.rocket_frames[tick+1][start:]
        e.rocket_frames[tick]=ink
    e.rocket_card=e.still(390).copy()
    frame=e.rocket_card
    d=frame[:,283:470].mean((1,2))-frame[:,:90].mean((1,2))
    edges=np.flatnonzero((d<-15.)&(np.arange(1170)>792)&(np.arange(1170)<910))
    if not len(edges):raise ValueError('cannot locate native rocket card')
    e.rocket_dy=int(edges[-1])-832
    y,x=np.ogrid[:315,:320]
    e.rocket_matte=np.minimum(np.clip(np.minimum(y,314-y)/13.,0.,1.),
                              np.clip(np.minimum(x,319-x)/16.,0.,1.)).astype('f')[:,:,None]
    print('Registered native rocket',e.code,e.rocket_dy,flush=True)

def close_rocket(e,i,frame,y):
    # Register the outgoing sticker against its own last native exposure.
    # The transparent background is the same chat wallpaper after sending.
    if not hasattr(e,'rocket_exit'):
        e.rocket_exit=e.still(430).copy()
        e.rocket_template=e.still(416)[y:y+315,230:550].copy()
    back=e.rocket_exit
    src=e.rocket_template
    crop=frame[y-50:y+315,216:564]
    pix=cv.cvtColor(crop,cv.COLOR_RGB2GRAY)
    template=cv.cvtColor(src[42:273,41:278],cv.COLOR_RGB2GRAY)
    def match(factor):
        icon=cv.resize(template,None,fx=factor,fy=factor,interpolation=cv.INTER_AREA)
        _,conf,_,pt=cv.minMaxLoc(cv.matchTemplate(pix,icon,cv.TM_CCOEFF_NORMED))
        return conf,factor,pt
    best=max(match(x/100.) for x in range(68,101,4))
    if best[0]<.37:return frame
    confidence,scale,(px,py)=max(match(x/100.) for x in range(round(best[1]*100)-2,min(101,round(best[1]*100)+3)))
    w,h=round(320*scale),round(315*scale)
    x0,y0=216+px-round(41*scale),y-50+py-round(42*scale)
    if not (215<=x0<=296 and y-12<=y0<=y+58):return frame
    area=frame[y0:y0+h,x0:x0+w]
    wallpaper=back[y0:y0+h,x0:x0+w].astype('f')
    resized=lambda f:cv.resize(f,(w,h),interpolation=cv.INTER_AREA).astype('f')
    observed=resized(src)-wallpaper
    weight=np.clip(np.sum((area.astype('f')-wallpaper)*observed)/max(1.,np.sum(observed**2)),0.,1.)
    ink=resized(e.rocket_frames[418])
    alpha=resized(e.rocket_matte)[:,:,None]
    area[:]=np.uint8(.5+area*(1-alpha)+alpha*(wallpaper+(ink-wallpaper)*weight))
    return frame

def rocket(e,i,raw):
    if not hasattr(e,'rocket_frames'):start_rocket(e)
    out=e.rocket_card.copy() if i<390 else raw
    if i<370 or i>=428:return out
    y=510+e.rocket_dy
    area=out[y:y+315,230:550]
    # Retain the native scale and transparency on send. The reference
    # and local cards close on different frames, so two dissolving
    # copies of the rocket would otherwise overlap at the end.
    if i>=418:return close_rocket(e,i,out,y)
    alpha=e.rocket_matte
    layer=e.rocket_frames[i].astype('f')
    # The browser shade fades at a different time in the reference.
    # Match the four clean glass corners to the localized pane. Protect
    # the red fins and metallic ink by weighting only glass-coloured pixels.
    diff=area.astype('f')-layer
    corners=np.float32([[np.median(diff[r:r+22,c:c+22],axis=(0,1))
                         for c in (0,298)] for r in (0,293)])
    if np.max(np.abs(corners))>3:
        off=cv.resize(corners,(596,586),interpolation=cv.INTER_LINEAR)[136:451,138:458]
        tint=np.clip(1.-(np.abs(layer-137.).max(axis=2)-51.)/32.,0.,1.)
        layer+=off*tint[:,:,None]
    area[:]=np.uint8(.5+layer*alpha+area*(1-alpha))
    return out

def _link_date(f,i):
    """Rebuild the date glass from its moving native silhouette, including counters."""
    # Its vertical travel depends on each message's localized line count.
    # On exit the entire chat translates, including the pattern under it.
    x0,x1=(0,780) if i>=496 else (268,512)
    strip=f[585:1004,x0:x1]
    r,g,b=strip.astype('i2').transpose(2,0,1)
    plate=((g>52)&(g<138)&(r>54)&(r<172)&(b>56)&(b<168)&(abs(b-r)<50))
    _,labels,boxes,_=cv.connectedComponentsWithStats(plate.astype('u1'))
    for label,(x,y,w,h,area) in enumerate(boxes[1:],1):
        if w>190 or h>47 or h<=7 or area<157:continue
        if i<496 and (abs(x+w/2+x0-390)>6 or w<45):continue
        if i>=496 and (h<36 or (w<55 and x>0 and x+w<780)):continue
        roi=strip[y:y+h,x:x+w]
        mask=labels[y:y+h,x:x+w]==label
        outline=np.zeros_like(mask,'u1')
        curves,_=cv.findContours(mask.astype('u1'),cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
        cv.drawContours(outline,curves,-1,1,cv.FILLED)
        # Invert the native white lettering against its local luminance.
        # Use only date-coloured pixels. Letters, wallpaper and adjacent
        # bubbles must never bleed into the estimate of the tinted glass.
        pix=roi.astype('f')
        fill=(outline & plate[y:y+h,x:x+w]).astype('f')
        from effect_glass import _glass
        _glass(roi,np.median(pix[mask],axis=0),1.,fill)
        green=float(np.median(roi[:,:,1][mask]))
        ink=np.clip((roi[:,:,1].astype('f')-green-4.)/(251.-green),0.,1.)
        # Paired iOS tint in the two stops of this wallpaper. Interpolate
        # by the card position so the gradient follows the moving chat.
        t=np.clip((y+585.-666.)/186.,-.24,1.55)
        tint=np.float32([185.-34.*t,126.,98.+42.*t])
        target=tint+(255.-tint)*ink[:,:,None]
        alpha=outline[:,:,None]*ease((h-7.)/14.)
        roi[:]=np.uint8(pix+(target-pix)*alpha+.5)
    return f


def links(e,i,f):
    if i<122:return slide(e,i,f)
    if 211<=i<220:return e.still(211).copy()
    if i<220 or i>=508:return f
    if 358<i<428:f=rocket(e,i,f)
    if i>=418:return _link_date(f,i)
    if i>377:return f
    if not hasattr(e,'firstSite'):
        for n in (220,225,230,235,240,250,260,270,285,295,305,315,325,337):
            page=e.still(n)
            if (page[235:819].min(2)<87).mean()>.62:
                e.firstSite=n
                break
        else:raise RuntimeError('incomplete localized WebView')
    return browser()(e,i,f)
