"""Validate both Russian profile titles on the encoded MP4s.

Follow the two slides independently of the compositor. During a transition
only compare the exposed portions of the chat and conversation list. Check
the suffix even when its former ellipsis had the same number of components.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from continuity import tap_pixels, timeline

# left, top, right, bottom in the delivered 780x1170 viewport
BOXES = {'iOS': ((200, 134, 565, 177), (166, 625, 580, 663)),
         'Android': ((211, 120, 603, 161), (146, 692, 564, 731))}


def reference(cap, box, index):
    cap.set(cv.CAP_PROP_POS_FRAMES, index)
    ok, frame = cap.read()
    if not ok:
        raise ValueError(f'No frame {index}')
    l, t, r, b = box
    tile = frame[t:b, l:r, 1].copy()
    stats = cv.connectedComponentsWithStats(np.uint8(tile < 112))[2][1:]
    letters = sorted((x, w, h) for x, y, w, h, n in stats if n > 15)
    # There are 23 letters, one detached right stroke (ы), and one accent (й).
    if len(letters) != 25 or min(min(w, h) for x, w, h in letters[-3:]) < 10:
        raise ValueError(f'f{index}: missing or truncated «ель»')
    margin = tile.shape[1] - sum(letters[-1][:2])
    if letters[0][0] < 1 or not 1 <= margin <= 9:
        raise ValueError(f'f{index}: name against the edge of the title')
    return tile


def position(index, ios):
    (a, b), (c, d) = ((27, 71), (150, 197)) if ios else ((88, 123), (187, 219))
    if index < a or index >= d:
        return 0.
    if b <= index <= c:
        return 780.
    t = (index-a)/(b-a) if index < b else (index-c)/(d-c)
    remainder = (1.-t)**6*(1.+6.*t)
    return (1.-remainder if index < b else remainder)*780.


def compare(frame, box, ref, edge, row):
    l, t, r, b = box
    offset = round(-.3*(780.-edge) if row else edge)
    left = max(0, l+offset)
    right = min(round(edge)-4 if row else 780, r+offset)
    if right-left < 50:
        return None
    sample = frame[t:b, left:right]
    expected = ref[:, left-l-offset:right-l-offset]
    # Exclude the occluding 3D star. Never mask black glyphs or the pale tap.
    blue, green, red = cv.split(sample)
    star = (cv.subtract(blue, np.minimum(green, red)) > 74) & (blue > 155)
    keep = cv.dilate(np.uint8(star), np.ones((7, 7), 'u1')) == 0
    if keep.sum() < 600:
        return None
    x = green[keep].astype('f')
    y = expected[keep].astype('f')
    x -= x.mean()
    y -= y.mean()
    norm = np.sqrt((x*x).sum(dtype='d')*(y*y).sum(dtype='d'))
    return round(float((x*y).sum(dtype='d'))/max(norm, 1.), 4)


def inspect(path, platform):
    ios = platform == 'iOS'
    cap = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    try:
        if not ios:
            error = tap_pixels(cap)
            if error:
                raise ValueError(error)
        boxes = BOXES[platform]
        refs = [reference(cap, box, i) for box, i in zip(boxes, (0, 110 if ios else 156))]
        cap.set(cv.CAP_PROP_POS_FRAMES, 0)
        checks = [[], []]
        sizes = []
        failed = []
        for i in range(300):
            ok, frame = cap.read()
            if not ok:
                raise ValueError(f'No frame {i}')
            if not i:
                first = frame
            edge = position(i, ios)
            visible = False
            for which, (box, title) in enumerate(zip(boxes, refs)):
                corr = compare(frame, box, title, edge, which)
                if corr is None:
                    continue
                visible = True
                checks[which].append((corr, i))
                if corr < (.95 if edge in (0., 780.) else .90):
                    failed.append(i)
            if not visible:
                failed.append(i)
            landed = 86 <= i < 149 if ios else 144 <= i < 164
            if landed:
                x, y = (604, 642) if ios else (583, 706)
                blue, green, _ = cv.split(frame[y-15:y+15, x-15:x+15])
                sizes.append(int((cv.subtract(blue, green) > 55).sum()))
        if min(sizes) < max(100, .82*max(sizes)):
            raise ValueError('Unstable badge after landing')
        loop = np.array_equal(first, frame)
    finally:
        cap.release()
    pts = timeline(path, 300)
    return dict(status='ok' if loop and pts and not failed else 'inspect', pts=pts,
                loop=loop, frames=300, failed=sorted(set(failed)),
                badge_pixels=[min(sizes), max(sizes)], samples=[len(s) for s in checks],
                worst_correlation=[min(s) for s in checks])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    cv.setNumThreads(1)
    clips = json.loads((args.review/'clips.json').read_bytes())['clips']
    results = {}
    for platform in BOXES:
        key = f'ru/{platform}/profile_badge'
        digest = None
        try:
            item = clips[key]
            path = args.review/item['file']
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != item['sha256']:
                raise ValueError('Review digest mismatch')
            data = inspect(path, platform)
        except (OSError, ValueError, KeyError, cv.error) as exc:
            data = dict(status='inspect', error=str(exc))
        results[key] = dict(sha256=digest, **data)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(results, indent=2)+'\n')
    return int(any(entry['status'] != 'ok' for entry in results.values()))


if __name__ == '__main__':
    raise SystemExit(main())
