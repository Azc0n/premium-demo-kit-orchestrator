"""Keep a native sticker phase from a second take only across exact RGB joins."""
import argparse
import hashlib

import cv2 as cv
import numpy as np
from stage import WORK,read,save

def restore(code,earlier,start,end,top,bottom):
    name='infinite_reactions'
    current=WORK/'takes'/code/name/'out'
    archived=earlier.resolve()
    if not archived.is_relative_to((WORK/'rejected').resolve()) or code not in archived.parts:
        raise ValueError('expected an archived AVD take in the same language')
    def coverage(folder):
        src=folder/(name+'.android.en.cut.mov')
        stream=cv.VideoCapture(str(src),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
        try:
            stream.set(1,start)
            frames=[]
            for i in range(start,end+1):
                ok,frame=stream.read()
                if not ok:raise ValueError((src,i))
                frames.append(frame[top:bottom,106:562,::-1].copy())
            return np.stack(frames)
        finally:
            stream.release()
    original=coverage(current)
    replacement=coverage(archived)
    if not np.array_equal(original[[0,-1]],replacement[[0,-1]]):
        raise ValueError('native sticker poses do not join at both ends')
    def motion(frames):
        return min(float(cv.absdiff(a,b).mean())for a,b in zip(frames,frames[1:]))
    if not motion(original)<.5<motion(replacement):
        raise ValueError('no material continuity gain')
    path=current/'poses.json'
    data=read(path) if path.exists() else {}
    data[str(start)]={'source':str(archived),'top':top,'bottom':bottom,'end':end,
                      'original':hashlib.sha256(original).hexdigest(),'selected':hashlib.sha256(replacement).hexdigest()}
    np.savez_compressed(current/f'poses-{start}.npz',top=top,frames=replacement)
    save(path,data)
    return data[str(start)]

if __name__=='__main__':
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('lang')
    p.add_argument('previous_out',type=Path)
    p.add_argument('interval',type=int,nargs=4,metavar=('start','end','top','bottom'))
    args=p.parse_args()
    print(restore(args.lang,args.previous_out,*args.interval))
