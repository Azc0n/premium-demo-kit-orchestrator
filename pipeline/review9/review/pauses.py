"""Locate short, nearly static runs between active frames for editorial review."""
import argparse
import json
from pathlib import Path
import numpy as np


def runs(frames):
    n = len(frames)
    ink = np.array([r[0][1] for r in frames])
    speeds = np.array([r[-1][3] for r in frames])
    where = np.flatnonzero(ink < 95)
    cues = []
    for run in np.split(where, np.flatnonzero(np.diff(where) > 1) + 1):
        if not 2 <= len(run) <= 8:
            continue
        first, past = int(run[0]), int(run[-1]) + 1
        if first < 5 or past >= n - 5:
            continue
        before, after = slice(first - 4, first), slice(past, past + 4)
        left, right = (int(np.median(ink[cut])) for cut in (before, after))
        if min(left, right) < 510 or min(ink[first - 1], ink[past]) < 135:
            continue
        cues.append(dict(first=first, frames=len(run), sides=[left, right],
                         speed=[round(float(np.median(speeds[cut])), 2)
                                for cut in (before, after)]))
    return cues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('analysis', type=Path, help='JSON produced by measure.py')
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    report = {}
    for key, info in json.loads(args.analysis.read_text()).items():
        record = args.cache / ('flow2-' + info['sha256'] + '.json')
        raw = json.loads(record.read_text())
        cues = runs(raw['frames'])
        report[key] = dict(sha256=info['sha256'], cues=cues)
        if cues:
            print(key, ', '.join(f"{r['first']}+{r['frames']}" for r in cues))
    args.out.write_text(json.dumps(report, indent=2) + '\n')
    print(len(report), sum(len(row['cues']) for row in report.values()))


if __name__ == '__main__':
    main()
