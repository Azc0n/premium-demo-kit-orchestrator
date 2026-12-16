"""Consume only published masters, re-export a corrected take if its contents change."""
from deliver import *
import fcntl,traceback,collections
JOBS=[(l,p,k) for k in SCENES for l in DIRS for p in PLAT]
def read(p):
    try:return json.loads(p.read_text())
    except (FileNotFoundError,json.JSONDecodeError):return {}
def stamp(p):
    s=p.stat()
    return [s.st_ino,s.st_size,s.st_mtime_ns]
def save(p,data):
    tmp=p.with_suffix('.writing')
    tmp.write_text(json.dumps(data,indent=1,ensure_ascii=False)+'\n')
    tmp.replace(p)
def archive_stale(job,dest,log):
    # A withdrawn take must disappear from the viewing set as well.
    # Leave untracked files and user-edited copies alone.
    if job[0]=='en' or not dest.exists() or not log.exists():return
    if read(log).get('sha256')!=digest(dest) or source(*job).exists():return
    box=WORK/'withdrawn'/job[0]/job[1]/str(time.time_ns())
    box.mkdir(parents=True,exist_ok=True)
    dest.replace(box/dest.name)
    log.replace(box/log.name)
    print(time.strftime('%T'),'replacement pending',*job,flush=True)

def loop(options):
    lock=(WORK/'queue.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    validated={}
    tries=collections.defaultdict(int)
    last=''
    with ThreadPoolExecutor(options.workers) as pool:
        while True:
            todo=[]
            missing=[]
            invalid=[]
            success=[]
            for job in JOBS:
                src=source(*job)
                if job[0]!='en' and not source('en',*job[1:]).exists():
                    missing.append(job);continue
                dest=target(*job)
                log=receipt(*job)
                try:
                    pair=(stamp(src),stamp(mask(job[1],job[2])))
                except FileNotFoundError:
                    archive_stale(job,dest,log)
                    missing.append(job);continue
                if dest.exists() and log.exists():
                    key=pair+(stamp(dest),)
                    if validated.get(job)==key:
                        success.append(job);continue
                    rec=read(log)
                    if rec.get('layout')==revision(job[1],job[2],job[0]) and rec.get('input')==digest(src) and rec.get('alpha')==digest(mask(job[1],job[2])) and rec.get('sha256')==digest(dest):
                        validated[job]=key
                        success.append(job);continue
                if tries[(job,str(pair))]>=3:
                    invalid.append(job);continue
                if time.time()-src.stat().st_mtime<2:continue
                todo.append((job,pair))
            label=f'{len(success)} ready, {len(todo)} queued, {len(invalid)} failed, {len(missing)} waiting'
            todo.sort(key=lambda t:(t[0][0]!='en',t[0][2] not in ('no_ads','peer_colors','saved_tags','message_privacy')))
            signature=(label,tuple(success),tuple(invalid))
            if signature!=last:
                print(time.strftime('%T'),label,flush=True)
                save(WORK/'progress.json',dict(time=time.strftime('%F %T'),ready=success,waiting=missing,invalid=invalid,queue=[j[0] for j in todo]))
                last=signature
            if (WORK/'reload-export').exists():
                print('Reopening current export modules',flush=True)
                (WORK/'reload-export').rename(WORK/('reloaded-'+str(time.time_ns())))
                os.execv(sys.executable,[sys.executable,'-u',*sys.argv])
            if len(success)==len(JOBS) or (WORK/'pause-export').exists():break
            if not todo:
                if options.once:break
                time.sleep(7)
                continue
            # Leave capacity for the two native capture clocks during a
            # simulator rebuild. Waiting here never changes a movie frame.
            busy = os.getloadavg()[0] > max(36, 2*(os.cpu_count() or 8))
            slots = min(options.workers, max(1, getattr(options, 'busy_workers', 1))) if busy else options.workers*3
            pending={pool.submit(produce,job):(job,pair) for job,pair in todo[:slots]}
            for f in as_completed(pending):
                job,pair=pending[f]
                try:
                    print(time.strftime('%T'),*job,f.result(),flush=True)
                except Exception:
                    traceback.print_exc()
                    tries[(job,str(pair))]+=1
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--workers',type=int,default=1)
    p.add_argument('--busy-workers', type=int, default=1,
                   help='Concurrent exports during heavy simulator activity, capped by --workers')
    p.add_argument('--once',action='store_true')
    loop(p.parse_args())
