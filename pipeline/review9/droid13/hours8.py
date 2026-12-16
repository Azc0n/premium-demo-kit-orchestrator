"""Open the native hours list using one spring for the marker and the weekdays."""
import cv2 as cv
import numpy as np
from edits import ease


# Measured displacement of the address row in version four. Values are in
# pixels of the 780px-wide capture. Fold starts on the release of the tap.
REVEAL=(0,42,104,172,233,281,320,348,367,378,386,392,396,399,401,402)
FOLD=(402,399,388,370,346,319,288,253,215,178,146,119,96,77,61,48,37,28,20,14,9,5,2,1,0)


def apply(e,i,f):
    closed=e.still(0)
    if i<=31 or i>=177:return closed.copy()
    spread=e.still(92)
    travel=REVEAL[min(len(REVEAL)-1,i-31)] if i<=153 else FOLD[i-153]
    # Fix the leading time to its original baseline. The two Android
    # measurements round to different integer pixels when the card resizes.
    out=closed.copy()
    cut=580
    edge=cut+travel
    patch=closed[522:557,704:739]
    mat=cv.getRotationMatrix2D((17.,17.),180.*travel/402.,1.)
    out[522:557,704:739]=cv.warpAffine(patch,mat,(35,35),flags=cv.INTER_CUBIC,
                                       borderMode=cv.BORDER_REPLICATE)
    out[edge:]=closed[cut:1170-travel]
    # Each line fades with the same displacement, protected from the
    # address divider by a short feather. Never cross-fade two text positions.
    depth=np.arange(travel,dtype='f')
    opacity=ease(travel/319.)*ease((travel-depth)/(100.-64.*ease(depth/355.)))
    out[cut:edge]=spread[cut:edge]
    rows=out[cut:edge,48:712]
    rows[:]=np.uint8(255.5-(255.-rows)*opacity[:,None,None])
    return out
