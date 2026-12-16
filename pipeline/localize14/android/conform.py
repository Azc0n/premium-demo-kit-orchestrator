"""Schedule a single retake when the staged profile, script or relevant UI changed."""
import fcntl
import hashlib
import time
from stage import LANGS,NAMES,WORK,read,save
import partial14
import retry

def tick():
    audit=WORK/'inputs.json'
    if not audit.exists():return
    report=read(audit)
    if time.time()-report['asof']>150:return
    history=WORK/'conform.json'
    entries=read(history) if history.exists() else {}
    for key,old in entries.items():
        shot=report['shots'][key]
        if not shot.get('master') or shot['master']==old['source']:return
    waiting=[]
    for key,shot in report['shots'].items():
        if shot['state']!='mismatch' or key in entries:continue
        lang,platform,scene=key.split('/')
        if lang not in LANGS or platform!='Android' or scene not in NAMES:continue
        if scene in ('gifts','todo','business_links') and not (WORK/'masters/en'/(scene+'.mp4')).exists():continue
        master=WORK/'masters'/lang/(scene+'.mp4')
        if not master.is_file():continue
        if not shot.get('master') or hashlib.sha256(master.read_bytes()).hexdigest()!=shot['master']:continue
        only_name=all('.me.' in entry['path'] for entry in shot['delta'])
        rank=3 if scene=='no_ads' else 2 if only_name else 1 if scene.startswith('business_') else 0
        waiting.append((rank,key,lang,scene,shot))
    if not waiting:return
    rank,key,lang,scene,shot=min(waiting)
    if scene=='last_seen':
        partial14.reset(lang,scene,'B','script-revision',7.25)
    else:
        retry.reset(lang,scene,'script-revision')
    entries[key]=dict(source=shot['master'],at=time.time(),changed=[d['path'] for d in shot['delta']])
    save(history,entries)
    queue=WORK/'priority.json'
    save(queue,[[lang,scene]]+[x for x in read(queue)if x!=[lang,scene]])
    print('Conform',key,entries[key]['changed'],flush=True)

if __name__=='__main__':
    with (WORK/'conform.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        while not (WORK/'stop').exists() and not (WORK/'stop-retakes').exists():
            try:tick()
            except (FileNotFoundError,RuntimeError):pass
            time.sleep(20)
