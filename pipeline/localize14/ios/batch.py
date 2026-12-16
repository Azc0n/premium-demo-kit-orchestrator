"""Resume a capture run. Receipts are stable across retries and failed runs remain separate."""
import fcntl,os,sys,time,shutil,json,traceback,subprocess,concurrent.futures,threading,random
from pathlib import Path
from native import I,read,write,BASE,P
langs='ru ar de fr ko es uk id tr it nl pt-br fa pl ms uz kk be he'.split()
jobs=list(read(BASE/'takes.json'))
def run(a):
    lang,key=a
    n=devices.get()
    lockfile=None
    try:
        if key=='ai_compose' and (I/'hold-ai').exists():return
        queue=I/'locks'
        queue.mkdir(exist_ok=True)
        lockfile=(queue/(lang+'-'+key.replace('/','-'))).open('a')
        try:fcntl.flock(lockfile.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return
        root=I/'raw'/lang/key
        stamp=root/'ok.json'
        if stamp.exists():return
        if shutil.disk_usage(I).free<30*2**30:raise ValueError('disk space')
        if (I/'pause').exists():return
        if root.exists() and (root/'capture.log').exists():
            if not stamp.exists() and 'done {"aborted":false' in (root/'capture.log').read_text() and (root/'take.raw.mp4').exists():
                write(stamp,{'first':True});return
            backup=I/'rejected'/lang/key/str(time.time_ns());backup.parent.mkdir(exist_ok=True,parents=True);root.rename(backup)
        root.mkdir(exist_ok=True,parents=True)
        t=time.monotonic()
        with (root/'worker.log').open('w') as log:
            result=subprocess.run([sys.executable,P/'native.py',lang,key,str(n)],stdout=log,stderr=subprocess.STDOUT)
        ok=result.returncode==0 and (root/'take.raw.mp4').is_file()
        sec=round(time.monotonic()-t,1)
        if ok:write(stamp,dict(lang=lang,key=key,elapsed=sec,device=n))
        else:
            fail=I/'rejected'/lang/key/str(time.time_ns());fail.parent.mkdir(exist_ok=True,parents=True);root.rename(fail)
        print(time.strftime('%T'),n,lang,key,'ok' if ok else 'FAIL',sec,flush=True)
    except Exception:
        traceback.print_exc()
    finally:
        if lockfile:lockfile.close()
        devices.put(n)
if __name__=='__main__':
    import queue
    devices=queue.Queue()
    for n in os.environ.get('DEVICES','1 2 3 4').split():devices.put(n)
    tasks=[(lang,key) for lang in os.environ.get('LANGS',' '.join(langs)).split() for key in sys.argv[1:] or jobs]
    if os.environ.get('COLUMNS'):tasks.sort(key=lambda x:(sys.argv[1:] or jobs).index(x[1]))
    # Process corrective retakes as soon as a slot opens, including jobs
    # added mid-run. Exclusive renames avoid competing with another pool.
    import queue as q
    def claim():
        for path in sorted((I/'priority').glob('*.json')):
            item=path.with_suffix('.in_progress')
            try:path.rename(item)
            except FileNotFoundError:continue
            try:
                name,key=read(item)
                run((name,key))
                item.rename(item.with_suffix('.processed'))
            except Exception:
                item.rename(item.with_suffix('.error'))
                traceback.print_exc()
            return True
        return False
    def cycle(job):
        while not (I/'pause').exists() and claim():pass
        if job[1]=='wallpapers':
            run((job[0],'plate/wallpapers'))
        run(job)
    with concurrent.futures.ThreadPoolExecutor(max_workers=devices.qsize()) as pool:
        for i,job in enumerate(tasks):
            pool.submit(cycle,job)
            if i<5:time.sleep(.95)
