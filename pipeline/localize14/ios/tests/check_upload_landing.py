"""Check badge text, file landing and the input area in a continuous upload export."""
import argparse
import json
from pathlib import Path

import av
import cv2 as cv
import numpy as np


def bottom_delta(path, count):
    # Native geometry is sampled after cleanup. The last *exported* frames
    # can still show the outgoing bubble through the glass while it fades.
    # Use the empty strip below the buttons, away from the animated emoji.
    with av.open(str(path)) as movie:
        track = movie.streams.video[0]
        first = next(movie.decode(track)).to_ndarray(format='gray')[-32:].copy()
        movie.seek(int((count - 3) / 60 / track.time_base), stream=track)
        errors = [float(cv.absdiff(first, f.to_ndarray(format='gray')[-32:]).mean())
                  for f in movie.decode(track) if round(f.time * 60) >= count - 3]
        if len(errors) != 3:
            raise ValueError('Missing loop frames')
        return round(max(errors), 3)


def picker_row(path, send):
    """Track the selected file against its neighbor as the sheet leaves."""
    with av.open(str(path)) as movie:
        track = movie.streams.video[0]
        movie.seek(int(send / 60 / track.time_base), stream=track)
        missing, observed = [], 0
        for frame in movie.decode(track):
            number = round(frame.time * 60)
            if number < send:
                continue
            if number > send + 24:
                break
            rgb = frame.to_ndarray(format='rgb24')
            gray = cv.cvtColor(rgb, cv.COLOR_RGB2GRAY)
            if number == send:
                # The first two document icons have different colors. Locate
                # them without relying on title strings or left-to-right layout.
                mask = np.uint8(np.ptp(rgb, axis=2) > 64)
                stats = cv.connectedComponentsWithStats(mask)[2][1:]
                icons = sorted((y, x, w, h) for x, y, w, h, area in stats
                               if 55 <= w <= 90 and 55 <= h <= 90 and area >= 2300)
                if len(icons) < 2 or abs(icons[0][1] - icons[1][1]) > 4:
                    raise ValueError('Cannot identify adjacent picker rows')
                y, x, w, h = icons[0]
                other, left, width, height = icons[1]
                selected = gray[y:y+h, x:x+w].copy()
                neighbor = gray[other:other+height, left:left+width].copy()
            elif observed == 0:
                raise ValueError('Missing file selection frame')
            # The next row provides an independent estimate of sheet travel.
            # Stop when the toolbar covers it.
            search = gray[other-3:, left:left+width]
            _, score, _, (_, dy) = cv.minMaxLoc(cv.matchTemplate(search, neighbor, cv.TM_CCOEFF_NORMED))
            if score < .8:
                break
            top = y + dy - 3
            region = gray[top-3:top+h+3, x:x+w]
            # Normalized correlation alone can match faint compression residue
            # left by an icon even when the row has gone completely white.
            if (np.ptp(region) < .35 * np.ptp(selected)
                    or cv.matchTemplate(region, selected, cv.TM_CCOEFF_NORMED).max() < .75):
                missing.append(number)
            observed += 1
    if observed < 4:
        raise ValueError('Insufficient picker frames for a source row check')
    return dict(observed=observed, missing=missing)


def badge_text(path, stop):
    """Compare both live labels to the stop square through the entire zoom."""
    observed, unstable = 0, []
    with av.open(str(path)) as movie:
        for frame in movie.decode(video=0):
            number = round(frame.time * 60)
            if number >= stop:
                break
            if number != observed:
                raise ValueError('Non-contiguous badge frames')
            # The incoming video moves vertically with the localized caption.
            # Track the white square, independent of digit shapes and zoom time.
            white = np.uint8(frame.to_ndarray(format='gray')[190:530, 90:567] > 212)
            stats = cv.connectedComponentsWithStats(white)[2][1:]
            squares = [(x + w / 2, y + h / 2, (w + h) / 2) for x, y, w, h, area in stats
                       if x < 105 and 12 <= w <= 31 and abs(w - h) <= 2 and area >= .8 * w * h]
            if len(squares) != 1:
                raise ValueError(f'Cannot identify the badge stop button at frame {number}')
            x, y, side = squares[0]
            # Measure only the leading digits, avoiding the ring and unit suffix.
            digits = white[:, round(x + 2.4 * side):round(x + 7.1 * side)]

            def height(top, bottom):
                rows = np.flatnonzero(digits[round(top):round(bottom)].sum(axis=1) >= 2)
                return int(np.ptp(rows) + 1) if rows.size else 0

            timer = height(y - 1.4 * side, y)
            size = height(y + 1, y + 1.5 * side)
            observed += 1
            # Allow for hinting, subpixel rounding and compression. A stale
            # 1x bitmap drawn at the 1.9x content scale is about half height.
            if not all(.72 * side <= h <= 1.32 * side for h in (timer, size)):
                unstable.append(number)
    if not observed or observed != stop:
        raise ValueError('Incomplete badge zoom')
    return dict(observed=observed, unstable=unstable)


def landing(path):
    report = json.loads(path.with_suffix('.json').read_text())
    cues = {beat['cue']: round(beat['actual'] * 60) for beat in report['beats']}
    # The sheet has uncovered the icon by 300 ms. Stop before the deliberate
    # return scroll. Horizontal motion is still expected during the landing.
    start = cues['send'] + 18
    stop = min(cues[key] for key in ('return', 'cleanup', 'restore') if key in cues)
    if stop - start < 24:
        raise ValueError('Too little time to observe the handoff')
    frames = []
    with av.open(str(path)) as movie:
        track = movie.streams.video[0]
        if (track.width, track.height, track.average_rate) != (720, 1080, 60):
            raise ValueError('Expected the 720 x 1080 continuous export at 60 fps')
        movie.seek(int(start / 60 / track.time_base), stream=track)
        for frame in movie.decode(track):
            number = round(frame.time * 60)
            if number >= stop:
                break
            if number >= start:
                if number != start + len(frames):
                    raise ValueError('Non-contiguous landing frames')
                pixels = frame.to_ndarray(format='rgb24')
                frames.append(cv.cvtColor(pixels, cv.COLOR_RGB2GRAY))
    if len(frames) != stop - start:
        raise ValueError('Incomplete landing')

    # Use the actual localized document icon as the template. The caption,
    # sticker and animated emoji can change independently of the message.
    r, g, b = pixels.astype(np.int16).transpose(2, 0, 1)
    green = np.uint8((g - r > 60) & (g - b > 60) & (g > 163))
    stats = cv.connectedComponentsWithStats(green)[2][1:]
    icons = [(x, y, w, h) for x, y, w, h, area in stats
             if 60 <= w <= 100 and 60 <= h <= 100 and area >= 2500]
    if len(icons) != 1:
        raise ValueError('Cannot uniquely identify the sent document icon')
    x, y, w, h = icons[0]
    template = frames[-1][y:y+h, x:x+w]
    tops = []
    for i, frame in enumerate(frames, start):
        region = frame[y-50:y+h+50]
        match = cv.matchTemplate(region, template, cv.TM_CCOEFF_NORMED)
        _, score, _, (_, row) = cv.minMaxLoc(match)
        if score < .85 or row in (0, 100):
            raise ValueError(f'Lost the document icon at frame {i}')
        tops.append(y - 50 + row)
    changes = np.abs(np.diff(tops))
    result = dict(first=start, last=stop-1, max_step_px=int(changes.max()),
                  peak_frame=start + 1 + int(changes.argmax()) if changes.any() else None,
                  range_px=int(np.ptp(tops)))
    if report.get('bottom'):
        result['bottom_luma_delta'] = bottom_delta(path, report['frames'])
    if report.get('motionProfile'):
        result['picker_row'] = picker_row(path, cues['send'])
        if 'badge' in cues and 'reply' in cues:
            result['badge_text'] = badge_text(path, cues['reply'])
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('video', type=Path)
    result = landing(cli.parse_args().video)
    print(json.dumps(result))
    # Allow edge rounding and YUV chroma subsampling at 720 px.
    if result['max_step_px'] > 2:
        raise SystemExit('Vertical jump during the file handoff')
    if result.get('bottom_luma_delta', 0) > 2:
        raise SystemExit('Inspect the loop for content remaining below the input')
    if result.get('picker_row', {}).get('missing'):
        raise SystemExit('The selected file disappeared from the visible picker')
    if result.get('badge_text', {}).get('unstable'):
        raise SystemExit('Text size changed relative to the download badge')
