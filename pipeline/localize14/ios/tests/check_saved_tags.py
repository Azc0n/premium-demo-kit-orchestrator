"""Measure the English saved-tag strip and both filter changes in the final MP4."""
import argparse
from fractions import Fraction
import json

import av
import cv2 as cv
import numpy as np


def signals(path, export):
    samples = []
    with av.open(str(path)) as movie:
        for i, frame in enumerate(movie.decode(video=0)):
            if frame.pts * frame.time_base != Fraction(i, 60):
                raise ValueError(f'Off-clock sample at frame {i}')
            if export and (frame.width, frame.height) != (720, 1080):
                raise ValueError('Expected 720 × 1080')
            # The checkbox is saturated green on the glass. The strip stays
            # visible when the search field gains and loses its own checkbox.
            image = cv.resize(frame.to_ndarray(format='bgr24'), (720, 1080), interpolation=cv.INTER_AREA)
            b, g, r = cv.split(image[120:275].astype('i2'))
            green = (g-r > 63) & (g-b > 60) & (b < 133) & (r < 123)
            blue = (b > 222) & (b-g > 36) & (r < 94)
            _, xs = np.nonzero(green[109:141, 305:646])
            samples.append((xs.mean() + 305 if len(xs) > 400 else np.nan,
                            green[10:52, 105:167].sum(), blue[100:148, 315:465].sum()))
    if len(samples) != 601:
        raise ValueError('Expected the 601-frame English saved_tags story')
    return np.asarray(samples).T


def measure(path, export):
    x, query, selected = signals(path, export)
    # Ignore the search bar entrance and the tap indicator. Track the inner
    # 90% of travel for stalls, allowing subpixel movement near the ends.
    start, stop = 290, 364
    strip = x[start:stop]
    if not np.all(np.isfinite(strip)) or strip[0] - strip[-1] < 100:
        raise ValueError('Could not track the moving checkmark')
    travel = strip[0] - strip
    progress = travel / travel[-1]
    core = (progress[:-1] > .05) & (progress[:-1] < .95)
    stalled = np.flatnonzero(core & (np.diff(travel) < .25)) + start + 1
    # A selection needs both a blue chip and a checkmark in the query.
    active = np.flatnonzero((query[365:555] > 350) & (selected[365:555] > 500)) + 365
    if (len(active) < 60 or np.any(np.diff(active) != 1)
            or active[0] == 365 or active[-1] == 554):
        raise ValueError('Expected one sustained filter selection followed by a clear')
    return progress, dict(travel_px=round(float(travel[-1]), 2),
                          midpoint_frame=int(np.argmin(abs(progress - .5))) + start,
                          stalled_or_reversed=stalled.tolist(),
                          filter_on=int(active[0]), filter_off=int(active[-1] + 1))


def compare(video, reference):
    progress, actual = measure(video, True)
    source, original = measure(reference, False)
    return dict(video=actual, reference=original,
                mean_progress_difference_pct=round(float(abs(progress-source).mean()) * 100, 2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video')
    parser.add_argument('reference')
    args = parser.parse_args()
    print(json.dumps(compare(args.video, args.reference)))
