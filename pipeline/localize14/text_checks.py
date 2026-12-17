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
from wall_clock import CLOCK

WORK = Path(__file__).resolve().parents[2] / '.local/locale14'
cv.setNumThreads(1)
IOS_TAPS = CLOCK['iOS']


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
    from ios.gallery_frames import SELECTOR_FRAMES, gallery_timing, selector_timing
    mapping = json.loads(source.read_text())['mapping']
    slots = [*SELECTOR_FRAMES, *range(271, 277)] if with_selector else list(range(271, 277))
    plan = [mapping[t] for t in slots]
    exposures = dict(zip(slots, decode(raw / 'take.raw.mp4', plan, 'top')))
    index, _ = gallery_timing(exposures)
    result = exposures[index][..., ::-1], index
    return (*result, exposures[selector_timing(exposures)][..., ::-1]) if with_selector else result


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
    pink, green, photos = (IOS_TAPS[t] for t in (180, 206, 232))
    anchors = {pink-15: 390, green-21: 565, photos-17: 390}
    readings = {}
    warmth = {}
    ellipsis = edge_ellipsis(native)
    valid = not ellipsis
    for tick, image in read_frames(file, 194, photos):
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
             for start, end, sign in ((pink, pink+26, 1), (green, green+26, -1))
             for t in range(start, end)]
    valid &= min(steps) >= -1.5 and max(steps) < 15
    worst = np.min(coverage, axis=0)
    return dict(interval=[194, photos-1], stepRange=[round(min(steps), 2), round(max(steps), 2)], minimumCoverage=worst.round(4).tolist(),
                themes=readings, nativeEllipsis=ellipsis, status='ok' if valid and len(readings)==3
                and min(worst) >= .94 else 'inspect')


def gallery(file, native, native_frame=276):
    # The localized picker uses the settled native exposure, translated
    # up with the sheet. Check every visible exposure through the photo tap.
    ref = blue(native[1050:1110, 65:715]) > 105
    x0, x1 = span(ref)
    scores = []
    footer_error = []
    start, tap = IOS_TAPS[232], IOS_TAPS[266]
    settled = start + 34
    first_visible = start + 23
    for tick, image in read_frames(file, first_visible, tap+1):
        # The native gallery is 1,206 px wide. Its baseline sits 39 px
        # above the delivered one. Follow the lip during the entire lift.
        u = min(1., (tick-start+1)/35.)
        offset = round(1595 * (1.-u)**3.7 * (1.+2.7*u))
        shift = round((39 + offset)*130/201)
        ink = blue(image[1050 + shift:1110 + shift, 65:715]) > 56
        # The bottom of the button enters the viewport on the first tick.
        scores.append(retention(ref[:len(ink)], ink))
        if tick >= settled:
            # A held preview lip can leave the lettering complete but
            # obscure the centre thumbnail below the capsule for a second.
            expected = native[1134:1141, 342:479]
            visible = image[1159:1166, 342:479]
            footer_error.append(float(np.median(cv.absdiff(visible, expected))))
    worst = np.min(scores, axis=0)
    footer = max(footer_error)
    ellipsis = edge_ellipsis(ref)
    return dict(nativeEllipsis=ellipsis, interval=[first_visible, tap], nativeFrame=native_frame, inkBounds=[x0 + 65, x1 + 65],
                minimumCoverage=worst.round(4).tolist(), maxFooterError=round(footer, 2),
                worstFooterFrame=settled + footer_error.index(footer),
                status='ok' if not ellipsis and min(worst) >= .94 and footer < 45 else 'inspect')


def wallpaper_items(tile, image, platform):
    # Find the chosen gallery photograph inside its circular confirmation.
    # At these two client scales the central 92 px exclude rounded corners
    # and the tap ring. No English captions or fixed card heights are needed.
    size = 236 if platform == 'iOS' else 152
    center = size//2
    photo = cv.resize(tile, (size, size), interpolation=cv.INTER_AREA)
    tower = photo[center-46:center+46, center-46:center+46, 1]
    match = cv.matchTemplate(image[180:1040, 340:440, 1], tower, cv.TM_CCOEFF_NORMED)
    _, confidence, _, (_, top) = cv.minMaxLoc(match)

    # The sticker has a fuchsia L on the right. The incoming red heart
    # is on the left. Look for a dense region so sparks don't count.
    def position(mask, minimum):
        counts = np.convolve(mask[180:1020].sum(axis=1), np.ones(42), mode='valid')
        return int(counts.argmax())+201 if counts.max() >= minimum else None

    b, g, r = image.transpose(2, 0, 1)
    heart = position(((r > 184) & (g < 90) & (b < 95))[:, 12:255], 1600)
    sticker = position(((r > 179) & (b > 180) & (g < 113))[:, 425:], 350)
    return dict(photoScore=round(confidence, 3), photoY=top+226, lolY=sticker, heartY=heart)


def wallpaper_order(file, platform):
    gallery_frame = next(read_frames(file, 385, 386))[1]
    y = 531 if platform == 'iOS' else 543
    tile = gallery_frame[y:y+258, 261:519].copy()
    # Both clients pause after the wallpaper change, before the reply.
    # The reply then pushes both the confirmation and the sticker up.
    samples = {tick:wallpaper_items(tile, image, platform)
               for tick, image in read_frames(file, 843, 906) if tick in (843, 899, 902, 905)}
    first = samples[843]
    def in_order(row):
        return (row['photoScore'] > .76 and row['lolY'] is not None and row['heartY'] is not None
                and row['lolY']+80 < row['photoY'] < row['heartY']-140
                and first['photoY']-row['photoY'] > 180)
    valid = (first['photoScore'] > .76 and first['heartY'] is None and first['lolY'] is not None
             and first['lolY']+80 < first['photoY']
             and sum(in_order(samples[i]) for i in (899, 902, 905)) >= 2)
    return dict(samples=samples, status='ok' if valid else 'inspect')


def right_edge(view):
    shapes = cv.findContours(np.uint8(view.min(2) > 187), cv.RETR_EXTERNAL,
                            cv.CHAIN_APPROX_SIMPLE)[0]
    x, _, w, _ = cv.boundingRect(max(shapes, key=cv.contourArea))
    if x > 75 or w < 455:
        raise ValueError('Sponsored card not found')
    return x + w


def channel(file, master, ios):
    # The iOS master hides the card when the press ends, for the drawn bite.
    rest = 118 if ios else 122
    _, original = next(read_frames(master, rest, rest+1))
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
        # UIKit centers the label again inside its glass capsule. Register
        # the entire original ink mask once, against a clean exposure. Never
        # resize or re-align individual letters or individual video frames.
        hold = next(read_frames(file, rest, rest+1))[1]
        ink = np.uint8(hold[window].max(2) < 96)
        search = cv.copyMakeBorder(ink, 5, 5, 5, 5, cv.BORDER_CONSTANT)
        scores = cv.matchTemplate(search, np.uint8(label), cv.TM_CCOEFF_NORMED)
        _, fit, _, (x, y) = cv.minMaxLoc(scores)
        dx, baseline = x - 5, y - 5
        label = np.roll(label, (baseline, dx), axis=(0, 1))
        lo, hi = max(0, target[0] + dx - 4), target[-1] + dx + 5
        fixed = np.uint8(hold[1050:1107, 105+lo:105+hi].max(2) < 112)
        drift = 0
        # Posts pass either side of the control, and the poll waits there
        # during the bite. Only check for stray ink inside the material of
        # the button. Its center stays at 390 with at least 156 pixels on
        # either side.
        radius = max(146, int(target[-1]) + dx - 285 + 8)
        stray = 0
        # The native first line crosses the continuation under the toolbar.
        # Check the letters independently of the moving movie above them.
        caption = next(read_frames(master, 0, 1))[1][961:1001, 36:650, 1].copy()
        scores, shifts, returning = [], [], []
    offsets, coverage = [], []
    count = frames('no_ads', 'iOS' if ios else 'Android')
    for tick, image in read_frames(file, 0 if ios else 105, count if ios else 124):
        if ios:
            seen = image[window].max(2) < 143
            coverage.append(retention(label, seen))
            lane = np.uint8(image[1047:1110, 105+lo:105+hi].max(2) < 112)
            vertical = cv.matchTemplate(lane, fixed, cv.TM_CCOEFF_NORMED)
            drift = max(drift, abs(int(vertical.argmax()) - 3))
            left, right = 285-radius, 285+radius
            stray = max(stray, int(seen[:, max(0, left):lo].sum() + seen[:, hi:right].sum()))
            if tick < 37 or tick >= count-12:
                match = cv.matchTemplate(image[951:1030, 36:650, 1], caption,
                                         cv.TM_CCOEFF_NORMED)
                scores.append(float(match.max()))
                dy = int(match.argmax()) - 10
                if tick >= count-12:
                    returning.append(dy)
                if tick < 37 or tick >= count-6:
                    shifts.append(abs(dy))
        if 105 <= tick <= 123:
            # Below the close controls, a short rectangular matte can
            # remove the right side while the upper edge still looks fine.
            offsets.append(abs(right_edge(image[878:927]) - expected))
    worst = np.min(coverage, axis=0) if ios else np.ones(3)
    stats = dict(cardInterval=[105, 123], nativeRight=expected, maxEdgeError=max(offsets),
                 status='ok' if min(worst) >= .95 and max(offsets) <= 3 else 'inspect')
    if ios:
        stats.update(muteInterval=[0, count - 1], minimumCoverage=worst.round(4).tolist(),
                     muteOffset=[dx, baseline], muteFit=round(fit, 4),
                     muteVerticalDrift=drift, maxStrayPixels=stray)
        stats.update(captionMinScore=round(min(scores), 4),
                     captionDrift=max(shifts), captionReturn=returning)
        if (abs(dx) > 3 or abs(baseline) > 1 or fit < .78 or drift
                or stray > 8 or min(scores) < .94 or max(shifts) > 1
                or any(a < b for a, b in zip(returning, returning[1:]))):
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
                row['order'] = wallpaper_order(file, platform)
                if row['selector']['status'] != 'ok' or row['order']['status'] != 'ok':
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
