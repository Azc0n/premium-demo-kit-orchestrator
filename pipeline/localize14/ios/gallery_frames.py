"""Select a native Photos exposure without the next sheet in the held grid."""
import numpy as np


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
