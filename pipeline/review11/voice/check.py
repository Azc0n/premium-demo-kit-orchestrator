"""Verify both cuts, the timing of the actual glyph and the slide under the controls."""
import json
import cv2 as cv
import numpy as np

from build import KEY, OUT, WORK, sha


def thumb(img):
    b, g, r = img.transpose(2, 0, 1).astype('i')
    return (r > 210) & (g > 100) & (b < 138) & (r - g > 15)


def read(path, platform):
    v = cv.VideoCapture(str(path))
    assert v.get(cv.CAP_PROP_FPS) == 60
    cx, cy = (350, 1012) if platform == 'iOS' else (378, 1006)
    n = 0
    hand = []
    status = []
    bottom = []
    while True:
        ok, img = v.read()
        if not ok:
            break
        assert img.shape == (1170, 780, 3)
        if n == 0:
            first = img
        last = img
        if 548 <= n <= 600:
            y, x = np.where(thumb(img[cy-62:cy+35, cx-40:cx+34]))
            assert len(y) > 550, (platform, n, len(y))
            assert y.min() > 0 and y.max() < 96 and x.min() > 0 and x.max() < 73
            hand.append([int(np.ptp(x)) + 1, int(np.ptp(y)) + 1, len(y)])
        if platform == 'Android':
            status.append(float(cv.absdiff(first[:92], img[:92]).mean()))
            if 60 <= n <= 75 or 225 <= n <= 241 or 609 <= n <= 625:
                bottom.append(float(cv.absdiff(first[1155:, :580], img[1155:, :580]).mean()))
            if n == 615:
                assert not thumb(img[144:200, 340:405]).any()
        n += 1
    v.release()
    assert n == 660 and np.array_equal(first, last)
    if platform == 'Android':
        assert max(status) < 1. and max(bottom) < 1.7, (max(status), max(bottom))
    assert 60 <= hand[564-548][1] <= 65 and 39 <= hand[-1][1] <= 43
    print(platform, n, 'frames. Press at f564, rest at f600', hand[564-548], hand[-1])
    return np.array(hand)


def main():
    touches = json.loads((WORK / 'taps.json').read_text())
    samples = []
    for platform in ('iOS', 'Android'):
        rel = f'{platform}/{KEY}.mp4'
        clip = OUT / rel
        assert sha(clip) == touches[rel]['sha256']
        samples.append(read(clip, platform))
    difference = np.abs(samples[0] - samples[1]).max(0)
    print('Maximum difference in width, height and area', difference.tolist())
    assert difference[0] <= 3 and difference[1] <= 3 and difference[2] <= 100


if __name__ == '__main__':
    main()
