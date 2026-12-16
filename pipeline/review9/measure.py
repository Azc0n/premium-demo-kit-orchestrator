"""Native cadence inspection. Emits cues for review, not a visual pass/fail.

Track corners of moving type and UI chrome in both temporal directions. Pair
local motion with a separate pixel test for ink appearing for one frame,
step changes and holds. Coordinates and displacement are in 780x1170 units.
"""
import argparse
import cv2 as cv
import hashlib
import json
import os
import numpy as np
from pathlib import Path
from collections import deque
from time import monotonic
cv.setNumThreads(1)
VERSION = 'flow2'
H,W=585,390
def peak(diff):
    score=cv.resize(diff,(26,39),interpolation=cv.INTER_AREA)
    _,hi,_,(x,y)=cv.minMaxLoc(score)
    return [int(hi),x*30,y*30]
def segment(gray):
    # Sum of absolute luma differences and a localized fast-change test.
    a,b,c,d,e=gray
    l,r=cv.absdiff(b,c),cv.absdiff(c,d)
    outer=cv.max(cv.absdiff(a,b),cv.absdiff(d,e))
    back=cv.absdiff(b,d)
    pulse=cv.min(l,r)
    change=cv.max(l,r)
    reversal=cv.bitwise_and(cv.compare(pulse,35,cv.CMP_GT),
        cv.compare(cv.max(outer,back),8,cv.CMP_LE))
    step=cv.bitwise_and(cv.compare(cv.max(l,outer),6,cv.CMP_LE),cv.compare(r,32,cv.CMP_GT))
    hold=cv.bitwise_and(cv.compare(l,3,cv.CMP_LE),cv.compare(cv.min(cv.absdiff(a,b),r),24,cv.CMP_GT))
    f=[round(cv.mean(l)[0],4),cv.countNonZero(cv.compare(l,12,cv.CMP_GE))]
    return [f,peak(reversal),peak(step),peak(hold)]
def feature(img,one,two):
    corners=cv.goodFeaturesToTrack(img,540,.0028,8.,blockSize=4)
    if corners is None or len(corners)<8:return [0]*8
    q=corners.astype('f')
    settings=dict(winSize=(15,15),maxLevel=3,
                  criteria=(cv.TERM_CRITERIA_COUNT|cv.TERM_CRITERIA_EPS,16,.015),
                  minEigThreshold=.00006)
    v1,m1,e1=cv.calcOpticalFlowPyrLK(img,one,q,None,**settings)
    v2,m2,e2=cv.calcOpticalFlowPyrLK(img,two,q,None,**settings)
    ok=((m1&m2)>0)&(e1<10)&(e2<10)
    if ok.sum()<8:return [0]*8
    xy,prev,nxt=q[ok]*2,v1[ok]*2,v2[ok]*2
    norm=lambda v:np.sqrt((v*v).sum(1))
    before,after=xy-prev,nxt-xy
    p,n=norm(before),norm(after)
    accel=norm(after-before)
    # Reversals on moving glyphs, not at a stroke of a stationary letter.
    flip=(np.minimum(n,p)>.97)&(norm(after+before)<np.minimum(n,p)*.59)
    large=np.maximum(n,p)
    skip=(large>4.)&(np.minimum(p,n)<large*.15)
    xy_sel=xy[flip|skip]
    x,y=(0,0)
    if len(xy_sel)>0:x,y=np.median(xy_sel,axis=0).round().astype(int)
    count=len(xy)
    z=np.sort(np.stack((p,accel))).T
    speed,jerk=z[-min(15,count)]
    return [count,int(flip.sum()),int(skip.sum()),round(float(speed),2),round(float(jerk),2),
            int(x),int(y),int((large>=.65).sum())]
def scan(path):
    v=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    n=round(v.get(7))
    if not v.isOpened() or abs(v.get(5)-60.)>.0001:raise ValueError(path)
    def read():
        ok,buf=v.read()
        if not ok:raise ValueError('Truncated '+str(path))
        return cv.resize(cv.cvtColor(buf,cv.COLOR_BGR2GRAY),(W,H),interpolation=cv.INTER_AREA)
    a=read()
    g=deque([a,a,a,read(),read()],maxlen=5)
    out=[]
    for i in range(n):
        row=segment(g)
        track=feature(g[2],g[1],g[3]) if row[0][1]>=5 or cv.norm(g[2],g[3],cv.NORM_L1)>6800 else [0]*8
        out.append([*row,track])
        g.append(read() if i+3<n else g[-1])
    v.release()
    return out
def issue(rows):
    a=np.array([r[-1] for r in rows])
    v=np.array([r[0][0] for r in rows])
    def pick(arr,limit,count=8):
        picks=[]
        for i in np.argsort(-arr):
            if arr[i]<limit or len(picks)>=count:break
            if i<2 or i>len(rows)-4 or any(abs(i-k)<5 for k in picks):continue
            picks.append(int(i))
        return picks
    def cues(k,lim):
        score=np.array([r[k][0] for r in rows])
        return [[i,*rows[i][k]]for i in pick(score,lim)]
    jitter=a[:,1]
    stall=np.minimum(np.roll(a[:,2],1),a[:,2])
    stops=np.minimum(np.roll(v,-1),np.roll(v,1))/(v+.035)
    return dict(blinks=cues(1,30),cuts=cues(2,60),holds=cues(3,40),
        flips=pick(jitter,9),hardStartStop=pick(stall,15),gaps=pick(stops,5),
        peakFlow=round(float(np.percentile(a[:,3],97)),2),
        movingFrames=int((a[:,7]>=7).sum()))
def measure(p,tmp):
    key=hashlib.sha256(p.read_bytes()).hexdigest()
    f=tmp/(VERSION+'-'+key+'.json')
    if f.exists():return json.loads(f.read_text())
    frames=scan(p)
    record=dict(sha256=key,version=VERSION,frames=frames,summary=issue(frames))
    w=f.with_suffix('.'+str(os.getpid())+'.temp')
    w.write_text(json.dumps(record,separators=(',',':')))
    w.replace(f)
    return record
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--cache',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    args.cache.mkdir(parents=True,exist_ok=True)
    result={}
    for f in sorted(args.folder.glob('*/*.mp4')):
        if f.parent.name.lower() not in {'ios','android'} or '.body.' in f.name:continue
        start=monotonic()
        rec=measure(f,args.cache)
        stats=rec['summary']
        name=str(f.relative_to(args.folder))
        result[name]={**stats,'n':len(rec['frames']),'sha256':rec['sha256']}
        print(name,len(rec['frames']),round(monotonic()-start,1),'s',
              'flips',stats['flips'][:5],'gaps',stats['gaps'][:5],flush=True)
        args.out.write_text(json.dumps(result,indent=1)+'\n')
if __name__=='__main__':main()
