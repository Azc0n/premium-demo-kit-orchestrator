"""Lower the open reaction picker clear of the camera, as one rounded pane.

The Pixel lays the picker over the status bar. Move its exact silhouette and
restore the header behind it from the same take. The pane's own shadow is cast
again at the new place. No pixel outside the silhouette travels with it.
"""
import cv2 as cv
import numpy as np

DROP = 48
REST = (38.6, 620.6, 61.7, 644.3, 15.)     # left, right, top, bottom, radius
# The compact row below never reaches into these rows, so one exposure before
# each opening holds the header, the status bar and the wallpaper around them.
PLATES = ((117, 340, 116), (626, 800, 625))
CLEAN = 196
SHADE = 14


def smooth(t):
    u = np.clip(t, 0., 1.)
    return u*u*(3.-2.*u)


def outside(shape, h, w=780):
    """Distance from every pixel to a rounded rectangle, negative inside."""
    left, right, top, bottom, radius = shape
    y, x = np.ogrid[:h, :w]
    x = x+.5
    y = y+.5
    dx = np.abs(x-(left+right)*.5)-(right-left)*.5+radius
    dy = np.abs(y-(top+bottom)*.5)-(bottom-top)*.5+radius
    far = np.hypot(np.maximum(dx, 0.), np.maximum(dy, 0.))
    return (far+np.minimum(np.maximum(dx, dy), 0.)-radius).astype('f')


def opening(f):
    """Measure the growing pane in the clear margin beside its first icon."""
    # The row of recent reactions is inside the pane from the first frame on.
    # Right-to-left menus grow from an edge further to the left.
    row = np.flatnonzero(f[243:261].min((0, 2)) > 196)
    if not len(row) or row[0] > 60:
        return None
    left, right = int(row[0]), int(row[-1]+1)
    if left >= 39:
        return REST
    edge = round(30+.84*(left-20))
    margin = f[:700, edge:edge+6].min((1, 2)) > 207
    runs = np.flatnonzero(np.diff(np.r_[0, margin.view('i1'), 0]))
    spans = [(int(a), int(b)) for a, b in zip(runs[::2], runs[1::2]) if b-a > 40 and a < 240]
    if not spans:
        return None
    top, bottom = max(spans, key=lambda s: s[1]-s[0])
    # The margin crosses both corners on the left. Past the corner, left of
    # the arrow, the same edge is higher. The difference gives the radius.
    sizes = np.arange(15., 46.5, .5)
    insets = sizes-np.sqrt(np.maximum(sizes**2-(sizes-(edge-left+.5))**2, 0.))
    clear = f[:216, right-72:right-66].min((1, 2)) > 207
    covered = np.flatnonzero(~clear)
    drop = top-int(covered[-1])-1 if len(covered) else 0
    k = int(np.argmin(abs(insets-drop))) if 0 < drop < 24 else 0
    inset = float(insets[k])
    return float(left), float(right), top-inset-.3, bottom+inset+.3, float(sizes[k])


def lower(e, i, f, shape=None):
    """Draw the pane DROP pixels lower, less while it is still rising."""
    tick = next(p for a, b, p in PLATES if a <= i <= b)
    plate = e.still(tick)
    shape = shape or REST
    left, right, top, bottom, radius = shape
    amount = float(smooth((175.-top)/(175.-REST[2])))
    dy = int(round(DROP*amount))
    if dy <= 0:
        return f
    size = min(1170, int(bottom)+dy+SHADE+2)
    moved = (left, right, top+dy, bottom+dy, radius)
    before, after = outside(shape, size), outside(moved, size)

    def shadow(d):
        return 1.-.085*np.exp(-np.maximum(d, 0.)/2.6)

    out = f[:size].astype('f')
    # Uncover the header where the pane and its shadow have left.
    gone = smooth((SHADE-before)/4.)
    gone[CLEAN:] = 0.
    if i >= PLATES[1][0]:
        # The rocket behind this header keeps the pose of the plate. A live
        # strip above the pane would not match it.
        gone[:int(top)+dy] = 1.
    out[:CLEAN] += (plate[:CLEAN].astype('f')-out[:CLEAN])*gone[:CLEAN, :, None]
    light = shadow(after)
    light[CLEAN:] /= np.where(before[CLEAN:] > 0, shadow(before[CLEAN:]), 1.)
    out *= light[..., None]
    pane = cv.warpAffine(f[:size], np.float32([[1, 0, 0], [0, 1, dy]]), (780, size), flags=cv.INTER_NEAREST,
                         borderMode=cv.BORDER_REPLICATE)
    cover = np.clip(.5-after, 0., 1.)[..., None]
    out += (pane-out)*cover
    f[:size] = np.uint8(np.clip(out+.5, 0., 255.))
    return f
