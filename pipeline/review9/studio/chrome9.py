"""Keep the recorded status glyphs legible on dimmed sheets and profiles."""
import numpy as np
import cv2 as cv


def dark_android(image, plate):
    # Android renders the clock and system icons in the same positions
    # throughout this AVD take. Measure coverage on the plain chat list.
    for lo, hi in [(51, 126), (665, 732)]:
        ink = plate[34:66, lo:hi]
        alpha = np.clip((254. - ink.astype('f').mean(2)) / 155., 0., 1.)
        patch = image[34:66, lo:hi]
        t = (np.arange(32, dtype='f')[:, None, None] + 1.) / 33.
        surface = (1. - t) * image[33:34, lo:hi] + t * image[66:67, lo:hi]
        # The list itself already has the correct ink. Preserve the moving
        # edge of the list as it passes beneath individual status glyphs.
        dark = surface * (1. - .82 * alpha[:, :, None])
        result = np.where((surface.min(2) > 225.)[:, :, None], ink, dark)
        mask = cv.dilate(np.uint8(alpha > .06), np.ones((3, 3), 'u1')).astype(bool)
        patch[mask] = np.rint(result[mask]).clip(0, 255).astype('u1')


def light_ios(edit, image, i):
    # Use the same clock, signal, Wi-Fi and charge level as in the take,
    # including edge coverage. Keep the coloured wallpaper at the edges.
    if not hasattr(edit, '_status_coverage'):
        source = edit.still(650 if edit.name == 'gifts' else 0)
        edit._status_coverage = []
        for a, b in [(180,305), (820,905), (907,989), (990,1090)]:
            flat = source[69:126, a:b].astype('f')
            t = np.linspace(0., 1., len(flat), dtype='f')[:, None, None]
            tone = (1. - t) * flat[:4].mean(0) + t * flat[-4:].mean(0)
            alpha = np.clip((.968 - (flat / np.maximum(tone, 1.)).mean(2)) / .968, 0., 1.)
            assert np.count_nonzero(alpha > .96) > 16
            edit._status_coverage.append((a, b, alpha))
    for j, (a, b, alpha) in enumerate(edit._status_coverage):
        if edit.name == "gifts" and 1108 <= i < (1108,1113,1115,1117)[j]:
            continue
        piece = image[69:126, a:b]
        level = np.median(piece[alpha > .96])
        piece[:] = np.rint(piece + (254. - level) * alpha[:, :, None]).clip(0, 255).astype('u1')
