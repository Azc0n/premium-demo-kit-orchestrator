"""Resume isolated FFmpeg workers following successful captures; re-run only revised passes."""
import concurrent.futures,traceback
from native import *
from publish import ready,plan
from batch import langs

def receipt(lang,name):return I/'finished'/lang/(name+'.json')
def render(job):
    lang,name,v=job
    root=I/'work'/lang;root.mkdir(exist_ok=True,parents=True)
    log=root/(name+'.log');dest=receipt(lang,name)
    t=time.monotonic()
    with log.open('w') as f:
        try:
            s=subprocess.run([sys.executable,P/'finish.py',lang,name],stdout=f,stderr=subprocess.STDOUT,timeout=480)
            if s.returncode==0 and dest.is_file() and ready(dest):
                print(time.strftime('%T'),'ok',lang,name,v,'seam',read(dest)['seam'],round(time.monotonic()-t,1),flush=True)
                return
        except Exception:traceback.print_exc(file=f)
    print(time.strftime('%T'),'REVIEW',lang,name,v,log,flush=True)

def targets(keys):
    tasks=plan()
    agenda=I/'replacements.json'
    pending={(lang,k.split('/')[0]) for lang,k in read(agenda)} if agenda.exists() else set()
    for lang in langs:
        for name in keys or list(tasks):
            if (lang,name) in pending:continue
            parts={'last_seen':['A','B'],'message_privacy':['S','C'],'message_privacy_legacy':['A','B']}.get(name,[''])
            stamps=[I/'raw'/lang/name/sub/'ok.json' for sub in parts]
            if not all(p.exists() for p in stamps):continue
            dest=receipt(lang,name)
            ver=tasks[name]['v']
            if dest.exists() and dest.stat().st_mtime>max(p.stat().st_mtime for p in stamps):
                try:
                    if read(dest).get('v',0)>=ver:
                        ready(dest)
                        continue
                except Exception:
                    traceback.print_exc()
                    continue
            yield lang,name,ver
if __name__=='__main__':
    keys=sys.argv[1:]
    seen=set()
    def edition(job):
        lang,name,v=job
        stamps=[p.stat().st_mtime_ns for p in (I/'raw'/lang/name).glob('**/ok.json') if p.exists()]
        return (*job,max(stamps,default=0))
    with concurrent.futures.ThreadPoolExecutor(max_workers=int(os.environ.get('WORKERS','2'))) as pool:
        live=set()
        while not (I/'pause-render').exists() and not (I/'pause').exists():
            live={f for f in live if not f.done()}
            capacity=min(pool._max_workers,1 if os.getloadavg()[0]>48. else pool._max_workers)-len(live)
            if capacity>0:
                work=[p for p in targets(keys) if edition(p) not in seen]
                settings=plan()
                def urgency(job):
                    lang,key,v=job
                    # The two additional finishing stages have their own
                    # queues. Get these masters to them first so they can
                    # render while the remaining native takes are running.
                    if not settings[key].get('notes'):return 0
                    if key in {'translations','infinite_reactions'}:return 1
                    if key=='more_upload':return 2
                    if not (I/'masters'/lang/(key+'.mp4')).exists():return 3
                    return 4
                work.sort(key=urgency)
                for job in work[:capacity]:
                    live.add(pool.submit(render,job));seen.add(edition(job))
            if not live and not os.environ.get('WATCH'):break
            progress=I/'progress.json'
            if not live and progress.exists() and read(progress)['counts']['graded']==608:break
            time.sleep(2 if live else 5)
