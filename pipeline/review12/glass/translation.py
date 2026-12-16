"""Reveal the leading message and carry the scrolling ink under Translate."""
from functools import lru_cache

import cv2 as cv
import numpy as np

from layers import over, smooth, u8, wallpaper
from window11 import ENTER, bell


# Vertical travel measured on the body of the first channel post.
# Re-register the overscan with the complete initial and final exposures.
OUT = (0, 0, 0, 1, 2, 4, 7, 10, 14, 19, 24, 31, 38, 45, 53, 62, 73,
       84, 95, 107, 120, 132, 145, 159, 173)
IN = (292, 247, 211, 182, 147, 119, 94, 72, 56, 38, 25, 15, 7, 3, 0)
EDGE = 284


def split(i):
    from r8glide import slides
    if i < 239 or i >= 529:
        return 780
    if i <= 263:
        return ENTER[i-239]
    if i <= 509:
        return 0
    return slides['translations'][2][i-509]


def layout(i):
    if i < len(OUT):
        return OUT[i], int(round(24.*smooth((24-i)/22.)))
    if 197 <= i < 211:
        # Ease the final deceleration. The emulator briefly increased
        # the speed again on frame 206, just before the title appeared.
        travel = IN[i-197]
        track = (292, 249, 213, 180, 148, 120, 94, 71, 52, 36, 23, 13, 6, 2)
        shift = travel-track[i-197]+round(24.*smooth((i-197.)/14.))
        return travel, max(0, int(shift))
    if 211 <= i < 264 or i > 509:
        return 0, 24
    return 0, 0


@lru_cache(2)
def headline(edit, translated):
    # The same post is visible at both stops. Recover its native letter
    # coverage from the unoccluded rows, without cloning the toolbar's
    # shadow into the newly exposed upper corners.
    tile = edit.still(230 if translated else 0)[EDGE:555].astype('f')
    gray = tile[:18, 327:518].mean((1, 2))
    tile[:18] *= (254./gray)[:, None, None]
    tile[:10] = 254.
    return tile


def post(edit, frame, width, i, travel, shift):
    translated = 197 <= i < 500
    right = 666 if translated else 669
    w = min(width, right+4)
    if w <= 20:
        return
    # The list scrolls while the wallpaper and the two fixed panels stay
    # put. Transfer the foreground only, preserving the live native emoji.
    lower = 1066
    dst = frame[EDGE:lower, :w]
    source = dst.copy()
    y, x = np.ogrid[EDGE:lower, :w]
    visible = smooth((x-19.)/3.)*smooth((right+1.-x)/3.)
    moved = source[:-shift]
    over(dst[shift:], moved, visible)
    # Sample the exact entering lines from the same full message. The
    # uppermost scanlines are obscured by the fixed bar in the moving take.
    offset = shift-travel
    top = 274+offset
    count = min(shift+28, 555-EDGE+offset)
    if count > 0:
        tile = dst[:count]
        tx = x.astype('f')+.5
        ty = y[:count].astype('f')+.5
        radius = 34.
        dx = np.maximum(22.+radius-tx, np.maximum(0., tx-right+radius))
        dy = np.maximum(top+radius-ty, 0.)
        d = np.hypot(dx, dy)-radius
        # The same 34-pixel radius is visible immediately below the row
        # in the native exposure. Continue it above its existing crop.
        paper = wallpaper('translations', 'Math')[EDGE:EDGE+count, :w].copy()
        paper *= (1.-.049*np.exp(-np.maximum(0., d)/3.))[..., None]
        face = np.full_like(tile, 254)
        anchor = headline(edit, translated)
        first = max(0, offset)
        face[first:] = u8(anchor[first-offset:count-offset, :w])
        face[:, :42] = 254
        face[:, right-16:] = 254
        blend = np.clip(.5-d, 0., 1.)[..., None]
        patch = paper + (face-paper)*blend
        native = smooth((ty-EDGE-shift-14.)/13.)
        # Complete the buried edge with the archived exposure, feathering
        # to live rows before the calendar starts its animation.
        over(tile, patch, 1.-native)
    # Repaint the shadow under the real Translate control. The control
    # and the system row itself never move with the article.
    shade = np.exp(-np.arange(14, dtype='f')/3.)[:, None]
    dx = np.maximum(abs(x-389.5)-341.6, 0.)
    dst[:14] = u8(dst[:14]*(1.-.067*shade*np.exp(-dx/15.))[..., None])
    surface, h = bell(edit)
    over(dst[985-EDGE:], surface[:lower-985, :w], smooth((h[:lower-985]-1013.)/52.))


def moving_type(frame, x0, x1, begin, stop, gain=1.):
    """Use the remaining portion of the client fade below the glass."""
    if x1 <= x0 or gain <= .001:
        return
    y = np.arange(EDGE, stop, dtype='f')[:, None]
    x0 -= 9
    x1 += 8
    tile = frame[EDGE:stop, x0:x1]
    x = np.arange(x0, x1, dtype='f')[None, :]
    sides = smooth((x-x0)/10.)*smooth((x1-x)/10.)
    # White paper attenuates the clipped letter edges. The narrow right
    # edges of the native post and share icon stay in motion untouched.
    over(tile, np.float32([254., 254., 254.]),
         smooth((stop-y)/(stop-begin))*gain*sides)


def translate(edit, frame, i):
    edge = split(i)
    travel, shift = layout(i)
    if shift and edge:
        post(edit, frame, edge, i, travel, shift)
    if i <= 210:
        # The final English line stopped on the bar itself in the take.
        # Hide that line while the two moving reaction chips stay sharp.
        if 79 <= i <= 171:
            strip = frame[EDGE:409, 49:207].astype('f')
            blue = strip[..., 2]-strip[..., 0]
            ids = np.flatnonzero((blue > 13.).sum(axis=1) > 65)
            start = EDGE+int(ids[0]) if len(ids) else 357
            stop = max(EDGE, min(start-1, 345))
            moving_type(frame, 41, 649, min(stop-1, 303), stop)
        else:
            gain = smooth((travel-shift+19.)/24.) if shift else 1.
            moving_type(frame, 41, 649, 291, 333, gain)

    # Hide the next line of the translated article while the promo is
    # stationary. Otherwise, the first half crosses the lower control.
    if 202 < i < 260 and edge > 34:
        area = frame[1005:1066, 33:min(643, edge)]
        y = np.arange(1005, 1066, dtype='f')[:, None]
        gain = smooth((i-202.)/8.)*smooth((y-1004.)/20.)
        fade = smooth((1059.-y)/49.)[..., None]
        cover = np.float32(254.)*fade+bell(edit)[0][20:81, 33:min(643, edge)]*(1.-fade)
        over(area, cover, gain)
    if 240 <= i <= 286:
        reply(edit, frame, edge, i)
    # Suppress the very wide native scroll marker, as on the first
    # page. Its repeated flashes also land above the language picker.
    if 259 <= i <= 509:
        x = edge+771
        frame[286:1086, x:] = u8(wallpaper('translations', 'Valentine')[286:1086, 771:780-edge])
    if edge > 771 and i >= 510:
        frame[286:1066, 771:edge] = u8(wallpaper('translations', 'Math')[286:1066, 771:edge])
    if 255 <= i <= 286:
        # During the downward fling a strip of the previous chat row
        # can escape underneath the composer. Use the unobstructed,
        # stationary composer from this exact page.
        offset = edge
        view = frame[1060:, offset:]
        clean = edit.still(296)[1060:, :780-offset]
        over(view, clean, np.asarray(smooth((i-255.)/6.)*smooth((286.-i)/4.)))
        if 267 <= i <= 279:
            # The last avatar and its bubble clear the input together.
            paper = wallpaper('translations', 'Valentine')
            y = np.arange(996, 1067, dtype='f')[:, None]
            mix = smooth((i-267.)/5.)*smooth((279.-i)/2.)*smooth((y-1010.)/46.)
            over(frame[996:1067], paper[996:1067], mix)
    if i < 210 or 239 < i < 286:
        # The last scanline of the translated title belongs to the glass.
        # Suppress any single-row text fragments on that shared boundary.
        frame[283, 41:739] = frame[282, 41:739]
    return frame


# Original Y of the second message, determined from its three unchanged
# lines. The first part of this quote was covered for the entire entrance.
OLD = (345, 311, 278, 253, 227, 207, 199, 188, 180, 173, 171, 171, 171, 171,
       171, 171, 171, 171, 171, 171, 171, 171, 172, 174, 180, 189, 201, 213,
       231, 254, 273, 301, 325, 351, 375, 397, 418, 435, 448, 461, 469, 475, 477)
NEW = (345, 323, 310, 302, 298, 296, 295, 295)


def reply(edit, frame, edge, i):
    # The group arrives with its leading post clear of Translate.
    # Use the real high-resolution text rendered just after the scroll.
    stamp = edit.still(296)
    page = frame[:, edge:]
    width = page.shape[1]
    bg = wallpaper('translations', 'Valentine')[:, :width]
    if i < 244:
        original = pos = (592, 501, 439, 393)[i-240]
    else:
        original = OLD[i-244]
        pos = NEW[i-244] if i < 252 else round(295.+183.*smooth((i-266.)/21.))
    bottom = original+268
    shift = pos-original
    crop = page[EDGE:bottom+5].copy()
    # Preserve the full 60 fps dragon, sparks and motion streaks. Its
    # surrounding transparent padding can be compressed independently
    # of its animation. Keep space for Zhao's message and the composer.
    if i >= 248:
        dz = round(55.*smooth((i-247.)/6.)*smooth((279.-i)/10.))
        if dz and width > 118:
            a, b = bottom+10, min(bottom+417-dz, 1060-dz)
            tile = page[a:b, 118:]
            paper = bg[a:b, 118:]
            diff = np.max(abs(tile.astype('f')-paper), axis=2)
            mask = smooth((cv.dilate(diff, np.ones((3,3), 'u1'))-6.)/14.)
            mask *= smooth((np.arange(b-a, dtype='f')[:, None])/6.)
            transfer = tile.copy()
            over(tile, paper, mask)
            over(page[a+dz:b+dz, 118:], transfer, mask)
    # Relocate the two contiguous bubbles together. Restore just the
    # revealed wallpaper in the gap above the first visible message.
    y0 = 478-pos
    n = pos-4-EDGE if i < 244 else pos+271-EDGE
    view = page[EDGE:EDGE+n]
    body = stamp[EDGE+y0:EDGE+y0+n, :width].copy()
    # Transfer the dog's live TGS frame from the moving message.
    # Match the outer white margins to avoid a shifted wallpaper edge.
    if width > 445 and i >= 244:
        x = slice(445, min(508, width))
        low = pos+201-EDGE
        body[low:low+57, x] = crop[low-shift:low-shift+57, x]
    dy = np.arange(EDGE, EDGE+n, dtype='f')[:, None]
    # The previous reply becomes visible only as the page rolls back.
    backing = bg[EDGE:EDGE+n]
    diff = np.max(abs(body.astype('f')-bg[EDGE+y0:EDGE+y0+n]), axis=2)
    alpha = smooth((cv.dilate(diff, np.ones((3,3), 'u1'))-5.)/17.)
    if i < 246:
        appear = smooth((dy-284.)/55.)*smooth((246.-i)/4.)
        appear *= smooth((dy+y0-285.)/5.)
    else:
        appear = smooth((dy-284.)/55.)*smooth((pos-300.)/64.)
    appear += (1.-appear)*smooth((i-280.)/6.)
    alpha *= np.where(dy < pos-6., appear, 1.)
    view[:] = u8(backing)
    over(view, body, alpha)
