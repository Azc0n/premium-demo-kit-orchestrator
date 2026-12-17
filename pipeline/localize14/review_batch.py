"""Independent final review of the actual files in the current review.

Verify paths, content digests, simulator provenance, masks and timing. Compare
the displayed clips against their English partners, and inspect the measured
panel tracks separately. A changed file invalidates all of its prior results.
"""
import argparse
from collections import Counter
import release15 as r
import provenance
import audit
import panel_motion as panels
import scene_checks
import railcheck
from scene_spec import TOTAL_FRAMES, frames as planned_frames
import numpy as np
from PIL import Image
import os,time,json
from concurrent.futures import ThreadPoolExecutor

STORE=r.STATE/'review'
STORE.mkdir(parents=True,exist_ok=True)
def write(name,data):
    dest=STORE/name
    tmp=dest.with_suffix('.temporary')
    tmp.write_text(json.dumps(data,indent=1,ensure_ascii=False)+'\n')
    tmp.replace(dest)

def validate(job,clip,force,registry):
    k=r.pathkey(job)
    c,p,n=job
    dest=r.final(job)
    record=r.read(r.receipt(*job))
    ref=r.read(r.receipt('en',p,n))
    tag=clip['sha256']
    assert clip['file']==str(dest.relative_to(r.PACK)), 'path'
    assert tag==record['sha256']==r.digest(dest), 'file digest'
    assert clip['recipe']==r.recipe(n,p), 'scene definition'
    assert clip['reference']==ref['sha256'], 'stale reference'
    assert record['frames']==clip['frames']==ref['frames']==planned_frames(n,p), 'frame count'
    assert clip['size']==[780,1170] and clip['fps']==60, 'format'
    assert record['mask']==clip['bezel'] and r.digest(r.mask(p,n))==record['alpha'], 'mask'
    assert clip['loop'] and record['loop'] and record['blackPeak']<=38, 'corners or seam'
    assert r.continuity.timeline(dest,record['frames']), 'PTS'
    assert clip['master']==record['input']==r.digest(r.source(*job)), 'graded master'
    source=r.read(r.source(*job).with_suffix('.json'))
    assert source.get('recipe')==r.recipe(n,p), 'stale grade recipe'
    assert source['review']==13 and source['output']==record['input'], 'edition'
    assert source['source']==r.digest(r.master(*job)), 'native master'
    assert [source[q] for q in ('lang','platform','scene')]==[c,p.lower(),n], 'locale or scene'
    provenance.validate(job,source,registry)
    assert clip['capture']==provenance.capture_id(job,registry), 'capture changed since export'
    cache=STORE/('verified-'+tag+'.json')
    if force or not cache.is_file():
        if 'pulse' in record and not force:
            stats={q:record[q] for q in ('pulse','seamChange','blackPeak','meanMotion','still','maxChange')}
        else:
            rails=railcheck.Rails()
            stats=r.verify(dest,record['frames'],np.asarray(Image.open(r.mask(p,n)))[:,:,3],search=(p,n)==('iOS','no_ads'),rails=rails)
            stats['rails']=rails.report()
            stats['boundaries']=rails.boundaries.report()
        write(cache.name,stats)
    stats=r.read(cache)
    if force or 'geometry' not in stats or (n in ('rich_formatting','translations') and not stats['geometry']):
        stats['geometry']=scene_checks.inspect(job,dest)
        write(cache.name,stats)
    flow=panels.read(k,dest,clip)
    samples=panels.stalls(flow)
    with np.load(audit.storefile(job)) as small:
        assert str(small['sha256'])==tag,'frame fingerprint'
        frames=small['frames']
    assert len(frames)==record['frames']==len(flow),'frame audit'
    return dict(sha256=tag,**stats,frames=len(flow),panels=samples),frames

def run(strict,force):
    # Limit in-flight full resolution decoders. Consume results in scene
    # order, so each comparison still uses the English take from this run.
    workers=max(1,min(4,int(os.environ.get('PREMIUM_REVIEW_WORKERS','1'))))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return review(strict,force,pool)

def review(strict,force,pool):
    manifest=r.read(r.PACK/'clips.json')
    items=manifest['clips']
    registry=provenance.load()
    expected={r.pathkey(job) for job in r.JOBS}
    assert not set(items)-expected
    if strict:assert set(items)==expected and manifest['complete'], 'not all translations ready'
    disk={str(p.relative_to(r.PACK)) for p in r.MEDIA.rglob('*.mp4')}
    listed={c['file'] for c in items.values()}
    if strict:assert disk==listed, 'unexpected or missing movie on disk'
    rows={}
    flags={}
    errors={}
    casts=r.read(r.WORK/'ios/cast.json')
    checked=r.read(r.STATE/'inspected.json',{})
    movie=set()
    for platform in r.PLAT:
        for feature in r.SCENES:
            key='en/'+platform+'/'+feature
            base=None
            if (r.WORK/'pause-export').is_file():raise InterruptedError('Review paused')
            pending={job:pool.submit(validate,job,items[r.pathkey(job)],force,registry)
                     for job in ((c,platform,feature) for c in r.DIRS)
                     if r.pathkey(job) in items}
            for code in r.DIRS:
                job=(code,platform,feature)
                k=r.pathkey(job)
                if k not in items:continue
                try:
                    info,frames=pending.pop(job).result()
                    assert info['sha256'] not in movie,'duplicate'
                    movie.add(info['sha256'])
                    assert r.approved_cast(job,r.read(r.receipt(*job)),casts),'unconfirmed cast'
                    reversal=r.continuity.reversal(frames)
                    info['reversal']=reversal
                    suspect_turn=reversal['single'][1]>4 or reversal['run'][1]>1
                    if code=='en':
                        if suspect_turn:flags[k]=dict(checks=['reversal'],reviewed=checked.get(k)==info['sha256'])
                        base=info
                        english=frames
                    else:
                        assert base is not None,'no English match'
                        if feature=='rich_formatting':
                            phase=scene_checks.article_deviation(info['geometry'],base['geometry'])
                            info['scrollDeviation']=phase
                            if phase>.01:raise ValueError(('article scroll timing',phase))
                        metrics=audit.score(frames,english)
                        info['score']=metrics
                        def delta(f):return np.r_[0,np.abs(np.diff(f.astype('i2'),axis=0)).mean((1,2))]
                        track=r.continuity.stops(delta(frames),delta(english))
                        info['continuity']=track
                        observed=panels.compare(info['panels'],base['panels'])
                        suspects=r.continuity.flags(track)+r.motion_flags(metrics)
                        if info['pulse'][1]>base['pulse'][1]+.085:suspects.append('flash')
                        if info['seamChange']>base['seamChange']+3:suspects.append('loop')
                        if observed:suspects.append('panel')
                        if suspect_turn:suspects.append('reversal')
                        if suspects:
                            flags[k]=dict(checks=suspects,panels=observed,reviewed=checked.get(k)==info['sha256'])
                    rows[k]=info
                except Exception as ex:
                    errors[k]=type(ex).__name__+' '+str(ex)[:160]
            write('progress.json',dict(checked=len(rows),errors=len(errors),flags=len(flags),at=key))
    counts=Counter(k.split('/')[0] for k in rows)
    total=sum(row['frames'] for row in rows.values())
    summary=dict(timestamp=time.strftime('%F %T'),reviewed=len(rows),expected=len(expected),
         frames=total,locales=counts,errors=errors,flagged=flags,unlisted=sorted(disk-listed))
    extra={}
    for k,v in rows.items():
        lang,p,n=k.split('/')
        ref=rows.get('en/'+p+'/'+n,{})
        if lang=='en' or not ('rails' in v and 'rails' in ref):continue
        lines=list(railcheck.added(v['rails'],ref['rails']))
        if lines:extra[k]=lines
    summary['railsChecked']=sum('rails' in v for v in rows.values())
    summary['boundaryScans']=sum('boundaries' in v for v in rows.values())
    write('boundaries.json',{k:v['boundaries'] for k,v in rows.items() if v.get('boundaries')})
    write('horizontal.json',extra)
    write('results.json',rows)
    write('summary.json',summary)
    print('Reviewed',len(rows),'frames',total,'errors',len(errors),'flagged',len(flags),flush=True)
    if strict:
        if force:assert summary['railsChecked']==summary['boundaryScans']==1280, 'missing edge or indicator scans'
        assert not errors and len(rows)==1280 and total==TOTAL_FRAMES
        assert all(counts.get(code)==64 for code in r.DIRS)
        assert r.read(r.PACK/'clips.json')['clips']==items,'delivery changed during verification'
        assert not [k for k,v in flags.items() if not v['reviewed']], 'inspect flagged motions'
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--partial',action='store_true')
    parser.add_argument('--decode',action='store_true')
    options=parser.parse_args()
    run(not options.partial,options.decode)
