"""Continuously audit capture completeness against preflight data and recover short takes."""
from native import *
from retake import schedule
from batch import langs,jobs
from replacements import affected
import traceback,fcntl,hashlib
from functools import lru_cache

@lru_cache(18000)
def _digest(path,inode,nbytes,stamp):
    with path.open('rb') as data:
        digest=hashlib.sha256()
        for block in iter(lambda:data.read(1024*1024),b''):
            digest.update(block)
        return digest.hexdigest()

def media_sha(path):
    s=path.stat()
    return _digest(path,s.st_ino,s.st_size,s.st_mtime_ns)


def atomic(path,data):
    stage=path.with_suffix('.'+str(os.getpid())+'.part')
    write(stage,data)
    stage.replace(path)

def claims():
    result=set()
    for p in (I/'priority').glob('*'):
        if p.suffix in ('.json','.in_progress'):
            try:result.add(tuple(read(p)))
            except Exception:pass
    return result

def attempt(lang,key,ledger,busy,reason):
    k=lang+'/'+key
    total=len(ledger.get(k,[]))
    if total>=2 or (lang,key) in busy:return False
    with (I/'locks'/(lang+'-'+key.replace('/','-'))).open('a') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return False
        raw=I/'raw'/lang/key
        if reason=='Missing recording' and raw.exists():return False
        if reason=='No sync bar' and not (raw/'ok.json').exists():return False
        schedule(lang,key,priority=1)
        ledger.setdefault(k,[]).append({'reason':reason,'time':time.strftime('%F %T')})
        atomic(I/'retries.json',ledger)
        print(time.strftime('%T'),'Retry',lang,key,reason,total+1,flush=True)
        return True

def review_feedback():
    # The polish worker records a specific failure measured in the master.
    # A request is consumed once and never silently overwrites a new take.
    folder=I/'feedback'
    folder.mkdir(exist_ok=True)
    for request in sorted(folder.glob('*.json')):
        lang,key,why=read(request)
        if (lang=='en' or lang in langs) and key=='plate/effects':
            # A clean native drawer is a separate source shot. The current
            # master and its overlay timings must be preserved throughout.
            if (lang,key) in claims():continue
            if (I/'raw'/lang/key/'ok.json').exists():
                request.rename(request.with_suffix('.superseded'));continue
            atomic(I/'priority'/('0-'+lang+'-plate-effects.json'),[lang,key])
            request.rename(request.with_suffix('.accepted'))
            print(time.strftime('%T'),'Plate requested',lang,key,why,flush=True)
            continue
        if (lang!='en' and lang not in langs) or key not in jobs:
            request.rename(request.with_suffix('.invalid'))
            print(time.strftime('%T'),'Invalid feedback',request,flush=True)
            continue
        lockfile=I/'locks'/(lang+'-'+key.replace('/','-'))
        with lockfile.open('a') as lock:
            try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:continue
            raw=I/'raw'/lang/key/'ok.json'
            if not raw.is_file() or (lang,key) in claims():continue
            if request.stat().st_mtime<raw.stat().st_mtime:
                request.rename(request.with_suffix('.superseded'));continue
            if request.with_suffix('.accepted').exists():
                request.rename(request.with_suffix('.repeat'));continue
            schedule(lang,key,1)
            request.rename(request.with_suffix('.accepted'))
            print(time.strftime('%T'),'Retake requested',lang,key,why,flush=True)

def report(recover=False):
    if recover:review_feedback()
    revision=read(P/'passes.json')
    start=(I/'pause-before-cast-1837').stat().st_mtime if (I/'pause-before-cast-1837').exists() else time.time()-3600
    busy=claims()
    ledger=read(I/'retries.json') if (I/'retries.json').exists() else {}
    counts={'takes':0,'currentTakes':0,'masters':0,'graded':0,'total':len(langs)*len(revision)}
    cast={}
    summary={'updated':time.strftime('%F %T'),'counts':counts,'warnings':{},'locales':{}}
    for code in langs:
        expired=set(affected(code))
        data=summary['locales'][code]={'capture':[],'names':sorted(expired),'render':[],'masters':[],'graded':[]}
        hidden=set()
        stamps={}
        for key in jobs:
            raw=I/'raw'/code/key
            scene=key.split('/')[0]
            stamp=raw/'ok.json'
            if stamp.is_file():
                counts['takes']+=1
                prior=stamps.get(scene,0)
                stamps[scene]=max(prior,stamp.stat().st_mtime)
                if key not in expired:counts['currentTakes']+=1
            else:
                data['capture'].append(key)
                hidden.add(scene)
                if (code,key) in busy:continue
                failure=I/'rejected'/code/key
                recent=sorted([p for p in failure.glob('[0-9]*/worker.log') if p.stat().st_mtime>start])
                stale_master=key==scene and (I/'masters'/code/(scene+'.mp4')).exists() and not raw.exists()
                if recent or stale_master:
                    summary['warnings'][code+'/'+key]='Missing recording'
                    if recover:attempt(code,key,ledger,busy,'Missing recording')
            if key in expired:hidden.add(scene)
        for scene,row in revision.items():
            if scene in hidden:continue
            name=code+'/'+scene
            final=I/'finished'/code/(scene+'.json');master=I/'masters'/code/(scene+'.mp4')
            if not final.exists() or final.stat().st_mtime<stamps[scene] or read(final).get('v',0)<row['v'] or not master.exists():
                data['render'].append(scene)
                log=I/'work'/code/(scene+'.log')
                if log.exists() and log.stat().st_mtime>stamps[scene] and log.stat().st_mtime<time.time()-10:
                    trace=log.read_text(errors='replace')
                    if 'Traceback ' in trace:
                        detail=next((s for s in trace.splitlines() if 'Error:' in s or 'cv2.error:' in s),'Render error')
                        summary['warnings'][name]=detail[:190]
                        if recover and 'No sync bar:' in trace:
                            bad=next((key for key in jobs if '/'+key+'/take.raw.mp4' in trace),None)
                            if bad:attempt(code,bad,ledger,busy,'No sync bar')
                continue
            try:
                source=read(final)['sha256']
                if source!=media_sha(master):
                    summary['warnings'][name]='Master changed during validation'
                    continue
            except (FileNotFoundError,json.decoder.JSONDecodeError):continue
            data['masters'].append(scene)
            counts['masters']+=1
            tag=I.parent/'graded/ios'/code/(scene+'.json')
            if tag.exists() and tag.with_suffix('.mp4').exists():
                try:
                    approval=read(tag)
                    if approval.get('source')!=source or not approval.get('output'):continue
                    if approval.get('output')!=media_sha(tag.with_suffix('.mp4')):continue
                except (FileNotFoundError,json.decoder.JSONDecodeError):continue
                cast[code+'/iOS/'+scene]={'source':source,'output':approval['output'],'pass':row['v']}
                counts['graded']+=1
                data['graded'].append(scene)
    atomic(I/'cast.json',cast)
    atomic(I/'progress.json',summary)
    return counts,summary['warnings']

if __name__=='__main__':
    guard=(I/'track-lock').open('a')
    fcntl.flock(guard,fcntl.LOCK_NB|fcntl.LOCK_EX)
    while True:
        try:
            c,w=report('recover' in sys.argv)
            print(time.strftime('%T'),c,'warnings',len(w),flush=True)
            if c['graded']==c['total']:break
        except Exception:traceback.print_exc()
        if 'watch' not in sys.argv or (I/'pause').exists():break
        time.sleep(30)
