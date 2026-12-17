"""Retime simulator VFR with its sync stripe and per-take taps. No synthetic frames outside editorial transitions."""
from native import *
import cv2 as cv,numpy as np,hashlib
sys.path[:0]=[str(I/'backend'),str(BASE/'post'),str(C/'pipeline/tools')]
import av,finish_clip as clip,normalize
cv.setNumThreads(1)
def frames(name):return {s['id']:s['tracks']['iOS']['new']['frames'] for s in read(P.parent/'bootstrap/scenes.json')['shows']}[name]
def presentation_fix(name,part,selected,clock):
    if name=='message_privacy' and part=='C' and len(selected)>708:
        # A burst of pressed-state samples can defer the actual dismissal
        # until after the first star launches. Use the stripe clock for the
        # press if the complete 27-step dismissal fits before the next event.
        if (clock[681]-selected[681]>=3 and selected[708]-clock[681]==27
                and selected[679]<clock[680]<clock[681]):
            return 'dialog'
    if name=='infinite_reactions' and len(selected)>344:
        from adjacent import reaction_flight
        if reaction_flight(selected)!=selected:return 'flight'
    if name=='last_seen' and part=='B' and len(selected)>734:
        first=selected[685]
        if selected[693]!=first or selected[694:704]!=list(range(first+1,first+11)):
            return 'profile'
    if name=='ai_compose' and len(selected)>653:
        if any(selected[i]-selected[i-1]>2 for i in (*range(186,194),*range(646,654))):
            return 'editor'
    return None

def sampled(root,file,info,region):
    if root.parent.name=='plate' and root.name=='infinite_reactions':return info['mapping']
    name=root.parent.name if root.name in ('A','B','S','C') else root.name
    settings=read(P/'passes.json').get(name,{})
    selection=settings.get('resample',0)
    if name=='no_ads':
        path=root/'samples.json'
        if path.exists() and path.stat().st_mtime>Path(file).stat().st_mtime:
            saved=read(path)
            if (saved.get('revision'),saved.get('frames'))==('native-list-1',info['frames']):return saved['mapping']
        from channel_scroll import select
        return record_samples(path,info,region,'native-list-1',select(file,info['mapping']))
    if name in ('saved_tags','business_links','more_upload','todo'):
        from adjacent import open_contact,upload,checklist_exit,opening
        if name in ('business_links','saved_tags'):
            selected=opening(file,info['mapping'],name=='saved_tags')
            if name=='business_links':
                selected=open_contact(selected)
            elif selected==info['mapping']:
                return selected
        elif name=='more_upload':
            selected=upload(file,info['mapping'])
        else:
            from checklist_motion import select
            selected=checklist_exit(file,select(file,info['mapping']))
        return record_samples(root/'samples.json',info,region,'phase-1',selected)
    # During slideReset the simulator may queue one extra unique screen
    # just after a repeated slot. Consume that spare by walking the real
    # exposures in order. Leave either end of the gesture untouched.
    slide=None
    if name=='animated_emoji' and not selection and len(info['mapping'])==450:
        original=info['mapping']
        if any(original[i]==original[i-1] for i in range(414,436)):
            candidate=original.copy()
            for i in range(414,444):
                candidate[i]=max(original[i],candidate[i-1]+1)
            if candidate[443]==original[443] and max(b-a for a,b in zip(original,candidate))==1:
                slide=candidate
                selection='emoji-slide-1'
    if name=='animated_emoji' and not selection and len(info['mapping'])==486:
        # The last half-second is oversampled separately. Before it, use
        # unique contiguous native sticker and input presentations whenever
        # the VFR encoder put a spare in a neighbouring clock slot.
        slide=info['mapping'].copy()
        for i in range(20,411):
            if slide[i]>slide[i-1]:continue
            options=[j for j in range(max(1,i-24),min(412,i+25)) if slide[j]>slide[j-1]+1]
            if not options:continue
            j=min(options,key=lambda t:abs(t-i))
            if j<i:
                for t in range(j,i):slide[t]-=1
            else:
                for t in range(i,j):slide[t]+=1
        selection='emoji-closing-2'
    if not selection:return info['mapping']
    path=root/'samples.json'
    if path.exists() and path.stat().st_mtime>Path(file).stat().st_mtime:
        older=read(path)
        if (older.get('region'),older.get('frames'))==(region,info['frames']):
            if older.get('revision') in (f'{selection}-dialog-1',f'{selection}-editor-1',f'{selection}-profile-1',f'{selection}-flight-1'):
                return older['mapping']
            if older.get('revision')==selection and not presentation_fix(name,root.name,older['mapping'],info['mapping']):
                return older['mapping']
    sys.path.insert(0,str(P.parent/'polish'))
    from refine import refine
    selected=slide if slide is not None else refine(file,info,region)
    correction=presentation_fix(name,root.name,selected,info['mapping'])
    if correction=='dialog':
        selected[680:708]=[info['mapping'][680],*range(info['mapping'][681],selected[708])]
    if correction=='profile':
        from adjacent import profile_push
        selected=profile_push(file,selected)
    if correction=='editor':
        from ai_tabs import reanchor
        selected=reanchor(file,selected)
    if correction:
        selection=f'{selection}-{correction}-1'
        assert all(x<=y for x,y in zip(selected,selected[1:]))
    if name=='infinite_reactions' and len(selected)>381 and any(
            selected[n]==selected[n-1] for n in range(337,348)):
        # A static pre-tap picture may carry through the actual reaction
        # flight if the display server presents two identical slots there.
        # Keep both endpoints and choose unique native drawer phases.
        from refine import previews,choose,delta
        f=previews(file,region)
        fixed=choose(f,selected[313:381],continuous=slice(16,41))
        if np.all(delta(f[fixed])[337-313:348-313]>.15):
            selected[313:381]=fixed
    if name=='effects' and len(selected)==1080 and any(
            selected[n]==selected[n-1] for n in range(636,981)):
        # During the two incoming effects, Lottie can queue several native
        # presentations while the chat transaction holds the display clock.
        # Select those real phases within the busy segment only. No change
        # to the earlier picker's timing or to the closing reset.
        from refine import previews,choose,delta
        f=previews(file,region)
        fixed=choose(f,selected[628:989],radius=24,continuous=slice(3,-3))
        if np.all(delta(f[fixed])[1:]>.12):selected[628:989]=fixed
    if name=='infinite_reactions' and any(
            selected[n]-selected[n-1]>6 for n in range(403,439)):
        # The particle burst may be recorded at several times 60 Hz.
        # Separate these presentations from the following chat scroll.
        from refine import previews,choose,delta
        f=previews(file,region)
        old=selected[394:567]
        live=slice(14,70)
        if np.any(delta(f[old])[live]<.055):
            fixed=choose(f,old,radius=22,continuous=live)
            if np.all(delta(f[fixed])[live]>.055):selected[394:567]=fixed
    if name=='infinite_reactions' and any(selected[i]==selected[i-1] for i in range(615,631)):
        # The second picker opens after the press has settled. Keep each
        # delivered opening phase, shifting any idle slots into the pressed
        # still instead of repeating whole rows mid-flight.
        first=selected[605]
        for i in range(629,605,-1):
            selected[i]=max(first,min(selected[i],selected[i+1]-1))
    if correction=='flight':
        from adjacent import reaction_flight
        selected=reaction_flight(selected)
    if name=='translations':
        from translation_motion import select
        selected=select(file,selected)
    if name=='emoji_status':
        from status_cadence import select
        selected=select(file,selected)
    return record_samples(path,info,region,selection,selected)

def record_samples(path,info,region,selection,selected):
    assert len(selected)==info['frames']
    assert all(a<=b for a,b in zip(selected,selected[1:]))
    record=dict(revision=selection,region=region,frames=len(selected),mapping=selected,
                duplicates=sum(a==b for a,b in zip(selected,selected[1:])),
                max_shift=max(abs(a-b) for a,b in zip(selected,info['mapping'])))
    tmp=path.with_suffix('.'+str(os.getpid())+'.working')
    write(tmp,record);tmp.replace(path)
    return selected

def presentations(root,file,info,region):
    selected=sampled(root,file,info,region)
    if root.name in ('infinite_reactions','todo','animated_emoji') and root.parent.name!='plate':
        from adjacent import available_steps
        fixed=available_steps(file,root.name,selected)
        if root.name=='infinite_reactions':
            from reaction_timing import select
            fixed=select(file,fixed)
        if fixed!=selected:
            return record_samples(root/'samples.json',info,region,'native-step-1',fixed)
    return selected

def normalized(root,region,count,index_only=False):
    file=str(root/'take.raw.mp4')
    cache=root/'slots.json'
    fast=os.environ.get('IOS_SOFTWARE')!='1'
    if fast:
        from accelerate import decode
        if cache.exists():
            info=read(cache)
            if info.get('frames')==count and cache.stat().st_mtime>Path(file).stat().st_mtime:
                mapping=presentations(root,file,info,region)
                if index_only:return
                yield from decode(file,mapping,region)
                return
    with av.open(file) as c:
        v=c.streams.video[0]
        times=sorted(float(p.pts*v.time_base) for p in c.demux(v) if p.pts is not None)
    assert len(times)>0
    with av.open(file) as c:
        v=c.streams.video[0]; v.thread_count=2
        pos=1290 if region in ('top','gift') else 9
        source=c.decode(v)
        for j,f in enumerate(source):
            a,b=[np.frombuffer(p,dtype=np.uint8).reshape((-1,p.line_size))[pos:pos+12,24:96].mean() for p in f.planes[1:]]
            if ((a>172 and b>179) or (145<a<165 and b<26)) and f.time>.33:break
        else:raise RuntimeError('No sync bar: '+file)
        mapping=normalize.slot_frames(times,f.time,count)
        if mapping[0]<j: mapping=[max(j,x) for x in mapping]
        write(root/'slots.json',dict(zero=j,pts=f.time,duplicates=sum(x==y for x,y in zip(mapping,mapping[1:])),frames=count,mapping=mapping))
        assert len(mapping)==count
        mapping=presentations(root,file,read(cache),region)
        if index_only:return
        if fast:
            c.close()
            yield from decode(file,mapping,region)
            return
        previous=None
        for t in mapping:
            while j<t:
                f=next(source);j+=1;previous=None
            if previous is None:
                image=f.reformat(width=780,height=1696,format='rgb24',interpolation='LANCZOS',src_colorspace='ITU709',dst_colorspace='ITU709').to_ndarray()
                previous=np.ascontiguousarray(image if region=='gift' else image[:1170] if region=='top' else image[-(1298 if region=='upload' else 1170):])
            yield previous.copy()
def overlay(root,region,taps=None):
    return clip.Overlay(clip.load_taps(str(taps or root/'taps.json'),402),clip.RING,780/402,0 if region=='top' else 271,780,1170)
def encode(dest,count,stream):
    dest.parent.mkdir(parents=True,exist_ok=True)
    body=dest.with_suffix(f'.{os.getpid()}.body.mp4');temp=dest.with_suffix(f'.{os.getpid()}.stage.mp4')
    cmd=clip.encoder_cmd(str(body),12,'veryfast',clip.COLOUR_TAGS)
    cmd[-1:-1]=['-threads','2','-filter_threads','1']
    enc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for i,frame in enumerate(stream):
            if i==count-1:break
            assert frame.shape==(1170,780,3) and frame.dtype==np.uint8
            if i==0:first=frame.copy()
            if i==count-2:seam=float(cv.absdiff(first,frame).mean())
            enc.stdin.write(np.ascontiguousarray(frame))
    finally:
        enc.stdin.close();rc=enc.wait()
    if rc or i!=count-1:raise RuntimeError('Encoder failure '+str(rc)+' frame '+str(i))
    clip.concat_seam(str(body),str(temp));body.unlink()
    with av.open(str(temp)) as c:
        v=c.streams.video[0];assert v.frames==count and v.average_rate==60
        packets=[(p.pts,p.is_keyframe) for p in c.demux(v) if p.pts is not None]
        assert len(packets)==count and packets[-1][1]
    temp.rename(dest)
    return round(seam,3)
def bakery(first):
    h=216
    y,x=np.ogrid[:h,:780]
    mask=np.zeros((h,780),np.uint8)
    for l,r,t,b in [(61,120,42,113),(214,282,42,113),(500,576,42,116),(642,714,52,112),(110,152,130,176),(218,268,130,174),(511,572,130,174),(332,448,141,181)]:
        mask[t:b,l:r]=255
    soft=cv.GaussianBlur(mask,(0,0),4).astype('f')/255
    top=first[:h].astype('f')
    soft[cv.dilate(np.uint8(top.min(2)<176),np.ones((5,5),np.uint8))>0]=0
    delta=soft[...,None]*(np.median(top[18:56,8:42],axis=(0,1))-top)*.95
    def apply(f):
        z=f[:h].astype('f')
        ratio=np.clip(z[:,6:25].mean((1,2))/top[:,6:25].mean((1,2)),.5,1.03)
        w=np.clip((12-cv.blur(np.abs(z-top*ratio[:,None,None]).mean(2),(7,7)))/8.,0.,1.)
        f[:h]=np.clip(.5+z+delta*(ratio[:,None]*w)[...,None],0,255).astype(np.uint8)
    return apply
def timed_reset(stream,root):
    # The slide and the live sticker use the oversampled clock. UIKit's
    # keyboard is on a separate, unscaled animation. Preserve both layers
    # from this one take at the same local raster and at native speed.
    from itertools import islice
    seq=iter(stream)
    yield from islice(seq,415)
    tail=list(seq)
    assert len(tail)==71
    # At 45 Hz UIKit can itself hold identical keyboard positions. Carry
    # the actual, unscaled keys through the measured entrance in whole
    # pixels, leaving the animated picker visible until covered. The
    # localized keyboard and its surrounding glass all come from this take.
    offsets=[595,512,396,300,221,158,110,74,48,30,18,10,5,2]
    # Some system keyboards are five points taller. Register the dark
    # keyline where it meets the light top edge in this locale.
    settled=tail[54]
    light=settled[570:595,105:675].astype('f').mean(axis=(1,2))
    top=570+int(np.argmax(light[2:]-light[:-2]))
    flat=settled[top:]
    y,x=np.ogrid[:len(flat),:780]
    corner=np.hypot(np.maximum(0,50-y),np.maximum(0,50-np.minimum(x,779-x)))
    alpha=np.clip(50.5-corner,0.,1.).astype('f')[:,:,None]
    for i in range(35):
        f=tail[2*i].copy()
        if i<len(offsets):
            y0=min(len(f),top+offsets[i])
            f[566:]=tail[max(0,i-3)][566:]
            if i>=9:
                blend=min(1.,(i-9.)/4.)
                clean=settled[566:top]
                f[566:top]=cv.addWeighted(f[566:top],1-blend,clean,blend,0)
                if y0>top:
                    gap=np.repeat(clean[-1:],y0-top,axis=0)
                    f[top:y0]=cv.addWeighted(f[top:y0],1-blend,gap,blend,0)
            h=len(f)-y0
            if h>0:
                f[y0:]=np.uint8(flat[:h]*alpha[:h]+f[y0:]*(1-alpha[:h]))
        yield f

def scene(lang,name,N):
    if name in ('message_privacy','message_privacy_legacy','last_seen'):
        import composite
        yield from composite.scene(lang,name,N,normalized,overlay,clip)
        return
    root=I/'raw'/lang/name
    setup=I/'prep'/lang/name/'ios/script.json'
    cfg=read(setup if setup.exists() else setup.parent.parent/'script.json')
    region=cfg['region']
    n=round(cfg['duration']*60)
    oversampled=name=='animated_emoji' and n==486 and N==450
    if name=='wallpapers':
        from wallpaper_clock import RAW_FRAMES,OUTPUT_FRAMES
        if (n,N)!=(RAW_FRAMES,OUTPUT_FRAMES):
            raise ValueError(('Unexpected wallpaper clocks',n,N))
    elif n!=N and not oversampled:raise ValueError(('Different length',name,n,N))
    from review import pin,touches
    paint=overlay(root,region,touches(root,name))
    from locale_polish import edit
    stream=normalized(root,'gift' if name in ('gifts','business_location') else 'upload' if name=='more_upload' else region,n)
    if oversampled:stream=timed_reset(stream,root)
    for i,f in enumerate(edit(stream,name,N,root)):
        if name in ('business_hours','business_location'):
            pin(f)
            if i==0:clean=bakery(f)
            if name=='business_hours' or i<52 or i>=147:clean(f)
        paint.apply(i,f)
        yield f
def render(lang,name):
    N=frames(name)
    version=read(P/"passes.json")[name]["v"]
    folder=I/'finished'/lang;folder.mkdir(parents=True,exist_ok=True)
    dest=folder/(name+'.mp4')
    t=time.monotonic()
    from locale_polish import smoothloop
    seam=encode(dest,N,smoothloop(scene(lang,name,N),N,name))
    write(dest.with_suffix('.json'),dict(name=name,lang=lang,v=version,seam=seam,frames=N,sha256=hashlib.sha256(dest.read_bytes()).hexdigest()))
    print(time.strftime('%T'),lang,name,'loop',seam,round(time.monotonic()-t,2),flush=True)
if __name__=='__main__':
    for lang in sys.argv[1].split(','):
        for name in sys.argv[2:]:
            try:render(lang,name)
            except Exception:
                import traceback;traceback.print_exc();sys.exit(1)
