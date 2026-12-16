"""Check the native AI style row at rest and through sheet transitions."""
from pathlib import Path
import re

import cv2 as cv
import numpy as np

from stage import LANGS,WORK,read,save

ROW=re.compile(r'tone row cells=(\d+) width=(\d+) room=(\d+) textPx=([\d.]+) gap=([-\d.]+)')

def witness(folder):
    log=folder/'out/ai_compose.android.en.log'
    if not log.exists():return None
    values=ROW.findall(log.read_text(errors='replace'))
    if not values:return None
    n,width,room,size,gap=values[-1]
    return dict(cells=int(n),width=int(width),room=int(room),textPx=float(size),gap=round(float(gap),2))

def valid(row):
    # Real 1206 px-wide Pixel, 12dp sheet margin and 8dp row inset.
    return (row and row['cells']==6 and row['width']==1134 and row['room']==181
            and 29.9<=row['textPx']<=36.1 and row['gap']>=14.)

def geometry(bgr):
    # At 780 px the native 402 dp screen has a 12 dp card margin and 8 dp
    # inner padding. The approved English row divides its 362 dp in sixths.
    centers=780/402*(20.+(np.arange(6)+.5)*362./6.)
    labels=bgr[686:717,:,1]<188
    result=[]
    for center in centers:
        x0,x1=round(center-58),round(center+58)
        x=np.flatnonzero(labels[:,x0:x1].sum(0)>=2)+x0
        if not len(x):return []
        result.append([int(x[0]),int(x[-1]),round(float((x[-1]+x[0])*.5-center),2)])
    return result

def check(path):
    source=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    if not source.isOpened():raise RuntimeError(path)
    try:
        source.set(cv.CAP_PROP_POS_FRAMES,170)
        bars=[]
        for i in range(170,411):
            ok,frame=source.read()
            if not ok:raise ValueError(('AI frame',i))
            if i==265:labels=geometry(frame)
            # A scrollbar darkens the interior of the sheet across nearly
            # its entire width for several rows, unlike the 1px divider.
            band=frame[621:1101,88:692:3,1].astype('i2')
            contrast=np.minimum(band[:-14],band[14:])-band[7:-7]
            rows=(contrast>23).mean(axis=1)>.75
            if np.count_nonzero(rows)>=4:bars.append(i)
        return dict(labels=labels,bars=bars,status='ok' if not bars and len(labels)==6 and
                    all(abs(x[2])<4.0 for x in labels) else 'inspect')
    finally:
        source.release()

def main():
    import argparse, hashlib
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('langs',nargs='*')
    parser.add_argument('--graded',action='store_true')
    parser.add_argument('--unified',action='store_true',help='Check staged English and the graded translations')
    args=parser.parse_args()
    cv.setNumThreads(1)
    published=args.graded or args.unified
    report=WORK/('tonecheck-graded.json' if published else 'tonecheck.json')
    result=read(report)if report.exists()else {}
    for code in args.langs or ['en',*LANGS]:
        master=WORK/'masters'/code/'ai_compose.mp4'
        path=master
        if published:
            top=WORK.parent/'unified' if args.unified else WORK.parent
            path=(top/'english/Android' if code=='en' else WORK.parent/'graded/android'/code)/master.name
        if not path.exists() or not master.exists():
            result.pop(code,None)
            continue
        folder=WORK/'takes'/code/'ai_compose'
        digest=hashlib.sha256(path.read_bytes()).hexdigest()
        if published:
            stamp=read(path.with_suffix('.json'))
            if stamp['source']!=hashlib.sha256(master.read_bytes()).hexdigest() or stamp['output']!=digest:
                result.pop(code,None)
                continue
        if result.get(code,{}).get('sha256')==digest:continue
        info=check(path)
        info.update(sha256=digest,layout=witness(folder))
        print(code,info['status'],info['layout'],[x[-1]for x in info['labels']],len(info['bars']),flush=True)
        result[code]=info
        save(report,result)
    save(report,result)
    print('Verified',sum(v['status']=='ok' and bool(valid(v['layout'])) for v in result.values()),'of',len(result))
if __name__=='__main__':main()
