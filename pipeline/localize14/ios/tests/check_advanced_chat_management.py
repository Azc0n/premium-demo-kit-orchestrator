"""Compare the archive cascade with the English master and verify the two in-place swaps."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import sys

import av
import cv2 as cv

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from folder_reorder import inspect_export


def measure(path, count):
    images = []
    with av.open(str(path)) as clip:
        for i, frame in enumerate(clip.decode(video=0)):
            if frame.pts is None or frame.pts * frame.time_base != Fraction(i, 60):
                raise ValueError(f'Irregular timestamp at frame {i}')
            images.append(cv.resize(frame.to_ndarray(format='gray'), (360, 540), interpolation=cv.INTER_AREA))
    if len(images) != count:
        raise ValueError(f'Expected {count} frames, got {len(images)}')
    # Detect when each stationary title starts moving. Isolate the titles
    # from any overlapping shadow or avatar of the next flying chat.
    events = {}
    for key, y in [('pizza', 268), ('sticky', 336), ('shopping', 404)]:
        tile = images[10][y:y+18, 75:133]
        events[key] = next((i for i in range(20, 66)
                            if cv.absdiff(tile, images[i][y:y+18, 75:133]).mean() > 7), None)
    if None in events.values() or list(events.values()) != sorted(set(events.values())):
        raise ValueError(f'Missing or out-of-order movement: {events}')
    return images, events


def compare(movie, reference):
    report = json.loads(movie.with_suffix('.json').read_text())
    if not (report['direction']['continuous'] and report['loop_geometry_matches'] and not report['artwork']
            and report['rings_enabled'] and report['folder_reorder']['restored'] == 3
            and [t['kind'] for t in report['contacts']] == ['drag', 'drag']):
        raise ValueError('Expected two folder gestures in one continuous client recording')
    master, original = measure(reference, 285)
    current, events = measure(movie, report['frames'])
    tabs = inspect_export(movie, report)
    delta = {key: events[key] - v for key, v in original.items()}
    scores, times = {}, {}
    # All stays selected through both swaps. Compare the archived
    # state until the list scrolls back to its original position.
    for i, source in ((0, 0), (93, 93), (tabs['order'][1]['frame'], 93),
                      (tabs['gestures'][-1]['start'] + 53, 93), (len(current) - 1, 284)):
        for j in range(1, 6):
            top = 197 + 68*(j-1)
            bottom = top + 57
            tile = master[source][top:bottom, 15:203]
            area = current[i][top-10:bottom+10, 5:213]
            score = cv.matchTemplate(area, tile, cv.TM_CCOEFF_NORMED).max()
            scores[f'{i}/row{j}'] = round(float(score), 3)
            if j >= 2:
                y = top + 4
                stamp = master[source][y:y+18, 294:347]
                area = current[i][y-5:y+23, 289:352]
                fit = cv.matchTemplate(area, stamp, cv.TM_CCOEFF_NORMED).max()
                times[f'{i}/row{j}'] = round(float(fit), 3)
    if max(map(abs, delta.values())) > 4 or min(scores.values()) < .70:
        raise ValueError(f'Inspect frame deltas {delta} and row matches {scores}')
    if min(times.values()) < .93:
        raise ValueError(f'Inspect chat timestamps: {times}')
    return dict(reference=original, export=events, delta_frames=delta, tabs=tabs,
                matches=scores, min_time_match=min(times.values()))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('movie', type=Path)
    parser.add_argument('--reference', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(compare(args.movie, args.reference), indent=2))
