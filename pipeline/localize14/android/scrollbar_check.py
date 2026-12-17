"""No scroll indicator may show at either edge of an Android clip.

The system draws its thumb as a flat translucent strip, eight pixels wide in
the published frame, flush with the edge of the list. It darkens whatever lies
under it by the same known share on every row and ends sharply. A wallpaper
line, a photo, a popup or a sliding page fails at least one of these tests.
Frame numbers in the report start from zero.
"""
import argparse
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2 as cv
import numpy as np

sys.path.insert(1, str(Path(__file__).resolve().parents[1]))
from scene_spec import DIRS, SCENES

ROWS = slice(96, 1062)          # between the rounded corners of the display
# Columns under the thumb, beside it, and directly at its inner border.
EDGES = {'right': (slice(773, 778), slice(763, 769), slice(770, 772)),
         'left': (slice(2, 7), slice(11, 17), slice(8, 10))}
SHORTEST, LONGEST = 48, 900
THUMB = -.364                   # log ratio of a fully shown thumb to its surroundings


def strips(shade, border=None):
    """Runs of rows that carry exactly the tint of the thumb."""
    tinted = np.abs(shade-THUMB) < .045
    # A bubble or a date may cross the strip for a few rows.
    tinted = cv.morphologyEx(tinted.astype('u1')[:, None], cv.MORPH_CLOSE, np.ones((7, 1), 'u1'))[:, 0]
    marks = np.flatnonzero(np.diff(np.r_[0, tinted, 0]))
    for top, bottom in zip(marks[::2], marks[1::2]):
        if not SHORTEST <= bottom-top <= LONGEST:
            continue
        body = shade[top+3:bottom-3]
        level = float(np.median(body))
        if abs(level-THUMB) > .0145 or np.median(np.abs(body-level)) > .014:
            continue
        # A popup over a darker wallpaper ends elsewhere, not where a thumb would.
        if border is not None and np.median(border[top+3:bottom-3]) > .75*THUMB:
            continue
        # The other end can lie behind the input or leave the screen.
        ends = [shade[max(0, top-22):max(0, top-5)], shade[bottom+5:bottom+22]]
        if not any(len(e) >= 10 and abs(np.median(e)) < .04 for e in ends):
            continue
        yield int(top)+ROWS.start, int(bottom)+ROWS.start, round(level, 3)


def inspect(path):
    video = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    seen = {side: [] for side in EDGES}
    count = 0
    while True:
        ok, frame = video.read()
        if not ok:
            break
        for side, (edge, *lanes) in EDGES.items():
            # The change must not depend on the colour below.
            outer, inner, beside = (frame[ROWS, lane].astype('f').mean((1, 2))+6. for lane in (edge, *lanes))
            found = list(strips(np.log(outer/inner), np.log(outer/beside)))
            if found:
                seen[side].append((count, *max(found, key=lambda s: s[1]-s[0])))
        count += 1
    video.release()
    hits = []
    for side, rows in seen.items():
        run = []
        for row in rows+[(10**9, 0, 0, 0.)]:
            if run and row[0]-run[-1][0] > 2:
                # The shortest flash of a thumb in Review 16 lasted three frames.
                if len(run) >= 3:
                    hits.append(dict(side=side, frames=[run[0][0], run[-1][0]], rows=[run[len(run)//2][1], run[len(run)//2][2]],
                                     tint=run[len(run)//2][3]))
                run = []
            run.append(row)
    return count, hits


def job(task):
    key, path = task
    count, hits = inspect(path)
    return key, dict(status='inspect' if hits else 'ok', frames=count, strips=hits,
                     sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--review', type=Path, required=True, help='Review folder with clips.json')
    cli.add_argument('--report', type=Path, required=True)
    cli.add_argument('--lang', nargs='+', choices=DIRS, default=list(DIRS))
    cli.add_argument('--scene', nargs='+', choices=SCENES, default=list(SCENES))
    cli.add_argument('--workers', type=int, default=3)
    args = cli.parse_args()
    clips = json.loads((args.review/'clips.json').read_text())['clips']
    keys = [f'{code}/Android/{name}' for code in args.lang for name in args.scene]
    tasks = [(key, args.review/clips[key]['file']) for key in keys]
    with ProcessPoolExecutor(args.workers) as pool:
        result = dict(pool.map(job, tasks))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=1)+'\n')
    failed = {k: v['strips'] for k, v in result.items() if v['status'] != 'ok'}
    for key, hits in failed.items():
        print(key, *(f"{h['side']} {h['frames'][0]}-{h['frames'][1]} y{h['rows'][0]}-{h['rows'][1]} {h['tint']}" for h in hits))
    print(f'{len(result)-len(failed)} of {len(result)} clips without a scroll indicator')
    return 1 if failed else 0


if __name__ == '__main__':
    raise SystemExit(main())
