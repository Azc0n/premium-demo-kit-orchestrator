"""Compare the two iOS folder changes and archive cascade with Marat's English render."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

import av
import cv2 as cv
import numpy as np


# The blue ring has a 21 px hole and a 56 px radius at the delivery size.
# Fit the annulus so a blue avatar below the strip cannot pull its centre.
AXIS = np.arange(-61.5, 62.)
RADIUS = np.hypot(AXIS[:, None], AXIS[None, :])
RING = ((RADIUS < 56.5) & (RADIUS > 21)).astype('f')


def title_bounds(tile, x, y, threshold):
    rows, cols = np.where(tile[y-20:y+20, x-26:x+26] < threshold)
    if not len(cols):
        raise ValueError('Missing All label')
    return np.array([cols.min(), cols.max(), rows.min(), rows.max()]) - [26, 25, 20, 19]


def inspect_tabs(strips, contacts):
    checks = []
    for contact in contacts:
        start = contact.get('ring_frame', contact['frame'])
        stop = start + 50
        errors, fits = [], []
        for i in range(start, stop + 1):
            tile = strips[i]
            blue = (tile[:, :, 2].astype('f') - tile[:, :, 0]).clip(0, 40)
            _, score, _, (left, top) = cv.minMaxLoc(cv.matchTemplate(blue, RING, cv.TM_CCOEFF_NORMED))
            x, y = left + 62, top + 62
            bounds = title_bounds(tile.mean(axis=2), x, y, 94)
            errors.append(abs(bounds.reshape(2, 2).mean(axis=1)).max())
            fits.append(score)

        # A fading second copy of All increases the width of the ink,
        # then shifts the baseline until the native label takes its place.
        landing = [title_bounds(tile.mean(axis=2), x, y, 170) for tile in strips[stop:stop+16]]
        drift = int(np.ptp(landing, axis=0).max())
        # Check Family stays intact until it actually goes under the glass.
        cx = 220 if len(checks) == 0 else 104
        ink = [int((tile[49:105, cx-48:cx+48].mean(axis=2) < 110).sum())
               for tile in strips[start-1:start+9]]
        checks.append(dict(start=start, min_ring_fit=round(min(fits), 3),
                           max_error_px=float(max(errors)), landing_drift_px=drift,
                           family_ink_ratio=round(min(ink) / max(1, ink[0]), 3)))
    return checks


def measure(path, contacts=None):
    images = []
    strips = []
    with av.open(str(path)) as clip:
        for i, frame in enumerate(clip.decode(video=0)):
            if frame.pts is None or frame.pts * frame.time_base != Fraction(i, 60):
                raise ValueError(f'Irregular timestamp at frame {i}')
            if contacts:
                if (frame.width, frame.height) != (720, 1080):
                    raise ValueError('Expected a 720 × 1080 export')
                strips.append(frame.to_ndarray(format='rgb24')[268:410, :365].copy())
            images.append(cv.resize(frame.to_ndarray(format='gray'), (360, 540), interpolation=cv.INTER_AREA))
    if len(images) != 285:
        raise ValueError(f'Expected 285 frames, got {len(images)}')
    # Detect when each stationary title starts moving. Isolate the titles
    # from any overlapping shadow or avatar of the next flying chat.
    events = {}
    for key, y in [('pizza', 268), ('sticky', 336), ('shopping', 404)]:
        tile = images[10][y:y+18, 75:133]
        events[key] = next((i for i in range(20, 66)
                            if cv.absdiff(tile, images[i][y:y+18, 75:133]).mean() > 7), None)
    # The second row is Little Sister on Family, Pizza on All. Track the
    # incoming portrait across the centre line rather than the drag log.
    for key, first, last in [('family', 105, 163), ('all', 222, 279)]:
        tile = images[last][273:316, 20:63]
        xs = []
        for i in range(first, last + 1):
            area = images[i][264:325, :]
            _, score, _, (x, _) = cv.minMaxLoc(cv.matchTemplate(area, tile, cv.TM_CCOEFF_NORMED))
            if score > .85:
                xs.append((i, x + tile.shape[1] / 2))
        if not xs or xs[0][1] < 235 or xs[-1][1] > 45 or np.diff([x for _, x in xs]).max(initial=0) > 3:
            raise ValueError(f'Incoming {key} page did not slide in from the right: {xs}')
        events[key] = next(i for i, x in xs if x < 180)
    if None in events.values() or list(events.values()) != sorted(set(events.values())):
        raise ValueError(f'Missing or out-of-order movement: {events}')
    return images, events, inspect_tabs(strips, contacts) if contacts else None


def compare(movie, reference):
    report = json.loads(movie.with_suffix('.json').read_text())
    if not (report['direction']['continuous'] and report['loop_geometry_matches'] and not report['artwork']
            and report['rings_enabled'] and report['folder_reorder']['restored'] == 3
            and [t['kind'] for t in report['contacts']] == ['drag', 'drag']):
        raise ValueError('Expected two folder gestures in one continuous client recording')
    master, original, _ = measure(reference)
    current, events, tabs = measure(movie, report['contacts'])
    if any(t['min_ring_fit'] < .85 or t['max_error_px'] > 4 or t['landing_drift_px'] > 2
           or t['family_ink_ratio'] < .85 for t in tabs):
        raise ValueError(f'Inspect the two labels during pickup and landing: {tabs}')
    delta = {key: events[key] - v for key, v in original.items()}
    scores, times = {}, {}
    # Compare each row at rest, including the archive preview and the
    # off-screen restoration while Family stays visible.
    for i in (0, 93, 175, 211, 284):
        for j, (top, bottom) in enumerate([(159, 186)] + [(197+68*k, 254+68*k) for k in range(5)]):
            tile = master[i][top:bottom, 15:203]
            area = current[i][top-10:bottom+10, 5:213]
            score = cv.matchTemplate(area, tile, cv.TM_CCOEFF_NORMED).max()
            scores[f'{i}/row{j}'] = round(float(score), 3)
            if j >= 2 or (j == 1 and i in (175, 211)):
                y = top + 4
                stamp = master[i][y:y+18, 294:347]
                area = current[i][y-5:y+23, 289:352]
                fit = cv.matchTemplate(area, stamp, cv.TM_CCOEFF_NORMED).max()
                times[f'{i}/row{j}'] = round(float(fit), 3)
    if max(map(abs, delta.values())) > 4 or min(scores.values()) < .70:
        raise ValueError(f'Inspect frame deltas {delta} and row matches {scores}')
    if min(times.values()) < .93:
        raise ValueError(f'Inspect chat timestamps: {times}')
    return dict(reference=original, export=events, delta_frames=delta, gestures=tabs,
                matches=scores, min_time_match=min(times.values()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('movie', type=Path)
    parser.add_argument('--reference', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(compare(args.movie, args.reference), indent=2))
