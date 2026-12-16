"""Shared, uncropped native reaction burst over a 402-by-603 pt chat."""
from pathlib import Path
import cv2 as cv
import numpy as np

SOURCE = Path(__file__).resolve().parents[3]/'.local/review8/droid13/pre/thumb-burst'


def smooth(t):
    t = min(1., max(0., t))
    return t*t*(3.-2.*t)


def overlay(image, frame, center):
    """Apply in place on RGB pixels. Center is the thumb glyph in 402pt units."""
    age = frame-552
    if not 0 <= age < 40:
        return
    path = SOURCE/f'{age:03d}.png'
    tile = cv.imread(str(path), cv.IMREAD_UNCHANGED)
    if tile is None:
        raise FileNotFoundError(path)
    h, w = image.shape[:2]
    scale = w/402.
    cx, cy = center
    # The iOS incoming effect is mirrored. Its emitter sits at x=20.8%
    # in this orientation. Leave four points of canvas at all edges.
    diameter = min(152., 2.*(cy-4.), 2.*(h/scale-cy-4.),
                   (cx-4.)/.208, (398.-cx)/.792)
    size = round(scale*diameter)
    x, y = round(scale*cx-.208*size), round(scale*cy-.5*size)
    assert 0 <= x <= w-size and 0 <= y <= h-size
    tile = cv.cvtColor(tile[:, ::-1], cv.COLOR_BGRA2RGBA).astype('f')
    tile[:, :, 3] *= smooth((frame-550.)/4.)*smooth((592.-frame)/8.)/255.
    tile[:, :, :3] *= tile[:, :, 3:]
    tile = cv.resize(tile, (size,size), interpolation=cv.INTER_AREA if size < len(tile) else cv.INTER_LINEAR)
    area = image[y:y+size, x:x+size]
    area[:] = np.uint8(.5+area*(1.-tile[:,:,3:])+tile[:,:,:3])
