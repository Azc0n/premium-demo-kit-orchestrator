"""Verify the Android 4 GB Uploads loop and single floating attachment control.

The test reads the delivered MP4 only. Frame numbers are zero-based. The
paperclip template and input position come from the same localized video.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from continuity import timeline
from scene_spec import DIRS, frames


def composer_top(image):
    # The shoulder of the glass remains visible even while text is being
    # entered. Find the band that continues into the bottom of the input.
    rows = np.flatnonzero((image[788:1055, 28:93].min(2) > 211).sum(1) > 34) + 788
    bands = np.split(rows, np.flatnonzero(np.diff(rows) > 1) + 1)
    return next((int(b[0]) - 2 for b in bands if len(b) > 8 and b[-1] > 1045), None)


def upload(images):
    # A full copy produces a second match. A semicircle cut off by the
    # input can escape template matching. It also covers the otherwise
    # clear blue channel between the round control and the field.
    anchor = images[0]
    top = composer_top(anchor)
    if top is None:
        raise ValueError('No starting input')
    template = anchor[top-71:top-33, 699:737, 1].copy()
    bad, metrics = [], []
    for i in range(367, 385):
        f = images[i]
        y = composer_top(f)
        if y is None:
            bad.append(i)
            continue
        match = cv.matchTemplate(f[736:1050, 680:759, 1], template, cv.TM_CCOEFF_NORMED)
        row, col = np.unravel_index(match.argmax(), match.shape)
        peak = float(match[row, col])
        dy = int(row + 736 + 19 - (y - 52))
        dx = int(col + 680 - 699)
        match[max(0, row - 35):row + 36] = 0
        other = float(match.max())
        gap = f[y-12:y-3, 719:755]
        # The outgoing bubble can lie behind the left edge of the
        # paperclip. The outer half of the gap stays over the wallpaper.
        blue = float(cv.subtract(gap[..., 0], gap[..., 2]).mean())
        bright = float((gap.min(2) > 197).mean())
        metrics.append((peak, other, abs(dx), abs(dy), blue, bright))
        if peak < .60 or other > .5 or abs(dx) > 2 or abs(dy) > 2 or blue < 90 or bright > .05:
            bad.append(i)
    report = dict(intervals=[[367, 384]], examined=len(metrics), failed=bad)
    if metrics:
        a = np.array(metrics)
        report.update(min_match=round(float(a[:, 0].min()), 3),
                      max_secondary_match=round(float(a[:, 1].max()), 3),
                      max_offset_px=a[:, 2:4].max(0).astype(int).tolist(),
                      min_gap_blue=round(float(a[:, 4].min()), 2),
                      max_gap_coverage=round(float(a[:, 5].max()), 3))
    return report


def inspect(path, scene, window, check):
    count = frames(scene, 'Android')
    video = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    images = {}
    first, last = window
    try:
        if (video.get(3), video.get(4), video.get(5), video.get(7)) != (780, 1170, 60, count):
            raise ValueError('Unexpected geometry, rate or length')
        for i in range(count):
            if not video.grab():
                raise ValueError(f'Missing frame {i}')
            if first <= i <= last or i in (0, count - 1):
                ok, f = video.retrieve()
                if not ok:
                    raise ValueError(f'Cannot decode frame {i}')
                images[i] = f
        if video.grab():
            raise ValueError('Extra frames')
    finally:
        video.release()
    valid_pts = timeline(path, count)
    loop = np.array_equal(images[0], images[count - 1])
    result = check(images)
    passed = loop and valid_pts and not result['failed']
    return dict(status='ok' if passed else 'inspect', frames=count, loop=loop, pts=valid_pts, **result)


def audit_review(scenes, window, check, description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('--review', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    cv.setNumThreads(1)
    entries = json.loads((args.review / 'clips.json').read_text())['clips']

    if isinstance(scenes, str):
        scenes = (scenes,)
    jobs = [(code, scene) for code in DIRS for scene in scenes]

    def one(job):
        code, scene = job
        key = f'{code}/Android/{scene}'
        digest = None
        try:
            row = entries[key]
            path = args.review / row['file']
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != row['sha256']:
                raise ValueError('Review digest mismatch')
            result = inspect(path, scene, window, check)
        except (KeyError, ValueError, OSError, cv.error) as exc:
            result = dict(status='inspect', error=str(exc))
        return key, dict(sha256=digest, **result)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = dict(pool.map(one, jobs))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(results, indent=2) + '\n')
    return int(any(row['status'] != 'ok' for row in results.values()))


if __name__ == '__main__':
    raise SystemExit(audit_review('more_upload', (367, 384), upload, __doc__))
