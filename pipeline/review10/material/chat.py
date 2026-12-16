"""Keep the departing Quick Replies bubble on the original chat paper."""
import cv2 as cv
import numpy as np


def ease(t):
    u = np.clip(t, 0., 1.)
    return u*u*(3.-2.*u)


def exit_chat(still, i, f):
    # On reset UIKit inserts the opening history *above* its starting point
    # and then moves it below the crop. Never expose this pre-roll. At 565
    # the actual entrance from below starts, with the live material on top.
    if not 552 <= i <= 561:
        return f
    # Top-to-bottom travel of the outgoing photo, measured at 3× from the
    # same uncovered detail inside it. Only its lower-left edge overlaps
    # the other take. No letter or image inside the bubble is resampled.
    shift = (0, 2, 9, 19, 35, 55, 81, 111, 146, 186)[i-552]
    before, after = still(551), still(562)
    top = 764
    y, x = np.ogrid[top:1809, :1206]
    bottom = 1622 - shift
    # The wallpaper is fixed in screen space. Use the unoccluded left
    # edge before reset and the newly revealed lower band after reset.
    plate = before[top:].copy()
    t = ease((y - 1400.) / 36.) * ease((x - 190.) / 66.)
    t += (1. - t) * ease((y - 1440.) / 36.)
    t *= 1. - ease((y - 1625.) / 25.) * ease((558. - i) / 6.)
    weight = np.broadcast_to(t, plate.shape[:2]).astype('f')
    cv.blendLinear(after[top:], plate, weight, 1. - weight, plate)
    # Maintain the genuine shadow and tail on the right edge. The clean
    # take only meets the bubble at its left edge and horizontal baseline.
    dx = np.maximum(318. - x, 0.)
    dy = np.maximum(y + .5 - (bottom - 48.), 0.)
    distance = np.hypot(dx - .5, dy) - 46.95
    coverage = ease((distance + .8) / 1.7) * ease((y - top) / 36.)
    coverage *= np.maximum(ease((1152. - x) / 16.), ease((y - 1623.) / 8.))
    if i >= 559:
        coverage *= ease((y - 1590.) / 36.)
    weight = coverage.astype('f')
    roi = f[top:]
    cv.blendLinear(plate, roi, weight, 1. - weight, roi)
    if i == 554:
        # The next outgoing caption peeks out below the real bubble tail.
        # Borrow that same tail from frame 551 with its measured 9 px travel.
        patch = f[1580:1639, 1096:]
        offset = before[1580+shift:1639+shift, 1096:]
        y, x = np.ogrid[1580:1639, 1096:1206]
        amount = ease((x - 1096.) / 12.) * ease((y - 1580.) / 14.) * ease((1639. - y) / 16.)
        amount = amount.astype('f')
        cv.blendLinear(offset, patch, amount, 1. - amount, patch)
    return f
