"""Restore the Android client's localized online label across the profile palette."""
import cv2 as cv
import numpy as np

# Page coordinates at 780 x 1170. Allow room for dots above Persian letters,
# Korean ascenders, and the descenders of the Arabic and Latin scripts.
STATUS = np.s_[438:482, 303:477]
STOPS = (241, 285, 325, 371)


def coverage(shots):
    # The recorded label has only 7-18 levels of contrast. Isolate its
    # original antialiasing on four different backgrounds. The median
    # rejects compression noise, gradient bands and background decorations.
    layers = []
    kernel = np.ones((9, 9), np.uint8)
    for index in STOPS:
        luma = shots[index][STATUS].astype('f') @ np.float32([.2126, .7152, .0722])
        ink = luma - cv.morphologyEx(luma, cv.MORPH_OPEN, kernel)
        peak = np.percentile(ink, 99.8)
        if peak >= 4.:
            layers.append(ink / peak)
    if len(layers) < 3:
        raise ValueError('Missing Android profile status in the native recording')
    label = np.median(layers, axis=0)
    y, x = np.where(label > .5)
    if len(x) < 100 or x.min() == 0 or y.min() == 0 or x.max() == label.shape[1]-1 or y.max() == label.shape[0]-1:
        raise ValueError('Incomplete or unregistered Android profile status')
    return np.clip((label - .115) / .86, 0., 1.)[..., None]


def restore_status(shots, palette):
    # Apply once in page space, after recolouring and before the two
    # parallax moves. The glyphs travel and blend with the same page.
    alpha = .89 * coverage(shots)
    for index in palette.path:
        band = palette.surfaces[index][STATUS]
        band[:] = np.rint(band + (255. - band) * alpha)
    shots[241][STATUS] = palette.surfaces[palette.path[0]][STATUS]
