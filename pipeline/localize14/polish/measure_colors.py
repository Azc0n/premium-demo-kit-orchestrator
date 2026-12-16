"""Read each frame's selection annulus and flat-surface colour for the timing comparison."""
from pathlib import Path
import json
import os
import cv2 as cv
import numpy as np
import itertools
ROOT=Path(__file__).resolve().parents[3]
REVIEW=Path(os.environ.get('REVIEW13_HOME',ROOT/'.local/output/Review-13'))
cv.setNumThreads(1)
def points(ios,profile,manual):
    if manual:
        if profile:
            x=[120+77*k for k in range(8)];y=[1009,1092] if ios else [997,1080];radius=25.3
        else:
            x=[125+88.16*k for k in range(7)];y=[879.5,969.5,1059.5];radius=26.6
    elif profile:
        x=[119,197,273,351,429,507,585,662] if ios else [89,175,260,345,431,516,601,687]
        y=[1009,1091] if ios else [991,1081];radius=25.8 if ios else 30.
    else:
        x=[121+89.7*k for k in range(7)] if ios else [93+99*k for k in range(7)]
        y=[879,969,1058] if ios else [883,979,1077];radius=29. if ios else 33.7
    angle=np.arange(84)*np.pi/42
    cells=np.array([(a,b) for b in y for a in x])
    px=np.rint(cells[:,0,None]+np.cos(angle)*radius-.5).astype('int')
    py=np.rint(cells[:,1,None]+np.sin(angle)*radius-.5).astype('int')
    return py,px

def measure(path,ios,manual):
    tracker=[points(ios,p,manual) for p in (False,True)]
    measurements=[[],[]]
    v=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    try:
        for frame in range(420):
            ok,f=v.read();assert ok
            if f.shape[:2]!=(1170,780):f=cv.resize(f,(780,1170))
            for p,(y,x) in enumerate(tracker):
                strength=np.percentile(f[y,x].min(axis=2),32,axis=1)
                measurements[p].append(strength)
    finally:v.release()
    states={}
    for p,rows in enumerate(measurements):
        a=np.asarray(rows)
        start,end=((239,392 if manual else 379) if p else (48 if manual else 54,211))
        base=np.median(a[start:end],0)
        normalized=(a-base)/np.maximum(38.,255.-base)
        peak=normalized.max(1)
        idx=np.argmax(normalized,axis=1)
        groups=[]
        for k,items in itertools.groupby(range(start,end),key=lambda j:idx[j]):
            block=list(items)
            if len(block)<3 or peak[block].max()<.39:continue
            groups.append(dict(index=int(k),fromFrame=block[0],through=block[-1],high=round(float(peak[block].max()),3)))
        states['profile' if p else 'name']={'groups':groups,'perFrame':np.round(normalized,3).tolist()}
    return states

def main():
    dest=ROOT/'.local/locale14/polish'
    dest.mkdir(exist_ok=True,parents=True)
    for platform in ('iOS','Android'):
        for source,folder in [('manual',REVIEW/'.compare/manual'),('review13',REVIEW),('revised',dest/'english')]:
            p=folder/(platform.lower() if source=='revised' else platform)/'peer_colors.mp4'
            if source=='revised' and (dest.parent/'english'/platform/'peer_colors.mp4').is_file():
                p=dest.parent/'english'/platform/'peer_colors.mp4'
            if not p.exists():continue
            data=measure(p,platform=='iOS',source=='manual')
            (dest/f'{platform}-{source}.json').write_text(json.dumps(data))
            print(platform,source,flush=True)
            for key,d in data.items():print(key,' '.join('%s=%d-%d'%(k['index'],k['fromFrame'],k['through']) for k in d['groups']),flush=True)
if __name__=='__main__':main()
