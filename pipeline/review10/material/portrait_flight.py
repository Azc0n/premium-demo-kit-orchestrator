"""Rigid registration of the actual flying portrait and its two backing views."""
from functools import lru_cache

import cv2 as cv
import numpy as np


# The portrait is a separate view. Several native refreshes repeated its
# pose even while the navigation transition and the video progressed. These
# are its measured centres and radii in the original 3× screen capture.
POSES = np.float32([
    (132.34, 1052.50, 113.2), (132.34, 1052.50, 113.2), (132.34, 1052.50, 113.2),
    (252.86, 1014.24, 111.), (294.78, 998.77, 110.), (338.96, 981.36, 108.9),
    (385.77, 961.51, 107.6), (435., 939.07, 106.3), (434.77, 938.76, 106.1),
    (484.85, 913.54, 104.4), (535.48, 885.84, 102.4), (586.26, 855.65, 100.1),
    (635.84, 822.96, 97.8), (684.34, 787.99, 95.2), (731.06, 751.20, 92.5),
    (731.03, 751.14, 92.5), (775.60, 712.37, 89.4), (817.67, 672.37, 86.3),
    (857.02, 631.24, 83.2), (857.03, 631.18, 83.2), (893.35, 589.66, 80.),
    (956.69, 506.99, 73.9), (983.57, 466.54, 70.9), (1007.43, 428.5, 68.1),
    (1027.88, 391.68, 65.6), (1045.6, 357.8, 63.4), (1071.75, 302.89, 59.5),
    (1071.82, 303.14, 59.7), (1080.80, 282.95, 58.6), (1086.91, 268.62, 58.),
    (1091., 263., 59.), (1092., 262., 59.)
])
LIST = [0, 0, -3, -53, -97, -141, -175, -208, -237, -259, -279, -296, -310]
CHAT = [1206, 1206, 1198, 1030, 883, 735, 621, 514, 417, 342, 274, 219, 173,
        135, 107, 86, 69, 55, 44, 35, 28, 19, 13, 10, 6, 4, 3, 2, 1, 1, 0, 0]
TARGET = cv.GaussianBlur(POSES, (1, 11), 1.66, borderType=cv.BORDER_REPLICATE)


def ease(t):
    u = np.clip(t, 0., 1.)
    return u*u*(3.-2.*u)


@lru_cache(1)
def grounds(still):
    # The video floats over a translating list and an independently
    # translating chat. Use each at its actual unoccluded position.
    rows = still(0).copy()
    rows[930:1168, :252] = rows[930:1168, 252:253]
    # Read the native shadow attenuation on the unobstructed near side
    # of the enlarged portrait. The ambient shadow is a separate layer.
    frame = still(121)
    attenuation = []
    for d in range(121, 198):
        patch = frame[1058:1064, 132+d:134+d].mean()
        attenuation.append(float(np.clip(patch/254., .84, 1.)))
    attenuation = np.maximum.accumulate(attenuation)
    return rows, still(161), still(144), attenuation


def restore(still, i, f):
    if not 121 <= i <= 148:
        return f
    n = i-121
    rows, chat, landing, shadow = grounds(still)
    cx, cy, r = POSES[n]
    x, y, rad = TARGET[n]
    lo = max(0, int(min(cx-r, x-rad))-75)
    hi = min(f.shape[1], int(max(cx+r, x+rad))+76)
    top = max(0, int(min(cy-r, y-rad))-75)
    end = min(f.shape[0], int(max(cy+r, y+rad))+76)
    roi = f[top:end, lo:hi]
    yy, xx = np.ogrid[top:end, lo:hi]
    mask = ease((r+64.-np.hypot(xx-cx, yy-cy))/46.)
    # Centre and radius are the only quantities changed. The portrait's
    # expression and colour remain those of this exposure.
    ratio = rad / r
    matrix = np.float32([[ratio, 0., x-ratio*cx-lo], [0., ratio, y-ratio*cy-top]])
    moved = cv.warpAffine(f, matrix, (hi-lo, end-top), flags=cv.INTER_CUBIC)
    alpha = ease((rad-.2-np.hypot(xx-x, yy-y))/1.5)
    backing = np.empty_like(roi)
    split = int(np.clip(CHAT[n], lo, hi))
    if split > lo:
        start = lo-LIST[n]
        layer = rows[top:end, start:start+split-lo]
        # Retain the dimming of the list as it passes under the chat.
        level = np.median(f[1153:1170, :int(min(52,split))])
        if i <= 123:
            level = 254.
        level = float(np.clip(level, 228., 254.))
        backing[:, :split-lo] = cv.convertScaleAbs(layer, alpha=level/254.)
    if split < hi:
        start = split-CHAT[n]
        backing[:, split-lo:] = chat[top:end, start:start+hi-split]
        if i >= 145:
            # Empty native target well before the video lands.
            backing[:min(355, end)-top] = landing[top:min(355, end), lo:hi]
        if i <= 143:
            mask *= ease((yy-371.)/18.)
        if i >= 145:
            mask *= ease((yy-196.)/24.)
    # Follow the new pose with the measured shadow, restricted to the
    # same clean strip of chat and list. Preserve buttons and timeline.
    depth = np.hypot(xx-x, yy-y-15.) * 113.2/rad
    gain = np.interp(depth, np.arange(121, 198), shadow, right=1.)
    backing = np.rint(backing * gain[..., None]).astype('u1')
    # The separate views can meet between two source pixels. Keep the
    # original unobscured portions, including the live shadow.
    weight = mask.astype('f')
    cv.blendLinear(backing, roi, weight, 1.-weight, roi)
    weight = alpha.astype('f')
    cv.blendLinear(moved, roi, weight, 1.-weight, roi)
    return f
