"""Check both decoded movies and the moving numeral zones on the final export."""
from pathlib import Path
import sys
import cv2 as cv
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools'))
from check_current import read_clip
FINAL=ROOT/'.local/create12/final'
# Quiet sections of the live cells with no camera motion or tap coverage.
WINDOWS={
    'iOS':[(59,116,158,304,215,346),(140,250,137,308,195,343),
           (183,237,234,987,318,1027),(325,463,126,753,194,790)],
    'Android':[(60,115,155,288,229,329),(132,235,146,288,211,332),
               (181,232,225,1017,300,1061),(325,464,106,752,171,790)]
}

def check(platform):
    path=FINAL/platform/'faster_download.mp4'
    info=read_clip(path)
    assert info['frames']==540 and info['rgbLoopIdentical']
    assert not info['possibleHolds'],info
    sections=WINDOWS[platform]
    parts=[[] for _ in sections]
    v=cv.VideoCapture(str(path))
    for i in range(info['frames']):
        ok,frame=v.read()
        assert ok
        for j,(a,b,x,y,r,t) in enumerate(sections):
            if a<=i<=b:
                parts[j].append(frame[y:t,x:r,1].astype('f'))
    v.release()
    for region,s in zip(parts,sections):
        delta=np.abs(np.diff(np.stack(region),axis=0)).mean(axis=(1,2))
        moving=np.flatnonzero(delta>.95)
        repeated=max(np.diff(np.r_[-1,moving,len(delta)]))-1
        print(platform,s[0],s[1],f'{len(moving)} of {len(delta)} steps moving, longest rest {repeated}')
        assert repeated<=2 and len(moving)>.8*len(delta)
    print(info['frames'],platform,info['sha256'])

if __name__=='__main__':
    for platform in WINDOWS:
        check(platform)
