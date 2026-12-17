"""Measure clearance between the Settings title, with or without a status emoji, and Search in iOS exports."""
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


# Fully docked titles, before the next page starts fading the toolbar.
WINDOWS = {'last_seen': (43, 94), 'message_privacy_legacy': (49, 101)}
# This account shows its plain name, without a status emoji or a Premium star.
PLAIN = {'message_privacy_legacy'}


def samples(path, start, stop):
    movie = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    try:
        if not movie.isOpened() or (movie.get(3), movie.get(4)) != (780, 1170):
            raise ValueError('Invalid iOS raster')
        movie.set(cv.CAP_PROP_POS_FRAMES, start)
        for i in range(start, stop):
            ok, frame = movie.read()
            if not ok:
                raise ValueError(f'Missing frame {i}')
            yield i, frame
    finally:
        movie.release()


def measure(frame, reference, plain=False):
    # The length of Edit pushes Search left by a language-specific amount.
    # The recorded Search glyph identifies the centre of its 44 pt glass.
    score_map = cv.matchTemplate(frame[115:219, 302:719, 1], reference, cv.TM_CCOEFF_NORMED)
    _, score, _, (x, _) = cv.minMaxLoc(score_map)
    if score < .8:
        raise ValueError('Missing Search glyph')
    edge = x + 302 + 28 - round(22 * 780 / 402)
    # Both scripts use yellow emoji. Ignore isolated compression noise and
    # the blurred list icons behind the QR control on the far left.
    b, g, r = frame[136:197, 138:edge].astype('i2').transpose(2, 0, 1)
    yellow = (r-b > 82) & (g-b > 29) & (r > 137)
    blue = (b-r > 90) & (b > 150)
    ink = np.maximum(np.maximum(r, g), b) < 118 if plain else yellow
    cols = np.flatnonzero(ink.sum(0) >= 2)
    gap = int(edge-138-cols[-1]) if len(cols) else -1
    badge = 0
    if plain and len(cols):
        # A badge would stand right after the last letter of the name.
        after = np.s_[:, max(0, cols[-1]-40):]
        badge = int(np.count_nonzero((yellow | blue)[after]))
    return gap, int(ink.sum()), edge, float(score), badge


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    cv.setNumThreads(1)
    clips = json.loads((args.review / 'clips.json').read_bytes())['clips']

    def path_for(key):
        item = clips[key]
        path = args.review / item['file']
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != item['sha256']:
            raise ValueError('Review digest mismatch')
        return path, digest

    try:
        reference_path, _ = path_for('en/iOS/last_seen')
        reference = next(samples(reference_path, 80, 81))[1][140:195, 548:604, 1].copy()
    except (OSError, KeyError, ValueError, cv.error) as exc:
        reference = None
        reference_error = f'English Search reference unavailable: {exc}'

    def check(key):
        scene = key.split('/')[-1]
        start, stop = WINDOWS[scene]
        result = dict(status='inspect', sha256=None, first=start, last=stop-1)
        try:
            path, result['sha256'] = path_for(key)
            if reference is None:
                raise ValueError(reference_error)
            if not timeline(path, frames(scene, 'iOS')):
                raise ValueError('Invalid frame count or timestamps')
            rows = [measure(f, reference, scene in PLAIN) for _, f in samples(path, start, stop)]
            gaps, area, edges, scores, badges = zip(*rows)
            result.update(minGapPx=min(gaps), minStatusInkPx=min(area),
                          closestFrame=start+gaps.index(min(gaps)),
                          searchLeftPx=round(float(np.median(edges))),
                          searchMatch=round(min(scores), 4), maxBadgePx=max(badges))
            # The design inset is 8 pt (15.5 px). Allow for glyph
            # overhang, colour bleed and rounding after export.
            if min(gaps) >= 12 and min(area) >= 90 and max(badges) < 30:
                result['status'] = 'ok'
        except (OSError, KeyError, ValueError, cv.error) as exc:
            result['error'] = str(exc)
        return key, result

    keys = [f'{code}/iOS/{name}' for code in DIRS for name in WINDOWS]
    with ThreadPoolExecutor(args.workers) as pool:
        results = dict(pool.map(check, keys))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(results, indent=2) + '\n')
    failures = [k for k in keys if results[k]['status'] != 'ok']
    print(len(keys), 'checked, inspect', failures)
    return bool(failures)


if __name__ == '__main__':
    raise SystemExit(main())
