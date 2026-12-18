"""Measure the sent file's vertical jump in a continuous more_upload export."""
import argparse
import json
from pathlib import Path

import av
import cv2 as cv
import numpy as np


def landing(path):
    report = json.loads(path.with_suffix('.json').read_text())
    cues = {beat['cue']: round(beat['actual'] * 60) for beat in report['beats']}
    # The sheet has uncovered the icon by 300 ms. Stop before the deliberate
    # return scroll. Horizontal motion is still expected during the landing.
    start, stop = cues['send'] + 18, cues['restore']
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
    return dict(first=start, last=stop-1, max_step_px=int(changes.max()),
                peak_frame=start + 1 + int(changes.argmax()) if changes.any() else None,
                range_px=int(np.ptp(tops)))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('video', type=Path)
    result = landing(cli.parse_args().video)
    print(json.dumps(result))
    # Allow edge rounding and YUV chroma subsampling at 720 px.
    if result['max_step_px'] > 2:
        raise SystemExit('Vertical jump during the file handoff')
