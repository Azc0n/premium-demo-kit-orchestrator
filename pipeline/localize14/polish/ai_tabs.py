"""Keep neighboring AI Editor pages separate during the iOS RTL slide.

The native outgoing page moves, but the incoming RTL text is sometimes
drawn at the final x from the very first tick. Reuse the two localized
views around the transition. The sheet, tap, selector and chat stay live.
"""
from itertools import islice
import cv2 as cv
import numpy as np

# Movement of the outgoing native copy glyph in the English master,
# in pixels within its 718 px content viewport, frames 713 through 726.
OFFSETS=(3,18,46,89,147,217,297,378,463,538,603,653,689,710)
LEFT, RIGHT, BOTTOM=31,749,988


def _mask(top):
    yy,xx=np.ogrid[top:BOTTOM,LEFT:RIGHT]
    r=63.
    dx=np.maximum(0.,np.maximum(LEFT+r-xx-.5,xx+.5-RIGHT+r))
    dy=np.maximum(0.,np.maximum(top+r-yy-.5,yy+.5-BOTTOM+r))
    return np.clip(r-np.hypot(dx,dy)-.25,0.,1.).astype('f')[...,None]


def _inside(frame,top):
    card=frame[top:BOTTOM,LEFT:RIGHT]
    color=np.median(card[8:22,166:560],axis=(0,1))
    mask=np.clip(2.*_mask(top)-1.,0.,1.)
    return np.rint(color+mask*(card.astype('f')-color)).astype('u1')


def _top(frame):
    bright=(frame[519:565,339:464].min(2)>245).sum(1)>80
    if not bright.any():
        raise ValueError('Missing AI editor card')
    top=int(np.flatnonzero(bright)[0])+519
    if not 534<=top<=550:
        raise ValueError(('Unexpected AI editor origin',top))
    return top


def _fit(page,height):
    # Two pixels of native sheet height can change between tabs. Preserve
    # both baselines at the original scale by changing a blank row only.
    d=height-len(page)
    if d==0:return page
    if d<0:return np.concatenate((page[:133+d],page[133:]))
    return np.concatenate((page[:133],np.repeat(page[133:134],d,axis=0),page[133:]))


def _reveal(page,i,shade):
    # Fade the result as a complete block, including the third baseline.
    progress=np.clip((i-715.)/24.,0.,1.)
    alpha=progress*progress*(3.-2.*progress)
    text=page[217:380,12:610]
    text[:]=np.rint(shade+(text.astype('f')-shade)*alpha)


def apply(seq,code):
    if code not in ('ar','fa','he'):
        yield from seq
        return
    it=iter(seq)
    yield from islice(it,711)
    run=[f.copy() for f in islice(it,19)]
    if len(run)!=19:
        raise ValueError('Incomplete AI style transition')
    old=_inside(run[0],_top(run[0]))
    new=_inside(run[16],_top(run[16]))
    if abs(len(old)-len(new))>3:
        raise ValueError('Unexpected AI editor card resize')
    shade=np.median(new[8:22,166:560],axis=(0,1))
    for j,dx in enumerate(OFFSETS,2):
        frame=run[j]
        top=_top(frame)
        area=frame[top:BOTTOM,LEFT:RIGHT]
        entering=_fit(new,len(area))[:,:dx].copy()
        _reveal(entering,711+j,shade)
        slide=np.concatenate((_fit(old,len(area))[:,dx:],entering),axis=1)
        area[:]=np.rint(area+_mask(top)*(slide.astype('f')-area))
    yield from run[:16]
    # In English, “of” becomes “have” and the whole line reflows up to
    # F738. Some right-to-left corrections only replace a letter or two.
    # Maintain continuity until that native correction is complete.
    for i,frame in enumerate(run[16:]+list(islice(it,9)),727):
        _reveal(frame[_top(frame):BOTTOM,LEFT:RIGHT],i,shade)
        yield frame
    yield from it


def reanchor(file, selected):
    """Keep native exposure spacing even during the two iOS sheet entrances.

    While the sheet is decelerating, presenting raw frames 0,1,2,6
    causes a sudden fourfold increase in travel. In either entrance,
    choose 0,2,4,6 when all three intermediate steps are available.
    Both endpoints of the run, the tap and every timestamp stay put.
    """
    if len(selected) != 1080:
        return selected
    result = list(selected)
    for start in (186, 646):
        for i in range(start, start + 8):
            a, b, c, d = selected[i-3:i+1]
            if (b-a, c-b, d-c) == (1, 1, 4):
                result[i-2:i] = [a+2, a+4]
    return result
