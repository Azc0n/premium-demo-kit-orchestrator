"""The chat wallpaper must stand still while the messages scroll over it.

Covers the chat with reactions, art/background_check.py covers the channel.
Every frame of both scrolls is compared with the same clip's own wallpaper:
the median of the interval, taken where no message ever passes. A layer that
was shifted together with the list leaves displaced lines of the pattern or a
step in the gradient there. Frame numbers start from zero, ends included.
"""
import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2 as cv
import numpy as np

from upload_check import DIRS, inspect

# Beside every bubble, share button and touch ring, between header and input.
LANE = np.s_[250:990, 750:771]
WINDOWS = {'infinite_reactions': ((441, 480), (829, 1018))}
LIMIT = .9


def backdrop(images):
    """Displacement of the pattern and colour drift in the exposed margin."""
    frames = sorted(images)
    areas = np.stack([images[i][LANE] for i in frames]).astype('f')
    plate = np.median(areas, axis=0)
    detail = plate[:, :, 1]-cv.GaussianBlur(plate[:, :, 1], (0, 0), 5.)
    inner = detail[10:-10, 3:-3]
    drift, shifts, failed = [], [], []
    for i, area in zip(frames, areas):
        # The dimmer of the picker and the round ring of a touch are absent
        # from these windows, so the whole lane has to agree.
        difference = float(np.abs(area-plate).mean())
        live = area[:, :, 1]-cv.GaussianBlur(area[:, :, 1], (0, 0), 5.)
        match = cv.matchTemplate(live, inner, cv.TM_CCOEFF_NORMED)
        dy, dx = np.unravel_index(int(match.argmax()), match.shape)
        shift = max(abs(int(dy)-10), abs(int(dx)-3))
        drift.append(difference)
        shifts.append(shift)
        if difference > LIMIT or shift:
            failed.append(i)
    return dict(intervals=[[frames[0], frames[-1]]], examined=len(frames), max_shift_px=max(shifts),
                max_difference=round(max(drift), 3), mean_difference=round(float(np.mean(drift)), 3), failed=failed)


def examine(job):
    key, path, digest = job
    scene = key.split('/')[-1]
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    try:
        if digest and actual != digest:
            raise ValueError('Review digest mismatch')
        parts = [inspect(path, scene, window, backdrop) for window in WINDOWS[scene]]
    except (ValueError, OSError, cv.error) as exc:
        return key, dict(sha256=actual, status='inspect', error=str(exc))
    row = dict(parts[0], intervals=[p['intervals'][0] for p in parts], failed=sum((p['failed'] for p in parts), []),
               status='ok' if all(p['status'] == 'ok' for p in parts) else 'inspect')
    for name in ('max_shift_px', 'max_difference', 'mean_difference'):
        row[name] = max(p[name] for p in parts)
    return key, dict(sha256=actual, **row)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--review', required=True, type=Path)
    cli.add_argument('--report', required=True, type=Path)
    cli.add_argument('--workers', type=int, default=2)
    args = cli.parse_args()
    clips = json.loads((args.review/'clips.json').read_text())['clips']
    jobs = []
    for code in DIRS:
        for scene in WINDOWS:
            key = f'{code}/Android/{scene}'
            if key not in clips:
                raise ValueError(f'Missing {key}')
            jobs.append((key, args.review/clips[key]['file'], clips[key]['sha256']))
    with ProcessPoolExecutor(args.workers) as pool:
        result = dict(pool.map(examine, jobs))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2)+'\n')
    return int(any(row['status'] != 'ok' for row in result.values()))


if __name__ == '__main__':
    raise SystemExit(main())
