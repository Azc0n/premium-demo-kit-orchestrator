"""Track the two native sticker timestamps during both chat scrolls."""
import cv2 as cv
import numpy as np
from effect_glass import _rounded, _glass, _ease


def _chips(first):
    # Measure the actual 12/24-hour or translated clock including AM/PM.
    chips = []
    for x_end, y in ((493, 424), (486, 946)):
        strip = first[y-13:y+13, x_end-114:x_end+3]
        bright = np.where(strip.min(axis=2)>231)[1]
        if not len(bright):
            raise ValueError('Missing sticker timestamp on first frame')
        left = int(bright.min()) + x_end - 114
        x = left-11
        width = x_end+11-x
        if not 65 <= width <= 131:
            raise ValueError(('Unexpected sticker time width',width))
        template = first[y-12:y+12,left:x_end,1].copy()
        chips.append((x, left, x_end, template, _rounded(width, 32, 16)))
    return chips


def draw(editor, i, frame):
    if not hasattr(editor, 'time_chips'):
        editor.time_chips = _chips(frame if i == 0 else editor.still(0))
    if 141 <= i <= 327 or 624 <= i <= 959:
        return frame
    for x, left, end, template, mask in editor.time_chips:
        # Search only vertically. Scroll distance and message reflow are
        # language dependent. Reject occluded labels behind either menu.
        band = frame[158:1050,left:end,1]
        scores = cv.matchTemplate(band,template,cv.TM_CCOEFF_NORMED)[:,0]
        index = int(np.argmax(scores))
        if scores[index] < .57:
            continue
        y = index + 158 + 12
        roi = frame[y-16:y+16,x:x+mask.shape[1]]
        fill = np.median(roi[3:29:2,5:-5:2], axis=(0,1))
        # Leave the white type, its antialiasing and the thin bevel intact.
        _glass(roi,fill,float(_ease((scores[index]-.57)/.25)),mask)
    return frame
