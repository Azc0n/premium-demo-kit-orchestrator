"""Apply the same 24 Android passes to English while keeping older releases intact."""
import fcntl
import os
import subprocess
import sys
import time
from pathlib import Path

from stage import WORK,read,save
from grade14 import PROFILES,master
from observe import fingerprint

def loop():
    lock=(WORK/'english.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    jobs=WORK/'jobs/unified'
    jobs.mkdir(exist_ok=True,parents=True)
    launch=Path(__file__).with_name('rebuild.py')
    while not (WORK/'stop').exists() and not (WORK/'stop-grader').exists():
        waiting=True
        for key in PROFILES:
            if (WORK/'stop').exists() or (WORK/'stop-grader').exists():return
            src=master('en','android',key)
            if not src.is_file():continue
            path=jobs/('en-'+key+'.json')
            dest=WORK.parent/'unified/english/Android'/(key+'.mp4')
            if dest.exists() and dest.stat().st_mtime>=src.stat().st_mtime and read(dest.with_suffix('.json'))['source']==fingerprint(src):continue
            if path.is_file() and read(path).get('error') and time.time()-path.stat().st_mtime<240:continue
            print(time.strftime('%T'),'english',key,flush=True)
            waiting=False
            with (WORK/'logs'/('en-finish-'+key+'.log')).open('a') as log:
                try:
                    subprocess.run([sys.executable,launch,'finish','--lang','en','--scene',key],
                                   env=dict(os.environ,PREMIUM_STAGE_EN='1'),stdout=log,
                                   stderr=subprocess.STDOUT,check=True,timeout=650)
                    save(path,dict(approved=True))
                except Exception as error:
                    print('FAILED',key,flush=True)
                    save(path,dict(error=str(error)))
        if waiting:time.sleep(8)

if __name__=='__main__':loop()
