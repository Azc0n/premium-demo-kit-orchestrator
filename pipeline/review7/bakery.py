#!/usr/bin/env python3
"""Match the i4 bakery map previews to the expanded map's blue pin.

Run with PROJECT PROJECT/.local/current-takes/iOS business_location DEST.mp4
or replace business_location with business_hours.
"""
from pathlib import Path
import argparse
import sys

import cv2 as cv
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'current'))
import ios_render


# Foreground medians in the native RGB crop before the touch overlay.
RED = np.float32([254, 92, 72])
BLUE = np.float32([1, 135, 255])
# Unmix the two overlapping pins during the map's native crossfade.
# The projection is 1 for red, 0 for blue or an achromatic pixel.
RED_ONLY = np.linalg.solve([RED, BLUE, [1, 1, 1]], [1, 0, 0]).astype('f')


class BluePin(ios_render.BakeryHeader):
    def __call__(self, src, geo, i, frame):
        image = super().__call__(src, geo, i, frame)
        if self.disclose:
            # Follow Disclosure's exact pixel position rather than estimating
            # its displacement with a second timing curve.
            strip = image[940:1550, 984:1069]
            red = strip[:, :, 0].astype('i2') - strip[:, :, 1]
            rows = np.flatnonzero((red > 125).sum(1) > 35)
            if not len(rows):
                raise ValueError(f'i4 business_hours pin missing at {i}')
            y = int(rows[0]) + 940
            patch = image[y - 14:y + 105, 970:1082]
            overlap = False
        elif i == 49:
            # The simulator holds the previous map pose for one refresh at
            # the very end of the zoom. The remaining travel is under a pixel.
            # Keep the final deceleration and sample the tap separately.
            return cv.addWeighted(image, .28, src.frame(geo.crop, 50), .72, 0.)
        elif i <= 32 or i >= 164:
            patch = image[920:1064, 936:1082]
            overlap = i == 32 or 164 <= i <= 170
        else:
            return image
        rgb = patch.astype('f')
        a = (rgb[:, :, 0] - rgb[:, :, 1] - 4.) / 158.
        if overlap:
            a = np.maximum(a, rgb @ RED_ONLY)
        a = cv.GaussianBlur(np.clip((a - .024) * 1.04, 0., 1.), (3, 3), .65)
        patch[:] = np.clip(rgb + a[:, :, None] * (BLUE - RED) + .5, 0., 255.)
        return image


def render(project, takes, key, dest):
    original = ios_render.BakeryHeader
    ios_render.BakeryHeader = BluePin
    try:
        return ios_render.render(project, takes / 'i4' / key, dest)
    finally:
        ios_render.BakeryHeader = original


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('takes', type=Path)
    parser.add_argument('key', choices=('business_hours', 'business_location'))
    parser.add_argument('dest', type=Path)
    args = parser.parse_args()
    sys.exit(render(args.project.resolve(), args.takes.resolve(), args.key, args.dest.resolve()))
