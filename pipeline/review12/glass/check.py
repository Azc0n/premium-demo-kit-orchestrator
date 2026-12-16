"""Decode all three deliveries and verify their loop, clearances and timing."""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
BASE = ROOT / '.local/create12'
SCRATCH = BASE / 'glass'
FILES = ('Android/advanced_chat_management.mp4',
         'iOS/advanced_chat_management.mp4', 'Android/translations.mp4')


def check(path, clip):
    v = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 2])
    assert v.isOpened() and v.get(cv.CAP_PROP_FPS) == 60
    n = 540 if 'translations' in clip else 285
    assert int(v.get(cv.CAP_PROP_FRAME_COUNT)) == n
    light = []
    for i in range(n):
        ok, frame = v.read()
        assert ok and frame.shape == (1170, 780, 3)
        if i == 0:
            first = frame
        if 'Android/advanced' in clip:
            light.append(frame[320:330, 99:132, 2].mean())
        if n == 540:
            if i in (0, 211, 225, 237, 529, 534, 539):
                # Blue or green wallpaper between panel and article,
                # then both bright shoulders of the bubble.
                paper = frame[287:294, 120:600, 2]
                assert (paper < 185).mean() > .98, (i, paper.mean())
                assert frame[301:314, 58:185].mean() > 246, i
                assert frame[301:314, 550:610].mean() > 246, i
            if 253 <= i <= 266:
                # The reply clears the bar. The red quote stripe stays
                # visible in full while the TGS dog starts moving.
                assert frame[287:292, 210:610, 1].mean() < 194, i
                stripe = frame[358:401, 130:218].astype('f')
                assert ((stripe[:,:,2]-stripe[:,:,1]) > 50.).any(axis=1).all(), i
                # The transferred streaks stay clear of the reply below.
                assert frame[877:886, 203:589].mean() > 251, i
            if i in (260, 265, 270, 274, 278, 280):
                # No stray dark glyphs below the input.
                assert frame[1156:1168, 195:650, 1].min() > 100
    assert not v.read()[0]
    assert np.array_equal(frame, first), clip
    v.release()
    if light:
        for a, b in ((101, 109), (262, 281)):
            change = np.abs(np.diff(light[a:b])).max()
            print(f'All Chats background f{a}..{b-1} peak delta {change:.2f}')
            assert change < 4.0
    return n


def main():
    taps = json.loads((SCRATCH / 'taps.json').read_text())
    total = 0
    with tempfile.TemporaryDirectory(dir=SCRATCH) as audit:
        for name in FILES:
            path = BASE / 'final' / name
            copy = Path(audit) / name
            copy.parent.mkdir(exist_ok=True)
            copy.symlink_to(path)
            total += check(path, name)
            if name in taps:
                assert hashlib.sha256(path.read_bytes()).hexdigest() == taps[name]['sha256']
        for program, cache, field in (('review/velocity.py', 'vel', 'cues'),
                                      ('measure.py', 'opt', 'gaps')):
            result = SCRATCH / (cache+'.json')
            subprocess.run([sys.executable, ROOT / 'pipeline/review9' / program, audit,
                            '--cache', SCRATCH / cache, '--out', result], check=True)
            data = json.loads(result.read_text())
            assert set(data) == set(FILES)
            for key, report in data.items():
                assert not report[field], (key, report[field])
    print('Verified', total, 'frames, three exact loop seams')


if __name__ == '__main__':
    main()
