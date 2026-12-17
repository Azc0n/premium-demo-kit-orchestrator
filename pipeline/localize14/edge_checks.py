"""Check real message travel in the unoccupied space directly beside the controls."""
import argparse
import hashlib
import json
from pathlib import Path
import os

import cv2 as cv
import numpy as np

from scene_spec import DIRS, frames
from text_checks import read_frames

TARGETS = (('iOS', 'animated_emoji'), ('iOS', 'more_upload'), ('iOS', 'no_ads'), ('Android', 'no_ads'))


def timer_ink(image):
    return np.clip((image[:, 44:124].min(2).astype('f') - 132.) / 86., 0., 1.)


def timer_sample(image, template, opening):
    # The first movie enters from below. The second sits near the upper
    # edge once the duck has removed the sponsored card. Find each real
    # time label before measuring the strips above and below its glyphs.
    lo, hi = (100, 800) if opening else (0, 216)
    scores = cv.matchTemplate(timer_ink(image[lo:hi]), template, cv.TM_CCOEFF_NORMED)
    y = lo + int(scores.argmax()) - 6
    if scores.max() < .70 or y < 0:
        return None
    tile = image[y:y+33, 33:136].astype('f')
    white = int((tile.min(2) > 210).sum())
    strip = np.vstack((tile[3:6, 17:86], tile[27:30, 17:86]))
    detail = np.percentile(np.abs(np.diff(strip, axis=1)).max(2), 98)
    return white, float(detail), strip.mean((0, 1))


def timer_report(samples):
    # Sharp lines crossing the first clock indicate missing local blur.
    # The second clock must still respond to the moving game underneath,
    # instead of covering it with a frozen rectangular patch.
    missing = [tick for tick, sample in samples.items() if sample is None]
    if missing:
        return dict(missing=missing), False
    ink = min(value[0] for value in samples.values())
    detail = float(np.mean([value[1] for i, value in samples.items() if i < 50]))
    colour = np.ptp([value[2] for i, value in samples.items() if i > 50], axis=0)
    span = float(colour.max())
    return dict(samples=len(samples), minimumInk=ink, edgeStrength=round(detail, 2),
                colourRange=round(span, 2)), ink >= 185 and detail < 8.2 and span > 36.


def channel(file, platform):
    # The list crosses the same strip in both directions. Sample all rows
    # up to, but excluding, the solid ink of the native buttons. This is
    # also where the previous flat wallpaper matte started.
    ios = platform == 'iOS'
    start, stop = (1014, 1035) if ios else (1005, 1017)
    # The next poll rests under the iOS controls while the duck eats. Use the
    # column right of it. Video posts cross that column in both directions.
    left, right = (606, 652) if ios else (52, 495)
    traces = []
    heights = []
    timers = {}
    for tick, image in read_frames(file, 0, frames('no_ads', platform)):
        if not ios:
            if tick == 0:
                template = timer_ink(image[570:592])
            if tick in range(0, 33, 4) or tick in (35, 39, 42, 45, 48) or tick in range(140, 221, 8):
                timers[tick] = timer_sample(image, template, tick < 50)
        # The localized sponsor changes height by language. Its height
        # within one shot must remain stable as the tap animation starts.
        if 95 <= tick <= 115:
            card = image[619:stop, 45:185]
            light = (card.min(2) > 197).mean(1)
            white = np.flatnonzero(light > .825)
            if ios and white.size:
                # The next post begins below it, after a strip of paper.
                paper = np.flatnonzero(light[white[0]+150:] < .1)
                if paper.size:
                    white = white[white < white[0]+150+paper[0]]
            heights.append(int(white[-1]-white[0]+1) if white.size else 0)
        traces.append(image[start:stop, left:right].copy())
    # During the hold the duck has already eaten the ad. Use the actual
    # exposed wallpaper of this take, including its colour conversion.
    wall = traces[180]
    rows = np.array([cv.absdiff(a, wall).mean((1, 2)) for a in traces])
    card = np.array([(a.min(2) > 198).mean(1) for a in traces])
    result = dict(sponsor=dict(frames=[95, 115], height=[min(heights), max(heights)]))
    ok = min(heights) >= 170 and max(heights)-min(heights) <= 4
    for key, a, b in [('opening', 0, 99), ('return', 225, len(traces))]:
        # Every scanline must see real activity, including the last one.
        delta = float(rows[a:b].max(0).min())
        coverage = float(card[a:b].max(0).min())
        mobile = int((rows[a:b].mean(1) > 20.).sum())
        result[key] = dict(frames=[a, b-1], leastChange=round(delta, 3),
                           leastCardCoverage=round(coverage, 4), activeFrames=mobile)
        ok &= delta > 37. and coverage > .48 and mobile >= 15
    if not ios:
        result['videoTimers'], passed = timer_report(timers)
        ok &= passed
    return dict(y=[start, stop-1], **result, status='ok' if ok else 'inspect')


def keyboard(file):
    # Across the key deck, the black home bar should not cover the
    # space key or overlay the first row of the emerging emoji sheet.
    hits = []
    for tick, f in read_frames(file, 0, 123):
        if tick == 0:
            first = f
        dark = f[1108:1166, 278:502].max(2) < 120
        if (dark.sum(1) >= 212).sum() >= 4:
            hits.append(tick)

    # On the return, follow the paperclip to locate the narrow wallpaper
    # gap below the input. Colourful or dark glyphs there mean the old
    # picker stayed at its initial height while the input descended.
    dock = 570 + int(np.diff(first[570:594, 230:565].mean((1, 2))).argmax())
    edges, gaps, positions, scores, drift = [], [], [], [], []
    for tick, f in read_frames(file, 405, 445):
        clip = cv.matchTemplate(f[402:577, 24:76, 1], first[495:565, 24:76, 1],
                                cv.TM_CCOEFF_NORMED)
        scores.append(float(clip.max()))
        edge = dock + 402 + int(clip.argmax()) - 495
        edges.append(edge)
        gap = f[edge-10:edge-2, 30:750]
        gaps.append(int(((np.ptp(gap, 2) > 87) | (gap.min(2) < 115)).sum()))
        if tick >= 420:
            # Register the moving key labels against this locale's own
            # resting deck, then check the glass *between* the keys too.
            deck = cv.matchTemplate(f[629:, 230:565, 1], first[647:712, 230:565, 1],
                                    cv.TM_CCOEFF_NORMED)
            scores.append(float(deck.max()))
            y = 629 + int(deck.argmax())
            positions.append(y)
            crop = f[y:y+224, 90:680]
            drift.append(float(cv.absdiff(first[647:647+len(crop), 90:680], crop).mean()))
    ok = (not hits and max(gaps) < 18 and min(scores) > .90 and max(drift) < 2.5
          and min(np.diff(edges)) >= -1 and max(np.diff(edges)) <= 15
          and 52 <= edges[-1]-edges[0] <= 69 and abs(edges[-1]-dock) <= 1
          and max(np.diff(positions)) <= 1 and abs(positions[-1]-647) <= 1)
    return dict(frames=[0, 122], indicatorFrames=hits, closing=[405, 444],
                inputTravel=edges[-1]-edges[0], gapInk=max(gaps),
                keyDrift=round(max(drift), 3), leastMatch=round(min(scores), 4),
                status='ok' if ok else 'inspect')


def upload_controls(images):
    """Measure each exposed control against its resting pose on frame 290."""
    settled = images[2][:, :, 1]
    limits, ink, drift = [], [], []
    for image in images:
        # The departing attachment sheet is neutral grey across the whole
        # input. Its last rows can still overlap the microphone on 288.
        # Read the edge between the buttons, independently of their ink.
        band = image[1070:1116, 146:630]
        grey = (band.min(2) > 224) & (np.ptp(band, axis=2) < 17)
        sheet = np.flatnonzero(grey.mean(1) > .92)
        # Leave two antialiased rows at the sheet edge out of the sample.
        stop = min(1113, 1070 + int(sheet[0]) - 2) if sheet.size else 1113
        limits.append(stop)
        # Check each icon separately so a moving paperclip cannot be
        # hidden by the much larger, stationary text field.
        for x, right in ((60, 133), (651, 723), (133, 651)):
            current = image[1040:stop, x:right, 1]
            reference = settled[1040:stop, x:right]
            drift.append(float(cv.absdiff(current, reference).mean()))
            if x != 133:
                ink.append(int((current < 100).sum()))
    clear = limits[0] >= 1088 and min(limits[1:]) == 1113 and min(ink) >= 280
    return max(drift), limits, clear


def upload(file):
    # RGB of the recorded outgoing blue bubble is distinct from Winter.
    # Read immediately before the field returns. A mask above it makes
    # the lower rows stay blue wallpaper for the duration of the scroll.
    # A Simulator can show the system home indicator over the last
    # three attachment tabs. Count dark continuous runs between icons,
    # away from gallery transitions. No localized title spans 224 px.
    bad = 0
    for tick, image in read_frames(file, 146, 282):
        if tick % 2:
            continue
        patch = image[1108:1166, 278:502].max(2)
        if int((patch < 120).sum(1).max()) >= 212:
            bad += 1
    # Register the flying caption against its own settled pose. A second
    # copy of the glyphs weakens the match and shifts the peak abruptly.
    flight = [f for _, f in read_frames(file, 282, 292)]
    landing = [f[:, :, 1] for f in flight]
    settled = landing[-2]
    title = settled[804:967, 359:653]
    scores, offsets = [], []
    for raster in landing[:8]:
        match = cv.matchTemplate(raster[786:985, 227:680], title, cv.TM_CCOEFF_NORMED)
        _, score, _, (x, _) = cv.minMaxLoc(match)
        scores.append(score)
        offsets.append(x - 132)
    jitter, limits, clear = upload_controls(flight[6:])
    strip = []
    for _, image in read_frames(file, 359, 364):
        strip.append((image[1021:1034, 295:539].min(2) > 180).mean(1))
    coverage = np.array(strip)
    weakest = float(coverage.mean(0).min())
    # The gallery starts at an absolute position. Short localized
    # captions travel farther to reach the trailing edge. Bound the
    # per-tick advance relative to each measured remaining distance.
    ok = (weakest > .38 and clear and jitter < 2.5 and min(scores) > .86 and not bad
          and min(np.diff(offsets)) >= -1
          and max(np.diff(offsets)) <= max(6., abs(offsets[0])*.38))
    return dict(frames=[359, 363], y=[1021, 1033], landing=[282, 291],
                leastCardCoverage=round(weakest, 4), controlDrift=round(jitter, 4),
                controlStops=limits, controlsVisible=clear,
                captionScore=round(min(scores), 4), captionOffsets=offsets, indicatorSamples=bad,
                status='ok' if ok else 'inspect')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--review', type=Path, required=True)
    cli.add_argument('--report', type=Path, required=True)
    args = cli.parse_args()
    clips = json.loads((args.review / 'clips.json').read_bytes())['clips']
    rows = {}
    for code in DIRS:
        for platform, name in TARGETS:
            key = f'{code}/{platform}/{name}'
            file = args.review / clips[key]['file']
            sha = hashlib.sha256(file.read_bytes()).hexdigest()
            if sha != clips[key]['sha256']:
                raise ValueError(f'Changed film {key}')
            result = (channel(file, platform) if name == 'no_ads' else
                      keyboard(file) if name == 'animated_emoji' else upload(file))
            rows[key] = dict(result, sha256=sha)
            if result['status'] != 'ok':
                print(key, result, flush=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    tmp = args.report.with_suffix(f'.{os.getpid()}.tmp')
    tmp.write_text(json.dumps(rows, indent=2) + '\n')
    tmp.replace(args.report)
    failed = sum(r['status'] != 'ok' for r in rows.values())
    print('Moving edges', len(rows), 'for inspection', failed)
    return int(bool(failed))


if __name__ == '__main__':
    raise SystemExit(main())
