"""Review a continuous English iOS wallpaper story against the generated master."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys

import av
import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wallpaper_clock import CUES, OUTPUT_FRAMES, TAPS

# Stable material, in a 360 × 540 viewport. Allow native sheet insets and
# the glass controls to differ slightly between simulator versions.
LANDMARKS = {
    'conversation': (0, (16, 200, 176, 222)),
    'profile': (96, (130, 73, 230, 172)),
    'change_wallpaper': (148, (168, 172, 315, 198)),
    'purple': (272, (229, 382, 290, 467)),
    'home': (325, (150, 377, 205, 461)),
    'recents': (391, (127, 252, 234, 358)),
    'tower': (460, (185, 88, 265, 260)),
    'apply_for_both': (702, (104, 495, 252, 521)),
    'upload': (790, (110, 443, 243, 459)),
    'confirmation': (843, (103, 444, 259, 474)),
    'reset': (1049, (16, 200, 176, 222)),
}


def caption_overlap(images):
    # Fit the pending and confirmed first lines simultaneously. Removing
    # low frequencies keeps the changing wallpaper out of the text score.
    def ink(frame):
        area = images[frame][443:460, 103:257].astype('f')
        return (area - cv.GaussianBlur(area, (9, 9), 2)).ravel()
    templates = np.stack([ink(790), ink(840)], axis=1)
    samples = np.stack([ink(i) for i in range(790, 839)], axis=1)
    scores, _, rank, _ = np.linalg.lstsq(templates, samples, rcond=None)
    if rank != 2 or not np.isfinite(scores).all():
        raise ValueError('Missing pending or confirmed caption')
    return round(max(0., float(scores.min(axis=0).max())), 3)


def measure(path):
    images, light, fire = {}, {}, []
    wanted = {row[0] for row in LANDMARKS.values()} | set(range(790, 841))
    i = -1
    with av.open(str(path)) as clip:
        for i, frame in enumerate(clip.decode(video=0)):
            if frame.pts is None or frame.pts * frame.time_base != Fraction(i, 60):
                raise ValueError(f'Irregular timestamp at frame {i}')
            if i in wanted or 515 <= i <= 620:
                image = cv.resize(frame.to_ndarray(format='gray'), (360, 540), interpolation=cv.INTER_AREA)
                if i in wanted:
                    images[i] = image
                if 515 <= i <= 620:
                    light[i] = float(image[128:223, 175:219].mean())
            if 815 <= i <= 1049:
                rgb = cv.resize(frame.to_ndarray(format='rgb24'), (360, 540), interpolation=cv.INTER_AREA)
                r, g, b = rgb[363:495, :160].transpose(2, 0, 1)
                if ((r > 184) & (g < 90) & (b < 95)).sum() > 600:
                    fire.append(i)
    if i + 1 != OUTPUT_FRAMES or not fire or not 850 <= fire[0] <= 880 or not 1000 <= fire[-1] < 1047:
        raise ValueError(f'Unexpected film length or fire interval: {i+1}, {fire[:1]}, {fire[-1:]}')
    dim = min(light, key=light.get)
    if not (540 < dim < 580 and light[dim] < .6 * min(light[515], light[620])):
        raise ValueError('Missing dimmer round trip')
    return images, dict(heart_interval=[fire[0], fire[-1]], darkest=dim,
                        caption_overlap=caption_overlap(images))


def compare(movie, reference):
    report = json.loads(movie.with_suffix('.json').read_text())
    if not (report['direction']['continuous'] and report['loop_geometry_matches']
            and not report['artwork'] and report['rings_enabled']):
        raise ValueError('Expected a continuous client pass with touch rings and a closed loop')
    taps = [round(t['t'] * 60) for t in report['taps'] if t['kind'] == 'tap']
    delta = [t - CUES[k] for k, t in zip(TAPS, taps)]
    if len(taps) != len(TAPS) or max(map(abs, delta)) > 4:
        raise ValueError(f'Unexpected tap frames {taps}')
    source, original = measure(reference)
    current, result = measure(movie)
    scores = {}
    for key, (frame, (x, y, right, bottom)) in LANDMARKS.items():
        tile = source[frame][y:bottom, x:right]
        area = current[frame][max(0, y-18):bottom+18, max(0, x-14):right+14]
        scores[key] = round(float(cv.matchTemplate(area, tile, cv.TM_CCOEFF_NORMED).max()), 3)
    if min(scores.values()) < .64 or result['caption_overlap'] > .16:
        raise ValueError(f'Inspect text or photo transitions: {scores}, {result}')
    return dict(taps=taps, delta_frames=delta, reference=original, export=result, matches=scores)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('movie', type=Path)
    parser.add_argument('--reference', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(compare(args.movie, args.reference), indent=2))
