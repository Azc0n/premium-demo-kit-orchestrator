"""Compare the article's vertical travel with the English 60 fps iOS reference."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys

import av
import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scroll_timing import travel


def measure(path, export):
    previous = None
    steps = []
    weak = []
    count = 0
    with av.open(str(path)) as movie:
        for n, frame in enumerate(movie.decode(video=0)):
            count += 1
            if frame.pts * frame.time_base != Fraction(n, 60):
                raise ValueError(f'Unexpected timestamp at frame {n}')
            if export and (frame.width, frame.height) != (720, 1080):
                raise ValueError('Expected 720 × 1080')
            # Use the same sampling grid for both movies. Match article text
            # between the fixed bars, before the editor starts to close.
            if 305 <= n <= 718:
                gray = cv.resize(frame.to_ndarray(format='gray'), (780, 1170))[:, 58:722:8]
                if previous is not None:
                    dy, confidence = travel(previous, gray)
                    steps.append(dy)
                    if confidence < .65:
                        weak.append(n)
                previous = gray
    if count != 840 or sum(steps) <= 0 or len(weak) > 10:
        raise ValueError(f'Cannot track the 14-second article in {path}')
    # The first and last part of the ease can legitimately move less than
    # one pixel per frame. Focus on the body of the scroll for holds.
    holds = [n for n, dy in enumerate(steps, 306) if 336 < n < 675 and dy <= 0 and n not in weak]
    return np.cumsum([0.] + steps), holds, weak


def compare(video, reference):
    actual, holds, weak = measure(video, True)
    original, _, _ = measure(reference, False)
    delta = np.abs(actual / actual[-1] - original / original[-1])
    return dict(mean_progress_difference_pct=round(float(delta.mean()) * 100, 3),
                max_progress_difference_pct=round(float(delta.max()) * 100, 3),
                stationary_or_reversed_frames=holds, uncertain_matches=weak)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('reference', type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.video, args.reference)))
