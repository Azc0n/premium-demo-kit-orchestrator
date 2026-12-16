"""Single native retake for sampled motion loss. Preserve the better AVD cut."""
from stage import *
import time,os,sys,fcntl
from quality import report
import retry

def keep_best(out,code,name):
    # This runs before a master is eligible for processing. A previous
    # capture is never mutated. A weak substitute cannot displace it.
    ref=WORK/'retakes'/code/(name+'.json')
    data=report(out,name)
    if name in ('business_links','effects','last_seen','ai_compose','gifts') or not data['reject']:return data
    if not ref.is_file():return data
    anchor=read(ref)
    folder=Path(anchor['path'])/'take'
    if not folder.is_dir():return data
    # Never resurrect English names or the obsolete white search strip.
    if (WORK/'personal-names').exists():
        evidence=folder/'out/done.json'
        if not evidence.is_file() or not read(evidence).get('casting'):return data
    # A cut with an outdated bio, script, named contact or locale is
    # ineligible even if its motion statistics are slightly better.
    for current in out.parent.glob('*.json'):
        archived=folder/current.name
        if not archived.is_file():return data
        def contents(p):
            obj=read(p)
            if isinstance(obj,dict):obj.get('capture',{}).pop('timeScale',None)
            return obj
        if contents(archived)!=contents(current):return data
    if data['drops']>anchor['drops'] and not (out/'done.json').exists():
        parked=folder.parent/'second-out'
        if parked.exists():return data
        out.rename(parked)
        clone(folder/'out',out)
        for file in out.iterdir():
            if file.name in ('done.json','graded.mp4','graded.taps.json','master.json','touches.json'):
                file.unlink()
        data.update(selected='prior',drops=anchor['drops'])
    return data

def queue(code,name,grade):
    if not grade['reject']:return
    path=WORK/'takes'/code/name
    job=WORK/'retakes'/code/(name+'.json')
    if job.exists():return
    if not (WORK/'masters'/code/(name+'.mp4')).is_file():return
    score=grade['drops']
    # The protocol tolerates 1–2 misses while the overlay enters the
    # viewport. Never convert a static hold into a retake.
    if score<5 and min(x[2] for part in grade['byPart'].values() for x in part['low'])>.73:return
    base=max(p['timeScale'] for p in grade['byPart'].values())
    scale=base if name=='gifts' else min(8.5,max(5.5,base*1.65))
    prior=retry.reset(code,name,'monitor')
    save(job,dict(path=str(prior),drops=score,scale=scale,date=time.time()))
def run():
    while not (WORK/'stop').exists() and not (WORK/'stop-retakes').exists():
        for k in NAMES:
            for l in LANGS:
                if (WORK/'stop').exists():return
                path=WORK/'takes'/l/k/'out'
                final=WORK/'masters'/l/(k+'.mp4')
                if not final.exists() or not (path/'done.json').exists():continue
                if (WORK/'retakes'/l/(k+'.json')).exists():continue
                job=WORK/'jobs/record'/(l+'-'+k+'.json')
                if job.exists() and read(job)['status']!='ok':continue
                if (WORK/'skip-retake'/k).exists():continue
                meta=path/'native-cadence.json'
                if not meta.exists():report(path,k)
                if meta.is_file():
                    data=read(meta)
                    if data.get('reject'):
                        # Let any compositor using the previous take finish.
                        if time.time()-final.stat().st_mtime<110:continue
                        try:queue(l,k,data)
                        except Exception as exc:print('Deferred',l,k,exc,flush=True)
        time.sleep(14)
if __name__=='__main__':run()
