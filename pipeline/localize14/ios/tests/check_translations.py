"""Check the directed English iOS translation story against Marat's English MP4."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

import av
import cv2 as cv
import numpy as np


# A distinctive line from each state in the original 9 s English recording.
# Sample coordinates use a 360 × 540 grid. Frame numbers are only used to
# extract reference text. The export can change scroll distances and timing.
# name, reference frame, (left, top, right, bottom), vertical search radius
LANDMARKS = (
    ('channel_uk', 0, (42, 156, 277, 178), 24),
    ('taco_uk', 78, (42, 156, 242, 178), 265),
    ('taco_en', 148, (42, 156, 297, 178), 265),
    ('channel_en', 225, (42, 145, 251, 164), 146),
    ('notification', 225, (59, 66, 207, 84), 33),
    ('group_zh', 290, (52, 337, 298, 375), 145),
    ('group_en', 341, (52, 263, 256, 301), 145),
    ('choose_language', 383, (201, 168, 314, 204), 58),
    ('arabic_option', 424, (202, 260, 260, 316), 80),
    ('group_ar', 492, (104, 286, 303, 325), 145),
    ('return_uk', 0, (42, 156, 277, 178), 24),
)


# The short quote is a separate Telegram node. It can flash the original
# even if the body holds its last translation while Arabic is loading.
QUOTES = (
    ('zh', 290, (61, 312, 251, 327), 135),
    ('en', 340, (61, 238, 250, 254), 100),
    ('ar', 493, (77, 259, 271, 275), 100),
)


def images(path, reference):
    with av.open(str(path)) as movie:
        for i, frame in enumerate(movie.decode(video=0)):
            if frame.pts is None or frame.pts * frame.time_base != Fraction(i, 60):
                raise ValueError(f'Off-clock sample at frame {i}')
            if not reference and (frame.width, frame.height) != (720, 1080):
                raise ValueError('Expected a 720 × 1080 export')
            yield cv.resize(frame.to_ndarray(format='gray'), (360, 540), interpolation=cv.INTER_AREA)


def similarity(image, landmark, anchors):
    _, index, (x, y, right, bottom), radius = landmark
    line = anchors[index][y:bottom, x:right]
    area = image[max(0, y-radius):bottom+radius, max(0, x-35):right+35]
    return float(cv.matchTemplate(area, line, cv.TM_CCOEFF_NORMED).max())


def measure(path, anchors, reference=False):
    found, seam, fallback, quotes = {}, {}, [], {}
    chinese = next(m for m in LANDMARKS if m[0] == 'group_zh')
    header = None
    drift = 0.0
    peak = run = count = 0
    for i, image in enumerate(images(path, reference)):
        count += 1
        if i == 0:
            opening = image
        # A visible flash of the original Chinese reply between English
        # and Arabic is a known failure mode of the language switch.
        if 'notification' in found and 'return_uk' not in found:
            for quote in QUOTES:
                name = quote[0]
                if (name not in quotes or name == 'zh') and similarity(image, quote, anchors) >= .72:
                    quotes.setdefault(name, i)
                    if name == 'zh' and 'en' in quotes:
                        fallback.append(i)
            if 'group_en' in found and 'group_ar' not in found and similarity(image, chinese, anchors) >= .72:
                fallback.append(i)
        if 'choose_language' in found and 'group_ar' not in found:
            # The submenu should expand below the bar. If its bounds and
            # position are retimed independently, it can cover the chat title.
            title = image[52:97, 183:304]
            if header is None:
                header = title.copy()
            drift = max(drift, float(cv.absdiff(header, title).mean()))
        if len(found) == len(LANDMARKS):
            continue
        mark = LANDMARKS[len(found)]
        score = similarity(image, mark, anchors)
        peak = max(peak, score)
        run = run + 1 if score >= .63 else 0
        if run >= 3:
            found[mark[0]] = i - 2
            peak = run = 0
    if len(found) != len(LANDMARKS):
        missing = LANDMARKS[len(found)][0]
        raise ValueError(f'{path.name}: missing {missing}, peak correlation {peak:.3f}, found {found}')
    if drift > 8:
        raise ValueError(f'Language menu covered the chat header: {drift:.2f}')
    if fallback:
        raise ValueError(f'Original Chinese reply reappeared during language change at {fallback}')
    if list(quotes) != ['zh', 'en', 'ar']:
        raise ValueError(f'Unexpected reply quote sequence: {quotes}')
    delta = cv.absdiff(opening, image)
    for name, patch in [('header', delta[50:140, 50:315]), ('post', delta[143:515, 38:285])]:
        seam[name] = round(float(patch.mean()), 3)
    if found['channel_uk'] != 0 or max(seam.values()) > 4:
        raise ValueError(f'Channel did not return to its opening state: {seam}')
    return dict(frames=count, first_visible=found, quotes=quotes, menu_header_mae=round(drift, 3), seam_mae=seam)


def compare(video, reference):
    indexes = {m[1] for m in LANDMARKS + QUOTES}
    anchors = {i: image for i, image in enumerate(images(reference, True)) if i in indexes}
    if set(anchors) != indexes:
        raise ValueError("Incomplete English reference")
    original = measure(reference, anchors, reference=True)
    actual = measure(video, anchors)
    if original['frames'] != 540:
        raise ValueError("Expected Marat's 540-frame English reference")
    delta = {key: n - original['first_visible'][key] for key, n in actual['first_visible'].items()}
    return dict(video=actual, reference=original, delta_frames=delta)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('--reference', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(compare(args.video, args.reference)))
