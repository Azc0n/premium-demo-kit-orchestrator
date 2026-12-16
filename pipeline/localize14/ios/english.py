"""Feed English through the shared simulator and grading pipeline.

This process is separate from the 608 translated jobs. It never writes the
published English delivery. It records hashes of every new review candidate.
"""
from native import *
from rebuild import choices,LENGTHS
import fcntl,hashlib

def publish(name):
    src=I/'finished/en'/(name+'.mp4')
    info=read(src.with_suffix('.json'))
    if info['seam']>1.75 or info['frames']!=LENGTHS[name]:raise ValueError('Review required '+name)
    if hashlib.sha256(src.read_bytes()).hexdigest()!=info['sha256']:raise ValueError('Master changed '+name)
    from publish import ready
    if not ready(src.with_suffix('.json')):raise ValueError('Review required '+name)
    return info['sha256']

def run():
    os.environ['PREMIUM_STAGE_EN']='1'
    seen=set()
    checked={}
    while not (I/'pause-render').is_file():
        changed=False
        plans=read(P/'passes.json')
        for name in sorted(LENGTHS,key=lambda n:bool(plans[n].get('notes'))):
            stamps=[I/'raw/en'/k/'ok.json' for k in choices([name])]
            if not all(p.is_file() for p in stamps):
                checked.pop(name,None)
                continue
            if name=='emoji_status' and not (I/'timer/en/ok.json').exists():continue
            stamp=max(p.stat().st_mtime_ns for p in stamps)
            receipt=I/'finished/en'/(name+'.json')
            sig=(name,stamp,plans[name]['v'])
            if sig in seen:continue
            checked.pop(name,None)
            seen.add(sig)
            if not receipt.exists() or receipt.stat().st_mtime_ns<stamp or read(receipt)['v']!=plans[name]['v']:
                folder=I/'work/en'
                folder.mkdir(parents=True,exist_ok=True)
                with (folder/(name+'.log')).open('w') as f:
                    rc=subprocess.run([sys.executable,P/'rebuild.py','render','en',name],stdout=f,stderr=subprocess.STDOUT).returncode
                if rc:
                    print(time.strftime('%T'),'REVIEW',name,'see',folder/(name+'.log'),flush=True)
                    continue
            try:checked[name]=publish(name)
            except Exception as error:
                print(time.strftime('%T'),'REVIEW',name,error,flush=True)
                continue
            path=I/'english.json.tmp'
            write(path,checked);path.replace(I/'english.json')
            print(time.strftime('%T'),'en',name,len(checked),flush=True)
            changed=True
            break
        ledger=I/'english.json'
        if ledger.exists() and read(ledger)!=checked:
            path=ledger.with_suffix('.json.tmp')
            write(path,checked);path.replace(ledger)
        if len(checked)==len(LENGTHS):return
        if not changed:time.sleep(5)

if __name__=='__main__':
    with (I/'english.lock').open('a') as handle:
        fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        run()
