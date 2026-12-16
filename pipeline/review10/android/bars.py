"""Keep the app's animated foreground separate from its system bar surfaces."""
from functools import lru_cache

import cv2 as cv
import numpy as np

from layers import diffuse, over, smooth, u8, wallpaper


@lru_cache(1)
def toolbar(edit):
    # Use the fully exposed bell, title, chevron and search controls from
    # the stationary take. Remove the Poll item's white backing in *linear
    # coverage* only, retaining the captured glass rim and type.
    source = edit.still(100)[49+968:].astype('f')
    h = len(source)
    from channel_take import ORIGIN
    paper = wallpaper('no_ads', 'Gaming', ORIGIN)[968:]
    y, x = np.ogrid[968:968+h, :780]
    x, y = x.astype('f') + .5, y.astype('f') + .5
    dx = np.minimum(np.abs(x-56.8), np.maximum(0., np.abs(x-442.3)-280.8))
    distance = np.hypot(dx, y-1062.5) - 42.7
    # Measured transmission in the clear right end of the Android button.
    # Work on the native material alone. Keep every dark glyph intact.
    foreground = smooth((source.min(2)-112.) / 120.)
    mix = smooth((-distance-.4) / 2.) * foreground
    # The poll covers x=21..654, with a 20 px glass kernel at the edge.
    poll = smooth((x-3.)/38.) * smooth((688.-x)/67.)
    surface = source + (.154 * mix * poll)[..., None] * (diffuse(paper[:h], 20.)-255.)
    clean = paper.copy()
    clean[:h] *= 1. - .060*np.exp(-np.maximum(distance, 0.)/5.5)[..., None]
    over_mask = np.clip(.58-distance, 0., 1.)[..., None]
    clean[:h] += (surface-clean[:h])*over_mask
    return clean


@lru_cache(2)
def windows(china):
    y, x = np.ogrid[85:261, :780]
    y = y.astype('f') + .5
    x = x.astype('f') + .5
    # Distances from the outside of the recorded 46dp buttons and the
    # separate 36dp translation row. Retain their real anti-aliased edges.
    dx = np.minimum(np.minimum(abs(x-56.4), abs(x-723.6)), np.maximum(abs(x-390.)-232.5, 0.))
    top = np.hypot(y-155.35, dx)-44.8
    bar = np.hypot(y-248.4, np.maximum(abs(x-390.)-341.6, 0.))-34.9
    d = np.minimum(top, bar)
    weight = smooth((d-.20)/1.25)*smooth((y-85.)/23.)*smooth((261.-y)/17.)
    field = wallpaper('translations', 'Valentine' if china else 'Math')[85:261]
    light = 1.-.057*np.exp(-np.maximum(d, 0.)/4.7)
    return field*light[..., None], weight


def header(edit, i, frame):
    from r8glide import slides
    # The notification covers this surface; its reveal must remain above
    # both chats. Split masks at the *moving* edge between native pages.
    if 209 <= i <= 240:
        return frame
    if 201 <= i < 209:
        # The device cross-fades two sets of type during the alert zoom.
        # Reuse just the clean native header below the moving notification.
        frame[105:284] = edit.still(191)[105:284]
    if i < 209 or i >= 529:
        seam = 780
    elif i < 267:
        rgb = frame[205].astype('f')
        hits = np.flatnonzero(rgb[:, 0]-rgb[:, 1] > 49.)
        seam = int(hits[0]) if len(hits) else 780
    elif i <= 509:
        seam = 0
    else:
        seam = slides['translations'][2][i-509]
    fade = 1. if i < 209 else smooth((i-240.)/3.)
    for is_china, x, w in ((False, 0, seam), (True, seam, 780-seam)):
        if w < 1:
            continue
        field, weight = windows(is_china)
        over(frame[85:261, x:x+w], field[:, :w], weight[:, :w]*fade)
    # A few pixels of focus falloff below the second bar prevent
    # one-pixel fragments of rapidly scrolling lines from flashing.
    if 11 <= i <= 208:
        depth = smooth((i-11.)/6.)*smooth((208.-i)/4.)
        y = np.arange(283, 298, dtype='f')
        focus = diffuse(frame[282:323, 22:666], 5.0)[1:16]
        over(frame[283:298, 22:666], focus, (smooth((298.-y)/16.)*depth)[:, None])
    if 197 <= i <= 208:
        alert(edit, i, frame)
    return frame


def alert(edit, i, frame):
    # Keep notification lettering out of the focus plane until the type
    # behind it has diffused. Preserve the recorded alert trajectory.
    progress = float(smooth((i-197.)/11.))
    start = frame[104:284]
    scale = .911 + .089*progress
    transform = np.float32([[scale, 0, (1.-scale)*389.5], [0, scale, (1.-scale)*93.]])
    plate = cv.warpAffine(edit.still(236)[104:284], transform, (780, 180),
                          flags=cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)
    y, x = np.ogrid[:180, :780]
    dx = np.maximum(0., abs(x-389.5)-337.*scale)
    dy = np.maximum(0., abs(y-93.)-48.*scale)
    edge = (38.*scale-np.hypot(dx, dy)).astype('f')
    depth = smooth((i-197.)/4.)
    if i < 208:
        over(start, diffuse(start, 10.), smooth((edge+7.)/9.)*depth)
    if 198 <= i < 207:
        # The gap between the two headers resolves first as plain glass.
        # Bring the captured type into focus after its backing is opaque.
        clear = np.broadcast_to(edit.still(236)[125:126, 316:317], start.shape)
        over(start, clear, smooth((i-198.)/5.)*smooth((edge+2.)/4.))
    if 201 <= i < 206:
        plate = diffuse(plate, 4.5*(1.-smooth((i-202.)/4.)))
    gain = smooth((i-200.)/6.)
    over(start, plate, smooth(edge+1.)*gain)
    if i >= 205:
        # The last few pixels of shadow settle with the real rim.
        over(start, edit.still(236)[104:284], np.asarray(smooth((i-205.)/3.)))
