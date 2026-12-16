"""Replace the profile's decorative fill with the same app's plain fill.

The spring, buttons, avatar, profile gifts, and sharing menu remain on the
first take. A second recording with profileBackgroundEmoji unset supplies
the gradient. Sample its native unoccluded plate while the avatar is at rest.
"""
import cv2 as cv
import numpy as np
from export import engine,U,sha
from travel import ramp

class PlainProfile:
    def __init__(self,e):
        self.pm=e.key=='pm_noforwards'
        path=U/'takes/plain35'/e.key/'source/take.mp4'
        e.metadata['plain']={'build':'b35','input':str(path.relative_to(U)),'sha256':sha(path),'sample':88}
        source=engine.VideoSource(str(path))
        plate=source.frame((0,0,1206,784),88).astype('f')
        self.plate=plate
        self.calibration=np.median(plate[125:190,314:366],axis=(0,1))
        # Restrict the transfer to the original motif locations. Only clean
        # pink / purple native background is eligible to cross the matte.
        positions=[(438,123),(768,123),(603,173),(244,201),(962,201),
                   (390,285),(816,285),(104,409),(273,409),(933,409),(1102,409),
                   (390,533),(816,533),(244,618),(962,618),(603,654),
                   (438,695),(768,695)]
        coverage=np.zeros(plate.shape[:2],'u1')
        for x,y in positions:cv.circle(coverage,(x,y),53,255,-1)
        r,g,b=cv.split(plate)
        chroma=(r-g if self.pm else b-g)
        clean=ramp((chroma-72.)/14.)
        self.weight=cv.GaussianBlur(coverage.astype('f')/255.,(29,29),6.)*clean
        self.outside=1.-cv.dilate(coverage,np.ones((9,9),'u1')).astype('f')/255.

    def paste(self,i,f):
        enter,leave=(37,311) if self.pm else (65,161)
        if i<=enter or i>=leave:return f
        region=f[:784]
        # Follow the actual translucent dimming behind the sharing alert.
        ratio=1.
        if self.pm and 178<=i<=308:
            ratio=np.median(np.median(region[125:190,314:366],axis=(0,1))/self.calibration)
        new=self.plate*np.float32(ratio)
        d=new-region
        if i<enter+10 or i>leave-7:
            # The rim around the expanding picture also brightens the
            # profile. Follow its intensity using nearby unmarked pixels
            # from the same exposure, so the halo moves with the avatar.
            valid=self.outside*ramp((26.-np.abs(d).max(axis=2))/8.)
            surface=cv.resize(np.dstack((d*valid[...,None],valid)),(134,87),interpolation=cv.INTER_AREA)
            blurred=cv.GaussianBlur(surface,(0,0),5.3)
            offset=blurred[...,:3]/np.maximum(.03,blurred[...,3:])
            new-=cv.resize(offset,new.shape[1::-1],interpolation=cv.INTER_LINEAR)
            d=new-region
        # Exclude type, camera edges, and glass controls from both takes.
        alpha=ramp((39.-np.abs(d).max(axis=2))/9.)
        alpha*=ramp((d[...,1]+4.)/6.)
        alpha*=self.weight
        cv.blendLinear(np.clip(np.rint(new),0,255).astype('u1'),region,alpha,1.-alpha,region)
        return f
