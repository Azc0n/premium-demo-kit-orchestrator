"""Keep the native checklist sheet, extended under the system icons."""
import cv2 as cv
import numpy as np
import r8todo
from edits import ease
from layers import over
from walls6 import lift

# The compact capture window ends its sheet below the system bar. On a phone
# the expanded sheet continues to the top edge of the screen.
APPROACH = 160.
# The settled photo sheet, and its reviewed path from the bottom of the screen.
SHEET = 257
GALLERY = (1141, 1051, 916, 754, 626, 524, 444, 382, 337, 301, 276, 258, 247,
           241, 238, 237, 238, 240, 242, 245, 248, 251, 253, 255, 256, 257)


def gallery_top(e, f):
    """Upper edge of the photo sheet on this exposure, from its own settled picture."""
    if not hasattr(e, 'gallery_strip'):
        e.gallery_strip = cv.cvtColor(e.still(76)[SHEET:SHEET+84, 40:740], cv.COLOR_RGB2GRAY)
    page = cv.cvtColor(f[SHEET-30:, 40:740], cv.COLOR_RGB2GRAY)
    _, score, _, (_, y) = cv.minMaxLoc(cv.matchTemplate(page, e.gallery_strip, cv.TM_CCOEFF_NORMED))
    return y+SHEET-30 if score > .8 else None


def ink(e, f):
    """Hold the dark system icons of the open picker over the live wallpaper."""
    reference = e.still(76)
    band = np.s_[3:17, :7]
    gain = float(f[band].mean()/reference[band].mean())
    for a, b in ((43, 139), (648, 749)):
        area = np.s_[22:77, a:b]
        over(f[area], reference[area].astype('f')*gain, np.clip(3.*r8todo.glyphs(e)[area], 0., 1.))
    return f


def edge(f):
    """First row of the opaque gray sheet in the middle of the screen, or None."""
    strip = f[:260, 300:480].astype('i2')
    flat = (strip.min(2) > 224) & (np.ptp(strip, axis=2) < 6)
    rows = flat.mean(1) > .55
    for y in np.flatnonzero(rows):
        if rows[y:y+9].all():
            return int(y)
    return None


def extend(e, f, y, rest, rising):
    """Raise the sheet by the missing part of the system bar as it approaches the top."""
    rise = rest*np.clip((APPROACH-y)/(APPROACH-rest), 0., 1.)
    if rise < .5 and not rising:
        return f
    top = y-rise
    radius = 42.*ease(top/90.)
    stop = y+44
    paper = np.median(f[y+3:y+9, 300:480], axis=(0, 1)).astype('f')
    # Rows of the native sheet keep their own contents. Only the two gaps
    # outside its rounded corners still show the chat.
    own = np.abs(f[y+2:stop].astype('f')-paper).max(2) < 5.
    left = np.where(own[:, :44].any(1), own[:, :44].argmax(1), 0)
    right = np.where(own[:, -44:].any(1), own[:, :-45:-1].argmax(1), 0)
    x = np.arange(780)
    gap = np.ones((stop, 780), bool)
    gap[y+2:] = (x < left[:, None]+2*(left > 0)[:, None]) | (779-x < right[:, None]+2*(right > 0)[:, None])
    yy, xx = np.ogrid[:stop, :780]
    yy, xx = yy.astype('f')+.5, xx.astype('f')+.5
    corner = np.hypot(np.maximum(radius-np.minimum(xx, 780.-xx), 0.), np.maximum(top+radius-yy, 0.))
    cover = (np.clip(radius+.5-corner, 0., 1.) if radius > .5 else 1.)*np.clip(yy-top+.5, 0., 1.)*gap
    if rising:
        # The client fades in a square title bar behind the rounded sheet.
        # Show the chat itself in the two corners, from the resting sheet.
        rows = slice(y-2, min(stop, 240))
        outside = (np.clip(corner-radius+.5, 0., 1.) if radius > .5 else np.zeros_like(corner))[rows, :, None]
        f[rows] = np.uint8(.5+f[rows]+(e.still(100)[rows].astype('f')-f[rows])*outside)
    sheet = np.broadcast_to(paper, (stop, 780, 3)).copy()
    sheet[:87] *= 1.-.72*r8todo.glyphs(e)[:min(87, stop), :, None]
    area = f[:stop]
    area[:] = np.uint8(.5+area+(sheet-area)*cover[..., None])
    return f


def draw(e, i, f):
    if not hasattr(e, 'sheet_rest'):
        e.prefetch([0, 76, 100, 180])
        e.sheet_rest = edge(e.still(180))
        if e.sheet_rest is None or e.sheet_rest > 70:
            raise ValueError(('expanded checklist', e.code, e.sheet_rest))
        # The sheet leaves once. Afterwards the same rows hold the light
        # title of the chat.
        rows = [edge(frame) for frame in e.src.frames(e.geo.crop, 240, 11)]
        e.sheet_left = 240+next(k for k, y in enumerate(rows) if y is None or y >= APPROACH)
        print('CHECKLIST SHEET', e.code, e.sheet_rest, e.sheet_left, flush=True)
    if 31 <= i < 81:
        # A slow disk delays the thumbnails. Keep the loaded grid on the
        # reviewed curve, and never below the native sheet.
        native = gallery_top(e, f)
        if native is not None or i > 34:
            top = min(GALLERY[min(25, i-31)], native or 1170)
            f = lift(f, e.still(76), top*402/780, SHEET*402/780)
    y = edge(f) if 96 <= i < e.sheet_left else None
    if y is None or y > 87:
        f = ink(e, f)
    if y is not None and y < (206 if i < 200 else APPROACH):
        f = extend(e, f, y, e.sheet_rest, i < 200)
    return f
