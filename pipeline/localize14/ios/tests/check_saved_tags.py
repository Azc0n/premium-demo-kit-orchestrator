"""Measure the English saved-tag strip and both filter changes in the final MP4."""
import argparse
from fractions import Fraction
import json

import av
import cv2 as cv
import numpy as np


def check_flight(frames):
    """Match the actual picker icon at multiple sizes, down to the inline chip."""
    # The first sample is two frames before touch-down. Comparing colour
    # contrast keeps the match independent of the wallpaper under the icon.
    template = frames[0][110:174, 269:333]
    sizes = [cv.resize(template, (n, n), interpolation=cv.INTER_AREA) for n in range(32, 69, 4)]
    points = []
    for frame in frames:
        def locate(icon):
            response = cv.matchTemplate(frame, icon, cv.TM_CCOEFF_NORMED)
            _, score, _, (x, y) = cv.minMaxLoc(response)
            return score, (x + icon.shape[1] // 2, y + icon.shape[0] // 2)

        score, point = max(map(locate, sizes))
        if score < .55:
            raise ValueError('Lost the checkmark before landing')
        points.append(point)
        if point[1] >= 800:
            break
    if points[-1][1] < 800:
        raise ValueError('Missing checkmark at the bottom of the reminder')
    step = np.linalg.norm(np.diff(points, axis=0), axis=1)
    first = int(np.argmax(step > 2))
    peak = float(step.max())
    if step[first] > 20 or peak > 85 or len(step) - first < 20:
        raise ValueError('The checkmark jumped out of the menu or landed too soon')
    return dict(first_step_px=round(float(step[first]), 1), peak_step_px=round(peak, 1),
                moving_frames=len(step) - first)


def check_filters(changes):
    """Test both live list changes without prescribing a choreography for rows."""
    def distance(a, b):
        return float(cv.absdiff(a, b).mean())

    results = []
    histories = [[frame[310:842, 60:-55] for frame in stack] for stack in changes]
    for stack in histories:
        first, last = stack[0], stack[-1]
        total = distance(first, last)
        if total < 15:
            raise ValueError('Expected two distinct histories')
        if any(distance(frame, last) > .08 * total for frame in stack[-4:]):
            raise ValueError('Unsettled history after filtering')
        if min(np.std(frame) for frame in stack) < .30 * min(np.std(first), np.std(last)):
            raise ValueError('Blank history during tag change')
        before = np.array([distance(frame, first) for frame in stack])
        after = np.array([distance(frame, last) for frame in stack])
        fraction = before / (before + after)
        middle = np.count_nonzero((fraction > .10) & (fraction < .90))
        step = float(np.max(np.abs(np.diff(fraction))))
        if middle < 4 or step > .50:
            raise ValueError('Saved tag history changed abruptly')
        results.append(dict(intermediate_frames=int(middle), largest_progress_step=round(step, 3)))
    on, off = histories
    if max(distance(on[-1], off[0]), distance(on[0], off[-1])) > .15 * distance(on[0], on[-1]):
        raise ValueError('Clearing the tag failed to restore the original messages')
    # Compare settled layouts only. Telegram can move shared rows in flight.
    reminder = changes[0][0][907:968, 150:665]
    for frame in (changes[0][-1], changes[1][0], changes[1][-1]):
        match = cv.matchTemplate(frame[832:1018, 75:], reminder, cv.TM_CCOEFF_NORMED)
        _, score, _, (x, y) = cv.minMaxLoc(match)
        if score < .95 or max(abs(x - 75), abs(y - 75)) > 1:
            raise ValueError('Anniversary reminder did not settle in place')
    return results


def signals(path, export):
    samples = []
    changes = [[], []]
    flight = []
    tick_widths = []
    with av.open(str(path)) as movie:
        for i, frame in enumerate(movie.decode(video=0)):
            if frame.pts * frame.time_base != Fraction(i, 60):
                raise ValueError(f'Off-clock sample at frame {i}')
            if export and (frame.width, frame.height) != (720, 1080):
                raise ValueError('Expected 720 × 1080')
            # The checkbox is saturated green on the glass. The strip stays
            # visible when the search field gains and loses its own checkbox.
            image = cv.resize(frame.to_ndarray(format='bgr24'), (720, 1080), interpolation=cv.INTER_AREA)
            if export:
                if 203 <= i <= 249:
                    b, g, r = cv.split(image[210:1055, 109:466].astype('f'))
                    flight.append(np.maximum(0, g - np.maximum(r, b) - 43))
                    # A white tick must remain visible through the swap from
                    # the moving picker icon to the native inline renderer.
                    b, g, r = cv.split(image[993:1042, 145:189])
                    _, xs = np.nonzero((r > 165) & (g > 204) & (b > 163))
                    tick_widths.append(int(np.ptp(xs)) + 1 if len(xs) >= 20 else 0)
                for start, stack in zip((376, 466), changes):
                    if start <= i <= start + 55:
                        stack.append(cv.cvtColor(image, cv.COLOR_BGR2GRAY))
            b, g, r = cv.split(image[120:275].astype('i2'))
            green = (g-r > 63) & (g-b > 60) & (b < 133) & (r < 123)
            blue = (b > 222) & (b-g > 36) & (r < 94)
            if export and 365 <= i < 555 and green[10:52, 105:167].sum() > 350:
                # The last letters of the unshifted Search placeholder must
                # clear the tag's area before a green query token is visible.
                if (g[3:51, 165:195] < 175).sum() > 60:
                    raise ValueError(f'Search label overlapped the tag at frame {i}')
            _, xs = np.nonzero(green[109:141, 305:646])
            samples.append((xs.mean() + 305 if len(xs) > 400 else np.nan,
                            green[10:52, 105:167].sum(), blue[100:148, 315:465].sum()))
    if len(samples) != 601:
        raise ValueError('Expected the 601-frame English saved_tags story')
    details = {}
    if export:
        details['flight'] = check_flight(flight)
        # Once the checkmark arrives, no blank frame or abrupt rescale
        # should separate it from the resting icon.
        landed = next((i for i, width in enumerate(tick_widths) if i >= 29 and width >= 15), None)
        if landed is None or landed > len(tick_widths) - 5:
            raise ValueError('No legible checkmark at the landing')
        widths = tick_widths[landed + 2:]
        if not min(widths) or max(widths) - min(widths) > 5:
            raise ValueError('The inline checkmark blinked or changed size')
        details['flight']['tick_width_px'] = [min(widths), max(widths)]
        details['filters'] = check_filters(changes)
    return np.asarray(samples).T, details


def measure(path, export):
    (x, query, selected), details = signals(path, export)
    # Ignore the search bar entrance and the tap indicator. Track the inner
    # 90% of travel for stalls, allowing subpixel movement near the ends.
    start, stop = 290, 364
    strip = x[start:stop]
    if not np.all(np.isfinite(strip)) or strip[0] - strip[-1] < 100:
        raise ValueError('Could not track the moving checkmark')
    travel = strip[0] - strip
    progress = travel / travel[-1]
    core = (progress[:-1] > .05) & (progress[:-1] < .95)
    stalled = np.flatnonzero(core & (np.diff(travel) < .25)) + start + 1
    # A selection needs both a blue chip and a checkmark in the query.
    active = np.flatnonzero((query[365:555] > 350) & (selected[365:555] > 500)) + 365
    if (len(active) < 60 or np.any(np.diff(active) != 1)
            or active[0] == 365 or active[-1] == 554):
        raise ValueError('Expected one sustained filter selection followed by a clear')
    result = dict(travel_px=round(float(travel[-1]), 2),
                  midpoint_frame=int(np.argmin(abs(progress - .5))) + start,
                  stalled_or_reversed=stalled.tolist(),
                  filter_on=int(active[0]), filter_off=int(active[-1] + 1))
    result.update(details)
    return progress, result


def compare(video, reference):
    progress, actual = measure(video, True)
    source, original = measure(reference, False)
    return dict(video=actual, reference=original,
                mean_progress_difference_pct=round(float(abs(progress-source).mean()) * 100, 2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video')
    parser.add_argument('reference')
    args = parser.parse_args()
    print(json.dumps(compare(args.video, args.reference)))
