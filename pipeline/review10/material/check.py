"""Decode each frame and check the three specific visual regressions."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import cv2 as cv
import numpy as np

from build import WORK, FINAL, SCENES, PREVIOUS, read


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inspect(name, path, digest):
    require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, f'Wrong SHA-256 for {path}')
    cam = cv.VideoCapture(str(path))
    require(cam.get(cv.CAP_PROP_FPS) == 60, f'Expected 60 Hz for {path}')
    n = SCENES[name]
    peak, early, floor = 0., 0, 255
    for i in range(n):
        ok, frame = cam.read()
        require(ok and frame.shape == (1170, 780, 3), f'Invalid frame {i} in {path}')
        if i == 0:
            initial = frame.copy()
        if name == 'quick_replies' and 552 <= i <= 560:
            # No part of the opening sticker, nor black lettering, should
            # peek out to the left of the departing food photo.
            b, g, r = cv.split(frame[560:1059, :160])
            early += int(np.count_nonzero(((r > 210) & (b < 116)) | (r < 75)))
        if name == 'animated_userpics' and 181 <= i <= 193:
            live = frame[109:226, 634:758]
            if i > 181:
                peak = max(peak, float(cv.absdiff(live, previous).mean()))
            previous = live
        if name == 'wallpapers' and 73 <= i <= 155:
            # No chat or composer is visible at either lower corner
            # while the profile spans the full crop, including menu entry.
            edge = np.hstack((frame[-8:, :16], frame[-8:, -16:]))
            floor = min(floor, int(edge.min()))
    require(not cam.read()[0], f'Too many frames in {path}')
    cam.release()
    require(np.array_equal(initial, frame), f'Loop mismatch in {path}')
    require(early == 0, f'Premature chat pixels in {path}')
    require(peak < 4., f'Portrait discontinuity in {path}')
    require(floor > 210, f'Uncovered corners in {path}')
    key, value = {'quick_replies': ('early_reveal_px', early),
                  'animated_userpics': ('peak_header_delta', round(peak, 3)),
                  'wallpapers': ('profile_corner_minimum', floor)}[name]
    return dict(frames=n, sha256=digest, **{key: value})


def main():
    taps = read(WORK / 'taps.json')
    expected = read(PREVIOUS / 'review/touches.json')
    folder = WORK / 'checks'
    links = folder / 'iOS'
    links.mkdir(exist_ok=True, parents=True)
    result = {}
    for name in SCENES:
        source = FINAL / (name + '.mp4')
        key = 'iOS/' + source.name
        require(taps[key]['taps'] == expected[key]['taps'], 'Tap schedule changed for ' + key)
        result[key] = inspect(name, source, taps[key]['sha256'])
        link = links / source.name
        if link.is_symlink():
            link.unlink()
        link.symlink_to(source)
    summary = json.dumps(result, indent=2)
    print(summary, flush=True)
    (WORK / 'checks.json').write_text(summary + '\n')
    for script in (PREVIOUS / 'measure.py', PREVIOUS / 'review/velocity.py'):
        subprocess.run([sys.executable, script, folder, '--cache', WORK / 'flow',
                        '--out', WORK / (script.stem + '.json')], check=True)


if __name__ == '__main__':
    main()
