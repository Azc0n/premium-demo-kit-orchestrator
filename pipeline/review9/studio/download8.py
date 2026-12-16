"""Keep both captured download cards clear of the translucent conversation bar."""
from functools import lru_cache

import cv2 as cv
import numpy as np

from common import PROJ, blit, soft


@lru_cache(maxsize=1)
def _ios_paper(src, crop):
    # At 281 both messages have cleared the title, before the next sticker.
    return src.frame(crop, 281)[330:382].copy()


def adjust_ios(src, geo, i, f):
    if 46 < i < 127 or 264 < i < 520:
        return f
    # Follow the bottom of the previous attachment through the bounce of the
    # next one. The new card's top edge remains in the original pixel grid.
    lower, opacity = 365, 1.
    if 40 <= i <= 46:
        lower = (364, 364, 363, 361, 359, 356, 354)[i - 40]
        opacity = soft((47 - i) / 3.)
    elif 127 <= i <= 132:
        lower = (353, 356, 359, 363, 364, 365)[i - 127]
        opacity = soft((i - 126) / 3.)
    elif 261 <= i <= 264:
        lower = (364, 363, 357, 352)[i - 261]
        if i == 264:
            opacity = .32
    elif 520 <= i <= 523:
        lower = (382, 378, 372, 367)[i - 520]
        opacity = soft((i - 519.4) / 3.6)
    y, x = np.ogrid[330:382, :f.shape[1]]
    mask = soft((y - 330) / 12.) * soft((lower - y) / 4.)
    mask = mask * soft((1034 - x) / 19.) * soft(x / 14.)
    blit(f[330:382], _ios_paper(src, geo.crop), opacity * mask.astype('f'))
    return f


@lru_cache(maxsize=1)
def _paper():
    # Same Gaming.png and centre crop as the emulator's 402 pt viewport.
    original = PROJ / 'pipeline/assets/wallpapers/Gaming.png'
    bg = cv.cvtColor(cv.imread(str(original)), cv.COLOR_BGR2RGB)
    return cv.resize(bg, (782, 1696), interpolation=cv.INTER_LINEAR)[:1170, 1:781]


@lru_cache(maxsize=1)
def _cycle(src):
    # The synchronized 180-frame DMJDuckX2 005 loop is entirely visible in
    # the first scroll position, including the top of the windscreen.
    return tuple(src.frames((360, 545, 384, 384), 0, 180))


def _matte(frame):
    # Extract the actual rendered sticker over its known wallpaper, retaining
    # anti-aliasing and transparency in the driver's windscreen.
    bg = _paper()[545:929, 360:744]
    distance = cv.absdiff(bg, frame).max(axis=2)
    mask = np.uint8(distance > 20)
    mask[277:298, 17:363] = 1  # Silver bumper crosses a grey part of Gaming.
    shape = cv.morphologyEx(mask, cv.MORPH_CLOSE, np.ones((3, 3), 'uint8'))
    _, labels, stats, _ = cv.connectedComponentsWithStats(shape)
    shape *= np.uint8(stats[labels, 4] > 500)
    _, labels, stats, _ = cv.connectedComponentsWithStats(1 - shape)
    shape |= np.uint8(stats[labels, 4] < 26)
    core = cv.erode(shape, np.ones((5, 5), 'uint8'))
    _, index = cv.distanceTransformWithLabels(
        1 - core, cv.DIST_L2, 5, labelType=cv.DIST_LABEL_PIXEL)
    direction = frame[core > 0][index - 1].astype('f') - bg
    delta = frame.astype('f') - bg
    norm = (direction * direction).sum(axis=2)
    alpha = np.clip((direction * delta).sum(axis=2) / (norm + 1.e-5), 0., 1.)
    alpha = np.maximum(alpha, np.clip((distance.astype('f') - 16.) / 100., 0., 1.))
    alpha[core > 0] = 1.
    alpha[cv.dilate(shape, np.ones((3, 3), 'uint8')) == 0] = 0.
    alpha[(shape == 0) & (distance < 8)] = 0.
    opacity = alpha[:, :, None]
    premultiplied = np.clip(frame - bg * (1. - opacity), 0., 255. * opacity)
    return np.dstack([premultiplied, alpha])


# Native y origin of the sticker during the two scrolls, from the wheels.
_ENTRY = (530, 509, 488, 465, 446, 429, 410, 390, 374, 357, 337, 321,
          306, 290, 275, 262, 249, 235, 220, 210, 198, 187, 176, 166,
          158, 150, 142, 137, 132, 128, 126, 125)
_EXIT = (114, 86, 45, -2, -57, -119)


def _car(src, i, f):
    origin = _EXIT[i - 507] if i >= 507 else _ENTRY[min(i - 270, len(_ENTRY) - 1)]
    fraction = float(soft((530. - origin) / 405.))
    # Allow the full roof to settle between the header and the PDF. Keep
    # the right edge anchored while the sticker eases into the smaller space.
    side = 384. - 40. * fraction
    top = origin + 81. * fraction
    x0 = 350
    y0 = max(208, origin + 8)
    y1 = origin + 410
    row = f[y0:y1, x0:752]
    page = _paper()[y0:y1, x0:752]
    scale = side / 384.
    shift = (scale - 1.) * .5
    affine = np.float32([[scale, 0., 744 - side - x0 + shift],
                         [0., scale, top - y0 + shift]])
    shot = _matte(_cycle(src)[(i + 1) % 180])
    moving = cv.warpAffine(shot, affine, (row.shape[1], row.shape[0]), flags=cv.INTER_CUBIC)
    a = np.clip(moving[:, :, 3:], 0., 1.)
    ink = np.clip(moving[:, :, :3], 0., 255. * a)
    row[:] = np.uint8(.5 + page * (1. - a) + ink)


def adjust_android(src, geo, i, f):
    if 270 <= i <= 512:
        _car(src, i, f)
    bg = _paper()
    # The transient system scroll bar stays in this empty margin.
    f[210:, 770:] = bg[210:, 770:]
    last = 288 if 527 <= i <= 531 else 268
    y = np.arange(207, last, dtype='f')
    if i < 270 or i >= 532:
        # The previous cell ends here. During the native zoom the next
        # document reaches slightly higher under the glass.
        zoom = soft((i - 41.) / 14.) * soft((131. - i) / 12.)
        edge = 216.7 - zoom * 1.5
        alpha = soft((y - 207.) / 3.) * soft((edge + 2. - y) / 3.)
    else:
        # The conversation bar has a feathered edge in screen coordinates.
        # Soften moving details behind the rim before they disappear. Narrow
        # the falloff at both ends so the stationary ZIP has a crisp border.
        ramp = soft((i - 269.) / 5.) * soft((532. - i) / 5.)
        stem = 210. + max(0., i - 528.) * 2.8
        end = 226. + 31. * ramp - max(0., i - 529.) * 1.3
        end = max(end, stem + 2.)
        alpha = soft((y - 207.) / 3.) * soft((end - y) / (end - stem))
        rolling = f[207:last]
        haze = cv.GaussianBlur(f[207:last + 24], (31, 31), 6.)[:len(y)]
        weight = ramp * soft((y - 207.) / 4.) * soft((end - 2. - y) / 37.)
        blit(rolling, haze, weight[:, None])
        if 527 <= i <= 531:
            # The black video and its white rim pass under the title before
            # the ZIP card. Fade just that departing cell into the wallpaper.
            bottom = (286, 264, 248, 234, 224)[i - 527]
            opacity = soft((i - 526.) / 5.)
            departing = opacity * soft((bottom - y) / 3.) * soft((y - 207.) / 3.)
            alpha += (1. - alpha) * departing
    blit(f[207:last], bg[207:last], alpha[:, None])
    return f
