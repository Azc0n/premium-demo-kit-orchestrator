"""Select a chronological path through the actual simulator animation samples.

A raw display frame can be skipped by nearest-time selection, or two different
timestamps can contain the same artwork. Compare image differences in the crop
and minimize cadence error within moving runs. The first and last samples are
fixed, and the timestamp cost is higher on intentional holds.
"""
from pathlib import Path
import os,subprocess
import cv2 as cv
import numpy as np

def previews(file,region):
    # Decode every presentation, including the high-rate samples omitted from
    # the 60 Hz cut. No synthetic picture is ever passed into the renderer.
    end=416
    h={'gift':416,'upload':318}.get(region,288)
    y=0 if region=='top' else end-h
    head=['ffmpeg','-nostdin','-v','error','-threads','1']
    body=['-i',str(file),'-an','-filter_threads','1','-vf']
    tail=['-enc_time_base','1:60','-fps_mode','passthrough','-pix_fmt','gray','-threads','1','-f','rawvideo','-']
    out=f'crop=192:{h}:0:{y},scale=40:60:flags=area,format=gray,settb=1/60,setpts=N'
    if os.getenv('IOS_SOFTWARE')!='1':
        args=['-hwaccel','videotoolbox','-hwaccel_output_format','videotoolbox_vld']
        args+=body+['scale_vt=w=192:h=416:color_matrix=bt709,hwdownload,format=nv12,'+out]
        p=subprocess.run(head+args+tail,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        if p.returncode==0 and p.stdout:
            return np.frombuffer(p.stdout,np.uint8).reshape((-1,60,40))
    raw=subprocess.check_output(head+body+['scale=192:416:flags=area,'+out]+tail)
    return np.frombuffer(raw,np.uint8).reshape((-1,60,40))

def delta(frames):
    return np.r_[0.,cv.absdiff(frames[1:],frames[:-1]).mean((1,2))]

def choose(frames,original,radius=6,continuous=None):
    f=np.asarray(frames)
    plan=np.array(original,dtype='i4')
    assert len(f)>plan[-1] and np.all(np.diff(plan)>=0)
    n=len(plan)
    if n<24:return list(original)
    left,right=plan[0],plan[-1]
    motion=delta(f[plan])
    # Look past a short freeze in both directions, but do not penalize
    # deliberate rests on either end of a moving shot.
    levels=np.lib.stride_tricks.sliding_window_view(np.pad(motion,9),19)
    middle=np.median(levels,axis=1)
    recent=np.minimum(levels[:,:9].max(1),levels[:,10:].max(1))
    speed=np.maximum(middle,np.percentile(levels,70,axis=1)*.6)
    active=(speed>.20)&(recent>.38)
    if continuous is not None:active[continuous]=True
    active[:3]=False;active[-3:]=False
    # Candidate windows in output time, with no capacity to reveal the
    # pre-roll or anything after the exact source duration.
    offsets=np.arange(-radius,radius+1)
    states=np.clip(plan[:,None]+offsets,left,right)
    limit=np.abs(offsets)[None,:]
    position=.022*(limit**2)+.06*limit
    stable=~active
    position=position*(1.+stable[:,None]*2.)
    # Sparse L1 distance band. The largest step permitted is bounded by
    # this source's local 60 Hz cadence, even for a variable frame rate.
    width=2*radius+max(1,int(np.diff(plan).max()))
    costs=np.full((len(f),width+1),1.e5,'f')
    costs[:,0]=0
    for d in range(1,min(width+1,len(f))):
        costs[:-d,d]=cv.absdiff(f[d:],f[:-d]).mean((1,2))
    max_advance=np.maximum(4,np.diff(plan,prepend=plan[0])+2)
    r=len(offsets)
    score=np.full(r,1.e12)
    score[radius]=0
    pred=np.zeros((n,r),'i2')
    for i in range(1,n):
        a=states[i-1,:,None]
        b=states[i,None,:]
        jump=b-a
        error=costs[a,jump.clip(0,width)]
        expected=max(.1,speed[i])
        # Real motion gets priority over a numerically closer timestamp.
        # A second, weaker cost discourages taking two full display steps
        # where an unused intermediate phase still exists in the source.
        change=score[:,None]+position[i,None,:]
        if active[i]:
            change=change+np.minimum(2.,abs(error/expected-1.))**2*.46
            change+=np.maximum(0.,1.-error/.21)**2*17.
            change+=(error<.128)*1300.
        else:
            change=change+.02*np.abs(jump-plan[i]+plan[i-1])
        # A sparse dust or particle phase can have a very small average
        # difference even though its artwork really changed. Do not trade
        # one such exposure for a new hold at an adjacent slide or tap.
        if motion[i]>.042:
            change+=(error<.026)*1800.
        change[(jump<0)|(jump>max_advance[i])]=1.e12
        pred[i]=np.argmin(change,axis=0)
        score=np.min(change,axis=0)
    j=radius
    final=np.empty_like(plan)
    for i in range(n-1,-1,-1):
        final[i]=states[i,j]
        j=pred[i,j]
    assert final[0]==left and final[-1]==right and np.all(np.diff(final)>=0)
    return final.tolist()

def select_exposures(frames,before,scene):
    if scene=='effects' and len(before)==1080:
        # Between the final Send tap and Clear Chat, three TGS animations
        # run continuously. On a delayed incoming-message callback the
        # simulator can stop presenting for 12–14 slots and then present
        # the remaining phases in a burst. Search wider only in this case.
        live=slice(621,993)
        changes=np.flatnonzero(np.diff(before[live],prepend=-1,append=-1))
        longest=int(np.diff(changes).max())-1
        if 3<=longest<=16:
            adjusted=choose(frames,before,radius=longest+2,continuous=live)
            if np.all(delta(frames[adjusted])[live]>.125):
                return adjusted
    return choose(frames,before)

def refine(file,info,region):
    frames=previews(file,region)
    before=info['mapping']
    after=select_exposures(frames,before,Path(file).parent.name)
    if len(after)!=info['frames']:raise ValueError('length mismatch')
    print('Presentation selection',Path(file).parent.name,
          sum(x!=y for x,y in zip(before,after)),'resampled times,',
          int(np.sum(delta(frames[before])<.09)),'to',int(np.sum(delta(frames[after])<.09)),'low-motion frames',flush=True)
    return after
