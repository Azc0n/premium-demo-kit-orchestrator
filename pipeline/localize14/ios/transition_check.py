"""Check the iOS status title and translated message positions in a review export."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scene_spec import DIRS, frames
from continuity import timeline


def window(movie, start, stop):
    movie.set(cv.CAP_PROP_POS_FRAMES, start)
    for i in range(start, stop):
        ok, frame = movie.read()
        if not ok:
            raise ValueError(f'Missing frame {i}')
        yield i, frame


def label(frame):
    # Track the blue ink, excluding the leading icon and the lighter tap ring.
    blue, green, red = frame[551:654, 138:747].astype('i2').transpose(2, 0, 1)
    y, x = np.where((blue >= 154) & (blue-red > 71) & (green-red > 30))
    if not x.size:
        raise ValueError('Missing status title')
    left, right = int(x.min()), int(x.max())
    ink = np.clip(blue-red, 0, 180).astype('u1')[y.min():y.max()+1, left:right+1]
    normalized = cv.GaussianBlur(cv.resize(ink, (470, 42)), (5, 3), .8)
    return right-left, right+138, normalized[:, 308:]


def status(movie, code):
    # A snapshot that covers only the English width drops the last word
    # during the pulse. Compare each language against its own first frame.
    widths, ends, scores = [], [], []
    for i, frame in window(movie, 0, 41):
        width, end, suffix = label(frame)
        if i == 0:
            first = suffix
        widths.append(width)
        ends.append(end)
        scores.append(float(cv.matchTemplate(suffix, first, cv.TM_CCOEFF_NORMED)[0, 0]))
    growth = max(widths)/max(1, widths[0])
    peak = float(np.median(scores[13:29]))
    passed = growth > 1.04 and peak > .56 and max(ends) < 744
    return passed, dict(samples=len(widths), startWidthPx=widths[0], peakWidthPx=max(widths),
                        growth=round(growth, 4), rightmostPx=max(ends),
                        suffixCorrelation=round(peak, 4))


def travel(points):
    if len(points) < 2:
        raise ValueError('Missing message position')
    delta = np.diff(points)
    # Extra path beyond the distance between endpoints detects a reversal.
    return dict(samples=len(points), spanPx=int(np.ptp(points)),
                extraTravelPx=int(np.abs(delta).sum()-abs(delta.sum())),
                maxStepPx=int(np.abs(delta).max()))


def translations(movie, code):
    # The reaction pair stays attached to its post even as its body reflows.
    channel = []
    for i, frame in window(movie, 89, 167):
        if i == 89:
            top = 728 if code == 'uk' else 820
            reference = frame[top:top+80, 36:193, 1].copy()
        match = cv.matchTemplate(frame[510:1152, 31:201, 1], reference, cv.TM_CCOEFF_NORMED)
        _, score, _, (_, y) = cv.minMaxLoc(match)
        if score > .79:
            channel.append(y)
    # For the two replies, measure the white row against the pink wallpaper.
    # This works across line counts and writing directions without OCR.
    reply = []
    for _, frame in window(movie, 289, 370):
        paper = cv.inRange(frame[646:1150, 116:643], (218, 216, 203), (255, 255, 255))
        rows = np.flatnonzero((paper > 0).sum(1) > 310)
        if not len(rows):
            raise ValueError('Missing translated reply')
        reply.append(int(rows[-1]))
    top_edge, bottom_edge = [], []
    for i, frame in window(movie, 458, 497):
        b, g, r = frame[311:958, 96:566].astype('i2').transpose(2, 0, 1)
        white = ((b+r-2*g) > 41).sum(1) < 264
        gaps = np.flatnonzero(np.diff(np.r_[0, ~white, 0])).reshape(-1, 2)
        starts = [end for start, end in gaps if end-start > 7 and 24 < start < 287]
        if len(starts) != 1 or not white.any():
            raise ValueError(f'Missing reply boundary at {i}')
        top_edge.append(int(starts[0]))
        bottom_edge.append(int(np.flatnonzero(white)[-1]))
    metrics = dict(channel=travel(channel), firstTranslation=travel(reply),
                   languageSwitchTop=travel(top_edge), languageSwitchBottom=travel(bottom_edge))
    passed = (len(channel) >= 46 and metrics['channel']['spanPx'] < 220 and
              metrics['firstTranslation']['spanPx'] < 110 and
              all(m['extraTravelPx'] <= 12 for m in metrics.values()) and
              metrics['languageSwitchTop']['maxStepPx'] <= 8 and
              metrics['languageSwitchBottom']['maxStepPx'] <= 6)
    return passed, metrics


CHECKS = {'emoji_status': status, 'translations': translations}


def inspect(path, code, name):
    if not timeline(path, frames(name, 'iOS')):
        raise ValueError('Invalid frame count or timestamps')
    movie = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    try:
        if not movie.isOpened() or (movie.get(3), movie.get(4)) != (780, 1170):
            raise ValueError('Invalid iOS raster')
        ok, data = CHECKS[name](movie, code)
        return dict(status='ok' if ok else 'inspect', **data)
    finally:
        movie.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    cv.setNumThreads(1)
    clips = json.loads((args.review / 'clips.json').read_bytes())['clips']

    def check(key):
        code, _, name = key.split('/')
        digest = None
        try:
            item = clips[key]
            path = args.review / item['file']
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != item['sha256']:
                raise ValueError('Review digest mismatch')
            result = inspect(path, code, name)
        except (OSError, KeyError, ValueError, cv.error) as exc:
            result = dict(status='inspect', error=str(exc))
        return key, dict(sha256=digest, **result)

    keys = [f'{code}/iOS/{name}' for code in DIRS for name in CHECKS]
    with ThreadPoolExecutor(args.workers) as pool:
        results = dict(pool.map(check, keys))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(results, indent=2) + '\n')
    failures = [k for k in keys if results[k]['status'] != 'ok']
    print(len(keys), 'checked, inspect', failures)
    return bool(failures)


if __name__ == '__main__':
    raise SystemExit(main())
