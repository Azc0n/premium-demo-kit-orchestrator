"""Pace the two channel scrolls with the exposures of the native list itself.

The client moves the list once per display tick and the simulator records
three or four pictures of every position. Choose a different list position
for each output frame. Wallpaper, glass and edge fades are never redrawn.
"""
import cv2 as cv
import numpy as np

# Beat time and duration in catalog.json, as 60 Hz positions.
SCROLLS = ((.596, 1.168), (3.832, .72))
LIMIT = 5.5
SCALE = 780. / 402.
# The ad's close button after the first scroll and the opening video post
# after the second, in points. Both stand still at these rows in English.
CLOSE, HOME = 660.7, 575.


def offsets(root, lang):
    """Extra travel measured on an earlier take with longer or shorter captions."""
    import json
    path = root/'channel-travel.json'
    return json.loads(path.read_text()).get(lang, [0., 0.]) if path.is_file() else [0., 0.]


def lengthen(script, extra):
    beats = [b for b in script['beats'] if b.get('action') == 'scroll']
    for beat, more in zip(beats, extra):
        beat['by'] = round(beat['by'] + more, 4)


def calibrate(root, lang, log):
    """Return True when both scrolls of the take end on the common rows."""
    import json
    import re
    close = re.findall(r'^beat .*"ad close button".*?"y":([0-9.]+)', log, re.M)
    home = re.findall(r'^geometry end: .*?msg1008=-?\d+,(-?\d+)', log, re.M)
    if not close or not home:
        raise ValueError('Missing channel geometry')
    first = float(close[-1]) - CLOSE
    second = float(home[-1]) - HOME - first
    if max(abs(first), abs(first + second)) < .6:
        return True
    # A missed display tick during a gesture can shorten the list travel.
    # Retry that take unchanged instead of persisting the error for this language.
    stalls = [float(t) for t in re.findall(r'^stall: [\d.]+ ms before ([\d.]+)', log, re.M)]
    for row in re.findall(r'^beat (.+)$', log, re.M):
        event = json.loads(row)
        if event.get('action') == 'scroll':
            start = event['actual']
            end = start + event.get('motionDuration', event.get('duration', 0))
            if any(start <= t <= end + 1 / 60 for t in stalls):
                print('Channel scroll stalled, keeping the previous travel', lang, flush=True)
                return False
    path = root/'channel-travel.json'
    saved = json.loads(path.read_text()) if path.is_file() else {}
    old = saved.get(lang, [0., 0.])
    saved[lang] = [round(old[0] + first, 3), round(old[1] + second, 3)]
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(saved, indent=1, sort_keys=True) + '\n')
    temp.replace(path)
    print('Channel travel', lang, saved[lang], flush=True)
    return False


def strips(file):
    # The message column below the header, at full vertical resolution.
    import os
    import subprocess
    out = 'crop=600:1040:24:560,scale=96:1040:flags=area,format=gray,settb=1/60,setpts=N'
    head = ['ffmpeg', '-nostdin', '-v', 'error', '-threads', '1']
    if os.getenv('IOS_SOFTWARE') != '1':
        head += ['-hwaccel', 'videotoolbox', '-hwaccel_output_format', 'videotoolbox_vld']
        out = 'scale_vt=w=780:h=1696:color_matrix=bt709,hwdownload,format=nv12,' + out
    else:
        out = 'scale=780:1696:flags=area,' + out
    data = subprocess.check_output(head + ['-i', str(file), '-an', '-filter_threads', '1', '-vf', out,
        '-enc_time_base', '1:60', '-fps_mode', 'passthrough', '-pix_fmt', 'gray', '-threads', '1',
        '-f', 'rawvideo', '-'])
    return np.frombuffer(data, 'u1').reshape(-1, 1040, 96)


def ease(t):
    t = np.clip(t, 0., 1.)
    return np.where(t < .5, 4. * t**3, 1. - 4. * (1. - t)**3)


def edges(picture):
    return cv.Sobel(picture, cv.CV_32F, 0, 1, ksize=1).clip(-70, 70)


def travel(pictures):
    """Cumulative list offset in output pixels. Embedded videos stay put."""
    margin = 130
    path = np.zeros(len(pictures))
    old = edges(pictures[0])
    for i, picture in enumerate(pictures[1:], 1):
        new = edges(picture)
        score = cv.matchTemplate(new, old[margin:-margin], cv.TM_CCORR_NORMED).ravel()
        peak = int(score.argmax())
        if score[peak] < .35:
            raise ValueError(('channel registration', i, float(score[peak])))
        part = 0.
        if 0 < peak < len(score) - 1:
            a, b, c = map(float, score[peak - 1:peak + 2])
            part = .5 * (a - c) / min(a - 2. * b + c, -1e-6)
        step = margin - peak - part
        path[i] = path[i - 1] + (step if abs(step) > .18 else 0.)
        old = new
    return path


def assign(path, clock, target, nominal):
    """Chronological exposures with the smallest distance from the curve."""
    error = np.abs(path[None] - target[:, None])
    # A resting list may keep the recorded time. A moving one follows position.
    cost = error**2 + .02 * (nominal[:, None] - clock[None])**2
    rows, cols = cost.shape
    best = cost[0].copy()
    back = np.zeros(cost.shape, 'i4')
    index = np.arange(cols)
    for row in range(1, rows):
        lowest = np.minimum.accumulate(best)
        previous = np.maximum.accumulate(np.where(best == lowest, index, 0))
        back[row, 1:] = previous[:-1]
        best = cost[row] + np.r_[np.inf, lowest[:-1]]
    chosen = [int(best.argmin())]
    for row in range(rows - 1, 0, -1):
        chosen.append(int(back[row, chosen[-1]]))
    chosen = np.asarray(chosen[::-1])
    return chosen, error[np.arange(rows), chosen]


def select(file, mapping):
    plan = list(mapping)
    pictures = strips(file)
    report = []
    for start, length in SCROLLS:
        first = round(60 * start) - 4
        last = min(len(plan) - 1, round(60 * (start + length)) + 5)
        lo, hi = plan[first], plan[last]
        path = travel(pictures[lo:hi + 1])
        distance = float(path[-1])
        if not 420 * SCALE < distance < 920 * SCALE:
            raise ValueError(('unexpected channel scroll distance', round(distance)))
        nominal = np.asarray(plan[first:last + 1], 'f') - lo
        frames = np.arange(first, last + 1) / 60.
        # The first display tick can fall anywhere inside a 60 Hz frame.
        best = None
        for phase in np.arange(-1.5, 1.51, .125):
            goal = distance * ease((frames - start - phase / 60.) / length)
            chosen, error = assign(path, np.arange(len(path)), goal, nominal)
            rank = float(error.max()), float(error.mean())
            if best is None or rank < best[0]:
                best = rank, chosen, phase
        (worst, mean), chosen, phase = best
        if worst > LIMIT:
            raise ValueError(('outlying scroll', start, round(worst, 1)))
        plan[first:last + 1] = (chosen + lo).tolist()
        report.append((round(distance), round(worst, 2), round(mean, 2), float(phase)))
    for i in range(1, len(plan)):
        plan[i] = max(plan[i], plan[i - 1])
    print('Native channel scroll', report, flush=True)
    return plan
