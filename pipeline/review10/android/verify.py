"""Validate the six Android exports and run the project cadence checks on them."""
from pathlib import Path
import argparse
import json
import subprocess
import sys
import tempfile

import cv2 as cv
import numpy as np

from render import CLIPS, OUT, R9, SCRATCH, replay


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=OUT)
    p.add_argument('--scratch', type=Path, default=SCRATCH)
    args = p.parse_args()
    scratch = args.scratch.resolve()
    taps = replay.read(scratch / 'taps.json')
    expected = replay.read(R9 / 'droid/recipes.json')
    reports = {
        'velocity': R9 / 'review/velocity.py',
        'flow': R9 / 'measure.py',
    }
    total = 0
    with tempfile.TemporaryDirectory(dir=scratch) as d:
        selected = Path(d) / 'Android'
        selected.mkdir()
        for key in CLIPS:
            path = args.out.resolve() / f'{key}.mp4'
            (selected / path.name).symlink_to(path)
            name = 'Android/' + path.name
            assert taps[name]['sha256'] == replay.sha(path), path
            movie = cv.VideoCapture(str(path))
            assert abs(movie.get(cv.CAP_PROP_FPS) - 60) < .001, path
            n = expected[key]['and_frames']
            assert int(movie.get(cv.CAP_PROP_FRAME_COUNT)) == n, path
            first = movie.read()[1]
            assert first.shape == (1170, 780, 3)
            movie.set(cv.CAP_PROP_POS_FRAMES, n-1)
            assert np.array_equal(first, movie.read()[1]), path
            movie.release()
            total += n
        for test, program in reports.items():
            report = scratch / f'{test}.json'
            subprocess.run([sys.executable, str(program), d, '--cache', str(scratch / test),
                            '--out', str(report)], check=True)
            results = json.loads(report.read_text())
            assert len(results) == len(CLIPS)
            for name, analysis in results.items():
                assert analysis['sha256'] == taps[name]['sha256']
                if test == 'velocity':
                    assert not analysis['cues'], (name, analysis['cues'])
                else:
                    assert not analysis['gaps'], (name, analysis['gaps'])
    print(f'Validated {len(CLIPS)} clips and {total} frames')


if __name__ == '__main__':
    main()
