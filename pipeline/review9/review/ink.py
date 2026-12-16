"""Locate abrupt local text changes, short flashes and hard loop seams for inspection.

Work in display coordinates. Each candidate is scored against multiple frames
on either side so a long scroll or a moving sticker rarely looks like a new
label. Genuine discrete events (e.g. typing, clocks, ticks) are expected.
"""
from collections import deque
import argparse
import hashlib
import json
from pathlib import Path
import cv2 as cv
import numpy as np

cv.setNumThreads(1)
VERSION = 'ink2'
W, H = 390, 585


def peak(energy, exterior):
    # Search across several glyphs. Evaluate a box every 8 display pixels.
    values = cv.boxFilter(energy, cv.CV_32F, (62, 25), normalize=False,
                          borderType=cv.BORDER_CONSTANT)[::4, ::4]
    # Surfaces that are already moving can reveal a full line of text
    # within one frame. Downweight busy surroundings on both sides.
    sq = cv.boxFilter(exterior, cv.CV_32F, (83, 42), normalize=True,
                      borderType=cv.BORDER_REPLICATE)[::4, ::4]
    values = values / (1.0 + np.maximum(sq - .9, 0) ** 1.4)
    _, value, _, (x, y) = cv.minMaxLoc(values)
    return [round(value / 1550., 2), x * 8, y * 8]


def analyze(images):
    a, b, c, d, e, f, g = images
    delta = cv.absdiff(c, d)
    # A strong stroke that is different between two nearly constant states.
    prior = cv.max(cv.absdiff(a, c), cv.absdiff(b, c))
    after = cv.max(cv.absdiff(d, e), cv.absdiff(d, f))
    hold = cv.max(prior, after)
    step = cv.subtract(delta, cv.addWeighted(hold, 4., hold, 0., 13))
    # Check a single anomalous exposure and a two-frame transient separately.
    quiet = cv.max(prior, cv.absdiff(e, g))
    quiet = cv.max(quiet, cv.absdiff(e, f))
    one = cv.max(quiet, cv.absdiff(c, e))
    two = cv.max(cv.max(prior, cv.absdiff(c, f)), cv.absdiff(f, g))
    two = cv.max(two, cv.absdiff(d, e))
    noise = cv.min(one, two)
    blink = cv.subtract(delta, cv.addWeighted(noise, 3., noise, 0., 9))
    return peak(step, hold), peak(blink, noise)


def scan(path):
    cap = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    n = int(cap.get(cv.CAP_PROP_FRAME_COUNT))
    if not cap.isOpened() or n < 12:
        raise ValueError(path)

    def take():
        ok, frame = cap.read()
        if not ok:
            raise ValueError(f'Truncated {path}')
        return cv.resize(cv.cvtColor(frame, cv.COLOR_BGR2GRAY), (W, H), interpolation=cv.INTER_AREA)
    first = [take() for _ in range(6)]
    window = deque(first, maxlen=7)
    points = []
    for i in range(6, n + 6):
        window.append(take() if i < n else first[i - n])
        step, pulse = analyze(window)
        points.append([(i - 3) % n, step, pulse])
    cap.release()
    points.sort()
    return points


def strongest(rows, kind, count=16):
    chosen = []
    for entry in sorted(rows, key=lambda x: -x[kind][0]):
        i = entry[0]
        score, x, y = entry[kind]
        if score < .65 or len(chosen) >= count:
            break
        if any(abs(j - i) <= 4 for j, *_ in chosen):
            continue
        chosen.append([i, score, x, y])
    return chosen


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source', type=Path)
    ap.add_argument('--cache', required=True, type=Path)
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--only', nargs='*')
    args = ap.parse_args()
    args.cache.mkdir(exist_ok=True, parents=True)
    result = {}
    for path in sorted(args.source.glob('*/*.mp4')):
        if path.parent.name not in ('iOS', 'Android'):
            continue
        if args.only and path.stem not in args.only:
            continue
        name = str(path.relative_to(args.source))
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        data = args.cache / f'{VERSION}-{digest}.json'
        if data.is_file():
            rows = json.loads(data.read_text())
        else:
            rows = scan(path)
            data.write_text(json.dumps(rows, separators=(',', ':')))
        a = strongest(rows, 1)
        b = strongest(rows, 2)
        result[name] = dict(sha256=digest, steps=a, blinks=b, frames=len(rows),
                            join=rows[0][1:])
        print(name, a[:1], b[:1], flush=True)
        args.out.write_text(json.dumps(result, ensure_ascii=False, indent=1) + '\n')


if __name__ == '__main__':
    main()
