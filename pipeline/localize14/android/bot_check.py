"""Verify both Android Business Bots control states on the final MP4s.

Inspect every settled frame of the native bar. Between states its status
and button deliberately animate between two different strings. Zero-based
frame numbers. No OCR or knowledge of a particular alphabet is required.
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


SCENE = 'business_bots'
STATES = {'active': (125, 300), 'paused': (340, 417)}


def ellipsis(ink):
    # Three uniformly spaced baseline dots at the end of the label.
    # Arabic letters can have several free dots above/below the baseline.
    _, _, stats, _ = cv.connectedComponentsWithStats(ink)
    width = ink.shape[1]
    dots = sorted(int(x) for x, y, w, h, size in stats[1:]
                  if 2 <= w <= 6 and 2 <= h <= 5 and 33 <= y <= 37
                  and size >= 4 and 23 <= width-x <= 48)
    return len(dots) >= 3 and all(4 <= d <= 8 for d in np.diff(dots[-3:]))


def bar(frame):
    crop = frame[214:307, 340:689]
    b, g, r = cv.split(crop)
    blue = np.uint8((b > 183) & (g > 100) & (g < 216) & (r < 143) & (cv.subtract(b, r) > 70))
    contours, _ = cv.findContours(blue, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    if not contours:
        return ['missing action'], None
    contour = max(contours, key=cv.contourArea)
    x, y, w, h = cv.boundingRect(contour)
    left, center = x+340, y+214+h//2
    if not (80 <= w <= 280 and 50 <= h <= 58 and
            abs(left+w-677) <= 3 and abs(center-260) <= 3):
        return ['action geometry'], None

    mask = np.zeros_like(blue)
    cv.drawContours(mask, [contour], -1, 1, -1)
    # A rectangular vertical edge means that the view clipped the pill.
    edge = max(int(mask[:, x+1].sum()), int(mask[:, x+w-2].sum()))
    ink = np.uint8((r > 180) & (g > 190) & (b > 190) & (mask > 0))[y:y+h, x:x+w]
    cols = np.flatnonzero(ink.sum(0) > 1)
    if not cols.size:
        return ['empty action'], None
    margin = int(min(cols[0], w-1-cols[-1]))
    issues = []
    if edge > 30 or margin < 20:
        issues.append('cut action')
    if ellipsis(ink):
        issues.append('ellipsized action')

    # Avatar and action share a fixed physical position in both writing
    # directions. The two dark lines must start beside the same avatar
    # and have enough room before the action. Exclude tinted wallpaper.
    areas = []
    for name, top, threshold in (('title', center-30, 115), ('status', center+1, 158)):
        line = frame[top:top+27, 109:left-8].min(2) < threshold
        cols = np.flatnonzero(line.sum(0) > 1)
        area = int(line.sum())
        areas.append(area)
        # Short Persian labels have less ink while still spanning the
        # entire word. Also require a minimum horizontal footprint.
        if (area < 225 or not cols.size or cols[-1]-cols[0] < 65 or
                cols[0] > 20 or cols[-1] >= line.shape[1]-3):
            issues.append('missing or clipped '+name)
    return issues, [w, edge, margin, *areas]


def inspect(path):
    count = frames(SCENE, 'Android')
    cap = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    failures, states, examined = {}, {}, 0
    try:
        if tuple(cap.get(k) for k in (3, 4, 5, 7)) != (780, 1170, 60, count):
            raise ValueError('Unexpected geometry, rate or length')
        for i in range(count):
            if not cap.grab():
                raise ValueError(f'Missing frame {i}')
            state = next((key for key, (a, b) in STATES.items() if a <= i <= b), None)
            if state is None and i not in (0, count-1):
                continue
            ok, frame = cap.retrieve()
            if not ok:
                raise ValueError(f'Cannot decode frame {i}')
            if i == 0:
                first = frame.copy()
            elif i == count-1:
                loop = np.array_equal(frame, first)
            else:
                examined += 1
                issues, metrics = bar(frame)
                if issues:
                    failures[i] = issues
                if metrics:
                    states.setdefault(state, []).append(metrics)
        if cap.grab():
            raise ValueError('Extra frames')
    finally:
        cap.release()
    pts = timeline(path, count)
    summary = {}
    for name, rows in states.items():
        values = np.asarray(rows)
        summary[name] = dict(width=int(np.median(values[:, 0])),
                             longest_straight_edge=int(values[:, 1].max()),
                             min_text_margin=int(values[:, 2].min()),
                             min_title_ink=int(values[:, 3].min()),
                             min_status_ink=int(values[:, 4].min()))
    return dict(status='ok' if loop and pts and not failures else 'inspect',
                frames=count, loop=loop, pts=pts, examined=examined, states=summary,
                intervals=list(STATES.values()), failed=sorted(failures), issues=failures)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    cv.setNumThreads(1)
    entries = json.loads((args.review / 'clips.json').read_text())['clips']

    def run(code):
        key = f'{code}/Android/{SCENE}'
        digest = None
        try:
            item = entries[key]
            path = args.review / item['file']
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != item['sha256']:
                raise ValueError('Review digest mismatch')
            result = inspect(path)
        except (KeyError, ValueError, OSError, cv.error) as exc:
            result = dict(status='inspect', error=str(exc))
        return key, dict(sha256=digest, **result)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = dict(pool.map(run, DIRS))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(results, indent=2)+'\n')
    return int(any(item['status'] != 'ok' for item in results.values()))


if __name__ == '__main__':
    raise SystemExit(main())
