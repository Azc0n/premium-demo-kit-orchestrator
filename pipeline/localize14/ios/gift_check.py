"""Check sheet arrival, attribute rolls, My Gifts spacing and profile corners."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path

import cv2 as cv
import numpy as np

from gift_motion import gift_grid_top
from transition_check import DIRS, frames, timeline, window


def inspect(movie):
    # Guard the disappearing action at the foot of the sheet throughout
    # arrival, not just after the sheet stops. A dark edge spanning the
    # centre of the screen cannot be part of either native action.
    black = []
    for _, frame in window(movie, 145, 251):
        # Localized table text can cross this area during the lift.
        # Measure uninterrupted runs, never the sum of unrelated glyphs.
        dark = frame[-38:, 64:716].max(2) < 32
        edges = np.diff(np.pad(dark.view('i1'), ((0, 0), (1, 1))), axis=1)
        lengths = np.where(edges == -1)[1] - np.where(edges == 1)[1]
        black.append(int(lengths.max(initial=0)))
    # Narrow coloured details, such as real confetti, are expected.
    # A band covering most of the value column is never intentional.
    streak = []
    for _, frame in window(movie, 282, 475):
        table = frame[660:930, 262:714]
        streak.append(int((np.ptp(table, axis=2) > 58).sum(1).max()))
    heights, gaps, tops = [], [], []
    for i, frame in window(movie, 557, 699):
        # The label and the tile grid move vertically together across
        # locales. The left part of the selected pill stays clear of taps.
        top = gift_grid_top(frame)
        bar = frame[top-94:top-25, 96:161, 1]
        occupied = np.flatnonzero((bar < 244).mean(1) > .7)
        if occupied.size == 0:
            raise ValueError(f'Missing selected gift tab at {i}')
        heights.append(len(occupied))
        gaps.append(93-int(occupied[-1]))
        tops.append(top)

    # The collection opened last is brought into view as a whole. Its
    # capsule ends before the edge of the screen, on both sides.
    margins, capsules = [], []
    for i, frame in window(movie, 850, 894):
        row = np.median(frame[356:361, :, 1], axis=0) < 246
        runs = np.flatnonzero(np.diff(np.pad(row.view('i1'), (1, 1))))
        spans = [(b-a, a, b) for a, b in runs.reshape(-1, 2)]
        if not spans:
            raise ValueError(f'Missing selected collection at {i}')
        width, left, right = max(spans)
        capsules.append(width)
        margins.append(min(left, len(row)-right))

    whites = []
    for i, frame in window(movie, 1116, 1139):
        # Sample each side only once the returning profile reaches it.
        sides = [frame[38:100, 26:81]]
        if i >= 1122:
            sides.append(frame[38:100, 703:739])
        whites.append(int((np.hstack(sides).min(2) > 194).sum()))

    # Rounded tile tops change by up to 6 px with the moving selection.
    # The left capsule is 28 pt tall in the 402 pt reference viewport.
    passed = (min(heights) >= 51 and min(gaps) >= 26 and np.ptp(tops) <= 9
              and max(whites) < 32 and max(black) < 120 and max(streak) < 225
              and min(margins) >= 8 and min(capsules) >= 90)
    return dict(status='ok' if passed else 'inspect', tabSamples=len(heights),
                minTabHeightPx=min(heights), minTabGapPx=min(gaps),
                gridTravelPx=int(np.ptp(tops)), cornerSamples=len(whites),
                collectionMarginPx=int(min(margins)), collectionWidthPx=int(min(capsules)),
                maxWhitePixels=max(whites), maxBlackFooterRun=max(black),
                maxColourBandPx=max(streak), sheetFrames=len(black)+len(streak))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--review', type=Path)
    mode.add_argument('--finished', type=Path)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    cv.setNumThreads(1)
    clips = json.loads((args.review/'clips.json').read_bytes())['clips'] if args.review else {}

    def check(lang):
        key = f'{lang}/iOS/gifts'
        digest = None
        try:
            if args.review:
                path = args.review/clips[key]['file']
                expected = clips[key]['sha256']
            else:
                path = args.finished/lang/'gifts.mp4'
                expected = json.loads(path.with_suffix('.json').read_bytes())['sha256']
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != expected:
                raise ValueError('Gift movie hash mismatch')
            if not timeline(path, frames('gifts', 'iOS')):
                raise ValueError('Invalid frame count or timestamps')
            video = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
            try:
                if (video.get(3), video.get(4)) != (780, 1170):
                    raise ValueError('Invalid gift viewport')
                result = inspect(video)
            finally:
                video.release()
        except (OSError, KeyError, ValueError, cv.error) as exc:
            result = dict(status='inspect', error=str(exc))
        return key, dict(sha256=digest, **result)

    with ThreadPoolExecutor(args.workers) as pool:
        results = dict(pool.map(check, DIRS))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(results, indent=2)+'\n')
    failures = [key for key, value in results.items() if value['status'] != 'ok']
    print(len(results), 'checked, inspect', failures)
    return bool(failures)


if __name__ == '__main__':
    raise SystemExit(main())
