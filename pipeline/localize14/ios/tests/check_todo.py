"""Compare the English iOS checklist with Marat's video using decoded frames only."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

import av
import cv2 as cv
import numpy as np


def checks(image):
    # Each filled circle has a bright tick inside. Exclude the smaller
    # participant avatars, task emoji and white service-message checks.
    b, g, r = cv.split(image[220:925, 175:365].astype('i2'))
    purple = (b - r > 25) & (b - g > 51) & (g < 162) & (r < 200)
    stats = cv.connectedComponentsWithStats(purple.astype('u1'))[2][1:]
    return sum(1 for x, y, w, h, area in stats
               if 31 <= w <= 46 and 31 <= h <= 46 and abs(w - h) <= 3 and area >= 500
               and np.count_nonzero(g[y+7:y+h-7, x+7:x+w-7] > 170) >= 20)


def dissolve(similarity, anchor):
    """Measure loss of the intact card, independent of the hold before deletion."""
    # Median over three frames rejects isolated compression and particle noise.
    smooth = np.median(np.lib.stride_tricks.sliding_window_view(similarity, 3), axis=1)
    full, gone = np.median(smooth[:5]), np.median(smooth[-5:])
    if full - gone < .65:
        raise ValueError('Missing intact or cleared checklist')
    remaining = (smooth - gone) / (full - gone)
    start, middle, end = [anchor + 1 + int(np.flatnonzero(remaining <= level)[0])
                          for level in (.9, .5, .1)]
    if not start < middle < end:
        raise ValueError('Checklist disappeared in a cut')
    return dict(start=start, midpoint=middle, end=end, frames=end-start,
                duration_ms=round((end-start) * 1000 / 60, 1))


def sheet_close(frames):
    """Track the light left edge above the composer, away from the new bubble."""
    tops, landed, distances = [], [], []
    # Match the final paperclip at its resting size and position. A large
    # blurred icon passing across the checklist is still in flight.
    clip = frames[276][1001:1059, 19:77]
    first = 235
    for i in range(first, 271):
        image = frames[i]
        light = cv.inRange(image[215:985, 10:189], (206, 176, 206), (255, 255, 255))
        light = cv.morphologyEx(light, cv.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        stats = cv.connectedComponentsWithStats(light)[2][1:]
        # Ignore isolated bright pixels once the sheet leaves this strip.
        y = max((row for row in stats if row[4] > 140), key=lambda row: row[4], default=None)
        tops.append(215 + int(y[1]) if y is not None else 985)
        match = cv.matchTemplate(image[988:1072, :99], clip, cv.TM_CCOEFF_NORMED)
        _, score, _, (x, y) = cv.minMaxLoc(match)
        distances.append(float(np.hypot(x - 19, y - 13)))
        landed.append(score >= .85 and distances[-1] <= 8)
    if max(tops[:4]) > 225 or min(tops[-4:]) < 970 or not all(landed[-4:]):
        raise ValueError('Missing open checklist or final paperclip')
    start, middle, end = [first + int(np.flatnonzero(np.asarray(tops) >= 215 + 770 * p)[0])
                          for p in (.05, .5, .95)]
    rest = first + next(i for i in range(len(landed)) if all(landed[i:]))
    if not start < middle < end <= rest:
        raise ValueError('The checklist did not collapse gradually into the paperclip')
    # Include the onset before the 5% crossing and stop at the stable icon.
    steps = np.diff(tops[:rest-first+1])
    return dict(start=start, midpoint=middle, end=end, paperclip=rest, top_y_from_235=tops,
                travel_frames=end-start, to_clip_frames=rest-start,
                max_landing_error_px=round(max(distances[rest-first:]), 2),
                peak_step_px=int(np.abs(steps).max()),
                peak_step_change_px=int(np.abs(np.diff(steps)).max()))


def check_slower(new, fast):
    # The first long closure took ten frames and the fast revision took
    # six. Compare duration and travel, independent of the send time.
    if not (6 < new['travel_frames'] < 10 and new['travel_frames'] > fast['travel_frames']):
        raise ValueError(f"Expected 7–9 frames of sheet travel, got {new['travel_frames']}")
    if new['peak_step_px'] >= fast['peak_step_px']:
        raise ValueError(f"Sheet still moves {new['peak_step_px']} px in one frame")
    return dict(added_travel_frames=new['travel_frames'] - fast['travel_frames'],
                added_to_clip_frames=new['to_clip_frames'] - fast['to_clip_frames'],
                peak_step_reduction_px=fast['peak_step_px'] - new['peak_step_px'],
                peak_step_change_reduction_px=fast['peak_step_change_px'] - new['peak_step_change_px'])


def measure(path, export, expected_frames=600):
    counts, card, similarity = [], [], []
    closing = {}
    anchor = 490  # All five tasks are checked and the list has stopped moving.
    with av.open(str(path)) as movie:
        for i, frame in enumerate(movie.decode(video=0)):
            if frame.pts is None or frame.pts * frame.time_base != Fraction(i, 60):
                raise ValueError(f'Off-clock sample at frame {i}')
            if export and (frame.width, frame.height) != (720, 1080):
                raise ValueError('Expected a 720 × 1080 export')
            image = cv.resize(frame.to_ndarray(format='bgr24'), (720, 1080), interpolation=cv.INTER_AREA)
            if i == 0:
                first = image
            if 235 <= i <= 270 or i == 276:
                closing[i] = image[:, :189].copy()
            # The outgoing lavender bubble fills this patch before and
            # after the five service rows move it up. Ignore the sheet.
            b, g, r = cv.split(image[365:705, 310:680].astype('i2'))
            card.append(i >= 210 and np.mean((b > 236) & (g > 188) & (b - g > 20) & (r > 202)) > .45)
            counts.append(checks(image) if i >= 210 else 0)
            if i >= anchor:
                # Score how much of the original bubble remains in place.
                # Cap each pixel's error to avoid overweighting dark text.
                patch = image[220:680, 234:688]
                if i == anchor:
                    intact = patch.copy()
                error = cv.absdiff(patch, intact).mean(axis=2, dtype='f')
                similarity.append(np.maximum(0, 1 - error / 32).mean())
    if len(card) != expected_frames:
        raise ValueError(f'Expected {expected_frames} frames, decoded {len(card)}')
    visible = np.flatnonzero(card)
    if not len(visible) or np.any(np.diff(visible) != 1) or visible[-1] == len(card)-1:
        raise ValueError('Expected one continuous checklist followed by its removal')
    start, end = int(visible[0]), int(visible[-1] + 1)
    # Reject missing rows and reversals. Allow a single noisy sample and
    # the disintegration of individual checks just before the bubble clears.
    levels = np.median(np.lib.stride_tricks.sliding_window_view(counts, 3), axis=1)
    levels = levels[start-1:end-13]
    steps = np.flatnonzero(np.diff(levels)) + 1
    if not len(levels) or levels[0] != 0 or levels[steps].tolist() != [1, 2, 3, 4, 5]:
        raise ValueError('Expected five successive purple checks')
    if len(levels) - steps[-1] < 20 or any(counts[end+10:]):
        raise ValueError('The completed list did not hold or its checks remained after removal')
    # The sticker can advance by one frame at the seam. Check the static
    # parts separately so its motion cannot hide a shifted chat or composer.
    delta = cv.absdiff(first, image)
    seam = {name: round(float(crop.mean()), 3) for name, crop in (
        ('chat', delta[:525]), ('sticker', delta[525:875]), ('composer', delta[875:]))}
    if max(seam['chat'], seam['composer']) > 3 or seam['sticker'] > 8:
        raise ValueError(f'Chat did not return to its opening state: {seam}')
    if counts[anchor] != 5:
        raise ValueError('Expected the completed checklist before dissolution')
    return dict(appears=start, checks=(steps + start).tolist(), removed=end, seam_mae=seam,
                dissolve=dissolve(similarity, anchor), sheet=sheet_close(closing))


def compare(video, reference, previous=None, previous_sheet=None, slower_than=None):
    direction = Path(__file__).resolve().parents[1] / 'direction/todo.json'
    count = json.loads(direction.read_text())['frames']
    actual = measure(video, True, count)
    original = measure(reference, False)

    def frames(row):
        return np.array([row['appears'], *row['checks'], row['removed']])
    offsets = frames(actual) - frames(original)
    if np.max(np.abs(offsets)) > 15:
        raise ValueError(f'Checklist timing differs by more than 250 ms: {offsets.tolist()} frames')
    result = dict(video=actual, reference=original, delta_frames=offsets.tolist())

    def sheet_error(sheet):
        # Use the same display ticks in both movies, with no phase alignment.
        delta = np.asarray(sheet['top_y_from_235']) - original['sheet']['top_y_from_235']
        return round(float(np.abs(delta).mean()), 2)

    result['sheet_mae_px'] = sheet_error(actual['sheet'])
    if previous_sheet:
        prior = measure(previous_sheet, True, count)['sheet']
        result.update(previous_sheet=prior, previous_sheet_mae_px=sheet_error(prior))
        if not slower_than and result['sheet_mae_px'] >= result['previous_sheet_mae_px']:
            raise ValueError('The sheet trajectory did not get closer to the reference')
    if slower_than:
        fast = measure(slower_than, True, count)['sheet']
        result.update(fast_sheet=fast, slowdown=check_slower(actual['sheet'], fast))
    if previous:
        old = measure(previous, True)['dissolve']
        new = actual['dissolve']
        result.update(previous_dissolve=old, start_shift_frames=new['start'] - old['start'],
                      added_dissolve_frames=new['frames'] - old['frames'])
        # An extra quarter-second before the same short animation must fail.
        if new['frames'] < max(old['frames'] + 4, old['frames'] * 1.5):
            raise ValueError(f'Dissolve barely changed: {old} -> {new}')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video')
    parser.add_argument('reference')
    parser.add_argument('--previous', help='Earlier ten-second English export')
    parser.add_argument('--previous-sheet', help='Same-length export before adjusting the sheet closure')
    parser.add_argument('--slower-than', help='Fast six-frame closure to compare against the new 7–9 frame motion')
    args = parser.parse_args()
    print(json.dumps(compare(args.video, args.reference, args.previous, args.previous_sheet, args.slower_than)))
