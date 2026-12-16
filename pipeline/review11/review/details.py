"""Regression checks for the two badge landings, profile palette and ad gap."""
from pathlib import Path
import cv2 as cv
import numpy as np
import sys

folder=Path(sys.argv[1])
def frames(name,start,count):
    reader=cv.VideoCapture(str(folder/(name+'.mp4')),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
    reader.set(1,start)
    for _ in range(count):
        ok,frame=reader.read()
        assert ok
        yield frame
    reader.release()

for pl,x,y,i in [('iOS',402,643,85),('iOS',502,153,200),
                 ('Android',367,707,144),('Android',452,137,237)]:
    crops=[f[y-24:y+24,x-24:x+24].copy() for f in frames(pl+'/profile_badge',i-4,8)]
    steps=[cv.absdiff(a,b).mean() for a,b in zip(crops,crops[1:])]
    print(pl,'badge',i,round(max(steps),2))
    assert max(steps)<1.75

def regions(f):
    return [a.mean((0,1)) for a in (f[10:42,34:90],f[90:116,694:739],f[692:712,440:486],
                                   f[741:775,6:27],f[761:799,759:775])]
profiles=np.array([regions(f) for f in frames('iOS/peer_colors',242,131)])
for k in [244,298,353]:
    a=profiles[k-243:k-242+16]
    d=a[-1]-a[0]
    p=((a-a[0])*d).sum(-1)/np.sum(d**2,axis=-1)
    spread=max(np.ptp(p,axis=1))
    print('profile',k,'largest phase spread',round(float(spread),4))
    assert spread<.035 and np.min(np.diff(p,axis=0))>-.007
# The poll must remain below the viewport until the next scroll.
for frame in frames('iOS/no_ads',127,9):
    assert frame[1011:1024,87:441].mean(1).min(1).max()<178
# No trace of the purple parcel in the middle tile after dismissal.
for frame in frames('iOS/gifts',485,11):
    b,g,r=frame[918:1027,328:453].astype('f').transpose(2,0,1)
    assert np.count_nonzero((b-g>95)&(r-g>64))<90
