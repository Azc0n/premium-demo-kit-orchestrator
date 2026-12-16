"""Register live localized gift pages on the measured Review 13 trajectories."""
import numpy as np
import cv2 as cv
from locale_polish import sm

# Y of the cap in the upper-right corner of the first gift row in the
# 780px Review 13 viewport. The native blur stays attached to the header.
_CAP=(1104,1090,1077,1064,1051,1037,1024,1011,997,984,971,958,944,931,
      918,904,891,878,864,851,838,824,811,798,784,771,758,745,732,720,707,
      695,683,672,661,651,641,631,622,613,605,597,590,583,577,572,566,562,
      558,554,551,548,546,544,542,541,540,539,539,538,538,538,538,538,538)
# X of the leading edge of Profile, measured under the portrait.
_LEAD=(778,726,642,551,461,375,296,235,182,140,109,84,63,48,36,28,21,16,
       13,10,8,6,5,4,3,2,1,0)
# The page resets to the same vertical extent in every language.
_SCROLL=(0,2,4,9,15,24,37,55,78,101,126,152,179,206,233,260,287,315,342,
         369,396,423,449,473,494,511,523,531,537,541,543,543,543)

def position(frame):
    roi=frame[324:417]
    hits=np.flatnonzero((np.sum(roi[:,:,0]<163,0)>82)&(np.sum(roi[:,:,2]>103,0)>77))
    return int(hits[0])-31 if len(hits) else 780

_MAP=(911, 911, 911, 911, 911, 911, 911, 911, 911, 911, 911, 911, 911, 911, 911, 911, 911, 911, 911, 911, 911, 911, 910, 910, 909, 908, 906, 904, 902, 899, 896, 892, 888, 884, 878, 872, 866, 859, 852, 844, 835, 826, 816, 806, 796, 784, 773, 761, 749, 737, 724, 711, 698, 684, 671, 658)

def opening(stream):
    # Start registration while the contact-info tile is still in view.
    # The first merchandise row becomes visible only halfway through the
    # swipe. Joining at its first fully tracked position avoids one jump.
    for i,target in enumerate(_MAP):
        full=next(stream)
        f=full[:1170].copy()
        if i==0:
            marker=cv.cvtColor(full[911:1067,500:743],cv.COLOR_RGB2GRAY)
        if i>=20:
            roi=cv.cvtColor(full[target-88:target+244,500:743],cv.COLOR_RGB2GRAY)
            _,score,_,(_,row)=cv.minMaxLoc(cv.matchTemplate(roi,marker,cv.TM_CCOEFF_NORMED))
            offset=row-88 if score>.83 else 0
            if offset:
                start=target-428
                y=np.arange(start,1170)
                indices=y+np.rint(offset*sm((y-start)/72.)).astype('i')
                f[start:]=full[indices]
        yield f
    seq=[next(stream)[:1250].copy() for _ in _CAP]
    cap=cv.cvtColor(seq[-1][538:600,500:750],cv.COLOR_RGB2GRAY)
    for frame,target in zip(seq,_CAP):
        start=target-64
        window=cv.cvtColor(frame[start:target+126,500:750],cv.COLOR_RGB2GRAY)
        _,score,_,(_,row)=cv.minMaxLoc(cv.matchTemplate(window,cap,cv.TM_CCOEFF_NORMED))
        offset=row-64 if score>.73 else 0
        f=frame[:1170].copy()
        if offset:
            y=211
            area=frame[y+offset:1170+offset]
            w=np.float32(sm(np.arange(25)/24.))[:,None]
            f[y:y+25]=cv.blendLinear(area[:25],f[y:y+25],np.broadcast_to(w,(25,780)),np.broadcast_to(1.-w,(25,780)))
            f[y+25:]=area[25:]
        yield f
    for i in range(56+len(_CAP),125):yield next(stream)[:1170].copy()

def clear(stack):
    # A small temporal median removes the overlaid particles so they travel
    # in screen space rather than sliding in with the navigation controller.
    return np.partition(np.stack(stack,axis=0),len(stack)//2,axis=0)[len(stack)//2].copy()

def status(out,portrait):
    # Keep the entire physical island stationary while the two separate
    # navigation bars cross behind the top edge of the viewport.
    out[:101]=portrait[:101]
    for y in range(101,113):
        f=float(sm((y-101.)/12.))
        out[y]=cv.addWeighted(out[y],f,portrait[y],1.-f,0.)

def appearance(incoming,grid):
    # Real controls, names and cards from this language's simulator. Keep
    # their full height to recover the scroll without interpolating text.
    seq=[next(incoming) for _ in range(492,557)]
    first=[]
    for i in range(510,522):
        f=seq[i-492]
        dx=max(0,position(f))
        if dx>38:continue
        first.append(cv.copyMakeBorder(f[:,dx:],0,0,0,dx,cv.BORDER_REPLICATE))
    if len(first)<3:raise ValueError('Profile sheet did not reach full width')
    early=clear(first[-9:])
    del first
    late=clear([f[:1170] for f in seq[-7:]])
    # Match the same photo row in both captures. Long localized captions
    # can place it lower, but do not alter the requested 280pt scroll.
    template=cv.cvtColor(late[920:1020,55:715],cv.COLOR_RGB2GRAY)
    _,score,_,(_,local_y)=cv.minMaxLoc(cv.matchTemplate(cv.cvtColor(early[1380:,55:715],cv.COLOR_RGB2GRAY),
                                                        template,cv.TM_CCOEFF_NORMED))
    distance=1380+local_y-920 if score>.78 else 543
    if not 520<=distance<=560:distance=543
    plane=np.vstack((early[:distance+855],late[855:]))
    # The portrait and system chrome stay fixed as the controls scroll up.
    portrait=late[:737].copy()
    fresh=early[:1170].copy()
    fresh[:737]=portrait
    for n in range(492,557):
        if n<494:
            yield grid.copy();continue
        left=_LEAD[min(n-494,len(_LEAD)-1)]
        offset=round(.3*(780-left))
        if n>=518:
            dy=round(distance*_SCROLL[min(n-518,len(_SCROLL)-1)]/543.)
            fresh[737:]=plane[737+dy:1170+dy]
        if left:
            out=np.empty_like(grid)
            area=grid[:,offset:offset+left]
            light=1.-.16*(1.-left/780.)
            out[:,:left]=cv.convertScaleAbs(area,alpha=light)
            halo=out[:,:left]
            w=min(84,left)
            alpha=1.-.084*np.exp(np.arange(-w,0,dtype='f')/27.)
            halo[:,-w:]=np.rint(halo[:,-w:]*alpha[None,:,None]).astype('u1')
            out[:,left:]=fresh[:,:780-left]
            status(out,portrait)
        else:
            out=fresh.copy()
        if n>=550:
            out=cv.addWeighted(out,1.-sm((n-550.)/6.),seq[n-492][:1170],sm((n-550.)/6.),0.)
        yield out

def confetti(frame,donor,n):
    # Extract only the real, moving celebration particles from the source
    # iPhone capture. No text, controls or profile images cross locales.
    weight=float(sm((n-478.)/8.)*sm((556.-n)/6.))
    if weight<=0:return
    mark=np.zeros(donor.shape[:2],'u1')
    for color in ((94,223,110),(242,127,42),(197,124,203),(41,158,247)):
        lo=tuple(max(0,v-19) for v in color)
        hi=tuple(min(255,v+19) for v in color)
        cv.bitwise_or(mark,cv.inRange(donor,lo,hi),dst=mark)
    c,labels,stats,_=cv.connectedComponentsWithStats(mark)
    keep=(stats[:,4]>=6)&(stats[:,2]<=28)&(stats[:,3]<=28)
    keep[0]=False
    matte=cv.dilate(keep[labels].astype('u1'),np.ones((3,3),'u1'))
    mask=cv.GaussianBlur(matte.astype('f'),(5,5),.77)*weight
    frame[:]=cv.blendLinear(donor,frame,mask,1.-mask)

_RETURN=(6,88,162,255,345,421,493,552,598,628,653,673,691,706,729,745,755,
         761,765,768,770,772,774,775,776,777,778,779,780)

def clear_chrome(page):
    """Separate the stationary status ink from the moving page backdrop."""
    # Clean only time, Island and signal symbols. Keep the native gradient
    # above and below them, even when the Marketplace is mid-scroll.
    top=page[:119].copy()
    aperture=np.zeros(top.shape[:2],np.uint8)
    for left,right,y,z in ((116,196,43,83),(291,490,21,104),(529,711,43,85)):
        aperture[y:z,left:right]=255
    ink=top.max(axis=2)<120
    matte=cv.dilate(ink.astype('u1'),np.ones((7,7),'u1'))
    area=cv.inpaint(top,matte & aperture,4.,cv.INPAINT_NS)
    # On a black glyph edge, the channel with the largest light output
    # gives the best opacity measurement. Reject compression noise.
    ratio=(top.max(2).astype('f')+1.)/(area.max(2).astype('f')+1.)
    ratio[(matte==0)|(aperture==0)|(ratio>.975)]=1.
    ratio[ratio<.02]=0.
    page[:101]=area[:101]
    return np.minimum(ratio[:101,:,None],1.)


def navigation(incoming,head,start,end,profile=None):
    # Both pages are the actual localized UIKit views in this take. Slide
    # those rigid pages on the same navigation curve as the 13th cut.
    pop=start==1106
    page=None
    for _ in range(start+1,end+1):page=next(incoming)
    page=page[:1170].copy()
    back,front=(page,head) if pop else (head,page)
    if pop:
        # At rest both ends of the loop show this same profile. On pop,
        # UIKit has already matted white corners into the incoming frame.
        # Use its own opening exposure beneath the device bezel instead.
        back[:120]=profile
    transmission=clear_chrome(front)
    clear_chrome(back)
    if not pop:
        # During a push these two pages use a flat system fill behind
        # the status bar. Extend its sides into the physical corners.
        front[:123,:177]=front[:123,190:191]
        front[:123,602:]=front[:123,588:589]
    offsets=_RETURN if pop else _LEAD
    for j in range(end-start+1):
        left=offsets[min(j,len(offsets)-1)]
        if left==780:
            out=back.copy()
            out[:101]=np.rint(out[:101]*transmission).astype("u1")
            yield out
            continue
        offset=round(.30*(780-left))
        out=np.empty_like(head)
        if left:
            area=back[:,offset:offset+left]
            light=1.-.16*(1.-left/780.)
            out[:,:left]=cv.convertScaleAbs(area,alpha=light)
            w=min(84,left)
            dark=1.-.084*np.exp(np.arange(-w,0,dtype='f')/27.)
            patch=out[:,left-w:left]
            patch[:]=np.rint(patch*dark[None,:,None]).astype('u1')
        out[:,left:]=front[:,:780-left]
        out[:101]=np.rint(out[:101]*transmission).astype("u1")
        yield out

# Registered travel of the marketplace grid, in display pixels.
_MARKET=(0, 0, 1, 3, 7, 13, 21, 31, 43, 59, 76, 95, 115, 136, 157, 178, 199, 220, 241, 262, 283, 304, 325, 346, 367, 388, 408, 429, 449, 469, 489, 508, 527, 546, 564, 582, 600, 617, 634, 651, 667, 683, 699, 714, 728, 742, 756, 769, 781, 793, 804, 815, 825, 835, 844, 852, 860, 868, 875, 881, 887, 893, 898, 903, 908, 912, 915, 918, 921, 924, 926, 928, 929, 930, 931, 932, 933, 934, 934, 934, 934, 934, 934, 934, 934, 934, 934, 934, 934, 934)

def market(incoming,head):
    # Register each row against its immediate predecessor. Use one real
    # exposure for the cards and the native translucent header at the
    # matching scroll position. The tall take also contains the next row.
    frames=[head]
    for _ in _MARKET:frames.append(next(incoming)[:1248].copy())
    y=[0]
    for j,f in enumerate(frames):
        cur=cv.cvtColor(f[:1170:1,::12],cv.COLOR_RGB2GRAY)
        if j:
            _,score,_,(_,offset)=cv.minMaxLoc(cv.matchTemplate(cur[350:1040],prev[450:940],cv.TM_CCOEFF_NORMED))
            if score<.88:raise ValueError('Unregistered market at '+str(1012+j))
            y.append(max(y[-1],y[-1]+100-offset))
        prev=cur
    if not 872<y[-1]<990:raise ValueError('Marketplace scroll distance '+str(y[-1]))
    print('Marketplace travel',y[-1],'px',flush=True)
    yield head[:1170].copy()
    for j,d in enumerate(_MARKET,1):
        target=round(d*y[-1]/_MARKET[-1])
        k=max(1,int(np.searchsorted(y,target)))
        if y[k]==target:
            yield frames[k][:1170].copy()
            continue
        k0=k-1
        blend=(target-y[k0])/float(y[k]-y[k0])
        # Keep the content below the bar pin-sharp. The header's changing
        # glass is interpolated between its matching native light samples.
        out=frames[k0][:1170].copy()
        diff=target-y[k0]
        if diff>71:raise ValueError('Market scroll missing '+str(diff)+'px')
        out[325:]=frames[k0][325+diff:1170+diff]
        out[:325]=cv.addWeighted(frames[k0][:325],1.-blend,frames[k][:325],blend,0.)
        yield out

# Blend factor measured inside the first-to-second colour transition at
# frames 627..639 of the approved iPhone recording before the tap appears.
_CHANGE=(.001,.015,.047,.124,.223,.347,.488,.631,.759,.868,.940,.994,.998)

def gift_grid_top(frame):
    # The gift tiles are the first three saturated wide regions below
    # the localized tabs. Ignore the tabs' small thumbnail icons.
    colors=np.ptp(frame[814:916,50:730],axis=2)
    rows=np.flatnonzero((colors>38).mean(axis=1)>.39)
    if not len(rows):
        raise ValueError('Cannot register the gift grid')
    return 814+int(rows[0])


def choices(incoming):
    """Rejoin live translated profile pages and the original gift grid.

    The simulator can block on a model load for the entire second colour
    transition. The three-column strip is language-independent. Restore
    that exact artwork and its moving outline from the pre-touch recording.
    The title, tabs and controls are always the localized UIKit views.
    """
    from sources import gift_frames
    source=gift_frames()
    try:
        shots=[next(incoming)[:1170].copy() for _ in range(557,698)]
        old=shots[609-557][237:741].copy()
        new=shots[685-557][237:741].copy()
        # The local camera may start the colour wash a couple of frames
        # earlier or later, but both endpoints must be fully settled.
        shift=np.mean(np.abs(new[73:165,96:208].astype('f')-old[73:165,96:208]))
        if shift<50:raise ValueError('Missing localized cap or profile selection')
        yy,xx=np.ogrid[553:641,504:584]
        edge=np.float32(sm(np.minimum(np.minimum(xx-504,583-xx),np.minimum(yy-553,640-yy))/8.))
        for i,f in enumerate(shots,557):
            tile=next(source)
            if i==557:
                # Register by the two actual tile tops. A longer localized
                # caption can move the tabs and the grid up OR down. The
                # join sits in the white inset, safely below the last tab.
                donor=gift_grid_top(tile)-12
                local=gift_grid_top(f)-12
                if abs(donor-local)>52:
                    raise ValueError(('Unexpected gift grid offset',donor,local))
                print('Profile gift grid',donor-local,flush=True)
            if i==601:
                target=cv.cvtColor(old[554-237:639-237,338:734],cv.COLOR_RGB2GRAY)
                cap=cv.cvtColor(tile[574:625,512:574],cv.COLOR_RGB2GRAY)
                _,score,_,xy=cv.minMaxLoc(cv.matchTemplate(target,cap,cv.TM_CCOEFF_NORMED))
                center=338+xy[0]+32
                if score<.7 or abs(xy[1]-20)>2:
                    raise ValueError('Localized gift status mark not found '+str((score,center)))
                print('Profile gift mark',center,'wash',round(float(shift)),round(score,2),flush=True)
            if 606<=i<690:
                u=_CHANGE[i-627] if 627<=i<640 else float(i>=640)
                wash=cv.addWeighted(old,1.-u,new,u,0.)
                # Capture the miniature animation directly beside the
                # translated name. No English text is inside this strip.
                patch=wash[553-237:641-237,center-40:center+40]
                art=tile[553:641,504:584]
                # A longer name puts its badge further down the radial
                # gradient. Register the local background before feathering.
                border=np.s_[:,72:79]
                delta=np.median(patch[border].astype('f')-art[border],axis=(0,1))
                field=np.median(art[border],axis=(0,1))
                tint=sm((52.-np.max(np.abs(art.astype('f')-field),axis=2))/35.)
                adjusted=np.clip(art+.5+tint[...,None]*delta,0,255).astype('u1')
                patch[:]=cv.blendLinear(adjusted,patch,edge,1.-edge)
                strength=float(sm((i-606)/7.)*sm((689-i)/7.))
                f[237:741]=cv.addWeighted(f[237:741],1.-strength,wash,strength,0.)
            # Keep every tap independent of the themed artwork.
            t=float(sm((i-557)/5.)*sm((697-i)/5.))
            f[local:]=cv.addWeighted(f[local:],1.-t,tile[donor:donor+1170-local],t,0.)
            yield f
    finally:source.close()
