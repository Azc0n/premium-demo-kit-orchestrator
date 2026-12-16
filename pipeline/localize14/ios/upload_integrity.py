"""Inspect the composer and the recent-files list in every iOS 4 GB export.

Uses decoded Review MP4s only. Frame numbers are zero-based and inclusive.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from continuity import timeline
from scene_spec import DIRS, frames


def composer(frame, tick, reference):
    # Only the moving sheet can legitimately obscure the input, and only
    # from below. Find its upper edge from neutral pixels across the chat.
    stop = 1114
    if tick in (124, 125) or 284 <= tick <= 288:
        start = 980 if tick < 126 else 1028
        band = frame[start:1116, 158:623]
        gray = (band.min(2) > 218) & (np.ptp(band, axis=2) < 16)
        sheet = np.flatnonzero(gray.mean(1) > .83)
        if len(sheet):
            stop = start+int(sheet[0])-2
    if stop < 1070:
        return None
    failures = []
    # The tapping finger obscures and shrinks the paperclip briefly.
    # At other times the entire clip must stay anchored, even while the
    # placeholder, microphone and send icon change in frames 358..365.
    bottom = min(stop, 1104)
    clip = frame[1052:bottom, 65:121, 1]
    target = reference[:len(clip)]
    if 117 <= tick <= 125:
        scores = cv.matchTemplate(frame[1048:bottom+4, 61:125, 1], target,
                                  cv.TM_CCOEFF_NORMED)
        score = float(scores.max())
        if score < .25:
            failures.append('tap')
    else:
        score = float(cv.matchTemplate(clip, target, cv.TM_CCOEFF_NORMED)[0, 0])
        if score < .92 or (clip < 112).sum() < .85*(target < 112).sum():
            failures.append('paperclip')
    # The glass transmits blue wallpaper. Its red component remains well
    # above that of bare wallpaper. Measure four strips independently, so
    # a partial cut cannot be hidden by the intact paperclip or blue card.
    area = frame[1048:min(1108, stop), 224:560, 2]
    strips = area.reshape(len(area), 4, 84)
    glass = float(np.min(np.median(strips, axis=(0, 2))))
    if glass < 169:
        failures.append('field')
    if stop >= 1112:
        rim = frame[1106:1112, 224:560, 2].reshape(6, 4, 84)
        if rim.mean((0, 2)).min() < 173:
            failures.append('bottom')
    if stop >= 1104:
        button = frame[1044:1109, 640:723]
        if tick <= 125 or tick >= 366:
            blue = cv.inRange(button, (174, 65, 0), (255, 204, 103))
            if cv.countNonZero(blue) < 1900:
                failures.append('send')
        elif tick <= 358 and (button.max(2) < 105).sum() < 285:
            failures.append('microphone')
    return failures, score, glass


def icon(crop, top, blue=False):
    # Locate real file icons regardless of label language. The warm ZIPs
    # alternate with a cool DOC. A row label must never enter the mask.
    if blue:
        mask = cv.inRange(crop, (196, 136, 0), (255, 238, 160))
    else:
        mask = cv.inRange(crop, (34, 65, 191), (146, 203, 255))
    contours = cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]
    for c in sorted(contours, key=cv.contourArea, reverse=True):
        x, y, w, h = cv.boundingRect(c)
        if 45 <= w <= 95 and 45 <= h <= 95:
            return x, y+top, w, h
    return None


def file_rows(frame, tick):
    # Under a rigid list pan the two ZIP icons are the same size and the
    # third is exactly two native row pitches below the first. Once the
    # tap overlaps the first ZIP, use the DOC in row two as the anchor.
    if tick < 239:
        anchor = icon(frame[598:740], 598)
        pitch = 240
    else:
        anchor = icon(frame[734:915, :155], 734, blue=True)
        pitch = 120
    if anchor is None:
        return (['anchor'], None, None) if tick <= 271 else None
    x, y, w, h = anchor
    if tick >= 271:
        # The rising Presets card can hide the upper edge of Budget.doc
        # on a late closing exposure. Its lower edge remains unobscured.
        y += h-77
        h = 77
    y += pitch
    # Below here the rail can cover the trailing edge during dismissal.
    if y+77 > 980:
        return None
    left = max(x-23, 0)
    roi = frame[y-18:y+98, left:x+105]
    last = icon(roi, y-18)
    if last is None:
        return ['icon'], None, None
    px, py, pw, ph = last
    errors = []
    drift = max(abs(px+left-x), abs(py-y), abs(pw-w), abs(ph-h),
                abs(w-77), abs(h-77), abs(ph-77), abs(pw-77))
    if drift > 3:
        errors.append('geometry')
    # Both .zip titles contain an ascender and descender. The subtitle
    # starts below the title, so the localized size string is excluded.
    height = None
    if x+280 <= 780:
        title = frame[y-1:y+40, x+94:x+280]
        black = np.flatnonzero((title.max(2) < 107).sum(1) > 1)
        height = int(black[-1]+1-black[0]) if len(black) else 0
        if not 26 <= height <= 32:
            errors.append('title')
    return errors, drift, height


def inspect(path):
    length = frames('more_upload', 'iOS')
    if length != 390 or not timeline(path, length):
        raise ValueError('Unexpected upload length or timestamps')
    cap = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    failures, zip_ink = {}, []
    seen, scores, glass, drift, labels, rows = [], [], [], [], [], []
    try:
        if (cap.get(3), cap.get(4)) != (780, 1170):
            raise ValueError('Unexpected iOS export size')
        for i in range(length):
            ok, f = cap.read()
            if not ok:
                raise ValueError(f'Cannot read frame {i}')
            if i == 0:
                ref = f[1052:1104, 65:121, 1].copy()
                if (ref < 112).sum() < 440:
                    raise ValueError('Missing initial paperclip')
            if 270 <= i <= 273:
                # The selected orange icon is replaced by a blue document
                # on the lift. A surviving orange crescent means two copies.
                icon_pixels = f[632:711, 54:134].astype('i2')
                warm = int(np.sum(icon_pixels[..., 2]-icon_pixels[..., 0] > 96))
                zip_ink.append(warm)
                if (i == 270 and warm < 4000) or (i > 270 and warm > 100):
                    failures.setdefault('pickup', []).append(i)
            if i <= 125 or i >= 284:
                sample = composer(f, i, ref)
                if sample is None:
                    if i == 288:
                        failures.setdefault('obscured', []).append(i)
                    continue
                issues, score, fill = sample
                seen.append(i)
                if not 117 <= i <= 125:
                    scores.append(score)
                glass.append(fill)
            elif 187 <= i <= 273:
                sample = file_rows(f, i)
                if sample is None:
                    continue
                issues, shift, height = sample
                rows.append(i)
                if shift is not None:
                    drift.append(shift)
                if height is not None:
                    labels.append(height)
            else:
                continue
            for issue in issues:
                failures.setdefault(issue, []).append(i)
    finally:
        cap.release()
    return dict(status='inspect' if failures else 'ok', failed=failures,
                pickupInkPx=zip_ink, inputSamples=len(seen), returnSamples=sum(i >= 350 for i in seen),
                clipMatch=round(min(scores), 4), glassMin=min(glass),
                listSamples=len(rows), iconErrorPx=max(drift, default=None),
                titleHeightPx=[min(labels), max(labels)] if labels else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    cv.setNumThreads(1)
    clips = json.loads((args.review/'clips.json').read_bytes())['clips']

    def run(code):
        key = f'{code}/iOS/more_upload'
        digest = None
        try:
            item = clips[key]
            path = args.review/item['file']
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != item['sha256']:
                raise ValueError('Review digest mismatch')
            result = inspect(path)
        except (KeyError, ValueError, OSError, cv.error) as exc:
            result = dict(status='inspect', error=str(exc))
        return key, dict(sha256=digest, **result)

    with ThreadPoolExecutor(args.workers) as pool:
        data = dict(pool.map(run, DIRS))
    args.report.parent.mkdir(exist_ok=True, parents=True)
    args.report.write_text(json.dumps(data, indent=2)+'\n')
    failed = [key for key in data if data[key]['status'] != 'ok']
    print(f'{len(data)} iOS uploads checked, inspect', failed)
    return bool(failed)


if __name__ == '__main__':
    raise SystemExit(main())
