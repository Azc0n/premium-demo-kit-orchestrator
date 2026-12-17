"""Measure visible panel travel in each delivered frame, independently of video PTS.

A playing sticker or movie can conceal a missed display tick in the containing
list. Match edges in three areas of the screen and check for locally repeated
positions followed or preceded by a doubled displacement. Compare to the same
gesture in the English clip. Results are review candidates, not auto-approvals.
"""
import fcntl, json, os, sys, time
from pathlib import Path
import cv2 as cv
import numpy as np
from deliver import WORK, HOME, digest, ff, sp
from scene_spec import REVIEW

PACK=HOME/REVIEW
ROOT=WORK/'panel-motion'
ROOT.mkdir(parents=True,exist_ok=True)
cv.setNumThreads(1)
HEIGHT=195
WIDTH=130
SIZE=6
STRIPS=[(28,76),(71,121),(116,167)]

def save(path,value):
    tmp=path.with_suffix('.part')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=1)+'\n')
    tmp.replace(path)

def offsets(old,new):
    result=[]
    # The displacement search has a 156px margin in either direction.
    pad=26
    for lo,hi in STRIPS:
        target=old[lo:hi,pad:-pad]
        if cv.meanStdDev(target)[1][0,0]<3.5:
            result.append((0.,0.,0.))
            continue
        corr=cv.matchTemplate(new[lo-pad:hi+pad],target,cv.TM_CCOEFF_NORMED)
        _,peak,_,(x,y)=cv.minMaxLoc(corr)
        def subpx(row,p):
            if p<=0 or p>=len(row)-1:return float(p)
            a,b,c=map(float,row[p-1:p+2])
            return p+.5*(a-c)/min(-1.e-6,a-2*b+c)
        result.append(((subpx(corr[y],x)-pad)*SIZE,(subpx(corr[:,x],y)-pad)*SIZE,peak))
    return result

def read(job,src,meta):
    dest=ROOT/(job.replace('/','-')+'.npz')
    if dest.exists():
        with np.load(dest) as store:
            if str(store['sha'])==meta['sha256']:return store['flow']
    raw=sp.check_output(ff('-i',src,'-filter_threads','1','-vf',
         'extractplanes=y,scale=130:195:flags=area','-pix_fmt','gray','-threads','1','-f','rawvideo','-'))
    images=np.frombuffer(raw,np.uint8).reshape(meta['frames'],HEIGHT,WIDTH)
    flow=np.zeros((len(images),len(STRIPS),3),'f')
    old=None
    for n,image in enumerate(images):
        now=cv.Laplacian(image,cv.CV_32F,ksize=1).clip(-70,70)
        if old is not None:flow[n]=offsets(old,now)
        old=now
    if digest(src)!=meta['sha256']:raise FileNotFoundError('replaced')
    tmp=dest.with_suffix('.tmp.npz')
    np.savez_compressed(tmp,sha=meta['sha256'],flow=flow)
    tmp.replace(dest)
    return flow

def stalls(flow):
    # Work per panel. Ignore pauses, cuts and toggles by requiring motion
    # before and after the local peak on one common axis.
    hits=[]
    for part in range(flow.shape[1]):
        q=flow[:,part,2]
        for axis in (0,1):
            motion=flow[:,part,axis]
            other=flow[:,part,1-axis]
            for t in np.flatnonzero((q>.69)&(abs(motion)<1.2)&(abs(other)<3.5)):
                if t<4 or t+5>=len(q):continue
                if max(abs(motion[t-1]),abs(motion[t+1]))<10:continue
                for k in (1,2,3):
                    if max(abs(motion[t:t+k]))>1.4:break
                    neighbors=np.r_[t-3:t,t+k:t+k+3]
                    if min(q[neighbors])<.38:continue
                    samples=motion[neighbors]
                    sign=1 if samples.mean()>=0. else -1
                    s=samples*sign
                    if s.min()<3.7 or np.max(abs(other[neighbors]))>max(4.,s.mean()*.45):continue
                    a=np.median(s[[0,1,4,5]])
                    peak=max(s[2:4])
                    if peak<max(10.,a*1.48) and k==1:continue
                    hits.append(dict(frame=int(t),panel=part,axis='xy'[axis],skip=k,
                        jump=round(float(peak),1),typical=round(float(a),1),
                        steps=np.rint(motion[t-3:t+k+3]).astype(int).tolist()))
                    break
    return hits

def compare(hits,base):
    groups={}
    for hit in hits:
        i=hit['frame']
        if any(abs(h['frame']-i)<=4 and h['axis']==hit['axis'] and h['jump']>=hit['jump']*.74 for h in base):continue
        k=i,hit['axis']
        if k not in groups:groups[k]=dict(hit,panels=[])
        groups[k]['panels'].append(hit['panel'])
    return sorted(groups.values(),key=lambda v:(-len(v['panels']),-v['jump']))

def watch(once=False):
    lock=(ROOT/'watch.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    results=ROOT/'by-key.json'
    records=json.loads(results.read_text()) if results.is_file() else {}
    while not (WORK/'pause-export').exists():
        if (ROOT/'reload').exists():
            (ROOT/'reload').replace(ROOT/'old-reload')
            os.execv(sys.executable,[sys.executable,'-u',*sys.argv])
        manifest=json.loads((PACK/'clips.json').read_text())
        clips=manifest['clips']
        seen={}
        for job,row in clips.items():
            if (WORK/'pause-export').exists():return
            if (ROOT/'reload').exists():break
            src=PACK/row['file']
            key='en/'+job.split('/',1)[1]
            try:
                old=records.get(job,{})
                if old.get('sha')!=row['sha256'] or old.get('v')!=1:
                    matched=read(job,src,row)
                    measures=stalls(matched)
                    old=dict(sha=row['sha256'],v=1,hits=measures)
                    records[job]=old
                    if len(seen)%10==0:save(results,records)
                if key!=job and key in seen:
                    old['review']=compare(old['hits'],seen[key]['hits'])
                seen[job]=old
            except (KeyError,FileNotFoundError,sp.CalledProcessError,ValueError) as e:
                print('pending',job,str(e)[:100],flush=True)
        save(results,records)
        candidates={k:v['review'] for k,v in seen.items() if v.get('review')}
        save(ROOT/'review.json',candidates)
        stamp=dict(checked=len(seen),requested=len(clips),frames=sum(clips[k]['frames'] for k in seen),
                   flagged=len(candidates),time=time.strftime('%F %T'))
        save(ROOT/'progress.json',stamp)
        print(stamp,flush=True)
        if once or len(seen)==1280:break
        time.sleep(34)

if __name__=='__main__':watch('--once' in sys.argv)
