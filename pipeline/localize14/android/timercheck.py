"""Inspect the native timer surface at opening, tap and dismissal in every language."""
from pathlib import Path
import argparse

import cv2 as cv
import numpy as np
from stage import LANGS, WORK, read, save
import grade14
import status14

cv.setNumThreads(1)

def inspect(path):
    src=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    src.set(cv.CAP_PROP_POS_FRAMES,441)
    cuts={}
    try:
        for frame in range(441,525):
            ok,im=src.read()
            if not ok:raise ValueError(('missing frame',frame))
            cuts[frame]=im
    finally:
        src.release()
    left,right,*_=status14.duration_surface(cuts[479])
    # The first tap and the emoji are above this field during the reveal.
    # Exclude the tracking glow on its right edge and the second tap below.
    strength={}
    for frame in range(453,516):
        roi=cuts[frame][604:644,left+70:right-76]
        strength[frame]=round(float(np.ptp(roi.mean(axis=(1,2)))),3)
    ghost={}
    for frame in range(458,514):
        roi=cuts[frame][603:647,left+5:left+29]
        ghost[frame]=round(float(np.ptp(roi.mean(axis=(1,2)))),3)
    worst=max(strength,key=strength.get)
    icon=max(ghost,key=ghost.get)
    # Validate that actual app text survives the entrance, press and exit.
    label={}
    for frame in (454,461,479,500,512,513,514,516):
        box=cuts[frame][554:605,left+14:right-14]
        label[frame]=int((box.mean(2)<136.).sum())
    return dict(status='ok' if strength[worst]<4 and ghost[icon]<4 and min(label.values())>95 else 'inspect',
                left=left,right=right,band=[worst,strength[worst]],icon=[icon,ghost[icon]],text=label)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--unified',action='store_true',help='Inspect the staged English publication')
    args=parser.parse_args()
    output=WORK/'timercheck.json'
    audit=read(output) if output.exists() else {}
    for code in ['en',*LANGS]:
        if code=='en':
            base=(WORK.parent/'unified' if args.unified else WORK.parent)/'english/Android'
        else:
            base=WORK.parent/'graded/android'/code
        src=base/'emoji_status.mp4'
        receipt=src.with_suffix('.json')
        if not (src.exists() and receipt.exists()):
            audit.pop(code,None);continue
        witness=read(receipt)
        if audit.get(code,{}).get('sha256')==witness['output']:continue
        fields=inspect(src)
        if grade14.sha(src)!=witness['output']:raise RuntimeError('File changed during audit')
        fields['sha256']=witness['output']
        audit[code]=fields
        print(code,fields['status'],fields['left'],fields['band'],fields['icon'],flush=True)
        save(output,audit)
    save(output,audit)
    print('Timer surfaces passed',sum(v['status']=='ok' for v in audit.values()),'of',len(audit))

if __name__=='__main__':main()
