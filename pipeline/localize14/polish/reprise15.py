"""Choose a matching native exposure when the scrolling layer missed a tick.

All candidates are other live captures of this same scene and language.
The stationary chat (including the selected effect playing in front of it)
must agree, as must the velocity on both sides of the candidate. Never
rescale a capture, invent a pose or re-time the preview's particles.
"""
import json
from pathlib import Path
import av
import cv2 as cv
import numpy as np
from track14 import displacement,PickerMotion

def panel(f):
    return cv.cvtColor(f[175:705,55:737],cv.COLOR_RGB2GRAY)

def candidates(file,indices):
    with av.open(str(file)) as c:
        v=c.streams.video[0]
        v.thread_count=1
        if (v.width,v.height,v.average_rate)!=(780,1170,60):return
        c.seek(int((min(indices)-.5)/(60*v.time_base)),stream=v,backward=True)
        for frame in c.decode(v):
            i=round(frame.pts*v.time_base*60)
            if i>max(indices):break
            if i in indices:
                yield i,frame.reformat(format='rgb24',src_colorspace='ITU709',dst_colorspace='ITU709').to_ndarray()

def quality(before,actual,next_,source,bounds):
    top,bottom=bounds
    # The bottom strip contains both the active particles and the text.
    diff=cv.absdiff(actual[bottom+5:],source[bottom+5:])
    if diff.mean()>1.9 or np.percentile(diff,99.9)>28:return
    if cv.absdiff(actual[:top-3],source[:top-3]).mean()>1.2:return
    # Reject a wrong page, different corner position or spurious LK track.
    middle=panel(source)
    left,l=displacement(panel(before),middle,1)
    right,r=displacement(middle,panel(next_),1)
    if min(l,r)<.36 or max(left,right)>-3.5:return
    if abs(left-right)>max(2.6,.11*abs(left+right)):return
    return float(diff.mean()+.2*abs(left-right)+.4*(2.-l-r))

class Reprise:
    def __init__(self,take,offset):
        self.selected={}
        self.notes=''
        self.top,self.bottom=179+round(offset),761+round(offset)
        cache=take.base/'polish/checks/ios'/take.code/'effects.json'
        self.advance={}
        info=cache.with_name('reprise.json')
        versions=take.base/'ios/rejected'/take.code/'effects'
        from plate15 import positions
        if not positions(take) and not versions.exists():return
        motion=PickerMotion(take)
        for i,f in candidates(take.input,range(378,431)):
            motion.add(i,f)
        ids,jumps,moving=motion.faults()
        if len(jumps)>1 or moving<19:return
        if jumps:
            # When an upstream selector discarded a whole repeated pose,
            # reclaim an actual still tick before the drag. Only do this if
            # the whole panel and preview are stationary at the cut.
            jump=jumps[0]
            lead=dict(candidates(take.input,range(363,383)))
            cost,start=min((float(cv.absdiff(lead[j],lead[j-1]).mean()),j) for j in range(364,383))
            if cost>1.35:return
            self.advance.update({j-1:x for j,x in candidates(take.input,range(start,jump))})
            ids=[q-1 if q<jump else q for q in ids]+[jump-1]
            self.advance[jump-1]=self.advance[jump-2].copy()
        if not ids or len(ids)>14 or min(ids)<380 or max(ids)>426:return
        if any(x+1 in ids for x in ids):return
        current=dict(candidates(take.input,{i+j for i in ids for j in (-1,0,1)}))
        current.update(self.advance)
        if not all(i+j in current for i in ids for j in (-1,0,1)):return
        ranked={}
        for p in sorted(versions.glob('*/masters.mp4'),reverse=True):
            try:
                for i,f in candidates(p,ids):
                    score=quality(current[i-1],current[i],current[i+1],f,(self.top,self.bottom))
                    if score is None or (i in ranked and score>=ranked[i][0]):continue
                    ranked[i]=(score,p.parent.name)
                    self.selected[i]=f[self.top:self.bottom,57:747].copy()
            except (OSError,ValueError):
                continue
        if missing:=[j for j in ids if j not in self.selected]:
            from plate15 import select
            for i,(f,source) in select(take,missing,current,self.top,self.bottom).items():
                self.selected[i]=f
                ranked[i]=source
        if len(self.selected)!=len(ids):
            self.selected.clear()
            return
        self.notes=' Matching live picker exposures '+str(sorted(self.selected))+' from same-language takes.'
        info.parent.mkdir(parents=True,exist_ok=True)
        info.write_text(json.dumps({'hash':take.ref,'indices':ranked},indent=2)+'\n')
    def apply(self,i,f):
        if i in self.advance and self.selected:f=self.advance[i]
        if i in self.selected:
            f[self.top:self.bottom,57:747]=self.selected[i]
        return f

class AndroidReprise:
    """Choose a native AVD exposure at a regular scroll position.

    Never borrow text or motion from another language or another effect
    phase. Header and chat pixels stay attached to the current capture.
    """
    def __init__(self,take):
        self.notes=''
        self.patches={}
        archived=take.base/'android/rejected'
        variants=list(archived.glob('*/'+take.code+'/effects-*/master.mp4'))
        if not variants:return
        seq=range(391,406)
        frames=dict(candidates(take.input,seq))
        def step(a,b):
            band=cv.matchTemplate(b[157:628,165:725:5],a[293:609,165:725:5],cv.TM_CCOEFF_NORMED)
            return 136-int(band.argmax()),float(band.max())
        def sudden(i):
            left,l=step(frames[i-1],frames[i]);right,r=step(frames[i],frames[i+1])
            if min(l,r)<.56 or max(left,right)<43 or max(left,right)<2.7*min(left,right):return False
            return 40<left+right<158
        faults=[i for i in seq[1:-1] if sudden(i)]
        if not faults:return
        ranked={}
        for donor in sorted(variants,key=lambda p:p.stat().st_mtime,reverse=True)[:4]:
            try:
                for i,f in candidates(donor,faults):
                    original=frames[i]
                    if cv.absdiff(f[:155],original[:155]).mean()>.7:continue
                    if cv.absdiff(f[654:],original[654:]).mean()>.7:continue
                    x,l=step(frames[i-1],f);y,r=step(f,frames[i+1])
                    if min(l,r)<.58 or min(x,y)<13 or max(x,y)>83:continue
                    if abs(x-y)>max(11,.18*(x+y)):continue
                    score=abs(x-y-4)
                    if i in ranked and ranked[i][0]<=score:continue
                    ranked[i]=(score,donor.parent.name)
                    self.patches[i]=f[157:649,163:725].copy()
            except (OSError,ValueError):
                continue
        if self.patches:
            self.notes=' Additional native AVD scroll positions '+str(sorted(self.patches))+'.'
            dest=take.base/'polish/checks/android'/take.code
            dest.mkdir(parents=True,exist_ok=True)
            (dest/'reprise.json').write_text(json.dumps({'hash':take.ref,'indices':ranked},indent=2)+'\n')
    def apply(self,i,f):
        if i in self.patches:f[157:649,163:725]=self.patches[i]
        return f
