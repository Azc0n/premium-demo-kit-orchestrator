"""Independent five-frame check for interrupted motion of a common UI layer.
A report marks a group of features with a peak or pause at the same moment.
A gesture changing speed can also trigger this detector. Inspect each cue.
"""
import argparse
import hashlib
import json
from pathlib import Path

import cv2 as cv
import numpy as np

cv.setNumThreads(1)


def inspect(path):
 v=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
 if not v.isOpened():
  raise RuntimeError(f"Cannot decode {path}")
 frames=int(v.get(cv.CAP_PROP_FRAME_COUNT))
 history=[];reports=[]
 for j in range(frames):
  ok,bgr=v.read();assert ok
  g=cv.resize(cv.cvtColor(bgr,cv.COLOR_BGR2GRAY),(260,390),interpolation=cv.INTER_AREA)
  history.append(g)
  if j<4:continue
  if len(history)>5:history.pop(0)
  if sum(cv.absdiff(history[z-1],history[z]).mean()for z in (1,2,3,4))<1.:continue
  p=cv.goodFeaturesToTrack(history[2],maxCorners=290,qualityLevel=.04,minDistance=7,blockSize=3)
  if p is None:continue
  p=p.reshape(-1,2)
  chain=np.zeros((5,len(p),2),dtype=np.float32)
  chain[2]=p
  valid=np.ones(len(p),bool)
  for a,b in ((2,1),(1,0),(2,3),(3,4)):
   q,s,e=cv.calcOpticalFlowPyrLK(history[a],history[b],chain[a].astype(np.float32),None,winSize=(15,15),maxLevel=3,criteria=(3,15,.04),minEigThreshold=.0002)
   chain[b]=q.reshape(-1,2)
   valid&=(s.ravel()>0)&(e.ravel()<15)
  pos=chain[:,valid]*3
  if pos.shape[1]<9:continue
  speed=np.diff(pos,axis=0)
  for w in (1,0):
   d=speed[:,:,w]
   orth=np.max(np.abs(speed[:,:,1-w]),axis=0)
   amp=np.max(np.abs(d),axis=0)
   direction=np.sign(np.sum(d,axis=0));vals=d*direction
   baseline=(vals[0]+vals[2])*.5
   m1=(vals[1]>.05*amp)&(vals[1]>np.maximum(vals[0],vals[2])*1.52+2)&(vals[1]-baseline>5)
   m2=(vals[1]<np.minimum(vals[0],vals[2])*.42)&(baseline-vals[1]>4)&(np.minimum(vals[0],vals[2])>2)
   for typ,m in [('leap',m1),('stop',m2)]:
    ok=m&(orth<.48*amp)&(np.min(vals[:3],axis=0)>-1.4)
    if ok.sum()<13:continue
    dirs=np.median(direction[ok]);ok&=direction==dirs
    if ok.sum()<11:continue
    vels=np.median(d[:,ok],axis=1)
    ok&=np.median(np.abs(d-vels[:,None]),axis=0)<np.max(np.abs(vels))*.27+.6
    if ok.sum()<11:continue
    reg=pos[2,ok]
    reports.append(dict(t=j-2,a='xy'[w],event=typ,matches=int(len(reg)),bounds=np.round([reg.min(axis=0),reg.max(axis=0)]).astype(int).tolist(),speed=np.round(np.median(d[:,ok],axis=1),1).astype(float).tolist()))
 v.release()
 return reports

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument("folder",type=Path)
 parser.add_argument("--cache",type=Path,required=True)
 parser.add_argument("--out",type=Path,required=True)
 args=parser.parse_args()
 args.cache.mkdir(exist_ok=True,parents=True)
 reports={}
 for movie in sorted(args.folder.glob("*/*.mp4")):
  if movie.parent.name not in ("iOS","Android"):continue
  h=hashlib.sha256(movie.read_bytes()).hexdigest()
  cache=args.cache/("travel-"+h+".json")
  if not cache.exists():
   events=inspect(movie)
   if h!=hashlib.sha256(movie.read_bytes()).hexdigest():
    raise RuntimeError(f"File changed during decode {movie}")
   cache.write_text(json.dumps(events,indent=1))
  else:
   events=json.loads(cache.read_text())
  path=str(movie.relative_to(args.folder))
  reports[path]=dict(sha256=h,cues=events)
  print(path,len(events),",".join(str(e["t"])+e["a"] for e in events),flush=True)
 args.out.write_text(json.dumps(reports,indent=1))
 print(len(reports),sum(len(v["cues"])for v in reports.values()))

if __name__=="__main__":
 main()
