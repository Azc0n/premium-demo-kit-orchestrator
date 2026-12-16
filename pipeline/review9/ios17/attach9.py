"""Align the bottom glass of the native sheets with the 8 pt chat inset."""
import cv2 as cv
import numpy as np
from functools import lru_cache
from export import smooth, engine
from travel import ramp

@lru_cache(1)
def extension(e):
    # The bottom-aligned capture contains 20 pt of safe area below the
    # viewport. Recover the actual 6 pt strip we need from the same exposure.
    x,y,w,h=e.crop
    return list(engine.VideoSource.frames(e.timeline,(x,y+h,w,18),125,160))

def shift(f,dy,top,span,tail=None):
    if abs(dy)<.02:return
    start=int(top)
    src=f[start:]
    y=np.arange(len(src),dtype='f')
    srcy=y-dy*ramp(y/(span+max(0.,dy)))
    if tail is not None:src=np.vstack((src,tail))
    w=f.shape[1]
    shape=(len(y),w)
    f[start:]=cv.remap(src,np.broadcast_to(np.arange(w,dtype='f'),shape),
                       np.broadcast_to(srcy[:,None],shape),cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)

def align(e,i,f):
    if e.key=='more_upload' and 125<=i<285:
        # File bar ends at y=1803 in this crop. Centre: 1710 -> 1692.
        dy=-18.*smooth((i-125)/4.)*smooth((284-i)/6.)
        shift(f,dy,1510,70,extension(e)[i-125])
    if e.key=='todo' and 32<=i<245:
        # Real panel height 186 px, original bottom 1743 px. During
        # collapse, follow the scale of the sheet back to the message.
        amount=smooth((i-31)/3.)*smooth((245-i)/6.)
        if i<91:
            shift(f,42.*amount,1280.,261.)
        else:
            # In the checklist, the switches are directly above the tabs.
            # Spend the extra height in the two blank gutters around the
            # title field to keep the SF text, switches and cells rigid.
            shift(f,23.*amount,617.,52.)
            shift(f,19.*amount,417.,37.)
    if e.key=='wallpapers':
        if 165<=i<=241:
            # The carousel sits 54 physical pixels above the large button.
            # Follow the native entrance spring through to the resting state.
            if i<188:
                col=f[1480:,598].astype(np.float32)
                paper=(np.min(col,axis=1)>247.).astype(np.uint8)
                starts=np.flatnonzero(np.diff(paper.astype(int))<0)
                lip=1481+int(starts[-1]) if len(starts) else 1581
                lip=min(max(1581,lip),1784)
            else:lip=1581+{240:14,241:33}.get(i,0)
            shift(f,48.*smooth((i-165.)/10.),lip-48,38)
        if 252<=i<=279:
            # The photo picker's glass footer has a different safe area.
            # Register it against the last visible grid row, never the
            # expanding preview which crosses it on the final exposure.
            dy=39.*smooth((i-251.)/3.)
            if i==279:prior=f[1640:].copy()
            shift(f,dy,1340,239)
            if i==279:
                y,x=np.ogrid[1640:1809,:1206]
                upper=1711.+np.maximum(0.,119.-np.minimum(x,1205.-x))**2/234.
                t=ramp((y-upper+5.)/7.).astype('f')
                cv.blendLinear(prior,f[1640:],t,1.-t,f[1640:])
    return f
