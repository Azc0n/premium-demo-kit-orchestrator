"""Validate both iOS bottom shots, including the native panel width and blue upload."""
from pathlib import Path
import hashlib
import json
import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
WORK = ROOT / '.local/create11'
SCENES = dict(more_upload=390, no_ads=280)


def endpoints(row, x0, x1):
    # The lens can surround black SF glyphs. Measure the two outside
    # edges, using the centre scanline and the local glass highlights.
    channel = row[x0:x1]
    ink = np.flatnonzero((channel[:, 0] > 239) & (channel[:, 1] > 182))
    assert len(ink)
    return int(x0 + ink[0]), int(x0 + ink[-1] + 1)


def check(name, counts):
    movie = WORK / 'final/iOS' / (name+'.mp4')
    assert hashlib.sha256(movie.read_bytes()).hexdigest() == counts['sha256']
    v = cv.VideoCapture(str(movie), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 2])
    assert v.get(cv.CAP_PROP_FPS) == 60.
    for i in range(SCENES[name]):
        ok, src = v.read()
        assert ok and src.shape == (1170, 780, 3)
        if not i:
            first = src.copy()
        if name == 'no_ads' and i in (0, 107, 123, 184, 218):
            row = np.median(src[1074:1079], axis=0)
            mute = endpoints(row, 175, 600)
            search = endpoints(row, 612, 762)
            assert abs(mute[1]-mute[0]-165*780/402) < 2.5, (i, mute)
            assert abs(sum(mute)/2-390) < 2., (i, mute)
            assert abs(search[1]-search[0]-40*780/402) < 2.5, (i, search)
            assert abs(780-search[1]-28*780/402) < 2., (i, search)
            if i == 218:
                print('Mute', mute, 'Search', search)
        elif name == 'more_upload' and 272 <= i <= 365:
            b, g, r = cv.split(src[630:1040].astype('i2'))
            green = (g-r > 18) & (g-b > 28)
            assert int(green.sum()) < 200, (i, green.sum())
            if 290 <= i <= 357:
                actual = np.median(src[762:812,581:714,::-1], axis=(0,1))
                assert np.max(np.abs(actual-[214,236,255])) < 5, (i, actual)
                if i == 310:
                    print('Upload RGB', actual)
    assert np.array_equal(first, src)
    assert not v.read()[0]
    v.release()
    print(name, SCENES[name], 'frames, identical loop')


if __name__ == '__main__':
    data = json.loads((WORK/'ios/taps.json').read_text())
    for k in SCENES:
        check(k, data['iOS/'+k+'.mp4'])
