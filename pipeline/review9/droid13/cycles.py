"""Detect repeatable, short-period changes in native 60 Hz interface captures.

Reports are prompts for visual review. A genuine animation may repeat at the
same frequency as an unintended blinking label or control.
"""
from pathlib import Path
import argparse
import hashlib
import json
import cv2 as cv
import numpy as np

cv.setNumThreads(1)
WIDTH,HEIGHT=65,98
SIGNATURE='cycles-1'
WINDOW=60


def sample(path):
    stream=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    if not stream.isOpened():raise ValueError(path)
    if int(stream.get(3))!=780 or int(stream.get(4))!=1170 or abs(stream.get(5)-60.)>.01:
        raise ValueError('Expected a 780×1170, 60 Hz export: '+str(path))
    result=[]
    for _ in range(int(stream.get(7))):
        ok,frame=stream.read()
        if not ok:raise IOError('Incomplete video '+str(path))
        result.append(cv.resize(frame,(WIDTH,HEIGHT),interpolation=cv.INTER_AREA))
    stream.release()
    return np.asarray(result)


def intervals(samples):
    # Compare each 12px tile against itself after 2–15 ticks. Its residual
    # at the candidate period must be much lower than at either neighbor.
    hits=[]
    for start in range(0,len(samples)-WINDOW+1,30):
        block=np.float32(samples[start:start+WINDOW])
        block-=block.mean(0,keepdims=True)
        amp=np.sqrt((block*block).sum(3).mean(0)/3.)
        points=np.flatnonzero(amp>5.)
        if not len(points):continue
        block=block.reshape((WINDOW,-1,3))[:,points]
        amplitude=amp.flat[points]
        spans=np.max(np.abs(np.diff(block,axis=0)),axis=2)
        quarter=np.array([np.max(p,axis=0) for p in np.array_split(spans,4)])
        active=(np.min(quarter,axis=0)>5.)
        def residual(t):
            d=block[:-t]-block[t:]
            return np.sqrt(np.mean(d*d,axis=(0,2)))
        distances=np.stack([residual(t) for t in range(1,17)])
        sides=(distances[:-2]+distances[2:])*.5
        center=distances[1:-1]
        strength=(sides-center)/(center+2.)
        score=strength*np.minimum(1.,sides*.10)*np.sqrt(amplitude)*active
        if score.max()<6.:continue
        found=[]
        for at in np.argsort(score.max(0))[-16:][::-1]:
            frequency=int(score[:,at].argmax())
            rank=float(score[frequency,at])
            if rank<6.:break
            a,b=np.unravel_index(points[at],(HEIGHT,WIDTH))
            x=int(round((b+.5)*780./WIDTH))
            y=int(round((a+.5)*1170./HEIGHT))
            if any(abs(x-u)+abs(y-v)<80 for u,v in found):continue
            found.append((x,y))
            period=frequency+2
            hits.append(dict(frame=start+WINDOW//2,x=x,y=y,period=period,
                             hz=round(60./period,2),score=round(rank,2),
                             residual=round(float(center[frequency,at]),2),
                             adjacent=round(float(sides[frequency,at]),2)))
            if len(found)==5:break
    return sorted(hits,key=lambda a:-a['score'])


def measure(path,cache):
    sha=hashlib.sha256(path.read_bytes()).hexdigest()
    report=cache/(SIGNATURE+'-'+sha+'.json')
    if report.is_file():return json.loads(report.read_text())
    s=sample(path)
    data=dict(sha256=sha,frames=len(s),hits=intervals(s))
    report.write_text(json.dumps(data,separators=(',',':')))
    return data


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path,help='one MP4, platform directory or directory with iOS/Android')
    p.add_argument('--cache',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--only',nargs='*')
    args=p.parse_args()
    args.cache.mkdir(parents=True,exist_ok=True)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    source=args.input
    if source.is_file():files=[source]
    else:
        files=list(source.glob('*.mp4'))
        for platform in ('Android','iOS'):files+=list((source/platform).glob('*.mp4'))
    files=sorted(f for f in files if '.body.' not in f.name and (not args.only or f.stem in args.only))
    if not files:raise SystemExit('No matching clips')
    out={}
    for path in files:
        key=path.parent.name+'/'+path.name
        entry=measure(path,args.cache)
        out[key]=entry
        if entry['hits']:
            print(key,' '.join('f{frame} @({x},{y}) period {period}'.format(**hit)
                               for hit in entry['hits'][:4]),flush=True)
    args.out.write_text(json.dumps(out,indent=2)+'\n')
    print('Reviewed',len(out),'clips;',sum(bool(x['hits']) for x in out.values()),'with review cues')


if __name__=='__main__':main()
