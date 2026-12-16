"""Track the native UI, even while unrelated stickers continue to animate."""
import json
from pathlib import Path
import cv2 as cv
import numpy as np

def displacement(before,after,axis):
    points=cv.goodFeaturesToTrack(before,260,.006,12,blockSize=5)
    if points is None or len(points)<8:return 0.,0.
    new,ok,error=cv.calcOpticalFlowPyrLK(before,after,points,None,winSize=(21,21),maxLevel=4,
        criteria=(cv.TERM_CRITERIA_EPS|cv.TERM_CRITERIA_COUNT,15,.035))
    shift=new[:,0,:]-points[:,0,:]
    keep=ok[:,0].astype(bool)&(error[:,0]<21.)&(abs(shift[:,1-axis])<3.5)
    values=shift[keep,axis]
    if not len(values):return 0.,0.
    # Independent effects have different velocity. Retain the largest group
    # of on-axis corners translating together to subpixel precision.
    counts=np.bincount((np.rint(values).astype('i4')+200).clip(0,400),minlength=401)
    center=np.convolve(counts,[1.,4.,1.],mode='same').argmax()-200
    same=abs(values-center)<1.4
    if not same.any():return 0.,0.
    return float(np.median(values[same])),float(same.sum()/len(points))

class NeedsPlate(ValueError):
    """The iOS picker has missing scroll positions and no auxiliary take yet."""

def collect(take,trace,reason):
    summary={'hash':take.ref,'lang':take.code,'scene':take.name,
             'platform':take.platform,'reason':reason,'trace':trace}
    folder=take.base/'polish'/'checks'/take.platform/take.code
    if getattr(take,'test',False):folder=folder/'previews'
    folder.mkdir(parents=True,exist_ok=True)
    file=folder/(take.name+'.json')
    tmp=file.with_suffix('.writing')
    tmp.write_text(json.dumps(summary,indent=1)+'\n')
    tmp.replace(file)
    if not reason:return
    aux=(take.ios and take.name=='effects' and reason.startswith('picker ')
         and not (take.raw.parent/'plate/effects/ok.json').is_file())
    if aux and getattr(take,'plate_device',None):raise NeedsPlate(reason)
    marker=folder/(take.name+('.plate' if aux else '.retake'))
    if getattr(take,'can_feedback',False) and not marker.exists():
        from approved import master,sha
        source=master(take.code,take.platform,take.name)
        if not source.exists() or sha(source)!=take.ref:
            raise ValueError(('master changed during motion check',take.platform,take.code,take.name))
        queue=take.base/take.platform/('feedback' if take.ios else 'requests')
        queue.mkdir(exist_ok=True)
        scene='plate/effects' if aux else take.name
        request=queue/(take.code+'-'+scene.replace('/','-')+'.json')
        tmp=request.with_suffix('.working')
        data=[take.code,scene,reason] if take.ios else {'sha256':take.ref,'reason':reason}
        tmp.write_text(json.dumps(data)+'\n')
        tmp.replace(request)
        marker.write_text(take.ref+'\n')
    raise ValueError((take.platform,take.code,take.name,reason))

class PickerMotion:
    def __init__(self,take):
        self.take=take
        self.prev=None
        self.rows=[]

    def add(self,i,f):
        if not 378<=i<=430:return
        gray=cv.cvtColor(f[175:705,55:737],cv.COLOR_RGB2GRAY)
        if self.prev is not None:
            v,s=displacement(self.prev,gray,1)
            if s<.32 or abs(v)<2.:
                # Optical-flow search can lose every feature when the
                # capture jumps two cells. The opaque, text-free top rows
                # are also suitable for wide-range block registration.
                match=cv.matchTemplate(gray[:344,26:634:3],self.prev[101:330,26:634:3],cv.TM_CCOEFF_NORMED)
                if match.max()>.72:
                    v,s=float(match.argmax()-101),float(match.max())
            self.rows.append([i,round(v,2),round(s,3)])
        self.prev=gray

    def faults(self):
        d=np.asarray(self.rows)
        i,v,s=d.T
        moving=(v < -5.) & (s>.14)
        faults=[]
        for j in np.flatnonzero((abs(v)<1.)&(s>.13)):
            if moving[max(0,j-4):j].any() and moving[j+1:j+5].any():
                faults.append(int(i[j]))
        # Time-map optimizers can have dropped the whole held exposure
        # while also losing a valid intermediate phase of the panel itself.
        jumps=[int(i[j]) for j in np.flatnonzero(v < -40.) if int(i[j])-1 not in faults]
        return faults,jumps,int(moving.sum())

    def check(self):
        faults,jumps,moving=self.faults()
        reason=('picker holds: '+','.join(map(str,faults))) if faults else None
        if jumps:reason=(reason+' / ' if reason else '')+'picker jumps: '+','.join(map(str,jumps))
        if moving<19:reason='picker drag too short: '+str(moving)
        collect(self.take,self.rows,reason)

class GridMotion:
    """Measure Android palette translation behind the animated bottle.

    Vertical displacement can exceed a whole row in one native exposure.
    Search all eight columns independently. Votes only count where the two
    recordings have a well-correlated strip, ignoring glass, heading or tap.
    """
    def __init__(self,take):
        self.take=take
        self.prev=None
        self.rows=[]

    def add(self,i,f):
        if not 384<=i<=416:return
        current=cv.cvtColor(f[157:631,165:725],cv.COLOR_RGB2GRAY)
        if self.prev is not None:
            shifts=[]
            for x in range(5,560,70):
                stripe=self.prev[130:,x:x+60]
                if np.count_nonzero(stripe<208)<stripe.size*.01:continue
                corr=cv.matchTemplate(current[:,x:x+60],stripe,cv.TM_CCOEFF_NORMED)
                if corr.max()>.52:shifts.append(130-int(corr.argmax()))
            shift=votes=0
            if shifts:
                shift=int(np.bincount(shifts).argmax())
                votes=int(np.count_nonzero(np.abs(np.array(shifts)-shift)<=2))
            self.rows.append([i,-shift,votes/8.])
        self.prev=current

    def check(self):
        moving=[i for i,v,s in self.rows if v < -5 and s>=.375]
        holds=[i for i,v,s in self.rows if v==0 and s>=.625 and moving and moving[0]<i<moving[-1]]
        reason=('Android picker holds: '+','.join(map(str,holds))) if holds else None
        # With the AVD under load consecutive distinct exposures can
        # still jump forward by two ticks and stall on the following one.
        samples=[(i,-v) for i,v,s in self.rows if v<-5 and s>=.375]
        abrupt=[b for (a,x),(b,y) in zip(samples,samples[1:])
                if b==a+1 and max(x,y)>44 and max(x,y)>3.*min(x,y)]
        if abrupt or any(y>96 for _,y in samples):
            reason='Android picker uneven steps: '+str(samples)
        collect(self.take,self.rows,reason)

class ListMotion:
    """Track the two fast-download scrolls independently of the counters."""
    def __init__(self,take):
        self.take=take
        self.prev=None
        self.rows=[]

    def add(self,i,f):
        if not (253<=i<=307 or 495<=i<=538):
            self.prev=None
            return
        gray=cv.cvtColor(f[349:1140,18:736],cv.COLOR_RGB2GRAY)
        if self.prev is not None:
            v,s=displacement(self.prev,gray,1)
            if s<.33 or v<-90:
                match=cv.matchTemplate(gray[:,::4],self.prev[260:735,::4],cv.TM_CCOEFF_NORMED)
                if match.max()>.75:
                    v,s=float(match.argmax()-260),float(match.max())
            self.rows.append([i,round(v,2),round(s,3)])
        self.prev=gray

    def check(self):
        issues=[]
        if self.take.ios:
            timing=self.take.raw/'slots.json'
            if timing.exists():
                # A still foreground may hide the entire collapse of the
                # video badge. Guard its native exposures separately.
                slots=json.loads(timing.read_text())['mapping'][481:498]
                if len(set(slots))<14:issues.append('badge collapse missing native frames')
        for start,end in ((253,307),(495,538)):
            motion=[(i,v,s) for i,v,s in self.rows if start<=i<=end]
            active=[i for i,v,s in motion if v < -3. and s>.35]
            if len(active)<10:
                issues.append('missing scroll near %d'%start)
                continue
            holds=[i for i,v,s in motion if abs(v)<.2 and s>.66 and active[0]<i<active[-1]]
            if holds:issues.append('list holds: '+','.join(map(str,holds)))
            samples=[(i,-v) for i,v,s in motion if v<-4 and s>.35]
            limit=(55 if start<400 else 130) if self.take.ios else (41 if start<400 else 94)
            jumps=[i for i,v in samples if v>limit]
            if not self.take.ios:
                jumps.extend(b for (a,x),(b,y) in zip(samples[1:],samples[2:])
                             if b==a+1 and max(x,y)>46 and max(x,y)>3.5*min(x,y))
            if jumps:issues.append('uneven list steps: '+str(sorted(set(jumps))))
        collect(self.take,self.rows,'; '.join(issues) or None)
