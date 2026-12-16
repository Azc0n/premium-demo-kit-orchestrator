"""Review contrast of iOS Wi-Fi, cellular and battery glyphs per frame."""
from pathlib import Path
import hashlib,sys,argparse,json
import cv2 as cv
import numpy as np
cv.setNumThreads(1)

def video(file):
    return cv.VideoCapture(str(file),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])

def reference(path):
    mov=video(path)
    f=mov.read()[1]
    mov.release()
    assert f.shape==(1170,780,3)
    sections=((115,198),(530,585),(586,640),(641,705))
    dark=[]
    for a,b in sections:
        im=cv.cvtColor(f[44:82,a:b],cv.COLOR_BGR2GRAY)
        mask=im<33
        assert mask.sum()>20
        dark.append((a,b,mask))
    return dark

def scan(path,parts):
    mov=video(path)
    rows=[]
    for i in range(int(mov.get(7))):
        ok,f=mov.read()
        if not ok:raise RuntimeError((path,i))
        image=cv.cvtColor(f[44:82,:],cv.COLOR_BGR2GRAY)
        vals=[]
        for a,b,mask in parts:
            p=image[:,a:b]
            val=float(np.median(p[mask]))
            contrast=val-float(np.median(p[~mask]))
            vals.extend((round(val),round(contrast)))
        rows.append(vals)
    mov.release()
    return rows

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('source',type=Path)
    parser.add_argument('cache',type=Path)
    parser.add_argument('--only',nargs='*')
    parser.add_argument('--reference',type=Path,default=Path('final/iOS/ai_compose.mp4'))
    args=parser.parse_args()
    parts=reference(args.reference)
    args.cache.mkdir(exist_ok=True,parents=True)
    for p in sorted((args.source/'iOS').glob('*.mp4')):
        if args.only and p.stem not in args.only:continue
        digest=hashlib.sha256(p.read_bytes()).hexdigest()
        store=args.cache/(digest+'.json')
        if store.exists():rows=json.loads(store.read_text())['luma']
        else:
            rows=scan(p,parts)
            store.write_text(json.dumps(dict(source=p.stem,luma=rows),separators=(',',':')))
        a=np.array(rows)
        # Require high contrast for at least one black and one white glyph.
        bright=(a[:,2::2]>201)&(a[:,3::2]>26)
        dark=(a[:,2::2]<55)&(a[:,3::2]<-33)
        mixed=bright.any(1)&dark.any(1)
        potential=(np.ptp(a[:,2::2],axis=1)>123)&(bright.any(1)|dark.any(1))
        def spans(z):
            pairs=np.flatnonzero(np.diff(np.r_[0,z,0])).reshape(-1,2)
            return ' '.join(str(i)+(('-'+str(j-1))if j-i>1 else '') for i,j in pairs[:14])
        print(p.stem,'known',sum(dark.all(1)|bright.all(1)),'mixed',int(mixed.sum()),spans(mixed),'possible',spans(potential),flush=True)
if __name__=='__main__':main()
