"""Check that the channel wallpaper stays still through both scrolls in “No Ads”."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scene_spec import DIRS

# Strips at the right edge, outside the cards and their share buttons.
STRIPS = {'iOS': np.s_[130:1000, 738:779], 'Android': np.s_[130:1000, 757:779]}
REACH = 9
# The ring of the tap on the close button spreads to the edge beside a wide ad,
# and on iOS the corner of that ad swings there as the duck pulls it away.
# The pattern is still matched on these frames, only brightness is left out.
# The widest translated ad (Italian) keeps its corner there until frame 134.
TOUCH = {'iOS': range(100, 136), 'Android': range(100, 122)}


def detail(area):
    area = area.astype('f')
    return area - cv.GaussianBlur(area, (0, 0), 5.)


def measure(frames, touch=()):
    """`frames` holds the green channel of one strip for every picture of a clip."""
    plate = np.median(frames[::6], axis=0)
    pattern = detail(plate)
    mark = pattern[REACH:-REACH, 2:-2]
    shift, drift, weakest = [], [], []
    for tick, area in enumerate(frames):
        match = cv.matchTemplate(detail(area), mark, cv.TM_CCOEFF_NORMED)
        dy, dx = np.unravel_index(match.argmax(), match.shape)
        shift.append(int(max(abs(dy - REACH), abs(dx - 2))))
        weakest.append(float(match[REACH, 2]))
        if tick in touch:
            drift.append(0.)
            continue
        # A patch from another part of the wallpaper differs over many rows.
        gap = np.abs(area.astype('f') - plate).mean(1)
        drift.append(float(np.convolve(gap, np.ones(12) / 12., 'valid').max()))
    result = dict(frames=len(frames), maxShift=max(shift), shiftFrame=int(np.argmax(shift)),
                  minPatternMatch=round(min(weakest), 3), matchFrame=int(np.argmin(weakest)),
                  maxLocalDifference=round(max(drift), 2), differenceFrame=int(np.argmax(drift)))
    still = result['maxShift'] == 0 and result['minPatternMatch'] > .7 and result['maxLocalDifference'] < 6.
    return dict(result, status='ok' if still else 'inspect')


def inspect(path, platform):
    movie = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    frames = []
    try:
        while True:
            valid, image = movie.read()
            if not valid:
                break
            frames.append(image[STRIPS[platform]][:, :, 1].copy())
    finally:
        movie.release()
    if len(frames) != 280:
        raise ValueError((path, len(frames)))
    return measure(np.stack(frames), TOUCH[platform])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=3)
    args = parser.parse_args()
    cv.setNumThreads(1)
    clips = json.loads((args.review / 'clips.json').read_bytes())['clips']

    def run(key):
        path = args.review / clips[key]['file']
        sha = hashlib.sha256(path.read_bytes()).hexdigest()
        if sha != clips[key]['sha256']:
            raise ValueError(('Changed clip', key))
        return key, dict(sha256=sha, **inspect(path, key.split('/')[1]))

    keys = [f'{lang}/{platform}/no_ads' for lang in DIRS for platform in STRIPS]
    with ThreadPoolExecutor(args.workers) as pool:
        results = dict(pool.map(run, keys))
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(results, indent=2) + '\n')
    bad = [key for key in keys if results[key]['status'] != 'ok']
    print(len(keys), 'checked, inspect', bad)
    return bool(bad)


if __name__ == '__main__':
    raise SystemExit(main())
