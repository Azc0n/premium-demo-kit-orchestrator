"""Check file landing and the area below the input in a continuous upload export."""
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
