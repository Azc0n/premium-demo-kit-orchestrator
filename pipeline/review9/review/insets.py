"""Locate the iOS paperclip in the delivered pixels and measure the input margins.

Matching the glyph is invariant to light/dark theme and backdrop. On the
opposite edge sample the vertical tangent of the same glass or mic capsule.
Mobile toolbar motion is kept in the observations, separately from the
dominant pose. Frames without a visible paperclip are deliberately skipped.
"""
from pathlib import Path
import argparse
import json
import hashlib
from collections import Counter
import numpy as np
import cv2 as cv
cv.setNumThreads(1)

def movie(file):
    return cv.VideoCapture(str(file),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])

def lookup(root):
    src=movie(root/'ai_compose.mp4')
    frame=src.read()[1]
    src.release()
    assert frame.shape==(1170,780,3)
    return cv.cvtColor(frame[1089:1143,28:80],cv.COLOR_BGR2GRAY)

def edge(gray,cy,x0,ay=7):
    if cy-ay<0 or cy+ay>=len(gray) or x0<7 or x0+8>gray.shape[1]:return None
    line=gray[cy-ay:cy+ay+1,x0-7:x0+8].astype(np.float32)
    profile=np.median(abs(line[:,2:]-line[:,:-2]),axis=0)
    if profile.max()<7:return None
    # The blue send button sits inside the glass. Measure its outer edge before the inner one.
    peaks=[i for i in range(1,len(profile)-1) if profile[i]>=max(8.,profile[i-1],profile[i+1]) and profile[i]>.14*profile.max()]
    if peaks and profile.argmax()-peaks[0]>=4:return x0+peaks[0]-6
    wins=np.argsort(-profile)
    k=next((j for j in wins if abs(j-6)<4 and profile[j]>profile.max()*.69),wins[0])
    return x0+int(k)-6

def inspect(p,needle,stride):
    src=movie(p)
    rows=[]
    for i in range(int(src.get(cv.CAP_PROP_FRAME_COUNT))):
        if not src.grab():raise RuntimeError((p,i))
        if i%stride:continue
        frame=src.retrieve()[1]
        img=cv.cvtColor(frame[864:],cv.COLOR_BGR2GRAY)
        out=cv.matchTemplate(img[:,:105],needle,cv.TM_CCOEFF_NORMED)
        lo,hi,xy1,xy2=cv.minMaxLoc(out)
        strength=max(-lo,hi)
        if strength<.885:continue
        ix,iy=xy1 if -lo>hi else xy2
        x,y=26+ix,27+iy
        left=edge(img,y,x-39)
        right=edge(img[:,::-1],y,15)
        bottom=edge(img[::-1].T,x,306-y-39)
        rows.append([i,x,306-y,round(float(strength),3),left,right,bottom])
    src.release()
    return rows

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder',type=Path)
    ap.add_argument('cache',type=Path)
    ap.add_argument('--step',type=int,default=1)
    ap.add_argument('--only',nargs='*')
    args=ap.parse_args()
    root=args.folder/'iOS'
    args.cache.mkdir(parents=True,exist_ok=True)
    needle=lookup(root)
    for p in sorted(root.glob('*.mp4')):
        if args.only and p.stem not in args.only:continue
        sha=hashlib.sha256(p.read_bytes()).hexdigest()
        store=args.cache/(str(args.step)+'-3-'+sha+'.json')
        if not store.is_file():
            rows=inspect(p,needle,args.step)
            store.write_text(json.dumps(dict(name=p.stem,sha256=sha,columns=['frame','x','bottomY','confidence','left','right','bottom'],rows=rows),separators=(',',':')))
        else:rows=json.loads(store.read_text())['rows']
        if not rows:continue
        centers=Counter((x,y) for _,x,y,*_ in rows)
        main,total=centers.most_common(1)[0]
        stable=[r for r in rows if tuple(r[1:3])==main]
        margins=[int(np.median([r[k] for r in stable if r[k]!=None])) if any(r[k] is not None for r in stable) else None for k in (4,5,6)]
        print(p.stem,len(rows),'center',main,total,'edges',margins,'other',centers.most_common(3)[1:],flush=True)
if __name__=='__main__':main()
