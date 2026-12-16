"""Locate shifted page transitions on the approved English clock.

The input is one measured luminance map per displayed frame. Results are
inspection candidates only. Shorter labels, wrapping and bidirectional text
change pixel scores even when the tap and the page are perfectly aligned.
"""
from pathlib import Path
import json
import numpy as np
import cv2 as cv

def compare(take,english,radius=14):
    if take.shape!=english.shape or take.ndim!=3:
        raise ValueError('Expected a matching luminance plane at every presentation')
    def features(batch):
        n,h,w=batch.shape
        if h%2 or w%2:raise ValueError('Unexpected frame grid')
        return cv.resize(batch.reshape(n*h,w),(w//2,n*h//2),interpolation=cv.INTER_AREA).reshape(n,-1)
    local=features(take)
    ref=features(english)
    n=len(local)
    # Compare coherent 15-frame intervals, retaining the direction of the
    # mismatch. A positive lag means the local transition is late.
    err=np.full((2*radius+1,n),255.,dtype='f')
    for j in range(-radius,radius+1):
        a,b=max(j,0),min(n,n+j)
        err[j+radius,a-j:b-j]=cv.absdiff(local[a:b],ref[a-j:b-j]).mean(1)
    energy=cv.absdiff(ref[1:],ref[:-1]).mean(1)
    mean=cv.blur(err,(15,1),borderType=cv.BORDER_REPLICATE)
    base=mean[radius]
    best=mean.argmin(0)
    gap=base-mean.min(0)
    shift=best-radius
    benefit=gap/np.maximum(base,1.)
    valid=(abs(shift)>=3)&(gap>=2.)&(benefit>.24)
    # A single text reflow is not a page transition. Only recommend a
    # review where several consecutive frames agree on the same offset.
    hits=[]
    for run in np.split(np.flatnonzero(valid),np.flatnonzero(np.diff(np.flatnonzero(valid))>1)+1):
        if len(run)<5:continue
        t=int(run[gap[run].argmax()])
        lag=int(np.rint(np.median(shift[run])))
        if abs(lag)<3 or abs(lag-int(shift[t]))>2:continue
        if energy[max(0,t-12):t+12].sum()<21.:continue
        hits.append(dict(frame=t,lag=lag,span=[int(run[0]),int(run[-1])],
                         gain=round(float(gap[t]),2),ratio=round(float(benefit[t]),3)))
    return hits

def scan():
    import release15 as r
    import audit
    from collections import Counter
    cv.setNumThreads(1)
    pack=r.read(r.PACK/'clips.json')['clips']
    store=r.STATE/'review'/'layout.json'
    old=r.read(store,{})
    data={}
    for platform in r.PLAT:
        for feature in r.SCENES:
            reference='/'.join(('en',platform,feature))
            if reference not in pack:continue
            def load(key):
                with np.load(audit.storefile(key.split('/'))) as s:
                    if str(s['sha256'])!=pack[key]['sha256']:raise ValueError(key+' changed')
                    return s['frames']
            base=None
            for code in r.DIRS:
                key='/'.join((code,platform,feature))
                if key not in pack or code=='en':continue
                stamp=[pack[key]['sha256'],pack[reference]['sha256']]
                if old.get(key,{}).get('pair')==stamp:
                    data[key]=old[key]
                    continue
                try:
                    if base is None:base=load(reference)
                    data[key]=dict(pair=stamp,alerts=compare(load(key),base))
                except (ValueError,FileNotFoundError) as error:
                    print(error,flush=True)
    store.parent.mkdir(exist_ok=True,parents=True)
    temp=store.with_suffix('.tmp')
    temp.write_text(json.dumps(data,indent=1))
    temp.replace(store)
    print('Compared',len(data),'against their English counterparts')
    print(Counter(k.split('/',1)[-1] for k,d in data.items() if d['alerts']).most_common(24))
if __name__=='__main__':scan()
