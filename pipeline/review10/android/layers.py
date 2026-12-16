"""Shared colour and wallpaper operations, before final BT.709 encoding."""
from functools import lru_cache
from pathlib import Path
import os

import cv2 as cv
import numpy as np


def u8(x):
    return np.uint8(np.clip(x + .5, 0., 255.))


def smooth(x):
    t = np.clip(x, 0., 1.)
    return (3. - 2. * t) * t * t


def over(dst, src, alpha):
    dst[:] = u8(dst + (src.astype('f') - dst) * alpha[..., None])


def diffuse(image, sigma):
    h, w = image.shape[:2]
    scale = max(1, int(sigma / 3.3))
    small = cv.resize(image.astype('f'), (w // scale, h // scale), interpolation=cv.INTER_AREA)
    filtered = cv.GaussianBlur(small, (0, 0), sigma / scale)
    return cv.resize(filtered, (w, h), interpolation=cv.INTER_CUBIC)


def asset(clip, name):
    path = Path(os.environ['PW']) / 'pipeline/review5-android/clips' / clip / 'assets' / name
    return cv.cvtColor(cv.imread(str(path)), cv.COLOR_BGR2RGB)


@lru_cache(8)
def wallpaper(clip, name, offset=0):
    # Native centre crop of the user-provided 1179 x 2556 PNG on the
    # 402 x 874 dp device. The compact chat takes are 123 dp lower.
    source = asset(clip, 'review-bg/' + name + '.png')
    assert source.shape == (2556, 1179, 3)
    paper = cv.resize(source, (782, 1696), interpolation=cv.INTER_AREA)
    x = 0 if offset == 238 else 1
    return paper[offset:offset+1170, x:x+780].astype('f')
