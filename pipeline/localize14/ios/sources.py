"""Make language-neutral layers from new simulator footage at native resolution."""
from native import I,read,write
import numpy as np
import cv2 as cv
import os

def source(name):
    base=I/'raw/en'/name
    if not (base/'ok.json').is_file():
        raise FileNotFoundError('First capture the English scene on iOS: '+name)
    return base

def positions(name):
    base=source(name)
    raw=base/'take.raw.mp4'
    for index in ('samples.json','slots.json'):
        p=base/index
        if p.is_file() and p.stat().st_mtime>raw.stat().st_mtime:
            return raw,read(p)['mapping']
    raise ValueError('Run rebuild.py references before rendering '+name)

def scroll_steps(raw,indices,start):
    from accelerate import decode
    # Register the entire moving rows. Emoji wiggles and the static top
    # search toolbar must not count as progress when the drawer is held.
    shift=0 if start<500 else -136
    y=np.zeros(len(indices),dtype=float)
    for j,frame in enumerate(decode(raw,indices,'top')):
        crop=cv.cvtColor(frame[396+shift:919+shift,85:665],cv.COLOR_RGB2GRAY)
        if j:
            profile=cv.matchTemplate(previous,crop[3:355],cv.TM_CCOEFF_NORMED).ravel()
            p=int(np.argmax(profile))
            delta=0.
            if 0<p<len(profile)-1:
                a,b,c=map(float,profile[p-1:p+2])
                if abs(a+c-2*b)>1e-8:delta=.5*(a-c)/(a+c-2*b)
            y[j]=y[j-1]+max(0.,p-3+delta)
        previous=crop
    return y

class DrawerCadenceError(ValueError):
    pass

def ordered_slots(cost):
    """Minimum total registration error on distinct, chronological frames."""
    rows,cols=cost.shape
    if rows>cols or rows<1:raise DrawerCadenceError('Not enough recorded exposures')
    parent=np.zeros((rows,cols),dtype=int)
    index=np.arange(cols)
    total=cost[0].copy()
    for i in range(1,rows):
        # For each target exposure, retain the best solution ending
        # strictly before it. A nearly stationary row can otherwise take
        # the last good exposure required for the following acceleration.
        best=np.minimum.accumulate(total)
        idx=np.maximum.accumulate(np.where(total==best,index,0))
        parent[i,1:]=idx[:-1]
        total=cost[i]+np.r_[np.inf,best[:-1]]
    selected=[int(total.argmin())]
    for i in range(rows-1,0,-1):
        selected.append(int(parent[i,selected[-1]]))
    return selected[::-1]

def pack_positions(start,count):
    raw,slots=positions('plate/infinite_reactions')
    path=raw.with_name('tray-'+str(start)+'.json')
    saved=read(path) if path.is_file() else {}
    if saved.get('stamp')==raw.stat().st_mtime_ns and len(saved.get('offset',[]))==count:
        return raw,saved['mapping']
    scrolls=read(raw.with_name('scrolls.json'))
    multiplier=raw.with_name('scroll-factor.json')
    factor=read(multiplier) if multiplier.exists() else 2
    times=np.arange(start,start+count)/60.
    clock=times.copy()
    progress=np.zeros(count)
    # Same easing and offsets as OfflineDemoTouch and the native script.
    for (begin,duration),travel in zip(scrolls,(455.,155.,704.)):
        t=np.clip((times-begin)/duration,0.,1.)
        clock+=(factor-1)*duration*t
        progress+=travel*np.where(t<.5,4*t**3,1.-4*(1.-t)**3)
    nominal=np.asarray(slots)[np.rint(60*clock).astype('i')]
    indices=np.arange(nominal[0]-3,nominal[-1]+4)
    measured=scroll_steps(raw,indices,start)
    ideal=(progress-progress[0])*(measured[-1]/(progress[-1]-progress[0]))
    if abs((measured[-1]-ideal[0])-(progress[-1]-progress[0])*780./402.)>25.:
        raise DrawerCadenceError('Unexpected picker travel. Recapture the isolated drawer.')
    # Pick real exposures, preserving chronological order and normal clock
    # positions when the panel is stationary. No synthetic intermediate.
    error=abs(measured[None]-ideal[:,None])+.02*abs(nominal[:,None]-indices[None])
    previous=-1
    selected=[]
    for i,row in enumerate(error):
        lo=previous+1
        hi=len(indices)-(count-i)+1
        previous=lo+int(row[lo:hi].argmin())
        selected.append(previous)
    deviation=np.abs(measured[selected]-ideal)
    if deviation.max()>14:
        alternative=ordered_slots(error**2)
        residual=np.abs(measured[alternative]-ideal)
        if residual.max()<deviation.max():
            selected,deviation=alternative,residual
    if deviation.max()>14:raise DrawerCadenceError(f'Dropped native reaction section at {start}, error {deviation.max():.1f}px')
    mapping=indices[selected].tolist()
    temp=path.with_suffix('.'+str(os.getpid())+'.tmp')
    write(temp,dict(mapping=mapping,stamp=raw.stat().st_mtime_ns,max_error=float(deviation.max()),
                    offset=np.rint(measured[selected]).astype('i').tolist()))
    temp.replace(path)
    return raw,mapping

def pack_frames(start,count):
    from accelerate import decode
    raw,mapping=pack_positions(start,count)
    offsets=read(raw.with_name('tray-'+str(start)+'.json'))['offset']
    return decode(raw,mapping,'top'),offsets

def gift_frames():
    from accelerate import decode
    raw,mapping=positions('gifts')
    yield from decode(raw,mapping[557:698],'gift')

def gift_reel():
    from accelerate import decode
    raw,mapping=positions('gifts')
    yield from decode(raw,mapping[184:557],'gift')

def pickup(previews,mapping):
    """Select the 15 real notebook positions using the menu's travel curve."""
    motion=np.array([.3,.4,1.2,2.4,5.7,12.5,15.,15.3,11.1,8.8,6.8,5.2,3.8,2.7])
    region=previews[:,16:31,9:32].astype('f')
    delta=np.abs(np.diff(region,axis=0)).mean((1,2))
    lo=mapping[450];hi=mapping[489]
    active=delta[lo:hi]
    trigger=np.flatnonzero(active>4.)
    if not len(trigger):raise ValueError('No notebook menu found in the English take')
    start=lo+int(trigger[0])-4
    end=max(start+14,lo+int(np.flatnonzero(active>2.4)[-1])+1)
    if end>hi or start<lo:raise ValueError('Unexpected timer presentation')
    phase=np.r_[0.,np.cumsum(delta[start:end])]
    target=np.r_[0.,np.cumsum(motion)]
    desired=np.interp(target/target[-1],phase/phase[-1],np.arange(len(phase)))
    chosen=np.rint(desired).astype(int)
    for j in range(1,len(chosen)):
        chosen[j]=max(chosen[j-1]+1,min(chosen[j],end-start+1-len(chosen)+j))
    return region[chosen+start]

def setup():
    from finish import normalized,frames
    (I/'timer').mkdir(exist_ok=True)
    from wallpaper_clock import RAW_FRAMES
    for name in ('emoji_status','infinite_reactions','gifts','wallpapers'):
        count=RAW_FRAMES if name=='wallpapers' else frames(name)
        list(normalized(source(name),'gift' if name=='gifts' else 'top',count,index_only=True))
    pack_positions(157,147)
    pack_positions(630,83)

def backdrop(dest):
    # Use the correct full-resolution, unscaled native region. The menu
    # component samples its live backdrop in simulator coordinates.
    raw,indices=positions('emoji_status')
    import av
    with av.open(str(raw)) as container:
        frame=next(f for j,f in enumerate(container.decode(video=0)) if j==indices[484])
        image=frame.to_ndarray(format='bgr24')
    if image.shape!=(2622,1206,3):raise ValueError('Expected a 402 pt @3x capture')
    # The preview of the notebook ends above the old menu. Continue the
    # surrounding soft material across the region under the replacement
    # menu. The former hard cut at row 910 was visible through the gap.
    y0,y1=908,1677
    yy,xx=np.ogrid[y0:y1,:1206]
    def smooth(x):
        x=np.clip(x,0.,1.)
        return x*x*(3.-2.*x)
    band=smooth((xx-156.)/(1050.-156.))
    area=image[y0:y1]
    smooth_bg=cv.GaussianBlur(area,(0,0),12.).astype('f')
    surface=smooth_bg[:,156:157]*(1.-band[:,:,None])+smooth_bg[:,1050:1051]*band[:,:,None]
    high=smooth_bg[:6].mean(axis=0,keepdims=True)
    low=smooth_bg[-8:].mean(axis=0,keepdims=True)
    # Ease from the actual material above and below the popup. Only the
    # unobstructed side columns contribute inside the original menu area.
    weight=smooth((yy-y0)/245.)*smooth((y1-yy)/219.)
    edge=np.where(yy[:,:,None]<(y0+y1)//2,high,low)
    fill=edge+(surface-edge)*weight[:,:,None]
    a=smooth((yy-y0)/18.)*smooth((y1-yy)/40.)*smooth((np.minimum(xx,1205-xx)-140.)/71.)
    area[:]=np.rint(area+(fill-area)*a[:,:,None]).clip(0,255).astype('u1')
    if not cv.imwrite(str(dest),image):raise ValueError(dest)
