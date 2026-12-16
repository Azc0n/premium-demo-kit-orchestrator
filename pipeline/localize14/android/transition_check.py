"""Regression checks on decoded frames of four localized Android demos.

Frame indices are zero based. The checks exercise the landing, the explanation
under Hide Read Time, the area occupied by the former upgrade toast, and the
screen position of both translated posts. No text dictionaries are needed.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path

import cv2 as cv
import numpy as np

from gallery_check import read_bands

WINDOWS = {
    'more_upload': [(288, 310)],
    'last_seen': [(401, 440)],
    'gifts': [(241, 380), (395, 464)],
    'translations': [(96, 161), (297, 354), (470, 503)],
}


def indicators(frame):
    b, _, r = frame.astype('i2').transpose(2, 0, 1)
    mask = np.uint8((b - r > 74) & (b > 180))
    return cv.connectedComponentsWithStats(mask)[2][1:]


def more_upload(samples):
    # Follow the file name beside the round progress control. The bubble's
    # height varies across languages, so measure the rest position first.
    shots = dict(samples)
    parts = indicators(shots[307])
    arcs = [(int(x), int(y)) for x, y, w, h, n in parts
            if 570 < y < 925 and 74 <= w <= 92 and 74 <= h <= 92 and n > 400]
    if len(arcs) != 1:
        return [307], {'progress_controls': arcs}
    left, top = arcs[0]
    x, y = left + 96, top - 6
    template = shots[307][y:y+43, x:x+155, 1].copy()
    positions, failed, scores = [], [], []
    for i, image in shots.items():
        score = cv.matchTemplate(image[y-12:1020, x:x+155, 1], template, cv.TM_CCOEFF_NORMED)
        offset = int(score.argmax()) - 12
        scores.append(float(score.max()))
        if (scores[-1] < .86 or (positions and offset > positions[-1] + 1)
                or (i >= 297 and abs(offset) > 1)):
            failed.append(i)
        positions.append(offset)
    # During the moving handoff, the previous export cut all pixels at
    # column 769. At native handoff the scrollbar then flashed on.
    contrast = [abs(float(image[241:931, 772:].mean()) -
                    float(image[241:931, 765:772].mean())) for image in shots.values()]
    if max(contrast) - min(contrast) > 12:
        failed.append(list(shots)[int(np.argmax(contrast))])
    return failed, dict(offsets=positions, minimum_score=round(min(scores), 4),
                        edge_range=round(max(contrast)-min(contrast), 2))


def last_seen(samples):
    # A full caption is followed by the Premium action row. The rounded
    # white row edge is an independent lower bound for the end of the text.
    failed, metrics = [], []
    for i, image in samples:
        rows = [int(y+h) for x, y, w, h, count in indicators(image)
                if 460 < y < 990 and (x < 142 or x > 620)
                and 50 <= w <= 75 and 29 <= h <= 48]
        if not rows:
            failed.append(i)
            continue
        y = max(rows)
        area = image[y+42:, 82:698]
        next_card = np.flatnonzero((area.min(2) > 249).mean(1) > .87)
        end = int(next_card[0]) if next_card.size else len(area)
        ink = np.flatnonzero((area[:end].max(2) < 196).sum(1) > 6)
        gap = end - int(ink[-1]) if ink.size else 0
        if ink.size < 36 or not next_card.size or gap < 8:
            failed.append(i)
        metrics.append((y, int(ink.size), gap, y+42+end))
    return failed, dict(minimum=list(min(metrics, default=())),
                        maximum=list(max(metrics, default=())))


def gifts(samples):
    failed, darkness, motion = [], [], {}
    previous = None
    for i, image in samples:
        if i < 395:
            # On a busy AVD, the cards can still advance while just the
            # model reel holds a frame. Isolate the reel from its captions
            # and the tap ring so that those cannot mask a stall.
            tile = cv.resize(image[129:380], (260, 84), interpolation=cv.INTER_AREA)
            if previous is not None:
                motion[i] = float(cv.absdiff(tile, previous).mean())
            previous = tile
            continue
        # This region must show the light gift table even while confetti
        # is passing over it. A toast covers more than half with charcoal.
        ratio = float((image[893:1022, 100:681].max(2) < 131).mean())
        darkness.append(ratio)
        if ratio > .22:
            failed.append(i)
    stalls = [i for i in motion if i-1 in motion and i+1 in motion
              and motion[i] < 1. and max(motion[i-1], motion[i+1]) > 4.5]
    if not motion or np.median(list(motion.values())) < 8.:
        stalls.append(241)
    return failed + stalls, dict(dark_area_peak=round(max(darkness), 4),
                                 reel_stalls=stalls, reel_frames=len(motion)+1)


def translations(samples):
    failed = []
    tops = [[], [], []]
    gaps = []
    first_top = None
    for i, image in samples:
        section = 0 if i < 200 else 1 if i < 400 else 2
        # The first post is separated from the previous one by a fine
        # wallpaper line. In the group, the top is just below the chips.
        counts = (image[:, 150:514].min(2) > 224).sum(1)
        if section == 0 and first_top is None:
            # Ukrainian starts with the English post, one line shorter.
            # Read its border once before the tap, then require the same
            # top for the entire transition, including the text reveal.
            first_top = 319 if counts[312:320].min() < 55 and counts[322:325].min() > 240 else 356
        y = first_top if section == 0 else 291
        # The encoder can spread a one-pixel antialiased edge over
        # two scanlines. Require a clear rise over a three-row window.
        matches = np.flatnonzero((counts[y-15:y+14] < 55) &
                                 (counts[y-13:y+16] > 187) &
                                 (counts[y-12:y+17] > 240))
        if not matches.size:
            failed.append(i)
            continue
        top = int(matches[np.argmin(np.abs(matches-13))]) + y - 13
        tops[section].append(top)
        if abs(top-y) > 4:
            failed.append(i)
        if section and (336 <= i <= 354 or i >= 490):
            # A reply and the original share a model. If only the quote
            # was rebound, the first bubble still draws at its old height
            # and dark text bleeds into the colored gap to the second one.
            near = np.flatnonzero(counts[top+112:840] < 60) + top + 112
            runs = np.split(near, np.flatnonzero(np.diff(near)>1)+1)
            gap = next((r for r in runs if 5 <= len(r) <= 21), None)
            if gap is None:
                failed.append(i)
                continue
            dark = int((image[gap[0]:gap[-1]+1, 148:550].max(2) < 115).sum())
            if dark > 8:
                failed.append(i)
            gaps.append(dark)
    return failed, dict(position_ranges=[[min(t), max(t)] if t else [] for t in tops],
                        maximum_spill=max(gaps, default=0))


CHECKS = dict(more_upload=more_upload, last_seen=last_seen, gifts=gifts,
              translations=translations)


def inspect(path, scene):
    samples = read_bands(path, WINDOWS[scene], np.s_[:])
    failed, details = CHECKS[scene](samples)
    return dict(status='inspect' if failed else 'ok', sha256=sha256(path.read_bytes()).hexdigest(),
                windows=WINDOWS[scene], failed_frames=sorted(set(failed)), **details)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    cv.setNumThreads(1)
    clips = json.loads((args.review/'clips.json').read_text())['clips']
    languages = sorted({key.split('/')[0] for key in clips})
    if len(languages) != 20:
        raise ValueError('Expected 20 languages')

    def run(key):
        clip = clips[key]
        info = inspect(args.review / clip['file'], key.split('/')[-1])
        if info['sha256'] != clip['sha256']:
            raise ValueError('Incorrect digest for '+key)
        return key, info

    names = [f'{lang}/Android/{scene}' for lang in languages for scene in WINDOWS]
    with ThreadPoolExecutor(args.jobs) as pool:
        rows = dict(pool.map(run, names))
    args.report.write_text(json.dumps(rows, ensure_ascii=False, indent=2)+'\n')
    return int(any(value['status'] != 'ok' for value in rows.values()))


if __name__ == '__main__':
    raise SystemExit(main())
