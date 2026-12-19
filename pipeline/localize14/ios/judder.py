"""Local motion discontinuities in a delivered 60 Hz clip. No frame synthesis."""
import argparse
from itertools import groupby
import json
from pathlib import Path

import av
import cv2 as cv
import numpy as np

FPS = 60
# Track at half delivery resolution. Reports are always in the input MP4's pixels.
W, H = 360, 540
MAX_HOLD = 4
HISTORY = 5 + MAX_HOLD


class UnderRings:
    """Keep only the small patches covered by the touch indicators for analysis."""
    def __init__(self):
        self.patches = {}

    def save(self, n, rgb, states):
        h, w = rgb.shape[:2]
        for cx, cy, _, radius, alpha in states:
            if alpha <= 0:
                continue
            x0, x1 = max(0, int((cx-radius)*W/w)-3), min(W, int((cx+radius)*W/w)+4)
            y0, y1 = max(0, int((cy-radius)*H/h)-3), min(H, int((cy+radius)*H/h)+4)
            if x1 <= x0 or y1 <= y0:
                continue
            patch = rgb[round(y0*h/H):round(y1*h/H), round(x0*w/W):round(x1*w/W)]
            small = cv.resize(patch, (x1-x0, y1-y0), interpolation=cv.INTER_AREA)
            gray = cv.transform(small, np.float32([[.2126, .7152, .0722]]))
            self.patches.setdefault(n, []).append((np.s_[y0:y1, x0:x1], gray))

    def apply(self, n, gray):
        for region, patch in self.patches.get(n, []):
            gray[region] = patch


def seed(gray, points):
    # Give each region its own corner budget. An embedded movie can otherwise
    # take every available track away from the much quieter scrolling text.
    mask = np.full((H, W), 255, 'u1')
    for xy in points.astype('i4'):
        cv.circle(mask, tuple(xy), 7, 0, -1)
    occupied = np.histogram2d(points[:, 1], points[:, 0], bins=(6, 4), range=((0, H), (0, W)))[0]
    patches = []
    for row, col in zip(*np.where(occupied < 18)):
        x, y = col*90, row*90
        area = np.s_[y:y+90, x:x+90]
        extra = cv.goodFeaturesToTrack(gray[area], 18-int(occupied[row, col]), .012, 8,
                                       mask=mask[area], blockSize=4)
        if extra is not None:
            patches.append(extra[:, 0] + np.float32([x, y]))
    return np.vstack(patches) if patches else np.empty((0, 2), 'f')


def recover_scroll(prev, gray, points, nxt, good):
    """Reacquire a fast-moving list when the local flow search lost its corners."""
    for y in range(90, H, 180):
        lost = ~good & (np.abs(points[:, 1] - y) < 90)
        if lost.sum() < 12:
            continue
        # A broad search supplies only an initial guess. Require the individual
        # small patches to agree in both directions before retaining a match.
        block = prev[y-24:y+24, 152:208]
        if block.std() < 6:
            continue
        score = cv.matchTemplate(gray, block, cv.TM_CCOEFF_NORMED)
        _, confidence, _, (x1, y1) = cv.minMaxLoc(score)
        shift = np.float32([x1 - 152, y1 - (y-24)])
        if confidence < .75 or not 12 <= np.linalg.norm(shift) <= 150:
            continue
        start = points[lost]
        hint, valid, error = cv.calcOpticalFlowPyrLK(
            prev, gray, start, start + shift, winSize=(17, 17), maxLevel=0, flags=cv.OPTFLOW_USE_INITIAL_FLOW)
        nxt[lost] = hint
        good[lost] = (valid[:, 0] > 0) & (error[:, 0] < 14)


def tracks(images):
    """Follow the same corners through each candidate and its two flanks."""
    points = np.empty((0, 2), 'f')
    history = np.empty((0, HISTORY, 2), 'f')
    lk = dict(winSize=(17, 17), maxLevel=3,
              criteria=(cv.TERM_CRITERIA_COUNT | cv.TERM_CRITERIA_EPS, 15, .02))
    for frame, gray in enumerate(images):
        if len(points):
            nxt, ok, error = cv.calcOpticalFlowPyrLK(prev, gray, points, None, **lk)
            good = (ok[:, 0] > 0) & (error[:, 0] < 14)
            if (~good).sum() >= 12:
                recover_scroll(prev, gray, points, nxt, good)
            good &= (nxt[:, 0] >= 0) & (nxt[:, 0] < W) & (nxt[:, 1] >= 0) & (nxt[:, 1] < H)
            if good.any():
                back, valid, _ = cv.calcOpticalFlowPyrLK(
                    gray, prev, nxt[good], points[good], flags=cv.OPTFLOW_USE_INITIAL_FLOW,
                    winSize=(17, 17), maxLevel=1)
                good[good] = (valid[:, 0] > 0) & (np.linalg.norm(back - points[good], axis=1) < .9)
            history = np.roll(history[good], -1, axis=1)
            history[:, -1] = (nxt[good] - points[good]) * 2
            points = nxt[good]
        yield frame, points * 2, history
        # Replenish lost tracks, including newly visible controls after a transition.
        if frame % 3 == 0 or len(points) < 70:
            added = seed(gray, points)
            if len(added):
                points = np.vstack((points, added))
                history = np.concatenate((history, np.full((len(added), HISTORY, 2), np.nan, 'f')))
        prev = gray


def disruptions(frame, xy, history):
    """Require a common direction and independently moving samples on both sides.

    A speed peak alone is normal for an ease. Look for an outlying step between
    two steady flanks, or a brief freeze with a compensating jump at either end.
    """
    speed = np.linalg.norm(history, axis=2)
    if not (speed[:, -1] >= 1.5).any():
        return
    for held in range(min(MAX_HOLD, frame-5)+1):
        steps = speed[:, -5-held:]
        a, b, d, e = steps[:, 0], steps[:, 1], steps[:, -2], steps[:, -1]
        inner = steps[:, 2:-2]
        peak = np.maximum(inner[:, 0], inner[:, -1])
        outer = (a+b+d+e) * .25
        ok = (np.minimum.reduce([a,b,d,e]) >= 1.5) & (peak >= 4)
        if held:
            # One jump at an edge of the run. A stop and a normal restart
            # (including a low-rate sticker) must not cause another take.
            low = np.where((inner[:, 0] > inner[:, -1])[:, None], inner[:, 1:], inner[:, :-1])
            ok &= (low.max(1) < np.minimum(.9, .18*outer))
            ok &= (peak > 1.5*outer) & (peak > 1.28*np.maximum(b, d))
        else:
            # A dropped picture sums two consecutive displacements even on
            # a decelerating list. Estimate one normal step from both sides.
            ok &= (peak > 1.4*np.maximum(b, d)) & (peak > 1.72*(b+d)*.5)
            ok &= (np.abs(a-b) + np.abs(d-e) < .78*outer)
        ok &= np.maximum(a+b, d+e) < 1.9*np.minimum(a+b, d+e)
        if ok.sum() < 5:
            continue
        ids = np.flatnonzero(ok)
        delta = history[ids, -5-held:]
        jump = np.where((inner[ids, 0] > inner[ids, -1])[:, None], delta[:, 2], delta[:, -3])
        unit = jump / peak[ids, None]
        flanks = delta[:, [0, 1, -2, -1]]
        aligned = (flanks * unit[:, None]).sum(2) >= .9 * steps[ids][:, [0, 1, -2, -1]]
        ids = ids[aligned.all(1)]
        if len(ids) < 5:
            continue
        # Positions at the discontinuity, not two ticks later. Use spatial
        # support to reject isolated optical-flow mismatches.
        positions = xy[ids] - history[ids, -2:].sum(1)
        close = (np.abs(positions[:, None] - positions[None]) < [140, 135]).all(2)
        support = close.sum(1)
        if support.max() < 5:
            continue
        group = close[support.argmax()]
        selected = ids[group]
        pts = positions[group]
        if np.ptp(pts, axis=0).max() < 42:
            continue
        start, end = frame - 2 - held, frame - 2
        yield dict(first=start, last=end, held=held, support=len(selected), total=len(ids),
                   local=bool((np.ptp(positions, axis=0) < [360, 540]).all()),
                   positions=pts, peak=float(np.median(peak[selected])),
                   typical=float(np.median(outer[selected])),
                   jump=start if np.median(inner[selected, 0]) >= np.median(inner[selected, -1]) else end)


def evidence(report, first, last):
    """Clock evidence can corroborate motion. Static intervals alone are harmless."""
    clock = report.get('clock', {})
    lo, hi = (first-2)/FPS, (last+1)/FPS
    return dict(client_ms=[s['ms'] for s in report.get('stalls', [])
                           if s['before'] >= lo and s['before'] - s['ms']/1000 <= hi],
                capture_ms=[g['ms'] for g in clock.get('capture_gaps', [])
                            if g['at'] <= hi and g['at'] + g['ms']/1000 >= lo],
                selected_ms=[g['ms'] for g in clock.get('long_intervals', [])
                             if first-1 <= g['frame'] <= last+1],
                repeated_slots=[n for n in report.get('repeated_source_slots', []) if first <= n <= last])


def local_cadence(events, size):
    """Keep regular freezes inside a small embedded animation for review.

    Four equally spaced jumps must overlap spatially. Never downgrade a
    wide scroll or an event corroborated by the source or client clock.
    """
    local = [e for e in events if e['local'] and e['held_frames'] and not any(e['clock'].values())]
    for i in range(3, len(local)):
        run = local[i-3:i+1]
        gaps = np.diff([e['frame'] for e in run])
        if not (gaps == gaps[0]).all() or not 3 <= gaps[0] <= 12:
            continue
        boxes = np.array([e['region'] for e in run])
        centers = boxes[:, :2] + boxes[:, 2:]*.5
        if (np.ptp(centers, axis=0) > np.array(size)*.15).any():
            continue
        for event in run:
            event.update(retry=False, cadence_frames=int(gaps[0]))


def measure(images, report=None, size=(720, 1080)):
    report = report or {}
    found = {}
    count = moving = 0
    for frame, xy, history in tracks(images):
        count += 1
        if frame < 1 or len(xy) < 5:
            continue
        if (np.linalg.norm(history[:, -1], axis=1) >= 1.5).sum() >= 5:
            moving += 1
        if frame >= 5:
            for hit in disruptions(frame, xy, history):
                key = hit['jump']
                if key not in found or found[key]['support'] < hit['support']:
                    found[key] = hit
    if count < 2 or count != report.get('frames', count):
        raise ValueError('Incomplete judder analysis')
    events = []
    scale = np.array(size) / (720, 1080)
    for key, hit in sorted(found.items()):
        pts = hit.pop('positions')
        left, top = np.floor(np.maximum(0, pts.min(0) - 16) * scale).astype(int)
        right, bottom = np.ceil(np.minimum([720,1080], pts.max(0)+16)*scale).astype(int)
        proof = evidence(report, hit['first'], hit['last'])
        # A missing picture on a small object should cover nearly two
        # normal steps. A partial catch-up can be the object's own cadence.
        if hit['held']:
            strong = hit['support'] >= 8 and (not hit['local'] or hit['peak'] >= 1.7*hit['typical'])
        else:
            strong = hit['total'] >= 24 or (hit['support'] >= 9 and hit['peak'] >= 8)
        confirmed = strong or any(proof.values())
        events.append(dict(frame=key, time_s=round(key/FPS, 4), first=hit['first'], last=hit['last'],
                           region=[int(left), int(top), int(right-left), int(bottom-top)],
                           kind='freeze_jump' if hit['held'] else 'jump', held_frames=hit['held'],
                           jump_px=round(hit['peak'], 2), local_step_px=round(hit['typical'], 2),
                           support=hit['support'], local=hit['local'], clock=proof, retry=confirmed))
    local_cadence(events, size)
    flagged = [e for e in events if e['retry']]
    status = 'retry' if flagged else ('review' if events or not moving else 'clear')
    return dict(frames=count, moving_frames=moving, events=events, retry=bool(flagged),
                flagged=len(flagged), status=status,
                excess_px=round(sum(e['jump_px']-e['local_step_px'] for e in flagged), 2))


def effect_holds(steps, report):
    """Find short full-picture holds between moving frames of a warmed effect.

    Small, rotating particles often have too few matching corners for flow.
    Require high contrast motion on both sides, in the same playback window.
    Ignore starts, static tails, sustained reading pauses and smooth easing.
    """
    starts = report.get('previews', []) + report.get('playback', [])
    if report.get('badge_flights'):
        cues = {b['cue']: b['actual'] for b in report['beats']}
        for flight in report['badge_flights']:
            starts.append(dict(id=flight['cue'], frames=flight['frames'], fps=FPS, badge=True,
                               at=cues[flight['cue']] + flight['scheduled_delay_ms']/1000))
    for i, (start, end) in enumerate(report.get('reaction_windows', [])):
        starts.append(dict(id=f'reaction-{i+1}', at=start, frames=round((end-start)*FPS),
                           fps=FPS, reaction=True))
    starts.sort(key=lambda e: e['at'])
    result = []
    for i, effect in enumerate(starts):
        begin = round(effect['at'] * FPS)
        end = min(len(steps), begin + round(effect['frames'] * FPS / effect['fps']))
        if i+1 < len(starts):
            end = min(end, round(starts[i+1]['at'] * FPS))
        # Pose zero of the badge is static. A repeated source slot on
        # the very next pose loses the start of the curve and has no
        # preceding motion for the general two-sided test below.
        if effect.get('badge') and begin + 2 < end:
            first = begin + 1
            after = first
            while after < end and after in report.get('repeated_source_slots', []):
                after += 1
            if first < after < end and max(steps[after:min(end, after + 3)]) >= 6:
                result.append(dict(id=effect['id'], frame=first, time_s=round(first / FPS, 4),
                                   held_frames=after-first, **evidence(report, first, after-1)))
        for first in range(begin + 2, end - 1):
            if steps[first-1] < 6 or steps[first] > 2:
                continue
            after = first + 1
            while after < end and steps[after] <= 2:
                after += 1
            if after == end or after-first > MAX_HOLD or steps[after] < 6:
                continue
            if max(steps[first:after]) > .15 * min(steps[first-1], steps[after]):
                continue
            proof = evidence(report, first, after)
            if effect.get('reaction'):
                # The native burst has its own cadence. Only count a short
                # freeze if the recorder missed multiple moving pictures.
                center = (first + after - 1) / (2 * FPS)
                proof['capture_ms'] = [gap['ms'] for gap in report.get('clock', {}).get('capture_gaps', [])
                                       if gap['at'] <= center <= gap['at'] + gap['ms'] / 1000]
                if (after-first < 2 or proof['repeated_slots'] != list(range(first, after))
                        or max(proof['capture_ms'], default=0) < (after-first)*1000/FPS - 2):
                    continue
            result.append(dict(id=effect['id'], frame=first, time_s=round(first / FPS, 4),
                              held_frames=after-first, **proof))
    return result


def capture_holds(steps, report):
    """Catch long recorder freezes that outlast the optical flow history."""
    holds = []
    repeats = report.get('repeated_source_slots', [])
    for _, group in groupby(enumerate(repeats), key=lambda entry: entry[1] - entry[0]):
        slots = [frame for _, frame in group]
        first, after = slots[0], slots[-1] + 1
        if len(slots) <= MAX_HOLD or first < 3 or after >= len(steps):
            continue
        # A reading pause can also have few source samples. Require steady
        # motion into the freeze, a large catch-up and a real timestamp gap.
        before = steps[first-3:first]
        if (min(before) < 6 or max(steps[first:after]) > 2
                or steps[after] < 1.5 * float(np.median(before))):
            continue
        proof = evidence(report, first, after)
        if max(proof['capture_ms'], default=0) >= 1000 * len(slots) / FPS - 2:
            holds.append(dict(frame=first, time_s=round(first / FPS, 4), held_frames=len(slots), **proof))
    return holds


def inspect(path, report=None, under_rings=None):
    with av.open(str(path)) as movie:
        track = movie.streams.video[0]
        if not track.average_rate or abs(float(track.average_rate) - FPS) > .01:
            raise ValueError('Expected a 60 fps clip')
        track.thread_count = 2
        steps = [0.]
        check_gaps = report and len(report.get('repeated_source_slots', [])) > MAX_HOLD
        check_effects = report and (report.get('playback') or report.get('reaction_windows')
                                    or report.get('badge_flights'))
        def images():
            previous = None
            for n, frame in enumerate(movie.decode(track)):
                if frame.pts is None or frame.pts * track.time_base * FPS != n:
                    raise ValueError(f'Irregular decoded timestamp at frame {n}')
                gray = frame.reformat(width=W, height=H, format='gray', interpolation='AREA').to_ndarray()
                if under_rings is not None:
                    under_rings.apply(n, gray)
                if check_gaps or check_effects:
                    if previous is not None:
                        tiles = cv.resize(cv.absdiff(previous, gray), (12, 18), interpolation=cv.INTER_AREA)
                        steps.append(float(np.partition(tiles.ravel(), -3)[-3:].mean()))
                    previous = gray
                yield gray
        result = measure(images(), report, (track.width, track.height))
        if check_gaps:
            result['capture_holds'] = capture_holds(steps, report)
            if result['capture_holds']:
                result.update(retry=True, status='retry')
        if check_effects:
            result['effect_holds'] = effect_holds(steps, report)
            if result['effect_holds']:
                result.update(retry=True, status='retry')
        result['clean_tap_frames'] = len(under_rings.patches) if under_rings else 0
        return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('movie', type=Path)
    args = parser.parse_args()
    print(json.dumps(inspect(args.movie), indent=2))
