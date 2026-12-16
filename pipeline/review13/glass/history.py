"""Pass the native AVD chat lists under the floating navigation controls."""
from pathlib import Path
import sys

import numpy as np
from layers import over, smooth, u8, wallpaper
from window11 import channel, bell
from bars import alert
import r8translate

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'review12/glass'))
from translation import layout, post, split


def translate(edit, i, raw):
    # Keep both upper surfaces from the actual client. ChatActivity sets
    # a 48dp top fade across the entire action bar and translation row.
    # A second cover above/below it would cut the scrolling text twice.
    frame = r8translate.fix(edit, i, raw)
    if 197 <= i <= 208:
        if i >= 201:
            frame[105:284] = edit.still(191)[105:284]
        alert(edit, i, frame)
    edge = split(i)
    channel(edit, i, frame)
    if 246 <= i <= 247:
        # The clean header in the alert handoff comes from f267, where
        # Wu Wei Qi is already behind it. Keep the f245 transition surface
        # for those two ticks until the live gap returns on f248.
        from bars import windows
        for china, x, count in ((False, 0, edge), (True, edge, 780-edge)):
            field, alpha = windows(china)
            over(frame[198:216,x:x+count], field[113:131,:count], alpha[113:131,:count])
    travel, shift = layout(i)
    if shift and edge:
        post(edit, frame, edge, i, travel, shift)
    if 202 < i < 260 and edge > 34:
        # Keep a clear area next to the stationary channel button.
        area = frame[1005:1066, 33:min(643, edge)]
        y = np.arange(1005, 1066, dtype='f')[:, None]
        gain = smooth((i-202.)/8.)*smooth((y-1004.)/20.)
        fade = smooth((1059.-y)/49.)[..., None]
        cover = 254.*fade + bell(edit)[0][20:81,33:min(643,edge)]*(1.-fade)
        over(area, cover, gain)
    # The reply's upper edge and all three Chinese rows now stay on the
    # original Android scroll. Do not split the quote across two exposures.
    if 259 <= i <= 509:
        frame[286:1086, edge+771:] = u8(wallpaper('translations', 'Valentine')[286:1086,771:780-edge])
    if edge > 771 and i >= 510:
        frame[286:1066, 771:edge] = u8(wallpaper('translations', 'Math')[286:1066,771:edge])
    if 255 <= i <= 286:
        # Use the same unobstructed floating field while the last post
        # passes under it during the reverse scroll.
        clean = edit.still(296)[1060:, :780-edge]
        over(frame[1060:,edge:], clean, smooth((i-255.)/6.)*smooth((286.-i)/4.))
        if 267 <= i <= 279:
            y = np.arange(996, 1067, dtype='f')[:, None]
            mix = smooth((i-267.)/5.)*smooth((279.-i)/2.)*smooth((y-1010.)/46.)
            over(frame[996:1067], wallpaper('translations', 'Valentine')[996:1067], mix)
    # A single half-covered texel at the lower lip otherwise persists
    # after the paragraph has passed behind Translate.
    if i < 209 or 240 <= i <= 286:
        frame[283, 42:739] = frame[282, 42:739]
    settle(frame, edge, i)
    return frame

def settle(frame, edge, i):
    if 120 <= i <= 171:
        # The first English line stops halfway behind Translate. Carry
        # the ink under the glass with the rest of that paragraph. The
        # moving reactions below and all live rows in the gap stay intact.
        y = np.arange(284, 315, dtype='f')[:, None]
        amount = smooth((i-120.)/5.)*smooth((171.-i)/4.)
        field = frame[284:315, 38:656]
        white = frame[284:315, 632:640].astype('f').mean(1, keepdims=True)
        over(field, white, amount*smooth((315.-y)/7.))

    if 247 < i < 276:
        # When the app pauses on Wu Wei Qi's quoted reply, expose complete
        # text rows. The quote itself passes behind the translate panel.
        # Apply the adjustment only to this one continuous bubble. Its
        # animated dog travels with it, preserving each original exposure.
        from translation import OLD
        unshifted = OLD[i-244]
        rise = round(27.*smooth((i-247.)/7.)*smooth((276.-i)/10.))
        if not rise:
            return
        y0, end = 284, unshifted+274
        a, b = 105, min(780-edge, 748)
        page = frame[:, edge:]
        dst = page[y0:end, a:b]
        paper = wallpaper('translations', 'Valentine')[y0:end, a:b]
        # Below the quote's rounded edges the pattern is screen-fixed.
        # Take its exact colour and pass only the recorded bubble edge.
        alpha = smooth((np.max(np.abs(dst-paper), axis=2)-6.)/15.)
        alpha = np.maximum(alpha, smooth((dst[:,:,1].astype('f')-220.)/29.))
        shifted = dst[rise:].copy()
        dst[:] = u8(paper)
        over(dst[:-rise], shifted, alpha[rise:])
        shade = np.exp(-np.arange(13, dtype='f')/4.)[:,None,None]
        dst[:13] = u8(dst[:13]*(1.-.055*shade))
