"""Move the native glass rail independently of the photo grid and file rows."""
import cv2 as cv
import numpy as np

# Measured on a 780 px-wide Simulator exposure.
NATIVE_X = 42
RADIUS = 61
REST_Y = 1006


def rail_top(frame):
    # Poll and Checklist share a baseline even when the attachment sheet
    # departs at a different frame after localization. Ignore text and the
    # animated selection lens, which crosses the first two tabs.
    marks = frame[1004:1165, 436:630].max(2) < 82
    rows = np.flatnonzero((marks[:, :76].sum(1) > 15) & (marks[:, 118:].sum(1) > 15))
    return max(REST_Y, int(rows[0]) + 1004 - 25) if rows.size else REST_Y


def eased(x):
    u = np.clip(x, 0., 1.)
    return u*u*(3.-2.*u)


def distance(x, y, width):
    cap = np.maximum(0., np.abs(x-(width-1)*.5) - (width*.5-NATIVE_X-RADIUS))
    return np.hypot(cap, y-RADIUS)


def protect(out, live):
    # The page slides behind the glass. A strip of the native tab bar is
    # visible in both donor pages and must not travel with either list.
    y, x = np.mgrid[1005:1039, :out.shape[1]].astype('f')
    d = distance(x, y-REST_Y, out.shape[1])
    band = out[1005:1039]
    alpha = eased((RADIUS + 2. - d) / 2.)[:, :, None]
    band[:] = np.rint(band + (live[1005:1039].astype('f')-band)*alpha)
    return out


def inset(frame, i, amount):
    if not 131 <= i <= 281:
        return
    p = eased((i-130.)/15.) * eased((282.-i)/12.)
    lift = float(p * amount)
    top = rail_top(frame)
    start = int(top-lift) - 2
    bottom = min(top + 2*RADIUS + 34, len(frame))
    width = frame.shape[1]
    y, x = np.mgrid[start:bottom, :width].astype('f')
    # One affine transform across the whole control and its live glass.
    sx = x + (x-(width-1)*.5) * lift / (width*.5-NATIVE_X-lift)
    d = np.minimum(distance(x, y-top, width), distance(sx, y+lift-top, width))
    # The upper contour meets moving type. Keep those scanlines at their
    # native origin. Fade the lower shadow only into the empty margin.
    upper = eased((RADIUS - .35 - d) / 1.2)
    lower = eased((RADIUS + 28. - d) / 24.)
    outside = np.minimum(x, width-1.-x)
    weight = upper + (lower-upper) * eased((y-top-8.)/30.)
    weight *= np.clip((outside-35.) / max(1., lift), 0., 1.)
    frame[start:bottom] = cv.remap(frame, x + (sx-x)*weight, y + lift*weight,
                                   cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)


def release_row(frame, i, held):
    """The source and the lifted selection must never own the same label."""
    # The pressed ZIP row is at rest in every language. Native UIKit can
    # release it up to two frames either side of the registered send. Use
    # its orange file glyph as the witness, not a language-specific delay.
    area = np.s_[627:719, 49:338]
    seal = frame[632:710, 54:133].astype('i2')
    visible = np.count_nonzero(seal[..., 0]-seal[..., 2] > 96) > 2500
    if i == 270 and not visible:
        frame[area] = held[area]
    elif i > 270 and visible:
        # Sample the empty trailing inset of this same white row. The
        # corner, divider, title above and the next row remain untouched.
        frame[area] = np.median(frame[640:703, 340:354], axis=(0, 1))
