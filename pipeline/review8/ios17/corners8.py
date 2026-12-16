"""Close the native navigation radii continuously in the 402 pt crop."""
import cv2 as cv
import numpy as np
from export import smooth

def ramp(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)

def reveal(f,ref,phase,sides=(0,1),max_offset=0.):
    # During the last third of a push UIKit retains the device corner radius
    # after the actual view is flush with the screen. Bring the same screen's
    # exposed outer pixels back in with a decelerating residual radius.
    if phase<=0.:return
    u=smooth(phase)
    r=246.*(1.-u)
    y,x=np.ogrid[:205,:219]
    for side in sides:
        offset=0. if side else max_offset*(1.-u)**1.53
        a=f[:,::-1] if side else f
        b=ref[:,::-1] if side else ref
        corner=a[:205,:219]
        cover=b[:205,:219]
        # Only the original top tangents. The Edit and Back buttons and
        # status icons remain live throughout the presentation.
        mask=ramp((223.-x-1.08*y)/34.)
        dx=np.maximum(r+offset-x,0.)
        dy=np.maximum(r-y,0.)
        edge=np.hypot(dx,dy)-r
        amount=ramp((1.5-edge)/2.5)*ramp((x-offset+2.)/2.)
        amount=(amount+(1.-amount)*smooth((u-.86)/.14))*mask
        corner[:]=np.rint(corner+(cover.astype('f')-corner)*amount[...,None]).astype('u1')

def during_web(e,i,f):
    if not 226<=i<=370:return
    # The authentication sheet opens in a pale host controller. Recover the
    # exposed dark sky from its own covered frame, including the glass shadow.
    for side in (0,1):
        if i>=365 and side:continue
        a=f[:,::-1] if side else f
        view=a[:171,:180]
        y,x=np.ogrid[:171,:180]
        clear=(np.min(view,axis=2)>49)&(np.ptp(view,axis=2)<36)&((x+y<177)|(y<18))
        if not clear.any():continue
        # Only pixels connected to the margin. Preserve the incoming sky
        # or chat wherever it has already crossed the top edge.
        m=cv.dilate(clear.astype('u1'),np.ones((5,5),'u1'))
        mask=cv.GaussianBlur(m.astype('f'),(7,7),1.2)
        sky=a[41:65,132:164]
        cover=np.median(sky,axis=(0,1))[None,None,:]
        if np.max(cover)>52:cover=f[49:63,137:156].mean(axis=(0,1))[None,None,:]
        view[:]=np.rint(view+(cover-view)*mask[...,None]).astype('u1')

def polish(e,i,f):
    if e.key=='business_links':
        during_web(e,i,f)
        if 378<=i<=394:reveal(f,e.still(396),(i-377)/15.,max_offset=47.)
    if e.key=='business_bots' and 111<=i<=128:
        reveal(f,e.still(130),(i-110)/16.,max_offset=57.)
    if e.key=='last_seen' and 703<=i<=722:
        reveal(f,e.timeline.still(1,729),(i-702)/16.,sides=(0,),max_offset=76.)
    if e.key=='pm_noforwards':
        if 42<=i<=76:reveal(f,e.still(84),(i-41)/19.)
        if 306<=i<=309:reveal(f,e.still(84),(310-i)/5.)
    if e.key=='translations' and 260<=i<=278:
        reveal(f,e.still(280),(i-259)/17.,sides=(0,),max_offset=70.)
    return f
