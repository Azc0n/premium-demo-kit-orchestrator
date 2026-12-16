"""Ease the three live chat-list badge changes before the native iOS effects."""
from collections import deque
import cv2 as cv
import numpy as np


def anchor(frame, y):
    # Find the status after the localized name, excluding avatars and counters.
    strip = frame[y-23:y+23, 178:594].astype('i2')
    r, g, b = cv.split(strip)
    ink = np.uint8((b-r > 85) & (g-r > 50))
    _, _, regions, _ = cv.connectedComponentsWithStats(ink)
    icons = [(178+x+round(w/2), y) for x, _, w, h, a in regions[1:]
             if 21 <= w <= 34 and 21 <= h <= 34 and a > 160]
    if len(icons) != 1:
        raise ValueError(('missing iOS status star', y, icons))
    x, y = icons[0]
    return np.s_[y-23:y+23, x-21:x+21]


def ease(t):
    t = min(1., max(0., t))
    return t*t*(3.-2.*t)


def pose(icon, scale, opacity, bg):
    h, w = icon.shape[:2]
    m = cv.getRotationMatrix2D(((w-1)/2., (h-1)/2.), 0., scale)
    shrunk = cv.warpAffine(icon, m, (w, h), flags=cv.INTER_CUBIC, borderValue=bg)
    return (shrunk.astype('f') - bg) * opacity


def arrive(seq):
    # The native list settles at a slightly different tick in each take.
    # Keep all exposures, and use the first emoji pose from this very row.
    # The client's burst begins seven frames after the badge changes.
    wait = deque()
    rows = (642, 790, 938)
    changed = 0
    for i, frame in enumerate(seq):
        if i < 642 or i > 752:
            yield frame
            continue
        if i == 642:
            slots = [anchor(frame, y) for y in rows]
            stars = [frame[box].copy() for box in slots]
        if changed < len(slots):
            box = slots[changed]
            star = stars[changed]
            if cv.absdiff(frame[box], star).mean() > 5.:
                if len(wait) < 13:
                    raise ValueError(('unexpected early iOS status', i))
                icon = frame[box].copy()
                bg = tuple(float(v) for v in np.median(star[:, -2:], axis=(0, 1)))
                for n, buffered in enumerate(wait):
                    mix = ease((n-3)/4.)
                    out = 1.-.59*ease((n+1)/7.)
                    into = .41+.65*ease((n-3)/7.)-.06*ease((n-10)/3.)
                    old = pose(star, out, 1.-mix, bg)
                    new = pose(icon, into, mix, bg)
                    buffered[box] = np.uint8(np.clip(np.rint(old+new+bg), 0, 255))
                changed += 1
        wait.append(frame.copy())
        if len(wait) > 13:
            yield wait.popleft()
        if i == 752:
            if changed != len(slots):
                raise ValueError(('missing iOS status transition', changed))
            yield from wait
            wait.clear()
