"""Check real Android gift sheet geometry and the order of the native reel."""
import argparse
import hashlib
import re

import cv2 as cv
import numpy as np
from stage import LANGS, WORK, read, save

OPEN=re.compile(r'gift premiere=(.+?) backdrop=(.+?) rowDp=(\d+)')
ROW=re.compile(r'gift row=(\d+) lines=(\d+) title=(\d+) textPx=([.\d]+)')

def witness(folder):
    log=folder/'out/gifts.android.en.log'
    if not log.exists():return None
    txt=log.read_text(errors='replace')
    values=OPEN.findall(txt)
    if not values:return None
    model,backdrop,dp=values[-1]
    rows=ROW.findall(txt)
    return dict(model=model,backdrop=backdrop,height=int(dp),rows=[
        dict(height=int(h),lines=int(n),title=int(t),size=float(s)) for h,n,t,s in rows[-3:]])

def valid(data):
    return bool(data and data['model']=='Midnight' and data['backdrop']=='Scarlet'
                and data['height']==67 and len(data['rows'])==3 and
                all(v['height']==201 and 1<=v['lines']<=2 and v['title']==1
                    and v['size']>=36. for v in data['rows']))

def crown(frame):
    image=cv.resize(frame[90:454,210:572],(181,182),interpolation=cv.INTER_AREA)
    return cv.GaussianBlur(image,(0,0),3)


def shots(path):
    cap=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    seen={'turn':{}}
    try:
        cap.set(cv.CAP_PROP_POS_FRAMES,190)
        for frame in range(190,454):
            ok,im=cap.read()
            if not ok:raise ValueError((frame,path))
            if frame>=380 and frame%3==0:
                seen['turn'][frame]=crown(im)
            if frame in (190,208,228,235,237,396,415):
                seen[frame]=im
            elif 390<=frame<=402:
                seen[frame]=im[:555].copy()
            # Fractional vsync at the tap can shift a live frame by a tick.
            # Compare the actual model strip, excluding the language-specific
            # title and the rotating labels, at five phases of the reel.
            if 250<=frame<=361 and any(abs(frame-i)<=4 for i in REEL):
                seen[frame]=cv.resize(im[135:339,84:696],(204,68),interpolation=cv.INTER_AREA)
    finally:
        cap.release()
    return seen

REEL=(255,268,287,311,356)

def sheet_edge(frame):
    # Outside the title and status glyphs, read the actual horizontal
    # divider between the dimmed profile and the sampled native sheet.
    band=np.median(frame[:218,140:218],axis=1)
    dy=np.abs(np.diff(band,axis=0)).mean(axis=1)
    return int(np.argmax(dy[24:214])+25)


def model_geometry(target,anchor):
    # Sparkles and the moving crown are independent TGS poses. Measure
    # the complete silhouette, then separately require the real gold crown
    # and white fur in the landing and settled views. No pixels in the
    # final recording are modified by this detector.
    poses={}
    for i in (235,396,415):
        panels=[v[i][90:453,210:571] for v in (anchor,target)]
        before,after=[cv.GaussianBlur(im,(0,0),12) for im in panels]
        _,score,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(
            after,before[35:-35,30:-30],cv.TM_CCOEFF_NORMED))
        pose=dict(score=round(score,4),dx=x-30,dy=y-35)
        if i!=235:
            # The native TGS may turn in the other direction at this exact
            # tick. Verify it matches a real English pose of the awarded
            # model, never an earlier model from the spinning reel.
            actual=crown(target[i])
            def fit(n,reference):
                _,s,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(
                    actual,reference[15:-15,15:-15],cv.TM_CCOEFF_NORMED))
                return round(s,4),n,2*(x-15),2*(y-15)
            s,n,x,y=max(fit(n,r) for n,r in anchor['turn'].items())
            pose['turn']=dict(score=s,frame=n,dx=x,dy=y)
            b,g,r=panels[-1].astype('i2').transpose(2,0,1)
            gold=(r-g>18)&(g-b>23)&(r>145)
            pose.update(gold=int(gold.sum()),fur=int((panels[-1].min(2)>194).sum()),
                        center=round(float(np.nonzero(gold)[1].mean()),2) if gold.any() else -1.)
        poses[i]=pose
    return poses


def valid_geometry(poses):
    def centered(p):
        return abs(p['dx'])<=20 and abs(p['dy'])<=15
    def matches(p,minimum):
        return ((p['score']>=minimum and centered(p)) or
                (p['turn']['score']>=.94 and centered(p['turn'])))
    return (poses[235]['score']>=.90 and centered(poses[235]) and
            matches(poses[396],.78) and matches(poses[415],.92) and
            all(9500<=p['gold']<=20500 and 15000<=p['fur']<=32500 and
                abs(p['center']-180)<=23 for i,p in poses.items() if i!=235))


def inspect(target,anchor):
    # The reference is the newly captured native English run, without bezel.
    alignment={}
    for i in (190,235,396):
        tmpl=anchor[i][150:341,286:494]
        if i==190:tmpl=anchor[i][244:440,286:494]
        y0=244 if i==190 else 150
        q=cv.matchTemplate(target[i][:560,256:524],tmpl,cv.TM_CCOEFF_NORMED)
        _,score,_,(x,y)=cv.minMaxLoc(q)
        alignment[i]=dict(dx=x-30,dy=y-y0,score=round(score,4))
    # The first white row of the benefits list gives a stable independent
    # measure of the height of the colorful preview.
    start=[int(427+np.argmax(target[k][427:635,165:595].min(2).mean(1)>244))
           for k in (228,235,237)]
    reel={}
    for frame in REEL:
        # On the fastest part of the reel a fraction of a display tick
        # can move a sticker by over 40 output pixels. Register horizontally
        # before comparing the actual models, without changing any frames.
        strip=anchor[frame][:,28:-28]
        def distance(d):
            view=target[frame+d]
            score=cv.matchTemplate(view,strip,cv.TM_SQDIFF)
            left=int(np.argmin(score))
            error=np.abs(strip.astype('f')-view[:,left:left+strip.shape[1]]).mean()
            return float(error),d,3*(left-28)
        best=min(distance(i) for i in range(-4,5))
        reel[frame]=dict(delta=round(best[0],2),phase=best[1],horizontal=best[2])
    edges=[sheet_edge(target[frame]) for frame in (190,235,396)]
    # App vector reactions use independently ticking subframes. Compare
    # the physical card origins and the visible reel under partial motion.
    poses=model_geometry(target,anchor)
    # Compare the same animated pose within a six-tick tolerance. Keep
    # the screen edge and carousel tests at their original frame numbers.
    # This distinguishes the rotating crown from a wrong or missing model.
    def pose_phase(n):
        m=cv.matchTemplate(target[n][:555,256:524],anchor[396][150:341,286:494],cv.TM_CCOEFF_NORMED)
        _,score,_,(x,y)=cv.minMaxLoc(m)
        return (round(score,4),n-396,x-30,y-150)
    peak,lag,x,y=max(pose_phase(i) for i in range(390,403))
    phase=dict(score=peak,offset=lag,dx=x,dy=y)
    near=peak>=.85 and abs(x)<=15 and abs(y)<=15 and poses[396]['score']>=.82
    detail=alignment[235]['score']>=.80 and (alignment[396]['score']>=.77 or near)
    result='ok' if (all(abs(u-v)<=2 for u,v in zip(edges,(171,85,85))) and
                      min(start)>=600 and max(start)-min(start)<=3 and
                      abs(alignment[235]['dy'])<=15 and abs(alignment[396]['dy'])<=15 and
                      alignment[190]['score']>.65 and
                      (detail or valid_geometry(poses)) and
                      max(v['delta'] for v in reel.values())<35. and
                      np.mean([v['delta'] for v in reel.values()])<26.) else 'inspect'
    return dict(status=result,top=start,edges=edges,alignment=alignment,reel=reel,poses=poses,phase=phase)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--unified',action='store_true')
    parser.add_argument('--raw',action='store_true')
    args=parser.parse_args()
    cv.setNumThreads(1)
    report=WORK/('giftcheck-raw.json' if args.raw else 'giftcheck.json')
    result=read(report) if report.exists() else {}
    def path(code):
        if args.raw:return WORK/'masters'/code/'gifts.mp4'
        if code=='en':return (WORK.parent/'unified' if args.unified else WORK.parent)/'english/Android/gifts.mp4'
        return WORK.parent/'graded/android'/code/'gifts.mp4'
    def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
    if not path('en').exists():raise SystemExit('Waiting for native English take')
    en=sha(path('en'))
    anchor=None
    for code in ['en',*LANGS]:
        src=path(code)
        proof=witness(WORK/'takes'/code/'gifts')
        if not src.exists() or not proof:
            result.pop(code,None)
            continue
        digest=sha(src)
        if not args.raw:
            receipt=read(src.with_suffix('.json'))
            master=WORK/'masters'/code/'gifts.mp4'
            if not master.exists() or sha(master)!=receipt['source'] or receipt['output']!=digest:
                result.pop(code,None)
                continue
        if result.get(code,{}).get('sha256')==digest and 'turn' in result[code].get('poses',{}).get('396',{}) and result[code]['reference']==en and 'horizontal' in result[code]['reel'][str(REEL[0])]:continue
        if anchor is None:anchor=shots(path('en'))
        q=inspect(shots(src) if code!='en' else anchor,anchor)
        q.update(sha256=digest,reference=en,layout=proof)
        if not valid(proof):q['status']='inspect'
        result[code]=q
        print(code,q['status'],q['edges'],[v['dy']for v in q['alignment'].values()],
              [v['delta']for v in q['reel'].values()],flush=True)
        save(report,result)
    save(report,result)
    print('Gifts passed',sum(q['status']=='ok' for q in result.values()),'of',len(result))
if __name__=='__main__':main()
