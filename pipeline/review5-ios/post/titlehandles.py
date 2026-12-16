"""Move UIKit's own selection thumb along the measured touch trajectory."""
import cv2 as cv
import numpy as np

def ease(t):
    t=max(0.,min(t,1.))
    return t*t*(3.-2.*t)

# 60 Hz coordinates of the dragged thumb. The new title is slightly longer.
trace=np.array([271.8,272.4,274.3,278.3,286.,300.,321.6,347.,384.,434.,499.,570.5,643.,709.,759.2,797.8,823.,844.,858.,866.,870.,872.])
def fix(self,i,f):
    if f.shape[1]!=1206:return f
    if 245<=i<=254:
        # The two text layouts agree, so just release the tinted selection.
        u=ease((i-244.)/10.)
        sel=np.s_[402:565,20:961]
        f[sel]=cv.addWeighted(self.still(244)[sel],1.-u,self.still(255)[sel],u,0.)
        return f
    if i<151 or i>190:return f
    end=self.still(185)
    start=self.still(156)
    if i<155:
        u=ease((i-150.)/5.)
        # Early frames are still settling by a single device pixel.
        sel=np.s_[401:562,16:291]
        a=f[sel] if i<=152 else self.still(252)[sel]
        f[sel]=cv.addWeighted(a,1.-u,start[sel],u,0.)
        return f
    # Copy both native glyph runs. Only the active range changes.
    p=trace[max(0,min(i-159,len(trace)-1))]
    center=264.+(p-trace[0])*664.5/(trace[-1]-trace[0])
    x=round(center)
    f[405:520,14:x]=end[405:520,14:x]
    f[405:520,x:966]=start[405:520,x:966]
    # Anchor the bar at the end of the selection, just above the held knob.
    f[448:521,x-3:x+3]=end[448:521,926:932]
    dest=f[519:585,20:972]
    # The recorded space between title and body has no text or background seam.
    scale=1.+.81*ease((i-154.)/7.)*(1.-ease((i-180.)/10.))
    src=end[519:558,906:951]
    # Preserve the top tangent of the dot as the finger lands and releases.
    mat=np.float32([[scale,0.,center-20.-22.5*scale],[0.,scale,.5*(scale-1.)]])
    knob=cv.warpAffine(src,mat,(dest.shape[1],dest.shape[0]),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_CONSTANT,borderValue=(252,252,252))
    dest[:]=knob
    return f
