"""Register the first scroll of the live Gifts profile."""
import cv2 as cv
import numpy as np
from edits import ease

# Measured inter-frame offsets of the settings and gift rows, 31→63.
STEP=np.float32((0.,.69,1.28,2.62,2.63,5.85,5.85,5.15,9.74,9.74,10.31,7.09,
                 18.79,10.31,22.67,16.85,16.13,21.99,20.04,21.3,22.67,22.67,
                 26.53,20.73,20.04,27.13,24.6,23.94,23.94,22.67,22.67,21.99,18.09))


def apply(e,i,f):
    if i==32:
        y=np.cumsum(STEP)
        curve=cv.GaussianBlur(y[None,:],(13,1),1.77)[0]
        e.correction=y-curve
        e.correction[:4]*=[0.,.25,.55,.85]
        e.correction[-7:]*=[.90,.78,.55,.26,.07,0.,0.]
        # Only the newly revealed last 6 pixels need an adjacent display
        # tick. The portrait, emoji and animated profile badge remain live.
        e.rim=[x[-48:].copy() for x in e.src.frames(e.geo.crop,33,30)]
        y,x=np.ogrid[:245,:780]
        upper=ease((y-43.)/43.)
        lower=ease((y-197.)/42.)
        e.scroll_mask=np.float32(np.maximum(lower,upper*ease((254.-np.abs(x-389.5))/80.)))[:,:,None]
    j=i-31
    dy=e.correction[j]
    def shift(src,delta):
        return cv.warpAffine(src,np.float32([[1.,0.,0.],[0.,1.,delta]]),
                             (780,src.shape[0]),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    out=shift(f,dy)
    out[:245]=np.uint8(.5+f[:245]+(out[:245].astype('f')-f[:245])*e.scroll_mask)
    if dy<0:
        extra=int(np.ceil(-dy))+1
        low=shift(e.rim[j-1],STEP[j+1]+dy)
        out[-extra:]=low[-extra:]
    if i==61:del e.rim
    return out
