"""Grade verified language masters, serializing work per take across slots."""
import argparse
import fcntl
import importlib
import os
import subprocess
import sys
import time
from pathlib import Path

import grade14
from stage import LANGS,WORK,read,save
from approved import master,result
from observe import fingerprint

def stopped():
    return any((WORK/x).exists() for x in ('stop','stop-grader'))

def grade(code,key):
    src=master(code,'android',key)
    dst=result(code,'android',key)
    path=WORK/'jobs/graded'/f'{code}-{key}.json'
    if not src.exists():return False
    with path.with_suffix('.lock').open('a') as file:
        try:fcntl.flock(file,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return False
        try:
            if dst.is_file() and dst.with_suffix('.json').is_file():
                receipt=read(dst.with_suffix('.json'))
                if (max(dst.stat().st_mtime,receipt['time'])>=src.stat().st_mtime
                        and receipt.get('source')==fingerprint(src)):return False
            if path.exists() and read(path).get('error') and time.time()-path.stat().st_mtime<180:
                return False
        except FileNotFoundError:
            # A retake may have superseded this one while the slot started.
            return False
        process=Path(__file__).with_name('grade14.py')
        cmd=[sys.executable,str(process),code,key]
        log=WORK/'logs'/f'graded-{code}-{key}.log'
        print(time.strftime('%H:%M:%S'),code,key,flush=True)
        with log.open('a') as handle:
            try:
                subprocess.run(cmd,stdout=handle,stderr=handle,timeout=650,check=True)
                save(path,dict(approved=True))
            except Exception as exc:
                print('FAILED',code,key,flush=True)
                save(path,dict(error=str(exc)))
        return True

def run(max_load):
    (WORK/'jobs/graded').mkdir(exist_ok=True,parents=True)
    while not stopped():
        importlib.reload(grade14)
        done=False
        for key in grade14.PROFILES:
            for code in LANGS:
                if stopped():return
                if max_load and os.getloadavg()[0]>max_load:break
                if grade(code,key):done=True
        if not done:time.sleep(6)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--max-load',type=float,default=0.)
    run(parser.parse_args().max_load)
