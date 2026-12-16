"""Assess per-frame contrast of the genuine system clock, Wi-Fi and battery."""
import argparse
import hashlib
import json
from pathlib import Path
import cv2 as cv
import numpy as np

cv.setNumThreads(1)
PARTS = {
    'Android': (28, 73, ((41, 135), (662, 705), (705, 739))),
    'iOS': (39, 87, ((115, 198), (530, 585), (586, 640), (640, 705)))
}


def groups(mask, limit=18):
    pairs = np.flatnonzero(np.diff(np.r_[0, mask, 0])).reshape(-1, 2)
    return ' '.join(str(i) + ('-' + str(j-1) if j-i > 1 else '') for i, j in pairs[:limit])


def probe(frame, sections):
    masks = []
    for x1, x2 in sections:
        f = frame[:, x1:x2]
        bg = np.median(f)
        lo, hi = np.percentile(f, [4, 96])
        # Detect the original foreground from the first frame of each file.
        # Android uses several clocks, backed by different native glyphs.
        bright = hi - bg > bg - lo
        ink = ((f - bg) if bright else (bg - f))
        full = np.percentile(ink, 96)
        if full < 18:
            return None
        core = ink > full * .78
        ring = cv.dilate((ink > .2 * full).astype('uint8'), np.ones((5, 5), 'uint8')) == 0
        if min(core.sum(), ring.sum()) < 16:
            return None
        masks.append((x1, x2, core, ring))
    return masks


def scan(path):
    y0, y1, parts = PARTS[path.parent.name]
    cap = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    if not cap.isOpened() or cap.get(3) != 780 or cap.get(4) != 1170:
        raise ValueError(path)
    rows = []
    for i in range(int(cap.get(cv.CAP_PROP_FRAME_COUNT))):
        ok, f = cap.read()
        if not ok:
            raise ValueError((path, i))
        gray = cv.cvtColor(f[y0:y1], cv.COLOR_BGR2GRAY)
        if i == 0:
            masks = probe(gray.astype('f'), parts)
            if masks is None:
                break
        line = []
        for a, b, core, ring in masks:
            tile = gray[:, a:b]
            line.append([int(np.median(tile[core])), int(np.median(tile[ring]))])
        rows.append(line)
    cap.release()
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('folder', type=Path)
    ap.add_argument('cache', type=Path)
    ap.add_argument('--only', nargs='*')
    args = ap.parse_args()
    args.cache.mkdir(exist_ok=True, parents=True)
    for movie in sorted(args.folder.glob('*/*.mp4')):
        if movie.parent.name not in PARTS or (args.only and movie.stem not in args.only):
            continue
        key = str(movie.relative_to(args.folder))
        sig = hashlib.sha256(movie.read_bytes()).hexdigest()
        path = args.cache / (sig + '.json')
        if path.is_file():
            rows = json.loads(path.read_text())['values']
        else:
            rows = scan(movie)
            path.write_text(json.dumps(dict(clip=key, values=rows), separators=(',', ':')))
        if not rows:
            print(key, 'no visible status bar', flush=True)
            continue
        v = np.asarray(rows)
        diff = abs(v[:, :, 0] - v[:, :, 1])
        low = (diff < 36).any(axis=1)
        print(key, 'min', diff.min(axis=0).tolist(), 'low', int(low.sum()), groups(low), flush=True)


if __name__ == '__main__':
    main()
