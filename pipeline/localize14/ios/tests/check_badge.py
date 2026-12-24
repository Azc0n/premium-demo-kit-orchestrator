"""Check the star actually appears and turns in the finished iOS video."""
from fractions import Fraction
import json
from pathlib import Path
import sys

import av
import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from badge_flight import POSES, studio_track


def center(rect, width):
    x, y, w, h = map(float, rect.strip('()').split(','))
    return np.array([x + w/2, y + h/2]) * 720 / width


def check_icon(masks, index, anchor):
    x, y = np.rint(anchor).astype(int)
    patch = masks[index][y-24:y+24, x-24:x+24]
    stats = cv.connectedComponentsWithStats(patch.astype('u1'))[2][1:]
    if not any(19 <= w <= 32 and 19 <= h <= 32 and area > 170
               and abs(l + w/2 - 24) <= 3 and abs(t + h/2 - 24) <= 3
               for l, t, w, h, area in stats):
        raise ValueError(f'No resting badge at the expected position on frame {index}')


def check_departure(masks, first, anchor):
    # The return starts nearly face-on. A row sliding under the model
    # leaves a second icon to the left, sometimes touching the first one.
    x, y = np.rint(anchor).astype(int)
    for i in range(first, first + 3):
        patch = masks[i][y-85:y+52, x-60:x+75]
        stats = cv.connectedComponentsWithStats(patch.astype('u1'))[2][1:]
        icons = [(l, w, h) for l, t, w, h, area in stats if area >= 100]
        if len(icons) != 1 or any(w > 1.32*h or l+w/2 < 54 for l, w, h in icons):
            raise ValueError(f'Check for a second star leaving the list on frame {i}')


def check_outline(samples, first, last, baseline, header):
    """Find a translucent copy even if it touches the departing star."""
    weak, strong = (45, 100) if header else (65, 135)
    original = samples[baseline] > (85 if header else 115)
    if original.sum() < 100:
        raise ValueError(f'Missing resting badge at frame {baseline}')
    for i in range(first, last + 1):
        # Allow two pixels of antialiasing and codec noise around solid edges.
        solid = cv.dilate((samples[i] > strong).astype('u1'), np.ones((5, 5), 'u1'))
        ghost = (samples[i] > weak) & (solid == 0) & original
        if ghost.sum() > .06 * original.sum():
            raise ValueError(f'Second or faded badge outline on frame {i} ({ghost.sum()/original.sum():.1%})')


def check_flat(samples, first, last, baseline, header):
    """A glossy replacement can pass the silhouette and duplicate tests."""
    original = samples[baseline]
    signal = original[:, :, 0] - original[:, :, 1 if header else 2]
    # Avoid the changing glass, the tap ring and compression on the contour.
    core = cv.erode((signal > (98 if header else 162)).astype('u1'), np.ones((3, 3), 'u1')) > 0
    if core.sum() < 55:
        raise ValueError(f'Missing badge colour at frame {baseline}')
    for i in range(first, last + 1):
        error = np.abs(samples[i][core] - original[core]).mean()
        if error > 11:
            raise ValueError(f'Badge colour changed at rest on frame {i} ({error:.1f}/255)')


def check(path):
    report = json.loads(path.with_suffix('.json').read_text())
    flights = report['badge_flights']
    if not report['direction']['continuous'] or len(flights) != 2:
        raise ValueError('Expected a single recording with two flights')
    cues = {b['cue']: b['actual'] for b in report['beats']}
    header, row = [np.rint(center(flights[0][key], report['screen_width_pt'])).astype(int)
                   for key in ('source', 'target')]
    outlines = {'header': [], 'row': []}
    colours = {'header': [], 'row': []}
    masks = []
    with av.open(str(path)) as movie:
        for i, frame in enumerate(movie.decode(video=0)):
            if (frame.width, frame.height) != (720, 1080) or frame.pts*frame.time_base != Fraction(i, 60):
                raise ValueError(f'Unexpected dimensions or timestamp at frame {i}')
            b, g, r = cv.split(frame.to_ndarray(format='bgr24').astype('i2'))
            for name, (x, y), color in [('header', header, g), ('row', row, r)]:
                roi = np.s_[y-23:y+23, x-27:x+27]
                outlines[name].append((b[roi] - color[roi]) * (b[roi] > 135))
                inner = np.s_[y-16:y+16, x-16:x+16]
                colours[name].append(np.stack([channel[inner] for channel in (b, g, r)], axis=-1))
            masks.append((b > 150) & (b - np.minimum(r, g) > 62) & (b > r-4))
    if len(masks) != report['frames']:
        raise ValueError('Incomplete video')
    track = studio_track()
    for way, (flight, kind) in enumerate(zip(flights, ('pop', 'push'))):
        lead = flight.get('lead_frames', 0)
        first = round(60*(cues[flight['cue']] + flight['scheduled_delay_ms']/1000)) + lead
        a, b = [center(flight[key], report['screen_width_pt']) for key in ('source', 'target')]
        poses = track[kind]['frames']
        check_icon(masks, first - 8, a)
        check_icon(masks, first + len(poses) + 3, b)
        end = first + len(poses) - 1
        source, target = ('header', 'row') if kind == 'pop' else ('row', 'header')
        tap = round(60*cues[flight['cue']])
        check_outline(outlines[source], tap, first + 2, tap - 3, source == 'header')
        check_outline(outlines[target], end - 6, end + 2, end + 4, target == 'header')
        # Leave one tick for sampling the first and last moving poses.
        check_flat(colours[source], tap, first - 1, tap - 3, source == 'header')
        check_flat(colours[target], end - 2, end + 2, end + 4, target == 'header')
        if kind == 'push':
            check_departure(masks, first, a)
        if abs(poses[-1]['yaw'] - poses[0]['yaw'] - (1 if way else -1)*2*np.pi) > 1e-5:
            raise ValueError('Expected one full turn')
        # Match both edge-on poses and the broad faces between them. The
        # avatar, unread dots and the touch indicator can also contain blue.
        offsets = range(-3, 7)
        samples = []
        for n in range(5, 35):
            pose = poses[n]
            origin = a + (b-a)*[pose['x'], pose['y']] + np.array([pose['dx'], pose['dy']])*720/780
            side = round((pose['h'] + 27)*720/780/track['starFill'])
            alpha = cv.imread(str(POSES/pose['file']), cv.IMREAD_UNCHANGED)[:, :, 3]
            expected = cv.resize(alpha, (side, side), interpolation=cv.INTER_AREA) > 120
            x, y = np.rint(origin - np.array(track['starCenter'])*side).astype(int)
            if x < 0 or y < 0 or x+side > 720 or y+side > 1080:
                raise ValueError(f'Off-screen star pose at {first+n}')
            scores = []
            for shift in offsets:
                seen = masks[first + n + shift][y:y+side, x:x+side]
                scores.append(2*(expected & seen).sum() / (expected.sum() + seen.sum()))
            samples.append(scores)
        quality = np.median(samples, axis=0)
        offset = offsets[quality.argmax()]
        print(kind, 'median silhouette match', round(float(quality.max()), 3), 'offset in frames', offset)
        if quality.max() < .72 or abs(offset) > 2:
            raise ValueError(f'Check visible rotation and timing at {flight["cue"]}')


if __name__ == '__main__':
    check(Path(sys.argv[1]))
