"""Keep each native menu label above a frosted backdrop while the picker grows."""
import cv2 as cv
import numpy as np
from edits import ease,mix

# Measured transmission from the high-frequency contrast of the Delete
# icon. Each run starts with the last completely opaque native menu.
LIFT={
 122:([1.,.926,.787,.705,.603,.566,.469,.389,.312,.275,.219,.162,.118,.101,.077,.060,.043,.025,.018],
       [296,314,364,394,429,448,483,508,536,548,566,582,596,603,614,619,625,629,635],318),
 631:([1.,.903,.763,.675,.580,.516,.438,.358,.286,.263,.184,.141,.114,.078,.038,.038,.011],
       [355,378,418,448,471,496,519,540,558,571,584,596,605,615,624,631,635],371)
}


def menu(e,i,f):
    start=122 if i<400 else 631
    coeff,bottom,y0=LIFT[start]
    j=i-start
    if j<0 or j>=len(coeff):return f
    box=np.s_[y0:y0+559,116:505]
    if j==0:
        e.opaque_menu=f[box].astype('f')
        return f
    # Invert the native fade inside the exact card boundary. Blur only
    # the moving backdrop, never the label, icons or growing picker.
    a=coeff[j]
    yy,xx=np.ogrid[:559,:389]
    border=np.hypot(np.maximum(np.abs(xx-194.)-169.,0.),np.maximum(np.abs(yy-279.)-254.,0.))
    inside=ease((24.8-border)/1.5)
    inside=inside*ease((yy+y0-bottom[j]-1.)/2.)
    out=f.copy()
    part=out[box]
    rest=part.astype('f')-a*e.opaque_menu
    support=inside.astype('f')[:,:,None]
    block=np.dstack((rest*support,support))
    low=cv.resize(block,(65,93),interpolation=cv.INTER_AREA)
    sigma=.5+3.45*min(1.,a*2.2)
    low=cv.GaussianBlur(low,(0,0),sigma)
    normal=cv.resize(low,(389,559),interpolation=cv.INTER_LINEAR)
    soft=normal[:,:,:3]/np.maximum(.004,normal[:,:,3:])
    weight=support*ease((a-.008)/.158)
    part[:]=np.clip(.5+part+(soft-rest)*weight,0.,255.).astype('u1')
    return out


def rail(f,glass,cover):
    # The palette crosses the top band. Track the actual rounded edge
    # so the header shadow does not turn into a rectangular dark stripe.
    band=np.median(f[45:112,265:569].mean(-1),1)
    hits=np.flatnonzero(band>213.)
    if len(hits)==0:return glass
    top=45+hits[0]
    y,x=np.ogrid[:110,:780]
    edge=np.hypot(np.maximum(np.abs(x-329.5)-273.,0.),np.maximum(top+18.-y,0.))
    mask=ease((20.-edge)/2.)*cover
    mask=np.maximum(mask,.18*ease((39.-edge)/25.)*cover)
    area=glass[:110]
    area[:]=np.uint8(.5+area+(f[:110].astype('f')-area)*mask[:,:,None])
    return glass


def popup_surfaces(out,expanded,scale,t,phase,regions):
    # Suppress the covered pixels from the very first translucent step.
    # Reuse the original spring and the glyphs from the fully open menu.
    from edits import popup_surfaces as render
    for l,top,r,b,rad,anchor,delay,amp in regions:
        if not 0<t-delay<6:continue
        x0,y0,x1,y1=[round(v*scale)for v in (l,top,r,b)]
        ax,ay=[v*scale for v in anchor]
        a=1.+(phase-1.)*amp
        left,right=(x0-ax)*a+ax,(x1-ax)*a+ax
        upper,lower=(y0-ay)*a+ay,(y1-ay)*a+ay
        radius=scale*rad*a
        y,x=np.ogrid[:1170,:780]
        dx=np.maximum(0.,radius-np.minimum(x+.5-left,right-x-.5))
        dy=np.maximum(0.,radius-np.minimum(y+.5-upper,lower-y-.5))
        level=ease((t-delay)/3.)
        weight=ease((radius+.8-np.hypot(dx,dy))/1.65)*level
        thumb=cv.resize(out,(156,234),interpolation=cv.INTER_AREA)
        soft=cv.resize(cv.GaussianBlur(thumb,(0,0),4.35),(780,1170))
        out[:]=np.uint8(.5+out+(soft.astype('f')-out)*weight.astype('f')[:,:,None])
    return render(out,expanded,scale,t,phase,regions)


def saved_open(e,i):
    t=i-119
    start=e.still(119)
    scale=780./402.
    result=cv.convertScaleAbs(start,alpha=1.-.18*ease((t-1.)/9.))
    y=round(541*scale)
    result[y:]=start[y:]
    v=np.interp(t-1,(0.,12.,19.),(0.,1.-2.*1.45/(3.*2.45),1.))
    phase=1.+(v-1.)**2*(2.45*(v-1.)+1.45)
    regions=((59,298,261,540,19,(226,529),1,.24),(18,219,323,291,27,(256,295),2,.34))
    return popup_surfaces(result,e.still(180),scale,t,phase,regions)


def frost_card(out,rect,radius,dy,a,reference):
    x,y,r,b=rect
    dest=out[y+dy:b+dy,x:r]
    height,width=dest.shape[:2]
    yy,xx=np.ogrid[:height,:width]
    boundary=np.hypot(np.maximum(0.,radius-np.minimum(yy+.5,height-yy-.5)),
                      np.maximum(0.,radius-np.minimum(xx+.5,width-xx-.5)))
    opacity=ease((radius+.6-boundary)/1.5).astype('f')[:,:,None]
    layer=dest.astype('f')-a*reference[y:b,x:r].astype('f')
    reduced=cv.resize(np.dstack([layer*opacity,opacity]),(width//6,height//6),interpolation=cv.INTER_AREA)
    filtered=cv.GaussianBlur(reduced,(0,0),.55+3.8*min(1.,a/.43))
    full=cv.resize(filtered,(width,height),interpolation=cv.INTER_LINEAR)
    smooth=full[:,:,:3]/np.maximum(.001,full[:,:,3:])
    dest[:]=np.clip(.5+dest+(smooth-layer)*(opacity*ease((a-.018)/.176)),0,255).astype('u1')


def saved_close(e,i,f):
    alpha=(.976,.863,.85,.767,.658,.59,.49,.33,.252,.156,.086,.03)[i-213]
    dy=-max(0,i-214)
    old=e.still(209)
    result=f.copy()
    frost_card(result,(115,578,506,1048),36.,dy,alpha,old)
    frost_card(result,(35,425,626,565),51.,dy,alpha,old)
    # Preserve the native flying tag in front of the closing action menu.
    bounds={215:(248,630,50),216:(217,802,48),217:(204,918,47),218:(196,1011,48)}
    if i in bounds:
        x,y,d=bounds[i]
        yy,xx=np.ogrid[-1:d+1,-1:d+1]
        ax=np.maximum(np.abs(xx+.5-d/2.)-d*.311,0.)
        ay=np.maximum(np.abs(yy+.5-d/2.)-d*.311,0.)
        alpha=ease((d*.191+1.3-np.hypot(ax,ay))/2.5)
        roi=np.s_[y-1:y+d+1,x-1:x+d+1]
        part=result[roi]
        part[:]=np.uint8(.5+part+(f[roi].astype('f')-part)*alpha[:,:,None])
    return result


def count(e,i,f):
    # The list had seven checked messages before adding Anniversary.
    # The client's offline index omits that new point from its counter.
    if not 274<=i<=565:return f
    strip=f[212:270].astype('i')
    mask=(strip[:,:,1]-np.maximum(strip[:,:,0],strip[:,:,2]))>32
    _,_,stats,_=cv.connectedComponentsWithStats(mask.astype('u1'))
    hits=[s for s in stats if 37<=s[2]<=51 and 37<=s[3]<=51 and s[4]>1050]
    if len(hits)!=1:return f
    x,y,w,h,_=hits[0]
    cx=round(x+w*.5+44.65*min(1.,w/45.))
    cy=round(212+y+h*.5)
    if i>278:cy=240
    out=f.copy()
    part=out[cy-11:cy+11,cx-8:cx+9]
    bg=np.linspace(part[:,:1].astype('f'),part[:,-1:].astype('f'),17,axis=1).squeeze(2)
    ink=part[3:18,3:14].astype('f')
    contrast=np.linalg.norm(ink-bg[3:18,3:14],axis=2)
    hue=ink[contrast>=np.percentile(contrast,90)].mean(0)
    part[:]=np.uint8(.5+bg+(hue-bg)*e.numeral())
    return out


def tags(e,i,f):
    # The native list's first drag produced −7.1, 0, −6.5, −7.1 px.
    # Reposition just the tag strip along a single accelerating path.
    left=count(e,298,e.still(298))[212:269]
    right=count(e,302,e.still(302))[212:269]
    x=(.43,2.45,6.91,13.5)[i-298]
    def shift(src,dx):
        return cv.warpAffine(src,np.float32([[1.,0.,dx],[0.,1.,0.]]),
                             (780,57),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    # Use native content where one or the other frame is cut by the edge.
    row=shift(left,-x)
    row[:,420:]=shift(right,20.65-x)[:,420:]
    f[212:269]=row
    return f
