"""Match the real Android reaction to the size of its iOS counterpart."""
from pathlib import Path
import cv2 as cv
import numpy as np
from edits import ease
from record9 import EXIT
from thumb9 import overlay


def setup(e):
    # Both clients use the very same 72 px MINI Like.webp. The captured
    # Android chip uses a much bigger size and starts below its bubble.
    # Keep the native pill and actual contact photo and size the thumb to
    # the calibrated 14-point settled glyph on the iPhone capture.
    e.tail = e.still(538)[1046:1062,344:460].copy()
    e.caption = e.still(538)[965:1007,348:652].copy()
    img = cv.imread(str(Path(e.src.path).parent/'assets/thumbsup-static.webp'),-1)
    rgba = cv.cvtColor(img,cv.COLOR_BGRA2RGBA).astype('f')
    rgba[:,:,:3] *= rgba[:,:,3:]/255.
    emoji = cv.resize(rgba,(28,28),interpolation=cv.INTER_AREA)
    native = e.still(599)
    plate = native[976:1036,344:460].copy()
    paper = native[977:1035,481:499].mean((0,1))
    pill = native[988:997,399:404].mean((0,1))
    # Only the footprint of the previous thumb is repaired. The avatar
    # and the contour around the ends are left as captured.
    orig = plate[:,12:65]
    y,x = np.ogrid[976:1036,356:409]
    coverage = np.clip(25.3-np.hypot(np.minimum(x-373.,0.),y-1005.8),0.,1.)
    orig[:] = np.uint8(.5+paper+(pill-paper)*coverage[:,:,None])
    area = plate[16:44,25:53]
    area[:] = np.uint8(.5+area*(1.-emoji[:,:,3:]/255.)+emoji[:,:,:3])
    e.mini = plate
    e.mini_paper = paper


def apply(e,i,f):
    if i==539:
        setup(e)
    if i in (539,540):
        # The original expanding bubble clipped the last line of its
        # transcript for two frames. Move it with the waveform above.
        start = 965-(i-539)
        f[start:start+42,348:652] = e.caption
        return
    if i<557:
        # Fit the actual chip during reveal. Its lower edge always fits
        # within the rounded bottom of the original speech bubble.
        offset = (42,38,31,25,20,16,12,9,7,5,3,2,1,0,0,0)[i-541]
        start = 966+offset
        area = f[start:1047,344:460]
        y,x = np.ogrid[start:1047,344:460]
        keep = np.clip(31.-np.hypot(np.minimum(x-362.,0.),np.maximum(y-1016.,0.)),0.,1.)
        area[:] = np.uint8(.5+area+(e.mini_paper-area)*keep[:,:,None])
        f[1046:1062,344:460] = e.tail
        if i<544:
            return
        u = ease((i-543.)/12.)
        size = .68+.32*u
        cx = 402.+7.*(1.-u)
        cy = 1006.+17.*(1.-u)
        matrix = np.float32([[size,0.,cx-344.-size*58.],[0.,size,cy-start-size*30.]])
        image = cv.warpAffine(e.mini,matrix,(116,len(area)),flags=cv.INTER_CUBIC,borderValue=tuple(e.mini_paper))
        opacity = ease((i-543.)/6.)
        area[:] = np.uint8(.5+area+(image.astype('f')-area)*(opacity*keep[:,:,None]))
    else:
        top = 976+(EXIT[i-600] if i>=600 else 0)
        clip = max(0,204-top)
        if clip<60:
            f[top+clip:top+60,344:460] = e.mini[clip:]
    if 552<=i<592:
        overlay(f,i,(383.*402./780.,1006.*402./780.))
