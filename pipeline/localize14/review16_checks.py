"""Measure colour selection, custom checkmark playback and flying emoji on final MP4s."""
import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2 as cv
import numpy as np

from scene_spec import DIRS


def window(movie, start, stop):
    if not movie.set(cv.CAP_PROP_POS_FRAMES, start):
        raise ValueError(('Cannot seek', start))
    for i in range(start, stop):
        if not movie.grab():
            raise ValueError(('Missing frame', i))
        yield i, movie


def ring(plane, cutoff):
    # Measure concentricity on the encoded result, independently of the
    # fitted unpressed edge in sweep14. Ignore chips without a white ring.
    area = np.uint8(np.ptp(plane[790:1140], axis=2) > cutoff)
    contours, links = cv.findContours(area, cv.RETR_TREE, cv.CHAIN_APPROX_NONE)
    for i, outer in enumerate(contours):
        if not 2450 < cv.contourArea(outer) < 5400:
            continue
        _, _, child, parent = links[0, i]
        if parent >= 0 or child < 0 or cv.contourArea(contours[child]) < 1470:
            continue
        centre = links[0, child, 2]
        if centre < 0 or cv.contourArea(contours[centre]) < 1250:
            continue
        a, b = [cv.fitEllipse(t)[0] for t in (outer, contours[centre])]
        return round(float(np.linalg.norm(np.subtract(a, b))), 3)
    return None


def colours(movie, platform):
    frames = [70, 97, 115, 138, 160, 183, 255, 276, 305, 328, 350, 371]
    errors = {}
    for i, v in window(movie, frames[0], frames[-1] + 1):
        if i in frames:
            frame = v.retrieve()[1]
            # Encoded edges have a different contrast for each hue.
            # Use the median from all thresholds yielding closed contours.
            centres = [ring(frame, threshold) for threshold in (38, 48, 58, 68, 78, 88)]
            values = [value for value in centres if value is not None]
            errors[i] = round(float(np.median(values)), 3) if values else None
    passed = all(x is not None and x < 1.5 for x in errors.values())
    return passed, dict(centreErrorPx=errors)


def checkmark(movie, platform):
    centre = 421 if platform == 'iOS' else 365
    shapes = []
    for i, v in window(movie, 150, 205):
        tile = v.retrieve()[1][254:650, centre-42:centre+42]
        green = cv.inRange(cv.cvtColor(tile, cv.COLOR_BGR2HSV), (40, 130, 100), (82, 255, 255))
        stats = cv.connectedComponentsWithStats(green)[2][1:]
        boxes = [(x, y, w, h) for x, y, w, h, n in stats if n > 600 and 32 < w < 76 and 32 < h < 76]
        if len(boxes) != 1:
            continue
        x, y, w, h = map(int, boxes[0])
        inside = tile[y+4:y+h-4, x+4:x+w-4]
        white = int((inside.min(2) > 210).sum())
        shapes.append((i, (w+h)*.5, white))
    first = next((i for i, _, white in shapes if white > 180), None)
    dark = next((i for i, _, white in shapes if white < 60), None)
    scale = float(np.ptp([size for _, size, _ in shapes])) if shapes else 0.
    passed = (len(shapes) >= 49 and dark is not None and first is not None and
              dark <= 158 and 175 <= first <= 181 and scale >= 2.
              and all(white > 180 for i, _, white in shapes if i >= 184))
    return passed, dict(visible=len(shapes), pressed=dark, reveal=first, sizeRangePx=scale)


def flights(movie, platform):
    # A moving sticker crosses the space between the composer and its
    # keyboard. Measure changed, saturated pixels in that band, away from
    # the tap circles. Colours vary with the actual emoji pose.
    counts = []
    for tick in (181, 292):
        hits = []
        for i, v in window(movie, tick-2, tick+15):
            crop = v.retrieve()[1][566:707, 100:680]
            if i == tick-2:
                before = crop.copy()
            diff = cv.absdiff(before, crop).max(2)
            ink = (diff > 50) & (np.ptp(crop, axis=2) > 60)
            if i >= tick:
                hits.append(int(ink.sum()))
        counts.append(sum(x > 450 for x in hits))
    return min(counts) >= 4, dict(flightFrames=counts)


CHECKS = {'peer_colors': colours, 'saved_tags': checkmark, 'animated_emoji': flights}


def measure(path, platform, scene):
    movie = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    try:
        ok, values = CHECKS[scene](movie, platform)
        return dict(status='ok' if ok else 'inspect', **values)
    finally:
        movie.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=3)
    args = parser.parse_args()
    cv.setNumThreads(1)
    clips = json.loads((args.review / 'clips.json').read_bytes())['clips']

    def run(key):
        lang, platform, name = key.split('/')
        path = args.review / clips[key]['file']
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        if sha != clips[key]['sha256']:
            raise ValueError(('Changed clip', key))
        return key, dict(sha256=sha, **measure(path, platform, name))

    keys = [f'{lang}/{platform}/{name}' for lang in DIRS for name in CHECKS
            for platform in ('iOS', 'Android') if (platform, name) != ('iOS', 'animated_emoji')]
    with ThreadPoolExecutor(args.workers) as pool:
        results = dict(pool.map(run, keys))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(results, indent=2) + '\n')
    bad = [key for key in keys if results[key]['status'] != 'ok']
    print(len(keys), 'checked, inspect', bad)
    return bool(bad)


if __name__ == '__main__':
    raise SystemExit(main())
