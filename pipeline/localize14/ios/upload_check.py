"""Compare the moving 4 GB input with its original, uncompressed-width UIKit rows."""

import json
import re

import cv2 as cv
import numpy as np

if __package__:
    from .accelerate import decode
else:
    from accelerate import decode


def draft_geometry(raw):
    # The log is in points on the 402 pt device. Recordings include
    # an extra 128 pixels of wallpaper above the bottom export window.
    line = next(s for s in (raw / 'autopilot.log').read_text().splitlines()
                if s.startswith('geometry t0:'))
    top = round((float(re.search(r'composer=([.0-9]+)', line)[1]) - 271) * 780 / 402)
    plan = raw / 'samples.json'
    if not plan.exists():
        plan = raw / 'slots.json'
    samples = json.loads(plan.read_text())['mapping']
    return top, samples


def lines(native, top):
    # Measure the native whitespace independently of the compositor. Locate
    # glyphs and the party emoji through luminance and saturation together.
    ink = native[top + 10:1105, 124:611].min(2) < 148
    active = np.flatnonzero(ink.sum(1) > 1)
    groups = np.split(active, np.flatnonzero(np.diff(active) > 1) + 1)
    runs = [g for g in groups if len(g) >= 10]
    if len(runs) != 1 + round((1038 - top) / 39):
        raise ValueError('Could not locate all native draft lines')
    for index, run in enumerate(runs):
        x = np.flatnonzero(ink[run].any(0)) + 124
        align_right = index == len(runs) - 1 and x[0] >= 208 and x[-1] > 530
        yield int(top + 10 + run[0]), int(top + 11 + run[-1]), -39 if align_right else 39


def compare(movie, raw):
    top, samples = draft_geometry(raw)
    start = 122
    # Use the exact native display phase for animated confetti, then the
    # source of the retyped field. No elapsed-time approximation.
    native = decode(raw / 'take.raw.mp4', samples[:start], 'upload')
    low = 1.
    worst = 0
    count = 0
    for begin, end in ((0, start), (373, 390)):
        movie.set(cv.CAP_PROP_POS_FRAMES, begin)
        for tick in range(begin, end):
            ok, image = movie.read()
            if not ok:
                raise ValueError(f'Missing upload frame {tick}')
            if tick < start:
                source = next(native)[-1170:]
                if tick == 0:
                    first = source.copy()
                    runs = list(lines(first, top))
            else:
                source = first
            # The last line still reveals until frame 377. Check all upper
            # lines from frame 373, when the text reaches its final position.
            for a, b, dx in runs[:-1] if 373 <= tick < 377 else runs:
                expected = source[a:b, 124:611].min(2) < 128
                visible = image[a:b, 124 + dx:611 + dx].min(2) < 162
                visible = cv.dilate(visible.astype('u1'), np.ones((3, 3), 'u1'))
                x = np.flatnonzero(expected.any(0))
                if len(x) < 12:
                    raise ValueError(f'Missing native upload ink at frame {tick}')
                for region in (slice(x[0], x[0] + 19), slice(None), slice(x[-1] - 18, x[-1] + 1)):
                    score = float(visible[:, region][expected[:, region]].mean())
                    if score < low:
                        low, worst = score, tick
            count += 1
    if next(native, None) is not None:
        raise ValueError('Excess native upload frames')
    return dict(draft_coverage=round(low, 5), draft_worst_frame=worst, draft_checked=count)
