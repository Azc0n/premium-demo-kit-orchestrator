"""Persist the capture ledger without counting archived or outdated releases."""
from stage import *
import fcntl,time,hashlib,collections
CACHE={}
def fingerprint(file):
    st=file.stat()
    key=st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns
    if key not in CACHE:CACHE[key]=hashlib.sha256(file.read_bytes()).hexdigest()
    return CACHE[key]

def collect():
    held=read(WORK.parent/'r16/report.json')['held']
    motion=read(WORK.parent/'panel-motion/review.json')
    result={};totals=collections.Counter()
    for code in LANGS:
        result[code]={}
        for key in NAMES:
            out=WORK/'takes'/code/key/'out'
            src=WORK/'masters'/code/(key+'.mp4')
            graded=WORK.parent/'graded/android'/code/(key+'.mp4')
            receipt=graded.with_suffix('.json')
            info=WORK/'jobs/record'/(code+'-'+key+'.json')
            rec=read(info) if info.is_file() else {}
            report={}
            if not src.exists():
                if (out/'done.json').exists():state='recorded'
                elif rec.get('status')=='busy':state='recording'
                elif rec.get('status')=='failed':state='capture error'
                else:state='pending'
            elif not (out/'done.json').exists() or not (out/'master.json').exists():
                state='missing witness'
            else:
                raw=read(out/'done.json')
                local=read(out/'master.json')
                h=fingerprint(src)
                report.update(master=h,shot=raw.get('time'),seconds=round(rec.get('end',0)-rec.get('start',0)))
                totals['master']+=1
                if h!=local.get('sha256'):state='master mismatch'
                elif not graded.exists() or not receipt.exists():state='grading'
                else:
                    approval=read(receipt)
                    final=code+'/Android/'+key
                    if h!=approval.get('source') or fingerprint(graded)!=approval.get('output'):state='regrading'
                    elif final in held:state='held';report['issues']=held[final].get('reasons')
                    elif final in motion:state='inspect';report['motion']=[w.get('frame')for w in motion[final]]
                    else:state='graded'
                    if state in ('held','inspect','graded'):
                        totals['current']+=1
                        report['output']=approval['output']
            report['state']=state
            totals[state]+=1;result[code][key]=report
    return dict(asof=time.time(),counts=dict(totals),release=result)
def watch():
    fp=open(WORK/'observe.lock','a')
    fcntl.flock(fp,fcntl.LOCK_EX|fcntl.LOCK_NB)
    last={}
    while not (WORK/'stop').exists() and not (WORK/'stop-observe').exists():
        try:
            table=collect()
            p=WORK/'freshness.json';tmp=p.with_suffix('.part')
            save(tmp,table)
            tmp.replace(p)
            if last!=table['counts']:
                print(time.strftime('%H:%M:%S'),table['counts'],flush=True)
                last=table['counts']
        except (FileNotFoundError,json.JSONDecodeError):pass
        time.sleep(35)
if __name__=='__main__':watch()
