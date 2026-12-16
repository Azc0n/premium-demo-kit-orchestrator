"""Frame coordinates measured in the new six-times-slower Froggo AVD take."""
from pathlib import Path
import runpy

import cv2 as cv
import numpy as np
from edits import ease, lead
from rlottie_python import LottieAnimation
import emoji8

Smile = runpy.run_path(str(Path(__file__).resolve().parents[2] / 'review12/smile/render.py'))['Smile']


def glass(edit, i, out):
    if not hasattr(edit, 'metal'):
        edit.metal = Smile('Android')
        edit.metal.plate(edit.src, edit.geo)
        # The native icon is blank for one tick (133), then jumps back
        # to full size. Resolve the 3D turn onto the *settled* glyph.
        edit.metal.endplate = edit.still(140)[edit.metal.area].copy()
    out = edit.metal(edit.src, edit.geo, i, out)
    if 123 <= i <= 140:
        out[509:576,31:94] = edit.still(140)[509:576,31:94]
    return out


def launch(edit, i, frame):
    # The chosen animated emoji is already in the draft on f293. Start
    # from the exposed caret on f292. Its resting Froggo animation is at
    # phase 69 when the flight ends, not the prior pack's phase 26.
    area = np.s_[515:570, 393:451]
    if i == 293:
        root = emoji8.assets(edit)
        edit.animation = LottieAnimation.from_tgs(str(root / 'packs6/FredThePug/16_🎉.tgs'))
        base = edit.still(292)[area].copy().astype('f')
        t = np.linspace(0, 1, 10, dtype='f')[None,:,None]
        ink = base[:,:10].copy()
        base[:,:10] = base[:,:1]*(1.-t) + base[:,9:10]*t
        edit.caret, edit.empty = ink-base[:,:10], base
    original = frame[area].copy()
    n = i-292
    move = np.float32([[1,0,48.*ease((n-9.)/7.)],[0,1,0]])
    frame[area] = np.uint8(np.clip(.5+edit.empty+cv.warpAffine(
        edit.caret, move, (58,55), flags=cv.INTER_CUBIC), 0., 255.))
    p = float(lead(n/17.))
    bend = np.sin(np.pi*p)
    x, y = 722.75-303.75*p, 860.5-317.5*p-22.*bend
    w = round(84.-36.*p+55.*bend)
    layer = np.asarray(edit.animation.render_pillow_frame(i-240,width=256,height=256)).astype('f')
    layer[:,:,:3] *= layer[:,:,3:]/255.
    tile = cv.resize(layer,(w,w),interpolation=cv.INTER_AREA)
    l, t = int(x-w/2)-2, int(y-w/2)-2
    mat = np.float32([[1,0,x-l-w/2],[0,1,y-t-w/2]])
    tile = cv.warpAffine(tile,mat,(w+4,w+4),flags=cv.INTER_LINEAR)
    piece = frame[t:t+w+4,l:l+w+4]
    tile = tile[:len(piece),:piece.shape[1]]
    piece[:] = np.uint8(.5+piece+(tile[:,:,:3]-piece*(tile[:,:,3:]/255.))*ease(n/1.4))
    if n >= 15:
        frame[area] = cv.addWeighted(frame[area],1.-ease((n-14.)/3.),
                                      original,ease((n-14.)/3.),0.)


def scroll(out, i):
    # Translation measured on all rows, excluding the top and bottom bars.
    steps = (0,4,12,21,28,36,43,59,46,61,78,58,72,76,76,76,76,
             76,87,63,73,79,52,66,49,34,39,19,16,8,0,0)
    x = np.cumsum(steps,dtype='f')
    plan = np.convolve(np.pad(x,(3,3),mode='edge'),
                       [.034,.115,.212,.278,.212,.115,.034],mode='valid')
    j = i-230
    speed = (plan[j+1]-plan[j-1])/2.
    if speed < 3.:
        return
    y = np.arange(670,1170,dtype='f')
    floor = 1031.+91.*ease((i-235.)/6.)
    active = ease((y-674.)/24.)*ease((floor+19.-y)/29.)
    xx = np.broadcast_to(np.arange(780,dtype='f'),(len(y),780))
    yy = np.broadcast_to((y-(x[j]-plan[j])*active).astype('f')[:,None],xx.shape)
    moved = cv.remap(out,xx,yy,cv.INTER_CUBIC)
    sigma = max(.45,speed*.048)
    blurred = cv.GaussianBlur(moved,(1,2*int(np.ceil(2.8*sigma))+1),sigma,sigmaY=sigma)
    out[670:] = np.uint8(.5+moved+(blurred.astype('f')-moved)*active[:,None,None])


def apply(edit, i, frame):
    if i <= 230:
        out = emoji8.apply(edit, i, frame)
        if 68 <= i <= 140:
            out = glass(edit, i, out)
        return out
    out = frame.copy()
    if i <= 260:
        scroll(out, i)
    if 293 <= i <= 309:
        launch(edit, i, out)
    if i <= 423:
        emoji8.frost(edit, i, out)
    if i < 434:
        y = 292
        if 339 <= i < 353:
            y = (289,280,271,260,251,244,238,231,227,224,221,219,218,216)[i-339]
        if 353 <= i < 424:
            y = 216
        if i >= 424:
            y = (212,205,196,182,160,138,111,86,48,13)[i-424]
        emoji8.duck(edit,out,i+30,y-258,0,y-6)
        if 423 <= i <= 430:
            area = np.s_[y+187:y+200,332:450]
            out[area] = edit.unicorn[area]
    if i >= 423:
        t = i-423
        last = (402,399,391,383,368,347,324,298,273,235,199,169,126,95,60,21,0)[min(16,t)]
        first = (465,427,402,375,352,332,316,305,296,293,292)[min(10,t-14)] if t >= 14 else 505
        top = (554,552,546,535,519,499,476,448,416,381,345,307,272,239)[t] if t<14 else first-258
        emoji8.duck(edit,out,i-449+30,top,last+4 if last else 0,first-5)
    return out
