"""Measure the visible star in two English iOS profile_badge videos at 720 px."""
import argparse
from pathlib import Path

import cv2 as cv
import numpy as np


FLIGHTS = {'pop': (27, 85), 'push': (149, 200)}


def silhouette(frame, n):
    # Exclude avatars, the composer and the rightmost unread counters.
    left, top = 178, 85
    tile = frame[top:740, left:605]
    b, g, r = cv.split(tile.astype('i2'))
    mask = (b > 180) & (b - np.minimum(r, g) > 46) & (b - r > -5)
    if 32 <= n <= 44:
        mask[:198-top] &= (b - g > 75)[:198-top]
    # The purple audio play button briefly touches the star.
    play = (abs(r-117) < 17) & (abs(b-209) < 13) & (abs(g-65) < 15)
    mask[290-top:390-top] &= ~play[290-top:390-top]
    mask = cv.morphologyEx(mask.astype('u1'), cv.MORPH_OPEN, np.ones((3, 3), 'u1'))
    contours, _ = cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    candidates = []
    for shape in contours:
        m = cv.moments(shape)
        area = m['m00']
        if area < 24:
            continue
        x, y = m['m10']/area + left + .5, m['m01']/area + top + .5
        if not (270 <= x <= 578 and 105 <= y <= 660):
            continue
        if (n < 33 or n >= 180) and (y >= 245 or x <= 387):
            continue
        if 62 <= n <= 152 and (y <= 493 or x >= 430):
            continue
        candidates.append([area, x, y, *cv.boundingRect(shape)[2:]])
    if not candidates:
        raise ValueError(f'No star at frame {n}')
    return max(candidates)


def track(path):
    video = cv.VideoCapture(str(path))
    samples = {}
    try:
        if abs(video.get(cv.CAP_PROP_FPS) - 60) > .01:
            raise ValueError(f'Expected 60 fps at {path}')
        for n in range(FLIGHTS['push'][1] + 1):
            ok, frame = video.read()
            if not ok:
                raise ValueError(f'Missing frame {n} in {path}')
            if any(start <= n <= end for start, end in FLIGHTS.values()):
                image = cv.resize(frame, (720, 1080), interpolation=cv.INTER_AREA)
                samples[n] = silhouette(image, n)
    finally:
        video.release()
    return samples


def resample(line):
    distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    # Equal weight per unit of travel, including fast parts of the turn.
    steps = np.linspace(0, distance[-1], 501)
    return np.column_stack([np.interp(steps, distance, axis) for axis in line.T])


def nearest(samples, line):
    origin = line[:-1]
    delta = line[1:] - origin
    t = np.einsum('ijk,jk->ij', samples[:, None, :] - origin, delta)
    t /= np.maximum((delta**2).sum(axis=1), 1e-12)
    projection = origin + np.clip(t, 0, 1)[:, :, None] * delta
    distances = np.linalg.norm(samples[:, None, :] - projection, axis=2)
    return distances.min(axis=1)


def compare(reference, take):
    tracks = [track(path) for path in (reference, take)]
    for kind, (start, end) in FLIGHTS.items():
        ref, new = [np.array([tr[i] for i in range(start, end+1)]) for tr in tracks]
        a, b = ref[:, 1:3], new[:, 1:3]
        gap = np.r_[nearest(resample(a), b), nearest(resample(b), a)]
        same_frame = np.linalg.norm(a-b, axis=1)
        print(f'{kind}  path mean {gap.mean():.2f} px  max {gap.max():.2f} px  '
              f'same-frame mean {same_frame.mean():.2f} px  '
              f'max height {ref[:, 4].max():.0f} and {new[:, 4].max():.0f} px')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference', type=Path)
    parser.add_argument('take', type=Path)
    args = parser.parse_args()
    compare(args.reference, args.take)
