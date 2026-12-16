"""Carry Review 13's status moves over the localized Android recordings."""
import numpy as np,cv2 as cv
import status8, timer8, glass8
from edits import ease,mix
from rlottie_python import LottieAnimation

def panel_position(frame):
    # Android moves the popup horizontally with the name's rendered width.
    filled=np.uint8(frame.min(2)>211)
    shape=cv.morphologyEx(filled,cv.MORPH_CLOSE,np.ones((7,7),'u1'))
    stats=cv.connectedComponentsWithStats(shape)[2]
    rects=[(x,y,w,h) for x,y,w,h,area in stats[1:] if w>514 and h>421 and area>135000]
    if len(rects)!=1:raise RuntimeError(('status picker bounds',rects))
    x,y,w,h=rects[0]
    paper=np.flatnonzero(filled.sum(1)>505)
    y=paper[0]-29 if paper.size else y-14
    return int(np.clip(x-4,0,193)),int(np.clip(y,0,586))

def preload(e):
    e.prefetch([0,52,75,96,100,105,116,218,247,439,440,479,513,530,608,633])
    e.loc1=panel_position(e.still(96))
    e.loc2=panel_position(e.still(247))
    x,y=e.loc2
    # Reuse the same live, populated picker after the user's second tap.
    # Preserve the first tap's own selected recent cells below.
    e.filled=[f[y:y+584,x:x+587].copy()for f in e.src.frames(e.geo.crop,247,25)]
    x,y=e.loc1
    e.leading=e.still(100)[y+196:y+347,x+11:x+153].copy()
    print('PICKER',e.code,e.loc1,e.loc2,flush=True)

def open_panel(e,i,f):
    if not hasattr(e,'filled'):preload(e)
    first=i<200
    start=53 if first else 219
    x,y=e.loc1 if first else e.loc2
    cx,cy=(e.taps[0 if first else 2][k]*780./402. for k in ('x','y'))
    t=i-start
    close=first and i>=106
    if close:
        p=ease((i-105.)/11.)
        top=e.still(116)
        scale=1.-.108*p
        alpha=1.-p
        base=cv.convertScaleAbs(top,alpha=.4+.6*p)
        base[:76]=mix(e.still(105)[:76],top[:76],p)
        tile=e.still(105)[y:y+584,x:x+587]
        tile=status8.defocus(tile,4.5*ease(((i-105.)/11.-.21)/.55))
    else:
        phase=min(1.,t/20.)
        v=1.+(phase-1.)**2*(2.1*(phase-1.)+1.1)
        scale=.47+.53*v
        alpha=ease(t/6.)
        a=ease(t/10.)
        orig=e.still(start-1)
        base=cv.convertScaleAbs(orig,alpha=1.-a*.599)
        base[:82]=mix(orig[:82],e.still(75 if first else 247)[:82],a)
        tile=e.filled[max(0,min(24,t-22)) if first else 0].copy()
        if first:tile[196:347,11:153]=e.leading
    # The two small bubbles above the sheet share its parent transform.
    yy,xx=np.ogrid[:584,:587]
    edge=np.hypot(np.maximum(abs(xx-294.)-267.,0.),np.maximum(abs(yy-304.)-252.,0.))
    shape=np.clip(23.5-edge,0.,1.)
    for radius,oy in ((6.85,9.6),(13.4,27.5)):
        bands=tile[int(oy)-3:int(oy)+3].min(2).mean(0)
        choices=np.flatnonzero(bands>219.)
        if len(choices)<52 and len(choices):
            dot=float(np.median(choices))
            shape=np.maximum(shape,np.clip(radius-np.hypot(xx-dot,yy-oy),0.,1.))
    mat=np.float32([[scale,0.,x+(cx-x)*(1.-scale)],[0.,scale,y+(cy-y)*(1.-scale)]])
    sprite=cv.warpAffine(tile,mat,(780,1170),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    mask=cv.warpAffine(shape.astype('f'),mat,(780,1170),flags=cv.INTER_LINEAR)
    if t<6 or close:
        frost=status8.defocus(base,18.*(alpha if close else 1.))
        weight=(mask*(ease(t/2.) if not close else alpha))[:,:,None]
        base=np.uint8(.5+base+(frost.astype('f')-base)*weight)
    out=np.uint8(.5+base+(sprite.astype('f')-base)*(mask*alpha)[:,:,None])
    if not close:
        if first and i>=99:out=mix(out,f,ease((i-98.)/4.))
        elif not first and t>=23:out=mix(out,f,ease((t-23.)/5.))
    return out

def scroll(e,i,f):
    x,y=e.loc2
    if not hasattr(e,'travel'):
        values=[0.]
        prev=None
        for a in e.src.frames(e.geo.crop,263,147):
            gray=a[y+40:y+569,x+29:x+555:2,1]
            if prev is not None:
                score=cv.matchTemplate(gray,prev[95:430],cv.TM_CCOEFF_NORMED)
                v=int(score.argmax())-95 if score.max()>.62 else 0
                values.append(values[-1]+v)
            prev=gray
        pos=np.array(values,dtype='f')
        smooth=cv.GaussianBlur(np.pad(pos,(8,8),mode='edge')[None,:],(13,1),1.64)[0,8:-8]
        e.travel=np.clip(smooth-pos,-12.,12.)
    delta=e.travel[i-263]*ease((i-263.)/6.)*ease((409.-i)/6.)
    if abs(delta)<.1:return f
    panel=f[y+38:y+574,x+8:x+579]
    height,w=panel.shape[:2]
    j,k=np.ogrid[:height,:w]
    y0=j-delta*ease(j/21.)*ease((height-1-j)/21.)
    panel[:]=cv.remap(panel,np.broadcast_to(k,(height,w)).astype('f'),np.broadcast_to(y0,(height,w)).astype('f'),cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    return f

def duration_surface(f):
    """Measure the native timer view and isolate its text from backdrop bleed.

    The nested Android blur includes two rules and a glyph from the screen
    underneath the first row. The empty gap between rows two and three has
    the unobstructed material, including its real side highlights.
    """
    field=f[700:726].mean(axis=(0,2))
    gradient=np.diff(field)
    left=int(np.argmax(gradient[55:274]))+56
    right=int(np.argmin(gradient[506:724]))+507
    if abs((left+right)*.5-390)>2 or not 370<=right-left<=600:
        raise ValueError(('unexpected native duration bounds',left,right))
    line=np.median(f[704:721,left:right],axis=0,keepdims=True).astype('f')
    src=f[522:652,left:right].astype('f')
    y,x=np.ogrid[522:652,left:right]
    edge=np.minimum(x+.5-left,right-.5-x)
    # Leave the original shadow and antialiasing along the two top corners.
    distance=np.hypot(np.maximum(42.-edge,0.),np.maximum(563.5-y,0.))
    shape=np.clip(42.-distance,0.,1.)*ease((y-522.)/4.)
    panel=np.broadcast_to(line,src.shape).copy()
    # Restrict the ink matte to connected glyph edges on the title baseline.
    # All antialiasing and contour detail are from the app at native scale.
    core=np.uint8((src.mean(2)<184.)&(y>=551)&(y<605)&(edge>26.))
    if int(core.sum())<85:raise ValueError('no first timer label in native panel')
    glyph=cv.dilate(core,np.ones((5,5),'u1')).astype(bool)
    paper=np.percentile(src[:,43:-43],86,axis=1,keepdims=True).astype('f')
    coverage=np.clip((paper-src)/(paper-29.),0.,1.)
    ink=src+(line-paper)*(1.-coverage)
    panel[glyph]=ink[glyph]
    return left,right,np.uint8(np.clip(panel+.5,0.,255.)),shape.astype('f')[...,None]

def clean_duration(surface,f):
    left,right,panel,alpha=surface
    view=f[522:652,left:right]
    view[:]=np.uint8(.5+view+(panel.astype('f')-view)*alpha)

def timer(e,i,f):
    if i==441:
        e.scholar=LottieAnimation.from_tgs(str(e.path/'assets/apacks/DuckEmoji/14-bird-6.tgs'))
        e.plate=e.still(479).copy()
        e.duration=duration_surface(e.plate)
        clean_duration(e.duration,e.plate)
        print('DURATION',e.code,*e.duration[:2],flush=True)
        e.profile=e.still(530).copy()
        e.under=e.still(440).copy()
        plate=e.still(513).copy()
        # Extend the true blurred colors behind the duration rows.
        t=np.linspace(0.,1.,448,dtype='f')[None,:,None]
        plate[180:1025,166:614]=np.uint8(.5+plate[180:1025,164:165]*(1.-t)+plate[180:1025,616:617]*t)
        e.exit=status8.defocus(plate,22.)
    f[:,774:]=f[:,773:774]
    if 458<=i<=513:clean_duration(e.duration,f)
    if 461<=i<=513:return f
    if i<461:
        d=i-440
        b=ease(d/20.)
        out=mix(status8.defocus(e.under,33.*b),e.exit,b)
        popup(e,out,ease((d-1.)/13.))
        x,y,size=timer8.GO[min(d-1,18)]
        x+=round((e.taps[3]['x']*780/402.-636.)*(1.-ease(d/17.)))
        y=round(y+147*ease((d-1.)/18.)-19*ease((d-11.)/8.))
        if i>=457:x,y,size=((409,343,292),(405,338,296),(401,332,300),(398,328,303))[i-457]
        timer8.duck(e,out,i,(x,y,size))
        if i>=458:
            yy,xx=np.ogrid[:1170,:780]
            mask=ease((np.maximum(abs(xx-405),abs(yy-333))-155.)/32.)*ease((i-457.)/4.)
            out=np.uint8(.5+out+(f.astype('f')-out)*mask[...,None])
    else:
        d=i-513
        out=mix(e.exit,e.profile,ease((d-.7)/12.))
        out[371:475,211:579]=mix(e.exit[371:475,211:579],e.profile[371:475,211:579],ease((d-8.)/5.))
        popup(e,out,1.-ease(d/10.))
        x,y,size=timer8.BACK[d-1]
        x+=round((e.taps[0]['x']*780/402.-460.)*ease(d/11.))
        timer8.duck(e,out,i,(x,round(y+147*(1.-ease(d/12.))),size))
        out=mix(out,f,ease((d-9.)/4.))
    z=ease((np.arange(110)-72.)/37.)[:,None,None]
    out[:110]=np.uint8(.5+f[:110]+(out[:110].astype('f')-f[:110])*z)
    return out

def popup(e,out,p):
    if p<=0:return
    # Preserve every glyph and press feedback of the native duration menu.
    yy,xx=np.ogrid[488:1043,138:642]
    a=ease((249.-abs(xx-390.))/28.)*ease((yy-489.)/26.)*ease((1040.-yy)/26.)
    area=out[488:1043,138:642]
    tile=e.plate[488:1043,138:642]
    if p<1:
        scale=.78+.22*p
        tile=cv.warpAffine(tile,np.float32([[scale,0.,252*(1.-scale)],[0.,scale,55*(1.-scale)]]),(504,555),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        a*=ease((236.*scale-np.abs(xx-390.))/29.)*ease((544.*scale+493.-yy)/20.)
    area[:]=np.uint8(.5+area+(tile.astype('f')-area)*(p*a[...,None]))

# Measured upper edge of the voice-room panel, including the four-pixel
# settling movement at the end. The contacts and speaker are never translated
# separately from the room on the same exposure.
ROOM_Y=(1008,925,835,742,652,569,493,427,368,318,272,232,198,165,139,116,94,76,59,45,33,24,18,11,6,3,2,0,0,0)

def call(e,i,f):
    if not hasattr(e,'voices'):
        e.voices=list(e.src.frames(e.geo.crop,883,45))
        e.edges=[]
        for r in e.voices:
            hits=np.flatnonzero((r.max(2)<76).sum(1)>632)
            e.edges.append(int(hits[0]) if hits.size else 1170)
        e.voice_start=next((k for k,y in enumerate(e.edges) if y<1070),None)
        if e.voice_start is None or e.voice_start>12:raise RuntimeError(('voice panel',e.edges))
        print('VOICE',e.voice_start,e.edges[4:12],flush=True)
    if i<887:
        # A fast device may already have opened the panel before the first
        # knee. Retain a single upward trajectory through that boundary.
        y=(1167,1130,1074)[i-884]
        rows=1170-y
        out=e.voices[0].copy()
        visible=min(e.edges[i-883],y)
        out[:visible]=f[:visible]
        anchor=e.voice_start
        if e.edges[anchor]+rows>1170:anchor+=1
        src=e.edges[anchor]
        out[y:]=e.voices[anchor][src:src+rows]
        return out
    idx=e.voice_start+i-887
    if e.voice_start>4:idx-=min(max(0,i-914),e.voice_start-4)
    if idx<0:return f
    g=ROOM_Y[min(i-887,len(ROOM_Y)-1)]
    top=e.edges[idx]
    r=e.voices[idx]
    if g==top:return r.copy()
    out=f.copy()
    if g>0:
        # One native view behind the panel for the entire rise, with the
        # Android dimmer measured on the profile header.
        back=e.voices[max(0,idx-1)] if e.edges[max(0,idx-1)]>=g else e.voices[0]
        out[:g]=cv.convertScaleAbs(back[:g],alpha=1.+.00027*(g-e.edges[max(0,idx-1)]))
        h=min(top,g)
        if h>0:out[:h]=cv.convertScaleAbs(r[:h],alpha=1.+.00027*(g-top))
    d=min(1170-top,1170-g)
    out[g:g+d]=r[top:top+d]
    if g+d<1170:
        # Reveal the real portion hidden below this exposure using the
        # closest adjacent one, registered to the same native panel edge.
        after=next(j for j in range(idx+1,len(e.edges)) if e.edges[j]<=g)
        y=e.edges[after]+d
        out[g+d:]=e.voices[after][y:y+1170-g-d]
    return out

def apply(e,i,f):
    if 53<=i<=101 or 106<=i<=115 or 219<=i<=246:
        f=open_panel(e,i,f)
    elif 263<=i<=409:f=scroll(e,i,f)
    elif 441<=i<=525:f=timer(e,i,f)
    elif 607<=i<634:f=status8.show_list(e,i,f)
    if 884<=i<=923:f=call(e,i,f)
    if 899<i<1165:f=status8.call_bar(e,i,f)
    return glass8.change_ink(e,i,f)
