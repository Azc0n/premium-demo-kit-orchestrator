from stage import *
import cv2 as cv
import numpy as np
cv.setNumThreads(1)
def probe(path,slots):
    cap=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    out=[]
    for i in slots:
        cap.set(cv.CAP_PROP_POS_FRAMES,i)
        ok,f=cap.read()
        if not ok:raise RuntimeError((path,i))
        out.append(f)
    cap.release()
    return out

def verify_badge(folder):
    file=next(folder.glob('*.cut.mov'))
    start,middle,end=probe(file,[4,154,291])
    whiteness=[round(float((f.min(2)>235).mean()),3) for f in (start,middle,end)]
    print('badge white ratios',whiteness,flush=True)
    if whiteness[1]<.65 or whiteness[1]-max(whiteness[0],whiteness[2])<.15:
        raise RuntimeError('Chat list not settled at f154: '+str(whiteness))
if __name__=='__main__':
    for code in LANGS:
        path=WORK/'takes'/code/'profile_badge/out'
        if not list(path.glob('*.cut.mov')):continue
        print(code)
        try:verify_badge(path)
        except Exception as exc:print(exc)
