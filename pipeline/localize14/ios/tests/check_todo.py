"""Compare the English iOS checklist with Marat's video using decoded frames only."""
import argparse
from fractions import Fraction
import json

import av
import cv2 as cv
import numpy as np


def checks(image):
    # Each filled circle has a bright tick inside. Exclude the smaller
    # participant avatars, task emoji and white service-message checks.
    b, g, r = cv.split(image[220:925, 175:365].astype('i2'))
    purple = (b - r > 25) & (b - g > 51) & (g < 162) & (r < 200)
    stats = cv.connectedComponentsWithStats(purple.astype('u1'))[2][1:]
    return sum(1 for x, y, w, h, area in stats
               if 31 <= w <= 46 and 31 <= h <= 46 and abs(w - h) <= 3 and area >= 500
               and np.count_nonzero(g[y+7:y+h-7, x+7:x+w-7] > 170) >= 20)


def measure(path, export):
    counts, card = [], []
    with av.open(str(path)) as movie:
        for i, frame in enumerate(movie.decode(video=0)):
            if frame.pts is None or frame.pts * frame.time_base != Fraction(i, 60):
                raise ValueError(f'Off-clock sample at frame {i}')
            if export and (frame.width, frame.height) != (720, 1080):
                raise ValueError('Expected a 720 × 1080 export')
            image = cv.resize(frame.to_ndarray(format='bgr24'), (720, 1080), interpolation=cv.INTER_AREA)
            if i == 0:
                first = image
            # The outgoing lavender bubble fills this patch before and
            # after the five service rows move it up. Ignore the sheet.
            b, g, r = cv.split(image[365:705, 310:680].astype('i2'))
            card.append(i >= 210 and np.mean((b > 236) & (g > 188) & (b - g > 20) & (r > 202)) > .45)
            counts.append(checks(image) if i >= 210 else 0)
    if len(card) != 600:
        raise ValueError('Expected 600 frames')
    visible = np.flatnonzero(card)
    if not len(visible) or np.any(np.diff(visible) != 1) or visible[-1] == 599:
        raise ValueError('Expected one continuous checklist followed by its removal')
    start, end = int(visible[0]), int(visible[-1] + 1)
    # Reject missing rows and reversals. Allow a single noisy sample and
    # the disintegration of individual checks just before the bubble clears.
    levels = np.median(np.lib.stride_tricks.sliding_window_view(counts, 3), axis=1)
    levels = levels[start-1:end-13]
    steps = np.flatnonzero(np.diff(levels)) + 1
    if not len(levels) or levels[0] != 0 or levels[steps].tolist() != [1, 2, 3, 4, 5]:
        raise ValueError('Expected five successive purple checks')
    if len(levels) - steps[-1] < 20 or any(counts[end+10:]):
        raise ValueError('The completed list did not hold or its checks remained after removal')
    # The sticker can advance by one frame at the seam. Check the static
    # parts separately so its motion cannot hide a shifted chat or composer.
    delta = cv.absdiff(first, image)
    seam = {name: round(float(crop.mean()), 3) for name, crop in (
        ('chat', delta[:525]), ('sticker', delta[525:875]), ('composer', delta[875:]))}
    if max(seam['chat'], seam['composer']) > 3 or seam['sticker'] > 8:
        raise ValueError(f'Chat did not return to its opening state: {seam}')
    return dict(appears=start, checks=(steps + start).tolist(), removed=end, seam_mae=seam)


def compare(video, reference):
    actual, original = measure(video, True), measure(reference, False)
    def frames(row):
        return np.array([row['appears'], *row['checks'], row['removed']])
    offsets = frames(actual) - frames(original)
    if np.max(np.abs(offsets)) > 15:
        raise ValueError(f'Checklist timing differs by more than 250 ms: {offsets.tolist()} frames')
    return dict(video=actual, reference=original, delta_frames=offsets.tolist())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video')
    parser.add_argument('reference')
    args = parser.parse_args()
    print(json.dumps(compare(args.video, args.reference)))
