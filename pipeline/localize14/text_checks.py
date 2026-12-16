"""Compare captured ink with delivered pixels in the moving gallery and channel.

These probes test specific layers, not the correctness of arbitrary translations.
Frame indices are zero based. Coordinates are in the delivered 780 x 1170 crop.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path

import cv2 as cv
import numpy as np

from scene_spec import DIRS, frames

WORK = Path(__file__).resolve().parents[2] / '.local/locale14'
cv.setNumThreads(1)


def read_frames(file, start, end):
    stream = cv.VideoCapture(str(file), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    try:
        if not stream.isOpened():
            raise ValueError(f'Cannot open {file}')
        if start:
            stream.set(cv.CAP_PROP_POS_FRAMES, start)
        for tick in range(start, end):
            ok, image = stream.read()
            if not ok or image.shape != (1170, 780, 3):
                raise ValueError(f'Missing or mis-sized frame {tick}')
            yield tick, image
    finally:
        stream.release()


def blue(image):
    return image[..., 0].astype('i2') - image[..., 2]


def span(mask):
    xs = np.flatnonzero(mask.any(axis=0))
    if len(xs) < 25:
        raise ValueError('Missing native ink')
    return int(xs[0]), int(xs[-1])


def retention(expected, observed):
    # Permit one pixel of anti-aliasing and the 4:2:0 chroma footprint.
    # Independently require both ends, including for right-to-left scripts.
    x0, x1 = span(expected)
    visible = cv.dilate(observed.astype('u1'), np.ones((3, 3), 'u1'))
    return np.array([visible[:, band][expected[:, band]].mean() for band in (
        slice(x0, x0 + 16), slice(None), slice(x1 - 15, x1 + 1))])


def gallery_reference(code, with_selector=False):
    from ios.accelerate import decode
    raw = WORK / 'ios/raw' / code / 'wallpapers'
    source = raw / 'samples.json'
    if not source.exists():
        source = raw / 'slots.json'
    from ios.gallery_frames import gallery_timing
    mapping = json.loads(source.read_text())['mapping']
    slots = [192, *range(271, 277)] if with_selector else list(range(271, 277))
    plan = [mapping[t] for t in slots]
    exposures = dict(zip(slots, decode(raw / 'take.raw.mp4', plan, 'top')))
    index, _ = gallery_timing(exposures)
    result = exposures[index][..., ::-1], index
    return (*result, exposures[192][..., ::-1]) if with_selector else result


def edge_ellipsis(mask):
    # Matching a clipped source to itself is not proof of a full caption.
    # Detect the three isolated, evenly spaced terminal dots of an iOS
    # truncation glyph at either edge, including a right-to-left label.
    stats = cv.connectedComponentsWithStats(mask.astype('u1'))[2][1:]
    boxes = stats[stats[:, 4] >= 6]
    if len(boxes) < 3:
        return False
    boxes = boxes[boxes[:, 0].argsort()]
    for end in (boxes[:3], boxes[-3:]):
        x, y, w, h, _ = end.T
        gap = np.diff(x + w/2.)
        if (np.all((w >= 2) & (w <= 8) & (h >= 2) & (h <= 8))
                and np.ptp(y + h/2.) <= 2 and np.ptp(gap) <= 2
                and gap.min() >= 5 and gap.max() <= 13):
            return True
    return False


def selector(file, source):
    # The native button moves 14 pixels down to reserve space for the last
    # message. The tint changes with the wallpaper but the lettering stays.
    native = blue(source[1046:1108, 63:717]) > 135
    coverage = []
    anchors = {177: 390, 198: 565, 226: 390}
    readings = {}
    warmth = {}
    ellipsis = edge_ellipsis(native)
    valid = not ellipsis
    for tick, image in read_frames(file, 175, 232):
        shown = blue(image[1060:1122, 63:717]) > 49
        coverage.append(retention(native, shown))
        _, g, r = image[320:400, 697:758].mean((0, 1))
        warmth[tick] = float(r-g)
        if tick not in anchors:
            continue
        center = anchors[tick]
        # Check both edges of the actual active outline, not the unselected
        # emoji. Green -> pink -> green must also be visible in the chat.
        values = blue(image[839:963])
        edges = [int((values[:, x-4:x+5] > 68).sum(0).max())
                 for x in (center-78, center+78)]
        readings[str(tick)] = dict(warmth=round(float(r-g), 2), edges=edges)
        valid &= (r-g > 25 if center == 565 else g-r > 26) and min(edges) > 85
    # A single swapped frame can still look correct at every anchor.
    # Require gradual travel in both directions at the actual press times.
    steps = [sign * (warmth[t+1] - warmth[t])
             for start, end, sign in ((180, 194, 1), (206, 222, -1))
             for t in range(start, end)]
    valid &= min(steps) >= -1.5 and max(steps) < 15
    worst = np.min(coverage, axis=0)
    return dict(interval=[175, 231], stepRange=[round(min(steps), 2), round(max(steps), 2)], minimumCoverage=worst.round(4).tolist(),
                themes=readings, nativeEllipsis=ellipsis, status='ok' if valid and len(readings)==3
                and min(worst) >= .94 else 'inspect')


def gallery(file, native, native_frame=276):
    # The localized picker uses the settled native exposure, translated
    # up with the sheet. Check every visible exposure through the photo tap.
    ref = blue(native[1050:1110, 65:715]) > 105
    x0, x1 = span(ref)
    scores = []
    footer_error = []
    for tick, image in read_frames(file, 245, 267):
        shift = {171: 75, 172: 54, 173: 41, 174: 32, 175: 28, 176: 26}.get(tick-74, 25)
        ink = blue(image[1050 + shift:1110 + shift, 65:715]) > 56
        # The bottom of the button enters the viewport on the first tick.
        scores.append(retention(ref[:len(ink)], ink))
        if tick >= 252:
            # A held preview lip can leave the lettering complete but
            # obscure the centre thumbnail below the capsule for a second.
            expected = native[1134:1141, 342:479]
            visible = image[1159:1166, 342:479]
            footer_error.append(float(np.median(cv.absdiff(visible, expected))))
    worst = np.min(scores, axis=0)
    footer = max(footer_error)
    ellipsis = edge_ellipsis(ref)
    return dict(nativeEllipsis=ellipsis, interval=[245, 266], nativeFrame=native_frame, inkBounds=[x0 + 65, x1 + 65],
                minimumCoverage=worst.round(4).tolist(), maxFooterError=round(footer, 2),
                worstFooterFrame=252 + footer_error.index(footer),
                status='ok' if not ellipsis and min(worst) >= .94 and footer < 45 else 'inspect')


def right_edge(view):
    shapes = cv.findContours(np.uint8(view.min(2) > 187), cv.RETR_EXTERNAL,
                            cv.CHAIN_APPROX_SIMPLE)[0]
    x, _, w, _ = cv.boundingRect(max(shapes, key=cv.contourArea))
    if x > 75 or w < 455:
        raise ValueError('Sponsored card not found')
    return x + w


def channel(file, master, ios):
    _, original = next(read_frames(master, 122, 123))
    # The original can be higher or lower depending on the poll above it.
    expected = right_edge(original[540:985])
    if ios:
        # The next post can show through on either side of the button.
        # Isolate the centered text run, independently of the render mask.
        from search_inset import CX, RADIUS
        # The exported search button is inset 28 pt. Its left edge
        # is closer to the text than in the uncropped native master.
        window = np.s_[1055:1101, 105:int(CX - RADIUS)]
        label = original[window].max(2) < 96
        xs = np.flatnonzero(label.any(axis=0))
        runs = np.split(xs, np.flatnonzero(np.diff(xs) > 18) + 1)
        target = next(r for r in runs if r.size and r[0] <= 285 <= r[-1])
        label[:, :target[0]] = False
        label[:, target[-1] + 1:] = False
        lo, hi = max(0, target[0] - 4), target[-1] + 5
        # Where a post passes either side of the control, only check
        # stray ink inside the material of the button. Its center stays
        # at 390 with at least 156 pixels on either side. During the
        # empty hold the entire region must be free of foreign ink.
        radius = max(146, int(target[-1]) - 285 + 8)
        stray = 0
    offsets, coverage = [], []
    count = frames('no_ads', 'iOS' if ios else 'Android')
    for tick, image in read_frames(file, 0 if ios else 105, count if ios else 124):
        if ios:
            seen = image[window].max(2) < 143
            coverage.append(retention(label, seen))
            left, right = (0, seen.shape[1]) if 105 <= tick <= 224 else (285-radius, 285+radius)
            stray = max(stray, int(seen[:, max(0, left):lo].sum() + seen[:, hi:right].sum()))
        if 105 <= tick <= 123:
            # Below the close controls, a short rectangular matte can
            # remove the right side while the upper edge still looks fine.
            offsets.append(abs(right_edge(image[878:927]) - expected))
    worst = np.min(coverage, axis=0) if ios else np.ones(3)
    stats = dict(cardInterval=[105, 123], nativeRight=expected, maxEdgeError=max(offsets),
                 status='ok' if min(worst) >= .95 and max(offsets) <= 3 else 'inspect')
    if ios:
        stats.update(muteInterval=[0, count - 1], minimumCoverage=worst.round(4).tolist(),
                     maxStrayPixels=stray)
        if stray > 8:
            stats['status'] = 'inspect'
    return stats


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--review', type=Path, required=True)
    cli.add_argument('--report', type=Path, required=True)
    args = cli.parse_args()
    clips = json.loads((args.review / 'clips.json').read_bytes())['clips']
    rows = {}
    for code in DIRS:
        for platform, scene in [('iOS', 'wallpapers'), ('iOS', 'no_ads'), ('Android', 'no_ads')]:
            key = '/'.join([code, platform, scene])
            file = args.review / clips[key]['file']
            checksum = hashlib.sha256(file.read_bytes()).hexdigest()
            if checksum != clips[key]['sha256']:
                raise ValueError(f'Changed video {key}')
            if scene == 'wallpapers':
                native, tick, sheet = gallery_reference(code, with_selector=True)
                row = gallery(file, native, tick)
                row['selector'] = selector(file, sheet)
                if row['selector']['status'] != 'ok':
                    row['status'] = 'inspect'
            else:
                master = WORK / platform.lower() / 'masters' / code / file.name
                row = channel(file, master, platform == 'iOS')
            rows[key] = dict(row, sha256=checksum)
            if row['status'] != 'ok':
                print(key, row, flush=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.report.with_suffix(f'.{os.getpid()}.tmp')
    tmp.write_text(json.dumps(rows, indent=2) + '\n')
    tmp.replace(args.report)
    print('Layer checks', len(rows), 'for inspection', sum(v['status'] != 'ok' for v in rows.values()))
    return int(any(v['status'] != 'ok' for v in rows.values()))


if __name__ == '__main__':
    raise SystemExit(main())
