"""One source clock for a continuous simulator take and its touch track."""
from collections import defaultdict, deque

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


def slots(times, count, *, time_base=None, marker=0, phase=0, clock=None):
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
    runs = retain_cadence(selected, ticks, unit)
    if clock is not None:
        clock['retained_cadence'] = runs
        clock['retained_updates'] = recovered
    return selected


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
    mapping = slots(pts, count, time_base=time_base, marker=index, phase=phase, clock=clock)
    start = float(pts[index] * time_base) - phase / FPS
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
