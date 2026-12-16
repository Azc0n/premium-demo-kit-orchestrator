"""Verify the two thumb contours and the next emoji row in each localized effects MP4.

All frame numbers are zero based. On the original faulty grade the zoom
landed between rows while the panel expanded. It truncated the hands and
expanded the smile below them into two disconnected halves. Measure the
visible shapes in the export, independently of the capture's tap file.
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

SCENE = 'effects'
# Avoid the tap pulse and the foreground heart burst over both fingers.
# Include every tick of the tray transition and of the subsequent hold.
WINDOWS = ((76, 112), (165, 191), (259, 372))


def components(image, ios):
    x0, x1, y0 = (55, 234, 170) if ios else (94, 319, 108)
    b, g, r = cv.split(image[y0:890 if ios else 649, x0:x1].astype('i2'))
    gold = np.uint8((r-b > 74) & (g-b > 30) & (r > 150) & (g > 80))
    _, labels, stats, _ = cv.connectedComponentsWithStats(gold)
    result = []
    for n, stat in enumerate(stats[1:], 1):
        x,y,w,h,area = map(int, stat)
        if area < 480 or w < 24 or h < 22 or w > 85 or h > 92:
            continue
        tile = labels[y:y+h, x:x+w] == n
        # A straight extraneous boundary is often longer than the entire
        # native cuff. Check interior silhouette jumps as well as both ends.
        rows = tile.sum(axis=1)
        edge = int(max(rows[0], rows[-1], np.max(np.abs(np.diff(rows)))))
        result.append((x+x0+w//2, y+y0+h//2, w, h, area, edge))
    return sorted(result, key=lambda box: box[1])


def foreground(frame, u, v):
    # A green heart passes *in front of* the Android down thumb. Require
    # evidence of that overlay in the missing pixels of the target slot.
    b, g, r = cv.split(frame[v-31:v+32, u-28:u+29].astype('i2'))
    return int(((g-r > 54) & (b-r > 32) & (g > 92)).sum())


def check_preview(cap, reject):
    """Detect the outgoing bubble independently of its text and the tap track.

    Its exposed left edge gives the real top even under a particle burst.
    Count the green fill across the body as well, so a sliver visible beside
    an overlapping white sheet cannot pass as a visible preview.
    """
    first, last = 81, 599
    cap.set(cv.CAP_PROP_POS_FRAMES, first)
    tops, support = [], []
    for i in range(first, last+1):
        ok, frame = cap.read()
        if not ok:
            raise ValueError(f'Missing preview frame {i}')
        b, g, r = cv.split(frame[276:866, 58:642].astype('i2'))
        bubble = (g > 232) & (r > 191) & (r-b > 8) & (g-b > 24) & (b < 231)
        # The native bottom edge is at y=652 for this 780 px viewport.
        # Require support on the same row beyond the left margin. A
        # yellow hand crosses the margin during the compact transition.
        band = np.flatnonzero((bubble[:, :78].sum(axis=1)>20) & (bubble.sum(axis=1)>180))
        pixels = int(bubble[652-276:, 100:].sum())
        support.append(pixels)
        if pixels < 9400 or not len(band):
            reject(i, 'Outgoing draft hidden by effect picker')
            continue
        top = int(band[0])+276
        tops.append(top)
        if abs(top-673) > 2:
            reject(i, f'Draft top at {top}, expected below the expanded picker')
    return dict(first=first, last=last, count=len(tops), min_gap=min(tops,default=0)-652,
                max_gap=max(tops,default=0)-652, min_visible_pixels=min(support))


def picker_ink(frame):
    """Four fully exposed rows between the end of the spring and the tap."""
    paper = frame[234:514, 164:724].min(axis=2)
    cells = paper.reshape(4, 70, 8, 70)[:, 5:-5, :, 5:-5]
    # A late document can show a translucent thumbnail in an otherwise
    # complete row. Check each cell independently of the rest of the row.
    # The tiny green spark at the end of row two is mostly transparent.
    ink = (cells < 143).sum(axis=(1, 3)).ravel()
    return np.delete(ink, 7)


def check_composer(cap, reject):
    """Look for full or partial numeric keys across the field after Send."""
    first, last = 618, 632
    cap.set(cv.CAP_PROP_POS_FRAMES, first)
    peaks = []
    for i in range(first, last+1):
        ok, frame = cap.read()
        if not ok:
            raise ValueError(f'Missing composer frame {i}')
        # Hint text and smiley are gray. The number keys have black ink.
        ink = int((frame[805:904, 15:279].max(axis=2) < 75).sum())
        peaks.append(ink)
        if ink > 80:
            reject(i, 'Numeric keyboard overlaps the composer')
    return dict(first=first, last=last, peak_dark_pixels=max(peaks))


def inspect(path, platform):
    ios = platform == 'iOS'
    count = frames(SCENE, platform)
    cap = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    problems = {}
    samples = [[], []]
    positions = {}
    neighbors = []
    overlay = []
    picker = {}
    def reject(i, message):
        problems.setdefault(i, []).append(message)
    try:
        if tuple(cap.get(n) for n in (3, 4, 5, 7)) != (780, 1170, 60, count):
            raise ValueError('Unexpected resolution, speed or length')
        for start, end in WINDOWS:
            cap.set(cv.CAP_PROP_POS_FRAMES, start)
            for i in range(start, end+1):
                ok, frame = cap.read()
                if not ok:
                    raise ValueError(f'Missing frame {i}')
                if not ios and 81 <= i <= 112:
                    # AVD loading can yield a blank heart even when both
                    # thumbs have already reached their full-size pose.
                    b, g, r = cv.split(frame[569:633,261:325])
                    if np.count_nonzero((g<145)&(r>142)&(b<145)) < 950:
                        reject(i, 'Missing heart in compact picker')
                if not ios and 310 <= i < 320:
                    ink = picker_ink(frame)
                    picker[i] = int(ink.min())
                    for cell in np.flatnonzero(ink < 150):
                        row, column = divmod(int(cell) + int(cell >= 7), 8)
                        reject(i, f'Late emoji in picker row {row+2} column {column+1}')
                shapes = components(frame, ios)
                if len(shapes) < 2:
                    reject(i, 'Missing thumb')
                    continue
                a,b = sorted(shapes[:2])
                positions[i] = (a[0], a[1], b[0], b[1])
                if ios:
                    centered = abs(a[0]-104) < 14 and abs(b[0]-189) < 14
                else:
                    centered = 130 <= a[0] <= 204 and 60 <= b[0]-a[0] <= 82
                if not centered or abs(a[1]-b[1]) > (40 if ios else 22):
                    reject(i, f'Unexpected pair {a[:2]}, {b[:2]}')
                for j, (x,y,w,h,ink,edge) in enumerate((a,b)):
                    if not ios and j == 1 and 270 <= i <= 288:
                        cover = foreground(frame, a[0]+71, a[1]+9)
                        if cover >= 90 and ink >= 800 and ink+cover >= 1590:
                            overlay.append(i)
                            continue
                    samples[j].append((w,h,ink,edge))
                    if ios:
                        whole = 48 <= w <= 68 and 40 <= h <= 72 and ink >= (1780 if j else 1850)
                    else:
                        whole = 48 <= w <= 62 and 51 <= h <= 67 and ink >= (1620 if j else 1790)
                    if not whole or edge >= 46:
                        reject(i, f'Clipped thumb {j+1} {(w,h,ink,edge)}')
                # The first smile below the fingers is fully exposed by
                # this point. A cut through its mouth widens it by 16px.
                if ios and 273 <= i <= 286 or not ios and 313 <= i <= 350:
                    candidates = [box for box in shapes[2:]
                                  if abs(box[0]-a[0]) <= 12 and 55 < box[1]-a[1] < 113]
                    if not candidates:
                        reject(i, 'Missing next row')
                        continue
                    x,y,w,h,ink,edge = candidates[0]
                    neighbors.append((i,w,h,edge))
                    if not (40 <= w <= 59 and 43 <= h <= 63) or edge >= 43:
                        reject(i, f'Split next row {(w,h,edge)}')
        for i in range(264, 288):
            if i not in positions or i-1 not in positions:
                continue
            change = np.subtract(positions[i], positions[i-1])
            vertical = change[3]-change[1]
            if ios and 266 <= i <= 268 and i+1 in positions:
                # The preview uses animated hands. At the first tick of
                # the grid iOS switches both to the still pose. This moves
                # the down thumb from 6 pixels above to 7 below before
                # optical scaling. Accept only a sustained pose change.
                def separation(index):
                    return positions[index][3]-positions[index][1]
                if (-11 <= separation(i-1) <= -5 and 7 <= separation(i) <= 12
                        and abs(separation(i+1)-separation(i)) <= 3):
                    vertical -= 17
            if abs(change[0]-change[2]) > 12 or abs(vertical) > 18:
                reject(i, 'Hands moved apart')
        preview = None if ios else check_preview(cap, reject)
        composer = None if ios else check_composer(cap, reject)
    finally:
        cap.release()
    pts = timeline(path, count)
    return dict(status='ok' if pts and not problems else 'inspect', frames=count, pts=pts,
                examined=sum(b-a+1 for a,b in WINDOWS), intervals=WINDOWS, covered=overlay,
                minimum_ink=[min((s[2] for s in group),default=0) for group in samples],
                max_horizontal_edge=[max((s[3] for s in group),default=0) for group in samples],
                neighbor_frames=len(neighbors), max_neighbor_width=max((s[1] for s in neighbors),default=0),
                preview=preview, composer=composer, picker_min_ink=picker, failed=sorted(problems), issues=problems)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    cv.setNumThreads(1)
    entries = json.loads((args.review/'clips.json').read_text())['clips']

    def run(pair):
        code, platform = pair
        key = f'{code}/{platform}/{SCENE}'
        digest = None
        try:
            item = entries[key]
            path = args.review/item['file']
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != item['sha256']:
                raise ValueError('Review digest mismatch')
            result = inspect(path, platform)
        except (KeyError, ValueError, OSError, cv.error) as exc:
            result = dict(status='inspect', error=str(exc))
        return key, dict(sha256=digest, **result)

    pairs = [(code, platform) for code in DIRS for platform in ('iOS', 'Android')]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = dict(pool.map(run, pairs))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(results, indent=2)+'\n')
    return int(any(item['status'] != 'ok' for item in results.values()))


if __name__ == '__main__':
    raise SystemExit(main())
