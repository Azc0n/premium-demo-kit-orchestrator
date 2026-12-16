"""Check RTL regressions on the actual localized Android exports.

The intervals are zero-based and inclusive. Only stable states are evaluated,
not the intentionally partial digits, labels and cards during a transition.
Each detector uses visible geometry; it does not depend on script metadata.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path

import cv2 as cv
import numpy as np


RTL = ('ar', 'fa', 'he')
WINDOWS = {
    'message_privacy': (350, 385),
    'business_location': (64, 120),
    'ai_compose': (830, 878),
    'gifts': (498, 507),
    'wallpapers': (480, 524),
    'emoji_status': (645, 730),
}
CASES = [(lang, scene) for scene in WINDOWS for lang in RTL
         if (lang, scene) != ('fa', 'emoji_status')]


def blue(roi, threshold=72):
    return roi[..., 0].astype('int16') - roi[..., 2] > threshold


def digits(frame, lang):
    # Read the three rightmost ink runs of the blue, centred "100 Stars".
    # Persian zeroes are dots. In Arabic and Hebrew the zeroes are wider
    # than the 1. A reversed 001 cannot pass either shape requirement.
    ink = blue(frame[838:883, 311:467], 68)
    columns = np.flatnonzero(ink.any(0))
    groups = np.split(columns, np.flatnonzero(np.diff(columns) > 1) + 1)
    runs = []
    for g in groups:
        if len(g) < 2:
            continue
        rows = np.flatnonzero(ink[:, g].any(1))
        if len(rows) > 1:
            runs.append((len(g), int(rows[-1] - rows[0] + 1)))
    if len(runs) < 3:
        return {'complete': -1}
    first, second, third = runs[-3:]
    if lang == 'fa':
        margin = first[1] - max(second[1], third[1]) - 4
    else:
        margin = min(second[0], third[0]) - first[0] - 2
    return {'digit_order_margin': margin}


def location(frame, lang):
    # The name should occupy the upper line above the lighter address.
    area = frame[918:967, 260:642]
    return {'bakery_title_ink': int((area.max(2) < 104).sum()) - 200}


def gift(frame, lang):
    area = frame[602:670, 42:738]
    color = blue(area)
    return {'left_option': int(color[:, :230].sum()) - 60,
            'right_title': int((area[:, 300:].max(2) < 115).sum()) - 160,
            'no_blue_overlay': 20 - int(color[:, 300:].sum())}


def wallpaper(frame, lang):
    # At 20% the right end shows a white percentage. The label is at
    # the opposite end on top of the thumb, in contrasting dark ink.
    area = frame[257:319, 222:550]
    return {'slider_label': int((area[:, :57].max(2) < 213).sum()) - 44,
            'percent': int((area[:, -58:].min(2) > 227).sum()) - 85}


def status(frame, lang):
    # The first Premium user's star must sit beside their display name
    # instead of overlaying the time. Ignore other avatars and badges.
    candidates = blue(frame[547:595, 224:629], 88)
    return {'badge_at_name': int(candidates.sum()) - 100}


def editor(frame, lang):
    area = frame[594:995]
    wave = blue(area[158:, 305:664], 92)
    return {'correction_underline': int(wave.sum()) - 76,
            'more_left': int(blue(area[:128, 53:189], 77).sum()) - 30,
            'copy_left': int(blue(area[255:, 38:105], 87).sum()) - 110}


DETECT = dict(message_privacy=digits, business_location=location,
              gifts=gift, wallpapers=wallpaper, emoji_status=status, ai_compose=editor)


def inspect(path, lang, scene):
    start, stop = WINDOWS[scene]
    movie = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    failed = []
    worst = {}
    try:
        if not movie.isOpened() or movie.get(cv.CAP_PROP_FPS) != 60:
            raise ValueError(f'Expecting a 60 fps recording: {path}')
        movie.set(cv.CAP_PROP_POS_FRAMES, start)
        for n in range(start, stop + 1):
            ok, frame = movie.read()
            if not ok or frame.shape != (1170, 780, 3):
                raise ValueError(f'Invalid Android frame {n}: {path}')
            margins = DETECT[scene](frame, lang)
            if min(margins.values()) < 0:
                failed.append(n)
            for key, value in margins.items():
                worst[key] = min(value, worst.get(key, value))
    finally:
        movie.release()
    return dict(status='inspect' if failed else 'ok',
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                interval=[start, stop], failed_frames=failed, minimum_margin=worst)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--workers', default=2, type=int)
    args = parser.parse_args()
    cv.setNumThreads(1)
    clips = json.loads((args.review / 'clips.json').read_text())['clips']

    def one(case):
        lang, scene = case
        key = f'{lang}/Android/{scene}'
        row = clips[key]
        result = inspect(args.review / row['file'], lang, scene)
        if row['sha256'] != result['sha256']:
            raise ValueError(f'Stale output for {key}')
        return key, result

    with ThreadPoolExecutor(max_workers=args.workers) as workers:
        report = dict(workers.map(one, CASES))
    args.report.write_text(json.dumps(report, indent=2) + '\n')
    return int(any(item['status'] != 'ok' for item in report.values()))


if __name__ == '__main__':
    raise SystemExit(main())
