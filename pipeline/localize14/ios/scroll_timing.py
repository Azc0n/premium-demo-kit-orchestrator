"""Register the scrolling article against the live editor's fixed controls."""
from collections import deque
from functools import lru_cache
import cv2 as cv
import numpy as np

def travel(previous,current):
    # Text and photograph content have the same y translation. Match the
    # stationary raster of the article, excluding the editor's glass bars.
    _,conf,_,(_,y)=cv.minMaxLoc(cv.matchTemplate(current[305:992],previous[395:902],cv.TM_CCOEFF_NORMED))
    return float(90-y),float(conf)

@lru_cache(49)
def controls(dy):
    y,x=np.indices((1170,780),dtype='f')
    # Move only the underlying page. Keep the nav and formatting controls
    # pinned. The short blend ends under their existing translucent glass.
    halo=np.maximum(np.clip((116.-x)/20.,0.,1.),np.clip((x-580.)/28.,0.,1.))
    top=np.clip((y-160.-77.*halo)/62.,0.,1.)
    bottom=np.clip((1092.-y)/99.,0.,1.)
    weight=np.minimum(top,bottom)
    step=np.rint(dy*weight*weight*(3.-2.*weight)).astype('i2')
    return (y.astype('i2')+step)[155:1096],x[155:1096].astype('i2')

def article_scroll(stream):
    # Nine observations solve the velocity at each central exposure. A
    # single missed tick changes the live delta but not the trajectory.
    source=iter(stream)
    for _ in range(365):yield next(source)
    queue=deque()
    y=0.
    adjusted=0
    def on_row(n,items):
        nonlocal adjusted
        i,f,y,c=items[5]
        if not 384<=i<=703:return f
        z=np.array([v[2] for v in items])
        speed=np.diff(z)
        if min(t[3] for t in items[1:])<.61 or min(speed)<-2 or max(speed)>65:return f
        if np.median(speed)<2.:return f
        # Preserve the native velocity curve, attenuating quantization
        # noise. Use integer rows so type stays sharp even during holds.
        center=float(np.average(z,weights=[1,2,3,4,5,6,5,4,3,2,1]))
        shift=int(round(center-y))
        if not shift or abs(shift)>22:return f
        rows,cols=controls(shift)
        f[155:1096]=f[rows,cols]
        adjusted+=1
        return f
    previous=None
    for n in range(365,710):
        f=next(source)
        g=cv.cvtColor(f[:,58:722:9],cv.COLOR_RGB2GRAY)
        d,conf=travel(previous,g) if previous is not None else (0.,1.)
        y+=d
        previous=g
        queue.append((n,f,y,conf))
        if len(queue)<=5:yield f
        if len(queue)==11:
            yield on_row(n,list(queue))
            queue.popleft()
    for i,f,y,c in list(queue)[5:]:yield f
    print('Article row corrections',adjusted,flush=True)
    yield from source
