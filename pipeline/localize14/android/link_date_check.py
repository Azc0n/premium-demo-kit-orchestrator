"""Check the Android business_links date in the exported phone crop.

Run with --review Review-17 --report links.json. The test uses the delivered
video alone, without the AVD take or any external colour reference.
"""
import argparse
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scene_spec import DIRS

SCENE = 'business_links'
# The date enters from below the outgoing bubble. Wait until its full
# height is visible in every locale. Follow the exit to the screen edge.
FIRST, LAST = 429, 503


def measure(frame, i):
    top = 590
    x0, x1 = (0, 780) if i >= 497 else (270, 510)
    crop = frame[top:972, x0:x1]
    # Select the mauve-to-copper material in BGR. The raw Pixel service
    # colour is much darker, and its wallpaper is visible through text.
    fill = cv.inRange(crop, (68, 111, 126), (173, 145, 215))
    # Thin strokes of the wallpaper can touch the outside of the pill.
    fill = cv.morphologyEx(fill, cv.MORPH_OPEN, np.ones((5, 5), "u1"))
    count, _, boxes, _ = cv.connectedComponentsWithStats(fill)
    pills = []
    for label in range(1, count):
        x, y, w, h, area = map(int, boxes[label])
        if not (64 <= w <= 188 and 37 <= h <= 47 and area >= .45*w*h):
            continue
        if i < 497 and abs(x0+x+w/2-390) > 4:
            continue
        pills.append((x, y, w, h))
    if len(pills) != 1:
        raise ValueError(f'Expected one date, found {len(pills)}')
    x, y, w, h = pills[0]
    # Tall Arabic glyphs and touching strokes may split the material into
    # several contours. Include enclosed spaces and omit the outer edge.
    yy, xx = np.ogrid[:h, :w]
    dx = np.maximum(0., np.abs(xx+.5-w/2)-(w-h)/2)
    core = np.hypot(dx, yy+.5-h/2) < h/2-3.
    roi = crop[y:y+h, x:x+w]
    letters = (roi.min(2) > 211) & core
    if letters.sum() < 100:
        raise ValueError('No readable localized date')
    # Encoded 4:2:0 chroma spreads into white strokes by about two pixels.
    # Use luminance to check even small enclosed areas between them.
    gray = cv.cvtColor(roi, cv.COLOR_BGR2GRAY)
    bg = core & (gray < 167)
    if bg.sum() < .48 * w*h:
        raise ValueError('Incomplete date fill')
    dark = int((bg & (gray < 112)).sum())
    clean = bg & (cv.dilate(np.uint8(gray > 167), np.ones((5,5),'u1')) == 0)
    if not clean.any():
        raise ValueError('No material outside text')
    level = gray[clean]
    spread = float(np.percentile(level, 95)-np.percentile(level, 5))
    if dark > 5 or spread > 8.:
        raise ValueError(f'Date contains dark or patterned pixels ({dark}, spread {spread:.1f})')
    return dict(y=top+y, red=int(np.median(roi[:, :, 2][clean])),
                text=int(letters.sum()), dark=dark, spread=spread)


def inspect(path):
    video = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    rows, errors = {}, {}
    try:
        if [video.get(k) for k in (3, 4, 5, 7)] != [780, 1170, 60, 540]:
            raise ValueError('Unexpected phone crop, rate or length')
        video.set(cv.CAP_PROP_POS_FRAMES, FIRST)
        for i in range(FIRST, LAST+1):
            ok, frame = video.read()
            if not ok:
                raise ValueError(f'Could not decode frame {i}')
            try:
                rows[i] = measure(frame, i)
            except ValueError as exc:
                errors[i] = str(exc)
    finally:
        video.release()
    # Both bubbles move the date upward onto the warmer wallpaper.
    if not errors:
        if rows[445]['y'] - rows[486]['y'] < 145 or rows[486]['red'] - rows[445]['red'] < 20:
            errors[486] = 'The date did not follow the conversation or the warm tint'
    return dict(status='inspect' if errors else 'ok', intervals=[[FIRST, LAST]],
                examined=LAST-FIRST+1, failed=sorted(errors), issues=errors,
                max_spread=max((row['spread'] for row in rows.values()), default=None),
                min_text=min((row['text'] for row in rows.values()), default=0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--review', type=Path, help='Review folder containing clips.json')
    mode.add_argument('--finished', type=Path, help='Output folder containing english and graded')
    parser.add_argument('--report', type=Path)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    cv.setNumThreads(1)
    if args.review:
        entries = json.loads((args.review/'clips.json').read_text())['clips']

    def run(code):
        key = f'{code}/Android/{SCENE}'
        digest = None
        try:
            if args.review:
                item = entries[key]
                path = args.review/item['file']
                expected = item['sha256']
            else:
                base = args.finished
                folder = base/'english/Android' if code == 'en' else base/'graded/android'/code
                path = folder/(SCENE+'.mp4')
                expected = json.loads(path.with_suffix('.json').read_text())['output']
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != expected:
                raise ValueError('Clip digest mismatch')
            result = inspect(path)
        except (KeyError, ValueError, OSError, cv.error) as exc:
            result = dict(status='inspect', error=str(exc))
        return key, dict(sha256=digest, **result)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = dict(pool.map(run, DIRS))
    text = json.dumps(results, indent=2)+'\n'
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(text)
    else:
        print(text, end='')
    return int(any(row['status'] != 'ok' for row in results.values()))


if __name__ == '__main__':
    raise SystemExit(main())
