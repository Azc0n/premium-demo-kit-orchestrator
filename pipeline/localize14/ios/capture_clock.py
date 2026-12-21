"""One source clock for a continuous simulator take and its touch track."""
from collections import defaultdict, deque
from itertools import chain

import numpy as np

from scenario import FPS


class CaptureMiss(ValueError):
    """The simulator dropped a required sample. Only a fresh take can recover it."""


def ordered_frames(decoded, pts, clock):
    """Match decoded pictures to presentation order, keeping equal timestamps stable."""
    pending = defaultdict(deque)
    index = buffered = 0
    for frame in decoded:
        if frame.pts is None or index >= len(pts):
            raise ValueError('Missing or unexpected decoded timestamp')
        if frame.pts != pts[index] and not buffered:
            clock['reordered_at'].append(index)
        pending[frame.pts].append(frame)
        buffered += 1
        while index < len(pts) and pts[index] in pending:
            queue = pending[pts[index]]
            yield queue.popleft()
            if not queue:
                del pending[pts[index]]
            index += 1
            buffered -= 1
        if buffered > 8:
            raise ValueError(f'Cannot match decoded frame to source timestamp {pts[index]}')
    if buffered or index != len(pts):
        raise ValueError('Truncated or inconsistent source clock')


def retain_cadence(selected, ticks, unit):
    """Keep contiguous 60 Hz runs that drift across a sample boundary.

    A skip and a repeat can be separated by several ticks. Match only
    complementary pairs with regular source spacing, in either order.
    No pictures are synthesized, and the sync frame never moves.
    """
    retained = []
    for n in np.flatnonzero(np.diff(selected) == 0):
        i = selected[n]
        if i != selected[n + 1]:
            continue
        # Inspect up to a third of a second each way. A timestamp must be
        # within 0.7 ticks of its slot, including at the most distant end.
        for distance in range(1, FPS // 3 + 1):
            found = False
            for step in (1, -1):
                edge = n if step > 0 else n + 1
                dest = edge + step * distance
                limit = dest + step
                if dest <= 0 or not 0 <= limit < len(selected):
                    continue
                candidate = i + step * distance
                if (selected[dest] != candidate - step or
                        (selected[limit] - candidate) * step < 1):
                    continue
                offsets = step * np.arange(1, distance + 1)
                src, dst = i + offsets, edge + offsets
                if (np.any(selected[dst] != src - step) or
                        np.max(np.abs(ticks[src] - dst * unit)) * 10 > 7 * unit or
                        np.any(np.abs((ticks[src] - ticks[src-step]) * step - unit) * 3 > unit) or
                        abs(ticks[selected[limit]] - ticks[candidate]) * 3 < 2 * unit):
                    continue
                selected[dst] = src
                retained.extend(dst.tolist())
                found = True
                break
            if found:
                break
    return sorted(retained)


def slots(times, count, *, time_base=None, marker=0, phase=0, clock=None, dismissals=()):
    """Prefer the final complete update before the midpoint of each pair of ticks."""
    pts = np.asarray(times)
    if (count < 1 or not 0 <= marker < len(pts) or not np.isfinite(pts).all()
            or np.any(np.diff(pts) < 0) or phase not in (0, 1)):
        raise ValueError('Invalid source clock')
    # Compare in integer ticks so exact half-frame ties never drift. The
    # seconds-based interface is also used by callers with no container timebase.
    if time_base is None:
        unit = 10**9
        ticks = np.rint((pts - pts[marker]) * FPS * unit).astype(np.int64)
    else:
        unit = time_base.denominator
        ticks = (pts - pts[marker]) * time_base.numerator * FPS
    ticks += phase * unit
    if ticks[-1] < (count - 1) * unit:
        raise CaptureMiss('Recording ended early')
    ends = (2 * np.arange(count) + 1) * unit
    selected = (2 * ticks).searchsorted(ends, side='left') - 1
    if selected[0] < 0 or 2 * ticks[selected[0]] < -unit:
        raise CaptureMiss('Recording missed the first frame')
    # Sometimes two separate 60 Hz updates straddle a bin edge by a few
    # milliseconds (e.g. t=315.6, 316.4, 317.7). Keep both actual pictures
    # rather than jumping over the first and holding the second twice. Never
    # promote identical timestamps, closely spaced sub-updates or older bins.
    recovered = []
    for n in np.flatnonzero(np.diff(selected) == 0):
        i = selected[n]
        if (n > 0 and i - 1 > selected[n - 1] and 2 * ticks[i - 1] >= (2 * n - 1) * unit
                and 3 * (ticks[i] - ticks[i - 1]) >= 2 * unit):
            selected[n] -= 1
            recovered.append(int(n))
    # As a glass sheet shrinks, the simulator can switch from one to
    # several updates per tick. The first dense sample can lie exactly
    # halfway between ticks. Divide a 1 + 3 run into 2 + 2 when either
    # tick can use that picture. Leave every other timestamp untouched.
    balanced = []
    for start, finish in dismissals:
        for i in range(max(1, start), min(count - 1, finish)):
            left, middle, right = selected[i-1:i+2]
            if (middle - left == 1 and right - middle >= 3
                    and ticks[middle] < i * unit
                    and 2 * ticks[middle + 1] == ends[i]
                    and ticks[middle + 1] < ticks[middle + 2]):
                selected[i] += 1
                balanced.append(i)
    runs = retain_cadence(selected, ticks, unit)
    if clock is not None:
        if balanced:
            clock['balanced_midpoints'] = balanced
        clock['retained_cadence'] = runs
        clock['retained_updates'] = recovered
    return selected


def distinct_samples(ticks, mapping):
    """Use a nearby unused real sample when a 60 Hz tick falls between updates."""
    # At the midpoint boundary two updates may fall into the same slot
    # and leave the next one empty. Prefer the shortest adjustment, then
    # the closest timestamps. Pin the sync frame and keep all pictures
    # within 3/4 of a tick, without looking at image content.
    if not np.any(np.diff(mapping) == 0):
        return mapping
    paths = [{mapping[0]: ((0, 0, 0.), None)}]
    for i, original in enumerate(mapping[1:], 1):
        choices = {}
        lo, hi = np.searchsorted(ticks, [i - .75, i + .75])
        for j in sorted(set(range(lo, hi)) | {original}):
            options = [((misses + (j == prev), changes + (j != original),
                         error + (ticks[j] - i)**2), prev)
                       for prev, ((misses, changes, error), _) in paths[-1].items()
                       if j == prev or ticks[j] > ticks[prev]]
            if options:
                choices[j] = min(options)
        paths.append(choices)
    pick = min(paths[-1], key=paths[-1].get)
    selected = mapping.copy()
    for i in reversed(range(len(paths))):
        selected[i] = pick
        pick = paths[i][pick][1]
    return selected


def motion_window(images, ticks, initial, first, *, prefix=None, scroll=None, scroll_only=False,
                  effects=(), extended_scrolls=(), text_motion=False):
    """Select whole pictures in presentation order. Pin two frames at either end.

    An effect can update in a different commit than the menu behind it. The
    last picture before a bin edge can show the same effect phase twice.
    Compare local changes over triples, keeping every replacement within one
    display interval on the first pass. A verified scroll retry can use
    up to 1.55 ticks. No interpolation or reconstructed pixels.
    """
    from functools import lru_cache
    import cv2 as cv

    @lru_cache(maxsize=256)
    def energy(left, right):
        d = cv.absdiff(images[left], images[right])
        cells = cv.resize(d, (8, 12), interpolation=cv.INTER_AREA)
        return np.maximum(cells.astype('f') - 1., 0.)

    @lru_cache(maxsize=256)
    def translation(left, right):
        if not scroll or left not in scroll or right not in scroll:
            return None
        # A dense scroll produces several UI commits per tick. Track the
        # moving rows separately from the stationary frame and keyboard.
        xy = np.mgrid[12:540:24, 12:360:24].reshape(2, -1)[::-1].T.copy().astype('f')
        moved, ok, error = cv.calcOpticalFlowPyrLK(scroll[left], scroll[right], xy, None,
                                                  winSize=(15, 15), maxLevel=2)
        dx, dy = (moved - xy).T
        valid = (ok[:, 0] > 0) & (error[:, 0] < 14) & (np.abs(dx) < 1.) & (np.abs(dy) > .3)
        if valid.sum() >= 15:
            delta = np.median(dy[valid])
            if (np.abs(dy[valid] - delta) < .7).sum() >= valid.sum() * .55:
                return float(delta) * 2
        # In a fast emoji picker the grid can move beyond the tracker
        # between two candidates. Confirm a large displacement against
        # the central rows before treating the pair as unmeasurable.
        band = scroll[left][186:330, 36:324]
        if band.std() < 10:
            return None
        scores = cv.matchTemplate(scroll[right][122:394, 36:324], band, cv.TM_CCOEFF_NORMED)
        offset = int(scores.argmax()) - 64
        if abs(offset) >= 12 and scores.max() >= .85:
            return float(offset * 2)
        return None

    def variation(a, b, c):
        if a == b == c:
            return 0.
        before, after = energy(a, b), energy(b, c)
        movement = before + after
        # The dead band allows smooth acceleration and quantization noise.
        residual = np.maximum(np.abs(before - after) - .18 * movement - 1., 0.)
        score = residual / (movement + 3.)
        cost = float(np.sum(score**2 * np.minimum(movement * .08, 1.)))
        # A video bubble can produce several commits in a single tick.
        # Treat an unchanged picture beside a large update as a pause,
        # even when the changed tiles are far apart between commits.
        low, high = sorted((float(before.max()), float(after.max())))
        if low < 1.5 and high > 6:
            cost += 12.
        if scroll:
            u, v = translation(a, b), translation(b, c)
            if u is not None and v is not None and u*v > 0:
                # During a font change, ink coverage can double while the
                # paragraph itself moves steadily. Prefer measured travel
                # when the rows agree. Keep the tile score as a tie-breaker.
                if text_motion:
                    excess = max(0., abs(u-v) - .07 * (abs(u) + abs(v)) - .25)
                    return .08 * cost + 3. * min(14., excess)**2
                # Leave room for easing. Penalize sudden changes in travel,
                # never a particular scroll speed or destination.
                excess = max(0., abs(u-v) - .08 * (abs(u) + abs(v)) - .3)
                if any(start <= ticks[b] < end for start, end in extended_scrolls):
                    cost += min(12., 1.8 * excess**2)
                else:
                    cost += min(5., .6 * excess**2)
        return cost

    # Dynamic programming over adjacent pairs. The original mapping is
    # always feasible. A real missing update stays visible in the report.
    fixed = initial if prefix is None else prefix
    states = {(int(fixed[0]), int(fixed[1])): 0.}
    back = {}
    for i in range(2, len(initial)):
        target = first + i
        default = int(initial[i])
        candidates = [default]
        # Without a tracked effect, a whole-screen score can favour the
        # moving emoji grid over the smaller chat bubbles during a send.
        eligible = (not scroll_only or (scroll is not None and default in scroll)
                    or any(begin <= target < end for begin, end in effects))
        if i < len(initial) - 2 and eligible and abs(ticks[default] - target) < 1:
            wide = any(start <= target < end for start, end in extended_scrolls)
            radius = 1.55 if wide else .95
            lo, hi = np.searchsorted(ticks, [target - radius, target + radius])
            candidates.extend(k for k in range(lo, hi) if k != default and k in images
                              and (not wide or k in scroll))
        elif i < len(initial) - 2 and default == initial[i-1] and initial[i+1] == default + 2:
            # A single update on the bin boundary can leave one duplicate
            # and one skipped picture. Offer that picture to the motion
            # scorer without changing either neighbour or inventing pixels.
            skipped = default + 1
            if (skipped in images and abs(ticks[skipped] - target) <= .8
                    and ticks[default] < ticks[skipped] < ticks[skipped + 1]
                    and min(energy(default, skipped).max(), energy(skipped, skipped+1).max()) >= 1.5):
                candidates.append(skipped)
        steps = {}
        for c in candidates:
            offset = .20 * (ticks[c] - target)**2 + .08 * (c != default)
            for (a, b), total in states.items():
                if c < b or (ticks[c] == ticks[b] and ticks[default] != ticks[initial[i-1]]):
                    continue
                pacing = .09 * min(2, (ticks[c] - ticks[b] - 1)**2)
                value = total + offset + pacing + .55 * variation(a, b, c)
                if value < steps.get((b, c), float('inf')):
                    steps[b, c] = value
                    back[i, b, c] = a
        states = steps
    chosen = initial.copy()
    chosen[-2:] = min(states, key=states.get)
    for i in range(len(initial)-1, 1, -1):
        chosen[i-2] = back[i, int(chosen[i-1]), int(chosen[i])]
    energy.cache_clear()
    translation.cache_clear()
    return chosen


def recover_bursts(ticks, mapping, contacts=(), *, dust_starts=()):
    """Keep rapid real updates following a short capture stall.

    Example: the picker opens, then the simulator delivers three distinct
    renders in the next 16 ms. Nearest-time sampling would hold the old
    picture twice and discard the first two updates. Use the complete
    sequence only when we can rejoin the clock within 12 display ticks.
    After a tap, allow up to half a second for a native transition to
    settle, never crossing another touch. A partial recovery can keep
    a missing tick while avoiding a much longer hold.
    Never shift the sync pair, promote equal timestamps or fill a true gap.
    """
    recovered = []
    taps = sorted(contact['frame'] for contact in contacts)
    for i in np.flatnonzero(np.diff(mapping) == 0):
        i = int(i)
        if i < 1 or mapping[i] != mapping[i+1]:
            continue
        after_tap = any(0 <= i - frame <= 6 for frame in taps)
        if mapping[i-1] == mapping[i] and not after_tap:
            continue
        source = int(mapping[i])
        if source + 1 >= len(ticks) or i+2 >= len(mapping):
            continue
        gap = ticks[source+1] - ticks[source]
        # A single repeat needs stronger evidence. A newly appearing video
        # may supply several updates per tick from separate layers. Recover
        # only when it immediately catches up, leaving the choice of phase
        # within each tick to the image comparisons below.
        dense = i+3 < len(mapping) and mapping[i+3] - source >= 4
        # A tap can delay the next vsync just past the midpoint. If a
        # burst follows, take the first real post-contact picture for that
        # slot only. The main recovery below must never cross the touch.
        if (dense and i + 1 in taps and 1.5 <= gap < 2.5
                and i + 1 <= ticks[source+1] <= i + 1.8
                and ticks[source+1] < ticks[source+2] <= ticks[mapping[i+2]]):
            mapping[i+1] = source+1
            recovered.append(dict(first=i+1, until=i+2))
            continue
        # A phase crossing just before the stall can split one freeze in
        # two. Include the straddling update when recovering that burst.
        following = np.diff(ticks[source+1:source+4])
        leads = gap < 1.5 and np.any((following >= 2.5) & (following <= 5.5))
        # Snapshots for a native deletion can arrive together after the
        # display callback stalls. Bound each sample by its *destination*
        # time (100 ms), including the first update after the trigger.
        dust = i in dust_starts and gap >= 2.5 and mapping[i+2] == source
        if not (dust or leads or (2.5 <= gap <= 5.5 and mapping[i+2] == source) or (1.5 <= gap < 2.5 and dense)):
            continue
        limit = i + (FPS//2 if dust or (after_tap and (gap >= 2.5 or leads)) else 12)
        max_offset = FPS / 10 if dust else 4.5
        limit = min(limit, len(mapping)-1, next((frame-1 for frame in taps if frame > i), limit))
        for end in range(i+2, limit+1):
            if mapping[end] < source + end-i:
                continue
            indices = np.arange(source+1, source+end-i)
            samples = ticks[indices]
            if (np.all(np.diff(samples) > 0) and samples[-1] < ticks[mapping[end]]
                    and np.max(np.abs(samples - np.arange(i+1, end))) <= max_offset):
                mapping[i+1:end] = indices
                recovered.append(dict(first=i+1, until=end))
            break
    return recovered


def recover_phase_runs(ticks, mapping):
    """Keep 60 Hz runs whose timestamps alternate around a bin boundary.

    The simulator can deliver one picture per tick for the whole effect
    with alternating early and late timestamps. Look beyond the short
    motion window, but require a complete ordered run within 0.8 ticks.
    """
    corrected = []
    for i in np.flatnonzero(np.diff(mapping) == 0):
        i = int(i)
        if i < 1 or mapping[i] != mapping[i+1]:
            continue
        source = int(mapping[i])
        for end in range(i+2, min(len(mapping), i+FPS+1)):
            if mapping[end] == mapping[end-1]:
                break
            if mapping[end] != source + end-i:
                if mapping[end] > source + end-i:
                    break
                continue
            run = ticks[source:source+end-i+1]
            spacing = np.diff(run)
            # At 600 Hz the last late picture can be stamped at n + 6/10
            # and the next on-time picture at n + 1. Keep that real update
            # only after three regular ticks, never inside a burst.
            rejoins = (len(spacing) >= 4 and .399999 <= spacing[-1] <= .44
                       and np.all(np.abs(spacing[:-1] - 1.) <= .200001))
            if (np.max(np.abs(run - np.arange(i, end+1))) < .800001
                    and (rejoins or np.all((spacing > .44) & (spacing < 1.56)))):
                mapping[i+1:end] = np.arange(source+1, source+end-i)
                corrected.append(dict(first=i+1, until=end))
            break
    return corrected


def motion_frames(stream, ticks, mapping, region, clock, transitions=(), contacts=(), *,
                  scroll_only=False, effects=(), extended_scrolls=(), tight_scroll_search=False, dust_starts=()):
    """Look ahead a few ticks without retaining a full-resolution movie."""
    import cv2 as cv
    clock['original_repeats'] = int(np.sum(np.diff(mapping) == 0))
    clock['recovered_phase_runs'] = recover_phase_runs(ticks, mapping)
    clock['recovered_bursts'] = recover_bursts(ticks, mapping, contacts, dust_starts=dust_starts)
    original = mapping.copy()
    text_motion = any(e.get('part') == 'reflow' for e in transitions)
    intervals = [(e['at'] * FPS, (e['at'] + e['duration']) * FPS)
                 for e in transitions if e.get('part') in ('scroll', 'reflow')]
    intervals.extend(extended_scrolls)
    pictures, images, scroll = {}, {}, {}
    cursor = -1
    for start in range(0, len(mapping), 12):
        end = min(start + 12, len(mapping))
        # A burst of particles can straddle a bin edge for several blocks.
        # Look through the next half-second for a matching repeated sample
        # before committing the earlier, otherwise skipped, source picture.
        burst = any(a < end and start < b for a, b in effects)
        # A skipped update in a dense scroll may pair with a repeat more
        # than a block later. Only widen the search for that gesture.
        extended = any(a < end and start < b for a, b in extended_scrolls)
        lookahead = FPS // 2 if burst or extended else 5
        lo, hi = max(0, start - 2), min(len(mapping), end + lookahead)
        first = int(mapping[lo])
        for old in [k for k in pictures if k < first]:
            del pictures[old], images[old]
            scroll.pop(old, None)
        while cursor < mapping[hi-1]:
            entry = next(stream, None)
            if entry is None:
                raise CaptureMiss('Missing decoded picture')
            cursor, frame = entry
            if cursor < first:
                continue
            plane = frame.planes[0]
            y = np.frombuffer(plane, np.uint8).reshape((-1, plane.line_size))[:frame.height, :frame.width]
            h = frame.width * 3 // 2
            crop = y[:h] if region == 'top' else y[-h:]
            images[cursor] = cv.resize(crop, (120, 180), interpolation=cv.INTER_AREA)
            if any(begin <= ticks[cursor] < finish for begin, finish in intervals):
                scroll[cursor] = cv.resize(crop, (360, 540), interpolation=cv.INTER_AREA)
            pictures[cursor] = frame
        if hi - lo > 4 and (not scroll_only or scroll or burst or np.any(np.diff(original[lo:hi]) == 0)):
            # Lock the two pictures already delivered, but evaluate repeat
            # permission at the boundary against the original clock.
            chosen = motion_window(images, ticks, original[lo:hi], lo, prefix=mapping[lo:lo+2],
                                   scroll=scroll, scroll_only=scroll_only, effects=effects, text_motion=text_motion,
                                   extended_scrolls=() if tight_scroll_search else extended_scrolls)
            mapping[start:end] = chosen[start-lo:end-lo]
        for k in mapping[start:end]:
            yield pictures[k]
    clock['motion_resampled'] = np.flatnonzero(mapping != original).tolist()


def sync_phase(frame, region, screen_width, sample=(16, 64)):
    """The off-crop strip is magenta at t=0 and cyan one tick later."""
    if frame.time < .33:
        return None
    if frame.format.name != 'yuv420p':
        raise ValueError('Expected yuv420p simulator frames')
    scale = frame.width / screen_width / 2
    y = 0 if region == 'bottom' else frame.height // 2 - round(20 * scale)
    u, v = [np.frombuffer(p, dtype=np.uint8).reshape((-1, p.line_size))[
        y + round(6 * scale):y + round(14 * scale), round(sample[0] * scale):round(sample[1] * scale)].mean()
        for p in frame.planes[1:]]
    if u > 172 and v > 179:
        return 0
    if 145 < u < 165 and v < 26:
        return 1
    return None


def select_frames(decoded, pts, time_base, width, report):
    clock = report['clock'] = dict(time_base=str(time_base), reordered_at=[])
    stream = enumerate(ordered_frames(decoded, pts, clock))
    # Keep one tick of pre-roll in case the first visible marker is cyan.
    recent = deque(maxlen=16)
    for index, frame in stream:
        recent.append((index, frame))
        phase = sync_phase(frame, report['region'], width)
        if phase is not None:
            break
        # A floating iOS keyboard covers most of the lower marker. Its
        # rounded corner leaves the first 10 pt visible. Require BOTH
        # original colors on consecutive display ticks for this smaller ROI.
        if (report.get('system_keyboard') and report['region'] == 'top' and len(recent) > 1
                and sync_phase(frame, 'top', width, (10, 20)) == 1
                and sync_phase(recent[-2][1], 'top', width, (10, 20)) == 0
                and 0 < frame.time - recent[-2][1].time < 1.5 / FPS):
            phase = 1
            clock['marker_sample'] = 'keyboard_corner'
            break
    else:
        raise CaptureMiss('No sync stripe')
    count = report['frames']
    sheet = report.get('sheet', ())
    dismissals = [(round(a['at'] * FPS), round(b['at'] * FPS))
                  for a, b in zip(sheet, sheet[1:])
                  if a['event'] == 'closing' and b['event'] == 'closed' and a['cue'] == b['cue']]
    mapping = slots(pts, count, time_base=time_base, marker=index, phase=phase, clock=clock,
                    dismissals=dismissals)
    if report.get('direct_capture'):
        ticks = (np.asarray(pts) - pts[index]) * (float(time_base) * FPS) + phase
        distinct = distinct_samples(ticks, mapping)
        clock['retained_direct_updates'] = np.flatnonzero(distinct != mapping).tolist()
        mapping = distinct
    start = float(pts[index] * time_base) - phase / FPS
    # A native pager can scroll independently of a message effect. The
    # client's motion receipt gives us its real start and end on this pass.
    scroll = bool(report.get('extended_scrolls')) or any(
        event.get('part') == 'scroll' for event in report.get('transitions', ()))
    effects = [(a * FPS, b * FPS) for field in ('reaction_windows', 'sticker_windows', 'motion_windows')
               for a, b in report.get(field, ())]
    effects.extend((round(a * FPS), round(b * FPS)) for a, b in report.get('editor_windows', ()))
    effects.extend((e['at'] * FPS, (e['at'] + e['duration']) * FPS)
                   for e in report.get('transitions', ()) if e.get('part') == 'reflow')
    # A direct take follows source timestamps only. Keep effect windows
    # for judder detection, without selecting frames by their contents.
    motion = (not report.get('direct_capture') and report.get('direction', {}).get('continuous')
              and (scroll or effects or bool(report.get('playback'))))
    if motion:
        ticks = (np.asarray(pts) - pts[index]) * (float(time_base) * FPS) + phase
        yield from motion_frames(chain(recent, stream), ticks, mapping, report['region'], clock,
                                 report.get('transitions', ()), report.get('contacts', ()),
                                 scroll_only=not report.get('playback'), effects=effects,
                                 dust_starts={round(d['at'] * FPS) for d in report.get('dust', ())
                                              if d['event'] == 'started'},
                                 extended_scrolls=report.get('extended_scrolls', ()),
                                 tight_scroll_search=report.get('tight_scroll_search', False))
    chosen = np.asarray(pts)[mapping]
    offsets = (chosen * float(time_base) - start - np.arange(count) / FPS) * 1000
    intervals = np.diff(chosen) * float(time_base) * 1000
    raw = np.asarray(pts[mapping[0]:mapping[-1] + 1])
    gaps = np.diff(raw) * float(time_base) * 1000
    clock.update(marker=index, phase=phase, source_pts=chosen.tolist(),
                 capture_gaps=[dict(at=round(float(raw[n] * time_base) - start, 4), ms=round(float(gaps[n]), 3))
                               for n in np.flatnonzero(gaps > 25 + 1e-6)],
                 offset_ms=np.round(offsets, 4).tolist(),
                 long_intervals=[dict(frame=int(n + 1), ms=round(float(intervals[n]), 3))
                                 for n in np.flatnonzero(intervals > 25 + 1e-6)])
    report.update(zero=int(mapping[0]) if phase else index, start=start, fps=FPS,
                  source_frames=mapping.tolist(),
                  repeated_source_slots=(np.flatnonzero(np.diff(mapping) == 0) + 1).tolist())
    if motion:
        return
    for wanted in mapping:
        if recent and wanted > index:
            recent.clear()
        while index < wanted:
            row = next(stream, None)
            if row is None:
                raise ValueError('Missing decoded picture')
            index, frame = row
        if wanted == index:
            yield frame
        elif recent and wanted >= recent[0][0]:
            yield recent[wanted - recent[0][0]][1]
        else:
            raise CaptureMiss('Sync pre-roll not available')
