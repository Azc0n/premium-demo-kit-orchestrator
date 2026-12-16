"""Frost the service date and round-video controls in Android Effects.

Input is RGB at the final 780 × 1170 crop, before the device bezel. The
native wallpaper pattern is baked into the fixed-opacity service fills.
Reconstruct the low-frequency colour only from pixels on the same plate.
"""
import cv2 as cv
import numpy as np


def _ease(x):
    t = np.clip(x, 0., 1.)
    return t * t * (3. - 2. * t)


def _glass(crop, tint, opacity, interior=1.):
    """Normalized masked convolution. Never sample text or another chip."""
    a = crop.astype(np.float32)
    red, green, blue = a.transpose(2, 0, 1)
    r, g, b = tint
    # White lettering, the arrow, clocks and crossing effects do not share
    # the chroma and luminance of the material behind them.
    distance = np.maximum(abs(green - red - (g - r)), abs(green - blue - (g - b)))
    hue = _ease((32. - distance) / 15.)
    light = _ease((green - g + 43.) / 17.) * _ease((g + 20. - green) / 10.)
    matte = hue * light * interior
    if matte.sum() < 55:
        return
    weights = matte[:, :, None]
    packed = np.concatenate((a * weights, weights), axis=2)
    # The small normalized surface is also stable when a sticker hides
    # most of the date for a few frames. Attenuate unsupported pixels.
    filtered = cv.GaussianBlur(packed, (49, 49), 9.)
    support = filtered[:, :, 3:]
    material = filtered[:, :, :3] / np.maximum(support, .01)
    alpha = weights * _ease(support / .28) * opacity
    crop[:] = np.rint(a + alpha * (material - a)).clip(0, 255).astype('u1')


def _service(frame, amount):
    # Date height is fixed. Its localized width and scroll trajectory are
    # not. Infer the moving band from native service-coloured pixels, even
    # with varying line wrapping or a partially overlapping effect.
    red, green, blue = frame[192:756, 295:485].astype('i2').transpose(2, 0, 1)
    valid = ((green > 84) & (green < 148) & (green - red > 26) &
             (green - blue > 6) & (blue - red > -6))
    counts = np.convolve(valid.sum(1), np.ones(43), mode='same')
    center = int(np.argmax(counts))
    if counts[center] < 130:
        return
    y = 192 + center
    _glass(frame[max(192, y - 27):y + 28, 295:485], (76, 124, 94), amount)


def _rounded(w, h, radius):
    y, x = np.mgrid[:h, :w].astype('f') + .5
    dx = np.maximum(abs(x - w / 2) - (w / 2 - radius), 0.)
    dy = np.maximum(abs(y - h / 2) - (h / 2 - radius), 0.)
    return _ease((radius - np.hypot(dx, dy)) / 1.4)


_CHIPS = (
    (33, 735, _rounded(100, 34, 9), (96, 161, 151)),
    (375, 735, _rounded(108, 34, 9), (105, 160, 115)),
    (516, 716, _rounded(62, 62, 31), (87, 130, 80)),
)


def _round_video(frame, i):
    offset = 0
    if i <= 914:
        # The video rises above the composer at slightly different speeds.
        # Track the first visible row of the circular transcript button.
        red, green, blue = frame[711:800, 516:579].astype('i2').transpose(2, 0, 1)
        active = ((green > 90) & (green < 160) & (green - red > 28) &
                  (green - blue > 29))
        rows = np.flatnonzero(active.sum(1) >= 5)
        if not len(rows) or active.sum() < 90:
            return
        offset = max(0, 711 + int(rows[0]) - 716)
    # Retire the effect with the native disintegration animation.
    amount = float(_ease((1027 - i) / 12.))
    for x, top, mask, tint in _CHIPS:
        y = top + offset
        bottom = min(y + len(mask), 800)
        if bottom <= y:
            continue
        _glass(frame[y:bottom, x:x + mask.shape[1]], tint, amount, mask[:bottom - y])


def apply_frame(i, frame, lang):
    """Update one RGB frame in place at its original 60 fps timestamp."""
    if 605 <= i <= 903:
        _service(frame, float(_ease((i - 604) / 9.)))
    if 900 <= i <= 1026:
        _round_video(frame, i)
    return frame


def apply(seq, lang):
    """Reuse one registration for every locale. Keep all native timestamps."""
    for i, frame in enumerate(seq):
        yield apply_frame(i, frame, lang)


class StatusGlass:
    """Diffuse the moving chat through the status glass, retaining system ink."""
    MARKS = (np.s_[30:70, 43:139], np.s_[30:70, 657:733])

    def __init__(self, first):
        # Recover the alpha of the white clock and radio from the native
        # first frame. The layout can be mirrored or use a 24-hour clock.
        self.ink = []
        self.weight = np.ones((110, 780), 'f')
        for box in self.MARKS:
            low = first[box].min(2).astype('f')
            alpha = _ease((low-147.)/52.)
            alpha = cv.GaussianBlur(cv.dilate(alpha, np.ones((3, 3), 'u1')), (5, 5), .78)
            self.ink.append(alpha)
            self.weight[box] = 1. - cv.dilate(alpha, np.ones((5, 5), 'u1'))
        self.slope = (1. - _ease((np.arange(141, dtype='f')-93.)/48.))[:, None]

    def apply(self, i, f):
        if 67 <= i < 606:
            return
        strength = float(_ease((67.-i)/11. if i < 67 else (i-605.)/11.))
        # Normalize by the background-only coverage. Neither a bright clock
        # nor the floating toolbar can cast a smudge into the wallpaper.
        roi = f[:141]
        a = roi.astype('f')
        w = self.weight[:, :, None]
        reduced = cv.resize(np.concatenate((a[:110]*w, w), 2), (195, 28),
                            interpolation=cv.INTER_AREA)
        reduced = cv.GaussianBlur(reduced, (19, 19), 2.95)
        band = cv.resize(reduced[:, :, :3] / np.maximum(reduced[:, :, 3:], .01),
                         (780, 110), interpolation=cv.INTER_LINEAR)
        band = cv.copyMakeBorder(band, 0, 31, 0, 0, cv.BORDER_REPLICATE)
        mask = np.broadcast_to(self.slope, a.shape[:2]).copy()
        # Floating bar and the rainbow's foreground bubbles stay crisp.
        mask[110:] *= 1.-_ease((a[110:].min(2)-176.)/28.)
        if 892 <= i <= 948:
            # The rainbow bubbles are drawn *above* the status layer. Their
            # pastel highlights and coloured rims are not background text.
            r, g, b = cv.split(a)
            marks = np.uint8((a.min(2)>190.) | (b>g+15.) |
                             ((r>172.) & (r>g-18.)) | (b>219.))
            marks[110:] = 0
            close = cv.morphologyEx(marks, cv.MORPH_CLOSE, np.ones((9, 9), 'u1'))
            shapes, _ = cv.findContours(close, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
            cv.drawContours(marks, shapes, -1, 1, cv.FILLED)
            mask *= 1.-cv.GaussianBlur(cv.dilate(marks, np.ones((3, 3), 'u1')).astype('f'),
                                        (5, 5), 1.)
        for box, alpha in zip(self.MARKS, self.ink):
            mask[box] *= 1.-alpha
        roi[:] = np.rint(a + strength*mask[:, :, None]*(band-a)).clip(0, 255).astype('u1')
