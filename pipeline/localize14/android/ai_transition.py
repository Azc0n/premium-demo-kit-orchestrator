"""Separate the Android style and correction tabs inside the native sheet.

Only the card below the active segment moves. Copy at integer offsets through
a single moving boundary so even RTL shaping stays sharp and captions never
blend together. Keep the app's actual tap, selector, header and chat.
"""
import numpy as np
from pathlib import Path
from importlib.util import spec_from_file_location, module_from_spec

_spec=spec_from_file_location('mobile_ai_tabs',Path(__file__).resolve().parent.parent/'polish/ai_tabs.py')
_mobile=module_from_spec(_spec)
_spec.loader.exec_module(_mobile)
OFFSETS=_mobile.OFFSETS

LEFT, RIGHT, BOTTOM = 23, 757, 1001
WIDTH=RIGHT-LEFT
# Android's Fix tap lands on 709. The Android selector reaches the target
# on 723. Match the approved 14-frame movement using the Android card width.
TRAVEL = tuple(round(x * WIDTH / 718) for x in OFFSETS)

def tops(frame):
    # At x62 the native rounded control and its first card each have a
    # distinct white edge clear of the title, divider, selection and taps.
    band=(frame[240:650,62:78].min(2)>248).mean(1)>.94
    starts=np.flatnonzero(band & ~np.r_[False,band[:-1]])+240
    starts=[int(i)for i in starts if i>=345 and band[i-240:i-235].all()]
    if not starts:raise RuntimeError('AI segment origin missing')
    return starts[0],next((j for j in starts[1:] if j-starts[0]>123),None)

def page(frame,top):
    # The side margins are plain paper. Remove external corner shading
    # before translating the native ink and leave the casing stationary.
    page=frame[top:BOTTOM,LEFT:RIGHT].copy()
    color=np.median(page[5:12,100:-100],axis=(0,1)).astype('uint8')
    for rows in [slice(None,24),slice(-24,None)]:
        page[rows,:31]=color
        page[rows,-31:]=color
    return page

def draw(e,i,frame):
    if not 709<=i<=723:return frame
    if not hasattr(e,'tab_pair'):
        first,last=e.still(707),e.still(721)
        entry,old_top=tops(first)
        _,new_top=tops(last)
        if old_top is None or new_top is None or not 130<=old_top-entry<=154:
            raise RuntimeError(('AI card geometry',e.code,entry,old_top,new_top))
        e.tab_pair=(old_top-entry,first,old_top,page(first,old_top),last,new_top,page(last,new_top))
    gap,old,ot,depart,new,nt,arrive=e.tab_pair
    control,_=tops(frame)
    top=control+gap
    height=BOTTOM-top
    # Card height can briefly change by one line in Arabic, Hebrew, Persian
    # or Korean. Anchor both pages at y=0 and vary the trailing blank space.
    cut=0 if i==709 else TRAVEL[i-710]
    split=WIDTH-cut
    paper=np.empty((height,WIDTH,3),dtype=old.dtype)
    paper[:]=np.median(old[ot+5:ot+13,145:615],axis=(0,1))
    if split:
        n=min(height,len(depart))
        paper[:n,:split]=depart[:n,cut:]
    if cut:
        if i>=721:
            nt2=tops(frame)[1]
            if nt2 is not None and abs(nt2-top)<4:arrive=page(frame,nt2)
        n=min(height,len(arrive))
        paper[:n,split:]=arrive[:n,:cut]
    # Restore the two rounded corners on the actual card along with
    # the native gutter below the segment. Its height is locale-specific.
    frame[top-9:top]=old[ot-9:ot]
    for x in (slice(0,LEFT+27),slice(RIGHT-27,None)):
        frame[top:top+28,x]=old[ot:ot+28,x]
    frame[top:BOTTOM,LEFT:RIGHT]=paper
    for x in (slice(LEFT,LEFT+27),slice(RIGHT-27,RIGHT)):
        frame[top:top+28,x]=old[ot:ot+28,x]
        frame[BOTTOM-28:BOTTOM,x]=old[BOTTOM-28:BOTTOM,x]
    # Keep the fixed bottom rail across the moving seam. The last
    # native glyph remains at least 20 px above this edge in every script.
    frame[BOTTOM-13:BOTTOM]=old[BOTTOM-13:BOTTOM]
    return frame
