"""Keep the live iOS group opening continuous across the video-chat setup."""
import numpy as np

def select(file,mapping):
    from refine import previews,delta
    frames=previews(file,'top')
    mapping=sheet(file,picker(file,mapping,frames))
    # If the incoming navigation is already continuous, retain all phases.
    if not any(mapping[i]==mapping[i-1] for i in range(768,789)):return mapping
    speed=delta(frames)
    candidates=np.flatnonzero(speed[mapping[754]:mapping[794]]>1.8)
    if not len(candidates):return mapping
    onset=int(candidates[0])+mapping[754]
    before=[x for x in range(mapping[751]+1,onset) if speed[x]>.052]
    # The live status bursts start after the list comes to rest. The list's
    # idle time has extra real simulator presentations (up to 120 Hz).
    # Hold that page for the measured setup delay, keeping the moving
    # portions of all three status bursts on their native exposures.
    target=771
    gap=target-752-len(before)
    if gap<0 or gap>15:return mapping
    intro=np.rint(np.linspace(mapping[621],mapping[648],28+gap)).astype(int).tolist()
    if intro!=sorted(intro):return mapping
    plan=mapping[:621]+intro+mapping[649:752]+before
    assert len(plan)==target
    # The 0.4 second iOS spring runs through the group title, duck and
    # video chat header. Keep every distinct real presentation.
    moving=[]
    for i in range(onset,mapping[825]):
        if not moving or speed[i]>.072:moving.append(i)
        if len(moving)==24:break
    if len(moving)!=24:return mapping
    plan.extend(moving)
    end=842
    # Past the spring's settling point the editorial timeline rejoins the
    # live clock. Preserve the join tap and timings on the call itself.
    prior=plan[-1]
    for n in range(len(plan),end):
        weight=(end-n)/(end-target-len(moving)+1)
        wish=mapping[n]+(moving[-1]-mapping[target+len(moving)-1])*weight
        lo=max(prior+1,round(wish)-2)
        hi=min(mapping[end]-(end-n),max(lo,round(wish)+2))
        if lo>hi:return mapping
        choice=max(range(lo,hi+1),key=lambda i:float(np.minimum(.17,abs(frames[i].astype('f')-frames[prior]).mean()))-.031*abs(i-wish))
        plan.append(choice)
        prior=choice
    plan.extend(mapping[end:])
    assert len(plan)==len(mapping) and np.all(np.diff(plan)>=0)
    if min(delta(frames[plan])[target:target+18])<.10:return mapping
    print('Live status presentations restored',gap,onset,flush=True)
    return plan

def register_notebook(file,low,high):
    # A matching grid icon can occupy the same few pixels as the first
    # pose in a 40px thumbnail. Register the artwork itself on the live
    # screen, and solve for one chronological path through all 15 poses.
    from timer_motion import Notebook,POSES
    from accelerate import decode
    import cv2 as cv
    actor=Notebook()
    frames=[f[340:785:4,267:567:4].copy() for f in decode(str(file),list(range(low,high)),'top')]
    values=np.stack(frames).astype('i2')
    y,x=np.mgrid[340:785:4,267:567:4]
    scores=[]
    for phase,left,top,size in POSES:
        rgba=np.asarray(actor.source.render_pillow_frame(phase,width=size,height=size))
        inside=(x>=left)&(y>=top)&(x<left+size)&(y<top+size)
        crop=rgba[y[inside]-top,x[inside]-left]
        visible=crop[:,3]>170
        goal=crop[visible,:3].astype('i2')
        score=np.abs(values[:,inside][:,visible]-goal).mean((1,2))
        scores.append(score)
    costs=np.array(scores)
    linked=costs.copy()
    prev=np.zeros_like(linked,dtype=int)
    for k in range(1,len(scores)):
        for i in range(len(frames)):
            if i<k:
                linked[k,i]=np.inf;continue
            start=max(0,i-5)
            best=int(np.argmin(linked[k-1,start:i]))+start
            linked[k,i]+=linked[k-1,best]
            prev[k,i]=best
    selected=[int(linked[-1].argmin())]
    for k in reversed(range(1,len(scores))):selected.append(prev[k,selected[-1]])
    picked=np.array(list(reversed(selected)))+low
    return picked

def picker(file,mapping,frames):
    # Match the actual notebook and its shadow, not the system clock or
    # translated controls. The original menu's flight has 15 distinct
    # presentations, though the raw display rate varies per language.
    from native import I,R,write,Path
    from refine import previews
    import os
    cache=I/'timer/reference-portable.npy'
    if not cache.is_file():
        from sources import pickup
        if Path(file).parent.parent.name=='en':
            reference=pickup(frames,mapping)
        else:raise ValueError('Run rebuild.py references to capture the English timer first')
        cache.parent.mkdir(exist_ok=True,parents=True)
        temp=cache.with_suffix('.'+str(os.getpid())+'.npy')
        np.save(temp,reference)
        temp.replace(cache)
    r=np.load(cache)
    low=mapping[450];high=mapping[489]
    error=abs(frames[low:high,None,16:31,9:32].astype('f')-r[None]).mean((2,3))
    picked=error.argmin(0)+low
    # Distinct, ordered samples even at the very start of the pickup.
    for j in range(len(picked)-2,-1,-1):picked[j]=min(picked[j],picked[j+1]-1)
    if picked[0]<low or error.min(0).mean()>20:raise ValueError('Native picker missed its menu')
    begin=int(np.searchsorted(mapping,picked[0]))
    if begin<458 or np.diff(picked[:6]).max()>3:
        # Background text and animated emojis can win against the tiny
        # duck at the start of a long press in the thumbnail matcher.
        picked=register_notebook(file,low,high)
        begin=int(np.searchsorted(mapping,picked[0]))
    # A long gesture may hold the presentation clock while the actual
    # notebook phases are already staged. Discard that duplicate interval.
    if begin>465 and mapping[461] < picked[0] and mapping[503]-picked[-1]>=26:begin=462
    if begin > 465 and mapping[461] < picked[0]:
        # A blocked gesture callback can consume display slots without
        # losing any of the 15 pickup poses. Only omit identical grid
        # frames, never a new pose. Leave room for distinct exposures
        # all the way to the native selection on frame 503.
        first = 503 - (len(picked) - 1) - (mapping[503] - picked[-1])
        if 463 <= first <= 465 and len(set(mapping[first - 1:begin])) == 1:
            begin = int(first)
    if not 451<=begin<=470:raise ValueError('Unexpected timer menu onset '+str(begin))
    following=begin+len(picked)
    boundary=503 if mapping[494]-picked[-1]<494-following else 494
    tail=np.rint(np.linspace(picked[-1],mapping[boundary],boundary-following+2)).astype(int)[1:-1].tolist()
    plan=mapping[:begin]+picked.tolist()+tail+mapping[boundary:]
    assert len(plan)==len(mapping) and np.all(np.diff(plan)>=0)
    print('Native iOS timer pickup',begin,round(float(error.min(0).mean()),2),flush=True)
    write(Path(file).parent/'menu-phase.json',dict(start=begin))
    return plan

def sheet(file,mapping):
    """Preserve intermediate drawer positions during the upward call spring."""
    from accelerate import decode
    lo,hi=880,906
    ticks=mapping[lo:hi]
    if max(np.diff(ticks))<3:return mapping
    first,last=ticks[0],ticks[-1]
    def row(image):
        levels=(image[92:,120:661].max(axis=2)<53).mean(axis=1)
        return next(iter(np.flatnonzero(levels>.89)),len(levels))+92
    raw=np.array([row(f) for f in decode(file,list(range(first,last+1)),'top')])
    actual=raw[np.array(ticks)-first]
    if max(-np.diff(actual))<240:return mapping
    start=next((j for j,y in enumerate(actual) if y<1170),None)
    end=next((j for j,y in enumerate(actual) if y<=92),None)
    if start is None or end is None or end-start<6:return mapping
    # Pick only physical frames between the same two endpoint dates.
    # The reference curve is measured at the leading edge of the sheet.
    curve=(1170,1147,1074,967,842,711,574,455,347,257,187,130,92)
    goals=np.interp(np.linspace(0.,12.,end-start+2),np.arange(13),curve)[1:-1]
    active=np.flatnonzero((raw<1170)&(raw>92))
    if len(active)<len(goals):return mapping
    low=0
    picked=[]
    for n,target in enumerate(goals):
        options=active[low:len(active)-len(goals)+n+1]
        arg=int(np.argmin(np.abs(raw[options]-target)))
        picked.append(int(options[arg])+first)
        low+=arg+1
    result=mapping[:lo+start]+picked+mapping[lo+end:]
    modified=raw[np.array(result[lo:hi])-first]
    if max(-np.diff(modified))>210 or min(-np.diff(modified))<0:return mapping
    if np.any(np.diff(result)<0) or len(result)!=len(mapping):return mapping
    print('Call drawer native positions',actual[start:end],modified[start:end],flush=True)
    return result
