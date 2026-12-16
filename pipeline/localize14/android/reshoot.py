"""Consume explicit post-production requests once per scene and language."""
import os,hashlib,time,json,traceback
import fcntl
from stage import *
from retry import reset

def execute(req):
    code,key=req.stem.split('-',1)
    if req.stem.startswith('pt-br-'):code,key='pt-br',req.stem[6:]
    if code not in LANGS or key not in NAMES:raise ValueError(req.name)
    src=WORK/'masters'/code/(key+'.mp4')
    done=WORK/'requested'/req.name
    item=read(req)
    if not src.exists():return False
    if done.exists():
        if read(done).get('sha256')!=item.get('sha256'):
            print('REVIEW NEEDED',req.name,item.get('reason'),flush=True)
        req.rename(done.with_suffix('.second'))
        return False
    if not str(item.get('reason','')).strip():raise ValueError('reason')
    if item['sha256']!=hashlib.sha256(src.read_bytes()).hexdigest():
        print('obsolete',req.name,flush=True)
        req.rename(done.with_suffix('.stale'))
        return False
    archive=reset(code,key,'post-review')
    if not (archive/'master.mp4').exists():raise ValueError('race')
    item.update(time=time.time(),origin=str(archive))
    save(done,item)
    req.rename(archive/'request.json')
    q=WORK/'priority.json'
    save(q,[[code,key]]+[x for x in read(q) if x!=[code,key]])
    print('requested capture',code,key,flush=True)
    return True

if __name__=='__main__':
    for n in ('requests','requested'):(WORK/n).mkdir(exist_ok=True)
    lock=open(WORK/'requests.lock','a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    while not (WORK/'stop').exists() and not (WORK/'stop-requests').exists():
        for f in (WORK/'requests').glob('*.json'):
            try:execute(f)
            except Exception:traceback.print_exc()
        time.sleep(10)
