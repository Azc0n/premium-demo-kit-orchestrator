"""Check the modal edge, protected-screen corner and iOS status bar in Review MP4s."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

from continuity import timeline
from scene_spec import DIRS, frames


def links(image, tick):
    # The join may move a couple of pixels. A dark line falls below BOTH
    # the gray sheet and the pink sheet. Measure independent 64 px spans.
    lum = cv.cvtColor(image[118:133, 134:646], cv.COLOR_BGR2GRAY)
    rows = lum.reshape(len(lum), 8, 64).mean(2)
    background = np.minimum(rows[:3].mean(0), rows[-3:].mean(0))
    depth = max(0., float((background-rows[3:-3].min(0)).max()))
    # A subpixel seam may undershoot then overshoot without ever going
    # black. Unlike a legitimate edge, that reverses slope in one row.
    gradient = np.diff(rows, axis=0)
    reversal = max(0., float(np.minimum(-gradient[:-1], gradient[1:]).max()))
    return dict(darkLineDepth=depth, reversal=reversal), (
        depth > 26 or reversal > 8 or background.mean() < 100)


@lru_cache(None)
def viewfinder(platform, width):
    """The upper left corner of the frame around a picture of this phone's screen."""
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root/'tools'))
    try:
        import device_corners
    finally:
        sys.path.pop(0)
    edge = device_corners.load(root/f'localize14/bootstrap/bezels/{platform} Top.png', 780)
    strokes = dict(weight=3., reach=51.) if platform == 'iOS' else dict(weight=5., reach=14.)
    frame = device_corners.viewfinder(device_corners.card(edge, width, 900, 780), 34, 1., 340, **strokes)
    return np.asarray(frame)[12:150, 12:150].astype('f')


def corner(platform):
    def measure(image, tick):
        # The card starts where the dark ground and its shadow end.
        row = image[700:720, 60:160].mean((0, 2))
        left = 60 + int(np.argmax(np.diff(row))) + 1
        pattern = viewfinder(platform, 780-2*left)
        area = cv.cvtColor(image[150:420, left-34:left+140], cv.COLOR_BGR2GRAY)
        # The bright card lies inside the curve. Compare the strokes alone.
        ink = cv.morphologyEx(area, cv.MORPH_TOPHAT, np.ones((15, 15), 'u1')).astype('f')
        score = cv.matchTemplate(ink, pattern, cv.TM_CCORR_NORMED)
        _, best, _, (x, y) = cv.minMaxLoc(score)
        away = abs(x-12)
        return {'outlineMismatch': round(1.-float(best), 3), 'outlineOffset': away}, best < .8 or away > 1
    return measure


def status_bar(image, tick):
    # Inspect every island scanline right through the lower rounded edge.
    # The charge is black in chat, white during the call, and changes
    # shade as a solid shape during the native opening animation.
    row = image[31:98, 347:433, 1].mean(1)
    cell = image[53:73, 654:690, 1].mean(1)
    color = float(cell.mean())
    error = color if tick < 870 or tick >= 1119 else 255.-color if tick >= 920 else 0.
    stripe = float(np.ptp(cell))
    peak = float(row.max())
    return dict(islandPeak=peak, batteryError=error, batteryStripe=stripe), (
        peak > 25 or error > 35 or stripe > 35)


def business_bar(image, tick):
    values, bad = status_bar(image, tick)
    # On the map zoom and bot return, dark pixels outside the registered
    # clock, island, signal, Wi-Fi and battery reveal an extra moving glyph.
    band = image[44:82, :, :].max(2)
    gaps = ((45, 117), (195, 293), (487, 532), (582, 589), (635, 641), (708, 749))
    spill = sum(int((band[:, a:b] < 58).sum()) for a, b in gaps)
    return dict(values, strayInkPx=spill), bad or spill > 30


def portrait_bar(image, tick):
    peak = float(image[31:98, 347:433, 1].mean(1).max())
    # A narrow copy of the last clock digit used to drift with the
    # underlying photo. These are its three unoccluded presentations.
    x = {448: 293, 450: 493, 453: 724}.get(tick)
    ghost = 0
    if x is not None:
        white = image[51:74, x-3:x+3].min(2) > 220
        ghost = int(white.sum(0).max())
    return dict(islandPeak=peak, movingClockRows=ghost), peak > 25 or ghost > 12


CHECKS = {
    ('iOS', 'business_links'): (98, 206, links),
    ('Android', 'pm_noforwards'): (668, 746, corner('Android')),
    ('iOS', 'pm_noforwards'): (668, 746, corner('iOS')),
    ('iOS', 'emoji_status'): (0, 1169, status_bar),
    ('iOS', 'business_bots'): (415, 446, business_bar),
    ('iOS', 'business_location'): (32, 169, business_bar),
    ('iOS', 'animated_userpics'): (0, 479, portrait_bar),
}


def inspect(path, platform, scene):
    start, end, measure = CHECKS[platform, scene]
    if not timeline(path, frames(scene, platform)):
        raise ValueError('Unexpected frame count or timestamps')
    cap = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    failed, worst = [], {}
    try:
        if (cap.get(3), cap.get(4)) != (780, 1170):
            raise ValueError('Unexpected export size')
        if start:
            cap.set(cv.CAP_PROP_POS_FRAMES, start)
        for tick in range(start, end+1):
            ok, image = cap.read()
            if not ok:
                raise ValueError(f'Missing frame {tick}')
            scores, bad = measure(image, tick)
            if bad:
                failed.append(tick)
            for key, value in scores.items():
                worst[key] = max(worst.get(key, 0.), value)
    finally:
        cap.release()
    return dict(status='inspect' if failed else 'ok', failed=failed, first=start, last=end,
                examined=end-start+1, **{k: round(v, 3) for k, v in worst.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    cv.setNumThreads(1)
    clips = json.loads((args.review/'clips.json').read_bytes())['clips']

    def check(key):
        digest = None
        try:
            item = clips[key]
            path = args.review/item['file']
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != item['sha256']:
                raise ValueError('Review digest mismatch')
            result = inspect(path, *key.split('/')[1:])
        except (KeyError, OSError, ValueError, cv.error) as error:
            result = dict(status='inspect', error=str(error))
        return key, dict(sha256=digest, **result)

    keys = [f'{c}/{p}/{s}' for c in DIRS for p, s in CHECKS]
    with ThreadPoolExecutor(args.workers) as pool:
        results = dict(pool.map(check, keys))
    args.report.parent.mkdir(exist_ok=True, parents=True)
    args.report.write_text(json.dumps(results, indent=2)+'\n')
    failures = [key for key, result in results.items() if result['status'] != 'ok']
    print(len(results), 'checked, inspect', failures)
    return bool(failures)


if __name__ == '__main__':
    raise SystemExit(main())
