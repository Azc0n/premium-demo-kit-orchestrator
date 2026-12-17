"""The display corners of the delivered phones, for pictures of their screens.

A screenshot keeps the curve of the device's own corner at its own scale.
The viewfinder around it follows the same curve at a constant distance.
"""
import numpy as np
from PIL import Image


def load(mask, width):
    """Opacity of the upper left screen corner in a bezel PNG, for a screen `width` px wide."""
    bezel = Image.open(mask).convert('RGBA').getchannel('A')
    side = round(bezel.width * .2)
    tile = Image.eval(bezel.crop((0, 0, side, side)), lambda a: 255 - a)
    return tile, side / bezel.width * width


def card(corner, cw, ch, width):
    """Mask of a whole screen reduced from `width` to `cw` px."""
    tile, side = corner
    result = Image.new('L', (cw, ch), 255)
    n = max(2, round(side * cw / width))
    tile = tile.resize((n, n), Image.LANCZOS)
    for turn, at in ((None, (0, 0)), (Image.FLIP_LEFT_RIGHT, (cw - n, 0)),
                     (Image.FLIP_TOP_BOTTOM, (0, ch - n)), (Image.ROTATE_180, (cw - n, ch - n))):
        result.paste(tile if turn is None else tile.transpose(turn), at)
    return result


def contour(shape):
    """Subpixel outline of a card mask, from the coverage along its rows and columns."""
    cover = np.asarray(shape, 'f') / 255.
    cw, ch = shape.size
    n = int(np.argmax(cover[0] > .998)) + 2
    tile = cover[:n, :n]
    top, left = n - tile.sum(0), n - tile.sum(1)
    # Take each half of the curve from the direction it crosses at a steep angle.
    across = [(i + .5, top[i]) for i in range(n) if top[i] <= i + .5]
    down = [(left[i], i + .5) for i in range(n) if left[i] < i + .5]
    corner = np.float32([(0., n)] + down[::-1] + across + [(n, 0.)])
    right = np.float32([(cw, 0.)]) + corner[::-1] * np.float32([(-1., 1.)])
    upper = np.vstack((corner, right))
    lower = upper[::-1] * np.float32([(1., -1.)]) + np.float32([(0., ch)])
    return np.vstack((upper, lower)), n


def viewfinder(shape, pad, k, side, weight=3., reach=51., centre=26.):
    """Strokes 13 px outside the contour of a card mask.

    `reach` is the straight part after the curve, `centre` half the mark in
    the middle of the top edge, `side` the start of the two lateral marks.
    """
    import cv2
    ss = 4
    cw, ch = shape.size
    points, curve = contour(shape)
    field = np.full(((ch + 2 * pad) * ss, (cw + 2 * pad) * ss), 255, np.uint8)
    cv2.fillPoly(field, [np.int32(np.rint(((points + pad) * ss - .5) * 16))], 0, shift=4)
    away = cv2.distanceTransform(field, cv2.DIST_L2, cv2.DIST_MASK_PRECISE) / ss
    half = max(2., round(weight * k)) / 2.
    end = curve + reach * k
    stroke = np.clip((half - np.abs(away - int(13 * k) + half)) * ss + .5, 0., 1.)
    y, x = np.ogrid[:field.shape[0], :field.shape[1]]
    x, y = (x + .5) / ss - pad, (y + .5) / ss - pad
    edge, middle = np.minimum(x, cw - x), np.abs(x - cw / 2.)
    level = np.where((edge < end) & (y < end), 178., 0.)
    level = np.where((middle < centre * k) & (y < 0), 185., level)
    level = np.where((edge < 0) & (y >= side) & (y < side + 70. * k), 165., level)
    strokes = Image.fromarray(np.uint8(np.rint(stroke * level)))
    return strokes.resize((cw + 2 * pad, ch + 2 * pad), Image.LANCZOS)
