"""Timed changes to the native AI result label, using the text from its own take."""
import cv2 as cv
import numpy as np
from common import soft, mix

# At capture resolution. A row in this table gives the stable frames on each
# side, the top of the line, then the boundaries of the affected word before
# and after correction. Skip unchanged prefixes and retain the live chrome.
WORDS = (
    (728, 740, 1281, 278, 340, 402, 1024),
    (742, 754, 1281, 610, 678, 694, 1024),
    (756, 768, 1350,  86, 267, 273, 1070),
    (771, 783, 1350, 367, 567, 567, 1070),
    (785, 798, 1350, 608, 740, 780, 1070),
    (798, 810, 1418,  86, 221, 252,  708),
)


def move(pixels, x, y=0., width=None):
    h, w = pixels.shape[:2]
    if width is None:
        width = w
    return cv.warpAffine(pixels, np.float32([[1., 0., x], [0., 1., y]]),
                         (width, h), flags=cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)


def correct(still, index, frame):
    # Each replacement used to clear the previous word first. On the final
    # line the system reported no intermediate layout at all. Keep a native
    # glyph visible throughout and allow the end of the line to make room.
    for first, last, y, left, before, after, right in WORDS:
        if not first < index < last:
            continue
        t = (index - first) / (last - first)
        space = soft(t / .88)
        release = soft((t - .02) / .46)
        arrive = soft((t - .46) / .40)
        old = still(first)[y:y+62, left:right]
        new = still(last)[y:y+62, left:right]
        row = frame[y:y+62, left:right]
        a, b = before - left, after - left
        row[:] = old[0, 0]
        shift = (b-a) * space
        # The corrected word and its blue underline rise together. Moving the
        # original and its neighbour independently avoids double lettering.
        part = move(old[:, :a], 0., -4. * release, b)
        focus = new[:, :b]
        if before != after:
            # Keep the reveal inside the space the suffix has already freed.
            width = min(b, a + shift + 1.)
            factor = width / b
            focus = cv.warpAffine(focus, np.float32([[factor, 0., 0.], [0., 1., 0.]]),
                                  (b, len(focus)), flags=cv.INTER_CUBIC,
                                  borderMode=cv.BORDER_REPLICATE)
        pose = move(focus, 0., 6. * (1. - soft(t / .85)))
        # Switch only the changed word at the low-contrast point. Neither
        # overlapping spellings nor a completely empty word are exposed.
        if t < .47:
            row[:, :b] = mix(row[:, :b], part, 1. - .67 * release)
        else:
            row[:, :b] = mix(row[:, :b], pose, .33 + .67 * arrive)
        tail = move(old[:, a:], shift, width=right-before)
        if t >= .74:
            # Native line layout aligns glyphs to thirds of a point. Restore
            # exact final kerning once the two positions are within a pixel.
            tail[:, b-a:] = mix(tail[:, b-a:], new[:, b:], soft((t-.74)/.26))
        begin = int(round(a + shift))
        row[:, begin:] = tail[:, begin-a:]
        break
    return frame


def emojify(still, index, frame):
    # The edited string contains a moon and sun. Open the word spacing on a
    # single curve before the actual TGS layers arrive. The second TGS was
    # clipped on its right edge for its first few frames.
    p = soft((index - 374.) / 11.)
    y1, y2 = 1409, 1481
    row = frame[y1:y2]
    before = still(374)[y1:y2]
    width = 868 - 374 + 12
    text = before[:, 283:283+width]
    sub = float(283 + 85 * p)
    x = int(sub)
    if index <= 380:
        row[:, 277:879] = before[0, 279]
    else:
        row[:, 351:879] = before[0, 279]
    if index >= 380 and index < 384:
        saved = row[:, 305:340].copy()
        row[:, 305:340] = before[0, 279]
        row[:, 305:340] = mix(row[:, 305:340], saved, soft((index-380)/4.))
    row[:, x:x+width] = move(text, sub-x)
    if 384 <= index < 392:
        # Delay exposure by a few ticks instead of displaying the cut edge.
        target = row[:, 877:968]
        full = still(392)[y1:y2, 877:968]
        scale = .19 + .81 * soft((index-384)/7.)
        affine = cv.getRotationMatrix2D((41., 36.), 0., scale)
        target[:] = cv.warpAffine(full, affine, (91, y2-y1), flags=cv.INTER_CUBIC,
                                  borderMode=cv.BORDER_REPLICATE)
    return frame


def edit(still, index, frame):
    if 376 <= index <= 391:
        return emojify(still, index, frame)
    if 728 < index < 810:
        return correct(still, index, frame)
    for opening in (180, 640):
        if opening - 4 < index < opening:
            # The first milky layer appeared at nearly full opacity on the
            # static composer. Introduce it gradually under the tap.
            box = np.s_[1440:1809, :]
            frame[box] = mix(frame[box], still(opening)[box],
                             soft((index - opening + 4.) / 4.))
    return frame
