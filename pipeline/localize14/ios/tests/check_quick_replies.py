"""Measure the English Quick Replies scroll and composer in a finished iOS take."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

import av
import cv2 as cv
import numpy as np


def track(path, taps, reference=False):
    rows = []
    edges = {tap: [] for tap in taps}
    count = 0
    with av.open(str(path)) as movie:
        for n, frame in enumerate(movie.decode(video=0)):
            count += 1
            if frame.pts * frame.time_base != Fraction(n, 60):
                raise ValueError(f'Unexpected timestamp at frame {n}')
            if not reference and (frame.width, frame.height) != (720, 1080):
                raise ValueError('Expected a 720 × 1080 export')
            if 104 <= n <= 158:
                gray = cv.resize(frame.to_ndarray(format='gray'), (720, 1080), interpolation=cv.INTER_AREA)
                rows.append(gray[248:990, 196:455].copy())
            for tap in taps:
                if tap - 2 <= n <= tap + 32:
                    # The left glass edge is lighter than the green wallpaper.
                    rgb = cv.resize(frame.to_ndarray(format='rgb24'), (720, 1080), interpolation=cv.INTER_AREA)
                    red = np.median(rgb[1022:1043, 94:203, 0], axis=0)
                    glass = np.flatnonzero(red > 170)
                    if not len(glass):
                        raise ValueError(f'Lost the composer at frame {n}')
                    edges[tap].append(int(glass[0]) + 94)
    if count != 600 or any(len(xs) != 35 for xs in edges.values()):
        raise ValueError('Missing frames in the ten-second story')
    # Follow the text of /special. Several shortcuts share the same cup icon.
    template = rows[-1][62:114]
    ys = []
    for n, row in enumerate(rows, 104):
        response = cv.matchTemplate(row, template, cv.TM_CCOEFF_NORMED)
        if response.max() < .72:
            raise ValueError(f'Lost the shortcut at frame {n}')
        ys.append(int(response.argmax()) + 248)
    return np.array(ys), [max(xs) - min(xs) for xs in edges.values()]


def measure(path, reference=None):
    report = json.loads(path.with_suffix('.json').read_text())
    taps = [t['frame'] for t in report['contacts'] if t['kind'] == 'tap']
    if len(taps) != 2 or [m['event'] for m in report['messages']] != [
            'shortcut', 'received', 'shortcut', 'removed']:
        raise ValueError('Expected two shortcut taps with one incoming question')
    y, shifts = track(path, taps)
    values = dict(composer_travel_px=shifts, scroll_px=int(y[0] - y[-1]),
                  reverse_px=max(0, int(np.diff(y).max())), final_step_px=int(np.abs(np.diff(y[-6:])).max()))
    if reference:
        original, _ = track(reference, taps, reference=True)
        values['mean_scroll_difference_px'] = round(float(np.abs(original - y).mean()), 2)
    return values


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--reference', type=Path)
    args = parser.parse_args()
    result = measure(args.video, args.reference)
    print(json.dumps(result))
    if max(result['composer_travel_px']) > 4:
        raise SystemExit('Composer moved sideways on shortcut selection')
    if not 545 <= result['scroll_px'] <= 562 or result['reverse_px'] > 1 or result['final_step_px'] > 2:
        raise SystemExit('Unexpected shortcut scroll distance, reversal or abrupt stop')
