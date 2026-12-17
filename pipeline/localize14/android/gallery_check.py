"""Check Android gallery, translation labels and PDF counters against the same locale's AVD.

    python pipeline/localize14/android/gallery_check.py --review Review-17 --report result.json

Covers the entire stationary gallery toolbar interval and both translation
label changes, including the tail of Android's animated text spans. Check
the PDF zoom and both scrolls at the old Android download crop line. Frames
are zero-based. The raw captures are required, even for a release check.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wall_clock import CLOCK
from text_checks import wallpaper_order

TAKES = Path(__file__).resolve().parents[3] / '.local/locale14/android/takes'
SCENES = ('wallpapers', 'translations', 'faster_download')


def read_bands(path, windows, roi):
    v = cv.VideoCapture(str(path), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    try:
        if (v.get(3), v.get(4), v.get(5)) != (780, 1170, 60):
            raise ValueError(f'Expected 780x1170 at 60 fps in {path}')
        for first, last in windows:
            if not v.set(cv.CAP_PROP_POS_FRAMES, first):
                raise ValueError(f'Cannot seek to frame {first} in {path}')
            for i in range(first, last + 1):
                ok, image = v.read()
                if not ok:
                    raise ValueError(f'Missing frame {i} in {path}')
                yield i, image[roi].copy()
    finally:
        v.release()


def wallpaper_colours(a,b,c):
    # Long localized bubbles cover most of the chat. Measure the exposed
    # wallpaper above the header and immediately above the palette instead.
    bands=(slice(0,92),slice(651,699))
    def shift(x,y):
        return [float(np.median(cv.absdiff(x[s],y[s]).max(axis=2))) for s in bands]
    return [round(min(shift(a,b)),1),round(min(shift(b,c)),1),round(max(shift(a,c)),1)]


def gallery(path, raw):
    if __package__:
        from .wallpaper_presets import PRESETS, GALLERY, PHOTO, centres
    else:
        from wallpaper_presets import PRESETS, GALLERY, PHOTO, centres
    clock = CLOCK['Android']
    times = [clock[i]-6 for i in (PRESETS[0][0], PRESETS[1][0], GALLERY)]
    shots = dict(read_bands(path, [(i,i) for i in times], np.s_[:,:]))
    a, b, c = [shots[t] for t in times]
    # A moved highlight without the corresponding change of wallpaper
    # isn't a preview. Compare both independent holds to the original.
    shifts = wallpaper_colours(a,b,c)
    # Use unobscured holds to locate the same two cards used by the renderer.
    pre = dict(read_bands(path, [(264,264),(328,328)], np.s_[:,:]))
    points = centres(pre[328],pre[264])
    if min(shifts[:2])<16. or shifts[2]>14.:
        raise ValueError(('Wallpaper colours',path,shifts))
    # All photos and the device mask are outside this native action bar.
    roi = np.s_[1098:1153, :]
    ref = dict(read_bands(raw, [(276, 276)], roi))[276]
    blue = cv.subtract(ref[..., 0], ref[..., 2])
    core = blue > 136
    ys, xs = np.where(core)
    if not len(xs) or xs.min() < 20 or xs.max() > 759 or ys.min() < 2 or ys.max() >= 53:
        raise ValueError(f'Invalid native gallery label in {raw}')
    lo, hi = int(xs.min()), int(xs.max())
    # Measure both ends independently and scan overlapping windows along
    # the run. A missing glyph at either end can hide in a whole-line mean.
    regions = [(lo, lo+20), (hi-19, hi+1), (lo, hi+1)]
    regions.extend((x, x+16) for x in range(lo, hi-14, 8)
                   if core[:, x:x+16].sum() >= 24)
    sets = [(ys[t], xs[t]) for left, right in regions
            for t in [(xs >= left) & (xs < right)]]
    before = np.array([blue[s].mean() for s in sets])
    failed, samples = [], []
    intervals = [(380, clock[PHOTO])]
    for i, image in read_bands(path, intervals, roi):
        ink = cv.subtract(image[..., 0], image[..., 2])
        ratio = np.array([ink[s].mean() for s in sets]) / before
        samples.append([*ratio[:3], min(ratio)])
        if ratio[2] < .52 or min(ratio) < max(.42, ratio[2]*.70):
            failed.append(i)
    return dict(frames=len(samples), intervals=intervals, native=[276],
                preview_positions=points, preview_frames=times, preview_colours=shifts,
                bounds=[lo, hi], min_visibility=dict(zip(
                    ['left', 'right', 'overall', 'window'],
                    np.min(samples, axis=0).round(4).tolist())), failed=failed)


def glyph(image):
    # Use luminance in addition to chroma to tolerate encoded tap rings
    # and the toolbar turning blue during the language change.
    b, g, r = [c.astype('i2') for c in cv.split(image)]
    return np.uint8((b-r > 48) & (r < 180))


def translations(path, raw):
    roi = np.s_[218:277, 70:683]
    markers = [88, 120, 296, 327]
    reference = {i:glyph(f) for i, f in read_bands(raw, [(i, i) for i in markers], roi)}
    for i, mask in reference.items():
        y, x = np.where(mask)
        if len(x) < 500 or x.min() < 8 or x.max() >= mask.shape[1]-8:
            raise ValueError(f'Invalid native translation label in {raw} at {i}')
    intervals = [(90, 130), (297, 337)]
    kernel = np.ones((3,3), 'u1')
    peak_extra, peak_lost, failed = 0., 0., []
    for frame, image in read_bands(path, intervals, roi):
        start, before, after = (90, 88, 120) if frame < 200 else (297, 296, 327)
        elapsed = frame-start
        t = np.clip((elapsed-.5)/12., 0., 1.)
        h = len(image)
        y = round(h*t*t*(3.-2.*t))
        expected = np.vstack([reference[before], reference[after]])[y:y+h]
        actual = glyph(image)
        # A small registration tolerance absorbs chroma subsampling. A
        # residual of the old word is still visible outside the new glyphs.
        extra = float((actual > cv.dilate(expected, kernel)).sum() / reference[after].sum())
        peak_extra = max(extra, peak_extra)
        lost = 0.
        if elapsed >= 13:
            lost = float((expected > cv.dilate(actual, kernel)).sum() / reference[after].sum())
            peak_lost = max(lost, peak_lost)
        if extra > .045 or lost > .035:
            failed.append(frame)
    # On the way back to the channel only its own label may show. The chat
    # leaving on top still covers the right part of the control at first.
    back = (519, 533)
    settled = glyph(dict(read_bands(path, [(537, 537)], roi))[537])
    remains = 0.
    for frame, image in read_bands(path, [back], roi):
        area = np.s_[:, :500]
        extra = float((glyph(image)[area] > cv.dilate(settled, kernel)[area]).sum() / settled.sum())
        remains = max(extra, remains)
        if extra > .045:
            failed.append(frame)
    intervals.append(back)
    return dict(frames=sum(b-a+1 for a, b in intervals), intervals=intervals, native=markers,
                max_extra=round(peak_extra, 4), max_missing=round(peak_lost, 4),
                returning_extra=round(remains, 4), failed=failed)


def download(path, raw):
    # Locate the neutral native file-size line independently of the tap
    # metadata used by the renderer. The preceding blue filename shifts
    # with wrapping higher up in the chat.
    roi = np.s_[940:1120, 235:465]
    still = dict(read_bands(raw, [(0, 0)], roi))[0]

    def gray(image):
        b, g, r = [c.astype('i2') for c in cv.split(image)]
        return (g > 105) & (g < 223) & (abs(r-b) < 35)

    active = gray(still[:, :110]).sum(1) > 5
    groups = np.flatnonzero(np.diff(np.r_[False, active, False])).reshape(-1, 2)
    runs = [(a, b) for a, b in groups if 12 <= b-a <= 26 and 43 < a < 143]
    if not runs:
        raise ValueError(f'Invalid native PDF size label in {raw}')
    top, bottom = runs[-1]
    center = int(round((top+bottom-1)/2))
    failed, offsets, missing = [], [], []
    for i, image in read_bands(path, [(149, 255)], roi):
        # A zoom enlarges both rows. Check for the full filename, a
        # single reading below it and no second baseline on either side.
        label = image[center-65:center-17]
        blue = (label[..., 0].astype('i2')-label[..., 2] > 62) & (label[..., 2] < 158)
        mask = gray(image)
        core = mask[center-17:center+18].sum()
        outer = mask[center+18:center+46].sum() + mask[center-25:center-17].sum()
        ys = np.where(mask[center-17:center+18])[0]
        off = abs(float(ys.mean())-17.) if len(ys) else 100.
        offsets.append(off)
        if blue.sum() < 870:
            missing.append(i)
        if core < 280 or outer > 125 or off > 5.5 or blue.sum() < 870:
            failed.append(i)
    # A moving bubble can cross y=211 in a single exposure. A hard
    # clip instead leaves a straight cut there throughout either scroll.
    # Also catch repairs that stretch a single high-contrast scanline.
    windows = [(270, 288), (509, 530)]
    edges, repeated = [], []
    for i, image in read_bands(path, windows, np.s_[205:218, :]):
        g = image[..., 1].astype('i2')
        if (np.abs(g[5:9]-g[4:8]) > 29).sum(1).max() > 200:
            edges.append(i)
        strip = g[:, 40:640]
        if ((strip[:-1].std(1) > 55) & (np.abs(np.diff(strip, axis=0)).mean(1) < .15)).any():
            repeated.append(i)
    for lo, hi in windows:
        band = [i for i in edges if lo <= i <= hi]
        if len(band) >= 8:
            failed.extend(band)
    failed.extend(repeated)
    return dict(frames=len(offsets)+sum(b-a+1 for a,b in windows),
                intervals=[(149,255), *windows], native=[0],
                baseline=940+center, max_offset=round(max(offsets), 3),
                filename_missing=missing, edge_hits=edges, repeated=repeated,
                failed=sorted(set(failed)))


def inspect(path, code, scene='wallpapers', *, raw=None):
    source = Path(raw) if raw else TAKES/code/scene/'out'/f'{scene}.android.en.cut.mov'
    check = {'wallpapers': gallery, 'translations': translations, 'faster_download': download}[scene]
    info = check(Path(path), source)
    if scene == 'wallpapers':
        info['order'] = wallpaper_order(path, 'Android')
    valid = not info['failed'] and (scene != 'wallpapers' or info['order']['status'] == 'ok')
    return dict(status='ok' if valid else 'inspect', scene=scene, code=code,
                sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(), **info)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    clips = json.loads((args.review/'clips.json').read_text())['clips']
    codes = sorted({key.split('/')[0] for key in clips})
    if len(codes) != 20:
        raise ValueError('Expected 20 languages')
    rows = {}
    for code in codes:
        for scene in SCENES:
            entry = clips[f'{code}/Android/{scene}']
            row = inspect(args.review/entry['file'], code, scene)
            if row['sha256'] != entry['sha256']:
                raise ValueError(f'Incorrect or stale clip for {code}/{scene}')
            rows[f'{code}/Android/{scene}'] = row
    data = json.dumps(rows, ensure_ascii=False, indent=2)+'\n'
    if args.report:
        args.report.write_text(data)
    else:
        print(data)
    return int(any(r['status'] != 'ok' for r in rows.values()))


if __name__ == '__main__':
    raise SystemExit(main())
