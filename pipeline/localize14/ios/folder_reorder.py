"""Inspect the English iOS folder strip independently of the client's reorder receipts."""

import av
import cv2 as cv
import numpy as np


# Match the annulus so the blue archive avatar cannot pull the centre.
AXIS = np.arange(-61.5, 62.)
RADIUS = np.hypot(AXIS[:, None], AXIS[None, :])
RING = ((RADIUS < 56.5) & (RADIUS > 21)).astype('f')


def title_bounds(tile, x, y, threshold):
    rows, cols = np.where(tile[y-20:y+20, x-26:x+26] < threshold)
    if not len(cols):
        raise ValueError('Missing All label')
    return np.array([cols.min(), cols.max(), rows.min(), rows.max()]) - [26, 25, 20, 19]


def inspect_tabs(strips, gestures):
    checks = []
    for index, (start, stop) in enumerate(gestures):
        errors, fits, detached = [], [], []
        for i in range(start, stop + 1):
            tile = strips[i]
            blue = (tile[:, :, 2].astype('f') - tile[:, :, 0]).clip(0, 40)
            _, score, _, (left, top) = cv.minMaxLoc(cv.matchTemplate(blue, RING, cv.TM_CCOEFF_NORMED))
            x, y = left + 62, top + 62
            bounds = title_bounds(tile.mean(axis=2), x, y, 94)
            errors.append(abs(bounds.reshape(2, 2).mean(axis=1)).max())
            fits.append(score)
            # Sample the clear band above Family. An independent grey
            # selection would leave a dark streak outside the lifted glass.
            band = np.median(tile[52:57, 46:280], axis=(0, 2))
            outside = np.abs(np.arange(46, 280) - x) > 85
            detached.append(int(np.count_nonzero(outside & (band < 239))))

        # A fading second copy of All increases the width of the ink,
        # then shifts the baseline until the native label takes its place.
        landing = [title_bounds(strips[i].mean(axis=2), x, y, 170) for i in range(stop, stop+16)]
        drift = int(np.ptp(landing, axis=0).max())
        # Check Family stays intact until it actually goes under the glass.
        cx = (220, 104)[index]
        ink = [int((strips[i][49:105, cx-48:cx+48].mean(axis=2) < 110).sum())
               for i in range(start-1, start+9)]
        checks.append(dict(start=start, min_ring_fit=round(min(fits), 3),
                           max_error_px=float(max(errors)), landing_drift_px=drift,
                           detached_fill_px=max(detached),
                           family_ink_ratio=round(min(ink) / max(1, ink[0]), 3)))
    if any(t['min_ring_fit'] < .85 or t['max_error_px'] > 4 or t['landing_drift_px'] > 2
           or t['family_ink_ratio'] < .85 or t['detached_fill_px'] > 12 for t in checks):
        raise ValueError(f'Inspect the two labels and selection during pickup and landing: {checks}')
    return checks


def inspect_order(strips, states):
    """Match both titles before, between and after drops, including selection."""
    first = strips[states[0]].mean(axis=2).astype('f')
    samples = []
    for i, all_x, family_x in zip(states, (91, 231, 91), (220, 104, 220)):
        tile = strips[i].mean(axis=2).astype('f')
        contrast = float(np.median(tile[52:57, family_x-12:family_x+12]) -
                         np.median(tile[52:57, all_x-12:all_x+12]))
        scores = []
        for src, dst, width in ((91, all_x, 17), (220, family_x, 41)):
            label = first[62:93, src-width:src+width]
            region = tile[59:96, dst-width-4:dst+width+4]
            scores.append(float(cv.matchTemplate(region, label, cv.TM_CCOEFF_NORMED).max()))
        if contrast < 10 or min(scores) < .85:
            raise ValueError(f'Expected selected All at x={all_x} and Family at x={family_x} on frame {i}')
        samples.append(dict(frame=i, all_x=all_x, family_x=family_x, contrast=round(contrast, 1),
                            title_match=round(min(scores), 3)))
    return samples


def inspect_export(path, report):
    contacts = report['contacts']
    if [t['kind'] for t in contacts] != ['drag', 'drag'] or len(report['taps']) != 2:
        raise ValueError('Expected two folder drags')
    gestures = []
    for contact, tap in zip(contacts, report['taps']):
        start = contact.get('ring_frame', contact['frame'])
        gestures.append((start, start + len(tap['path']) - 1))
    first, last = contacts
    if first['last'] >= last['first']:
        raise ValueError('No pause to show the reordered folders')
    states = [0, (first['last'] + last['first']) // 2, report['frames'] - 1]
    strips, changes = {}, []
    return_at, = [round(60 * beat['actual']) for beat in report['beats'] if beat['cue'] == 'unarchiveFly']
    if not states[1] < gestures[1][1] + 15 <= return_at < states[-1]:
        raise ValueError('The archive return overlaps the second drop or falls outside the recording')
    travel = []
    initial = None
    with av.open(str(path)) as clip:
        for i, frame in enumerate(clip.decode(video=0)):
            if (frame.width, frame.height) != (720, 1080):
                raise ValueError('Expected the 720 × 1080 export')
            if i in states or gestures[0][0]-1 <= i <= gestures[-1][1]+15:
                strips[i] = frame.to_ndarray(format='rgb24')[268:410, :365].copy()
            if gestures[0][0]-1 <= i <= gestures[-1][1]+10:
                # The bottom of the touch ring can cover the archive icon.
                # Compare the four rows below it for the entire exchange.
                rows = frame.to_ndarray(format='gray')[520:1070:3, ::3]
                if initial is None:
                    initial = rows.copy()
                changes.append(float((cv.absdiff(initial, rows) > 32).mean()))
            if i == states[1]:
                # The descending cards briefly cover Mom. Charlie travels
                # on the same stack until he leaves the bottom of the crop.
                frame_gray = frame.to_ndarray(format='gray')
                portraits = [(top, frame_gray[top:top+39, 50:112].copy()) for top in (590, 726)]
            if i >= return_at:
                region = frame.to_ndarray(format='gray')[520:1060, 36:134]
                candidates = []
                for top, portrait in portraits:
                    _, score, _, (_, y) = cv.minMaxLoc(cv.matchTemplate(region, portrait, cv.TM_CCOEFF_NORMED))
                    candidates.append((score, 520 + y - top))
                score, offset = max(candidates)
                if score > .8:
                    travel.append((i, offset))
    if states[-1] not in strips or not changes or max(changes) > .01:
        raise ValueError('The chat list moved during a folder reorder or the recording ended early')
    if (len(travel) < 2 or abs(travel[0][1]) > 2 or abs(travel[-1][1] - 408) > 2
            or any(b - a > 2 or not -2 <= next_y - y <= 55 for (a, y), (b, next_y) in zip(travel, travel[1:]))):
        raise ValueError(f'The rows below the archive did not move together: {travel}')
    return dict(order=inspect_order(strips, states), gestures=inspect_tabs(strips, gestures),
                max_list_change_pct=round(100 * max(changes), 3), return_travel_px=travel[-1][1])
