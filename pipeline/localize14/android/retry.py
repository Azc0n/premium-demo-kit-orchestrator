"""Requeue specific failed or replaced AVD takes, preserving their audit trail."""
import time,fcntl,sys,os,shutil
from stage import *
def reset(code,name,why):
    assert code in ['en',*LANGS] and name in NAMES
    dst=WORK/'rejected'/why/code/(name+'-'+str(int(time.time())))
    with open(WORK/'index.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        jobs=[WORK/'jobs'/k/(code+'-'+name+'.json') for k in ('record','process','graded')]
        if any(j.exists() and read(j).get('status')=='busy' for j in jobs):
            raise RuntimeError('busy')
        dst.mkdir(exist_ok=True,parents=True)
        folder=WORK/'takes'/code/name
        if folder.exists():folder.rename(dst/'take')
        for job in jobs:
            if job.exists():job.rename(dst/(job.parent.name+'.json'))
        movie=WORK/'masters'/code/(name+'.mp4')
        if movie.exists():movie.rename(dst/'master.mp4')
        print('requeue',code,name,why)
        return dst
if __name__=='__main__':
    for pair in sys.argv[2:]:reset(*pair.split('/'),sys.argv[1])
