"""Keep Android's live list layer and protect only system icons.

All source captures have 402 dp width and a 780 px master. Status text
and radio icons are screen-fixed. The app has already applied its own
gradient to the list. No static plate or full-width blur is needed.
"""
from functools import lru_cache
import cv2 as cv
import numpy as np


@lru_cache(maxsize=1)
def falloff():
    # A feathered halo around the two native mark groups. Its support
    # ends above the floating toolbar, including on the outside corners.
    y, x = np.ogrid[:99, :172]
    d = np.hypot(np.maximum(abs(x-86.)-36., 0.), y-49.)
    t = np.clip((46.-d) / 33., 0., 1.)
    return (t*t*(3.-2.*t)).astype('f')


def protect(frame, light, strength=1.):
    """Provide local contrast for the captured glyphs over moving history."""
    if strength <= 0:
        return frame
    for x in (3, 608):
        tile = frame[:99, x:x+172]
        # Android's status glyphs are white or dark neutral. Retain their
        # actual ink, with soft transitions through antialiased pixels.
        lo, hi = tile.min(2).astype('f'), tile.max(2).astype('f')
        if light:
            keep = np.clip((lo-201.)/47., 0., 1.)
        else:
            keep = np.clip((142.-hi)/70., 0., 1.)
        keep[:29] = keep[72:] = 0.
        # Exclude the ink itself from the adjacent background average.
        # Otherwise a flat wallpaper gets a visible halo around the clock.
        extent = cv.dilate(keep, np.ones((3, 3), 'u1'))
        weight = 1. - extent
        blur = lambda a: cv.GaussianBlur(a, (31,31), 6.)
        ambient = blur(tile * weight[...,None]) / np.maximum(blur(weight), .01)[...,None]
        contour = cv.GaussianBlur(keep, (11,11), 1.8)
        alpha = (strength * falloff() * (1.-.20*keep-.80*extent))[...,None]
        dst = tile + .86 * (ambient - tile)
        # A tiny soft contour follows actual system ink, never a bar.
        dst += ((0. if light else 255.) - dst) * (.52 if light else .17) * contour[...,None]
        tile[:] = np.uint8(np.clip(tile+(dst-tile)*alpha+.5, 0., 255.))
    return frame
