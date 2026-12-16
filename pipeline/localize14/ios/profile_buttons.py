"""Move the real portrait controls independently of the story progress rail."""
from itertools import chain,islice
import cv2 as cv
import numpy as np

def left_edge(frame):
    # Match the leading arc of the localized Edit capsule, not its title.
    cols=np.arange(411,667)[:,None]
    yy=np.arange(-31,32)
    xx=cols+np.rint(43.-np.sqrt(43.**2-yy**2)).astype('i')
    lum=frame.mean(2)
    signal=lum[167+yy,xx+4]-lum[167+yy,xx-1]
    score=np.median(signal,axis=1)
    return int(cols[score.argmax(),0])

def relocate(f,video,left,reveal):
    # The portrait darkens towards the status bar. Measure that same tint
    # on the unobscured picture, one scanline at a time.
    region=f[116:248]
    source=video[116:248].astype('f')
    ref=region.astype('f')
    ratio=np.median((ref[:,132:405]+1.)/(source[:,132:405]+1.),axis=(1,2))
    ratio[3:13]=np.linspace(ratio[2],ratio[13],12)[1:-1]
    ratio=cv.GaussianBlur(ratio,(1,11),2.)[:,0,None,None]
    clean=np.clip(source*ratio+.5,0,255).astype('u1')
    for x,right,dx in ((30,117,21),(left,750,-21)):
        a=x-5;b=right+5;dy=24
        yy,xx=np.ogrid[:100,a:b]
        distance=np.hypot(np.maximum(0.,np.maximum(x+43.-xx,xx-right+44.)),yy-51.)
        original=region[:100,a:b].copy()
        # The progress rail crosses the native controls at y=123. Retain
        # seven extra rows of context so the complete antialiased upper
        # curve and its shadow fit inside the working tile. Reflect only
        # the occluded annulus, tapering into unmodified glass inside.
        mirror=original[99:76:-1]
        mix=np.clip((26.-yy[:26])/15.,0.,1.).astype('f')
        mix=mix*mix*(3.-2.*mix)
        fresh=original[:26].astype('f')
        fresh[3:26]+=(mirror-fresh[3:26])*mix[3:26,:,None]
        original[:26]=np.uint8(fresh+.5)
        alpha=np.clip((46.5-distance)/2.,0.,1.).astype('f')
        # Restore the rail at its original position with its own mirrored
        # upper edge. Its full progress and the moving tip remain intact.
        restore=np.clip(48.-distance,0.,1.).astype('f')
        restore[:7]=0.
        patch=region[:100,a:b]
        paper=clean[:100,a:b].copy()
        paper[7:11]=patch[6:2:-1]
        if dx>0:
            # Keep the active part of the story rail's downwards shadow
            # continuous across the old button footprint. Its live opacity
            # is measured beside the controls, then gated by the rail tip.
            lit=np.clip((ref[6,a:b].mean(1)-162.)/84.,0.,1.).astype('f')
            spread=cv.GaussianBlur(lit[None,:],(13,1),2.5).T
            band=slice(11,27)
            dim=np.median(ref[band,29:38]-clean[band,29:38],axis=(1,2))
            dim=np.clip(dim,-24.,0.)
            shade=dim[:,None,None]*spread[None,:,:]
            paper[band]=np.uint8(np.clip(paper[band]+shade+.5,0,255))
        patch[:]=cv.blendLinear(paper,patch,restore,1.-restore)
        dest=region[dy:dy+100,a+dx:b+dx]
        if reveal<1.:
            delta=original.astype('f')-clean[:100,a:b]
            material=np.clip(dest.astype('f')+delta,0.,255.).astype('u1')
            original=cv.addWeighted(original,reveal,material,1.-reveal,0.)
        dest[:]=cv.blendLinear(original,dest,alpha,1.-alpha)

def position(stream,file):
    source=iter(stream)
    yield from islice(source,266)
    lead=list(islice(source,33))
    edge=int(np.median([left_edge(frame) for frame in lead[20::3]]))
    if not 412<=edge<=665:raise ValueError(('Unregistered Edit button',edge))
    print('Profile controls',edge,flush=True)
    video=cv.VideoCapture(str(file),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    video.set(1,270)
    queue=[];at=270
    roi=np.s_[237:600:6,121:656:6]
    try:
        for i,f in enumerate(chain(lead,source),266):
            while at<=min(479,i+30):
                ok,image=video.read()
                if not ok:raise ValueError('Missing portrait exposure')
                queue.append((at,cv.cvtColor(cv.resize(image,(780,780)),cv.COLOR_BGR2RGB)))
                at+=1
            queue=[(n,im) for n,im in queue if n>=i-1]
            if i<=267:
                yield f
                continue
            score,index=min((cv.absdiff(im[roi],f[roi]).mean(),j)for j,(_,im) in enumerate(queue))
            if score<15. or i>=275:
                reveal=min(1.,max(0.,(i-269.)/10.))
                relocate(f,queue[index][1],edge,reveal*reveal*(3.-2.*reveal))
            yield f
            if i>=444:
                yield from source
                return
    finally:
        video.release()
