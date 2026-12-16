"""Select a native Photos exposure without the next sheet in the held grid."""
import numpy as np


SELECTOR_FRAMES = range(184, 193)


def selector_timing(seq):
    # The callback for the first tap can arrive a few refreshes early.
    # Use the last settled exposure with the home card still selected
    # and the blue Photos title. The next card turns that title purple.
    for index in reversed(SELECTOR_FRAMES):
        frame = seq[index]
        title = frame[1046:1108, 63:717]
        if np.count_nonzero(title[..., 2].astype('i2') - title[..., 0] > 135) < 120:
            continue
        r, g, b = frame[800:960].astype('i2').transpose(2, 0, 1)
        outline = (b-r > 70) & (r < 165) & (g < 184) & (b > 184)
        if all(outline[:, x-4:x+5].sum(0).max() > 110 for x in (312, 468)):
            return index
    raise ValueError('Missing initial wallpaper theme before selection')


def gallery_timing(seq):
    # The centre thumbnail below the glass shows dark water. When the
    # selected photo starts to rise the pale preview obscures that strip.
    # Keep the last clean exposure for the hold and play every subsequent
    # presentation from the same recording after the tap.
    for index in range(276, 270, -1):
        water = seq[index][1153:1164, 337:482]
        if np.median(water) < 155:
            return index, 0 if index == 276 else 279 - (index + 1)
    raise ValueError('Missing unobscured Photos grid before selection')
