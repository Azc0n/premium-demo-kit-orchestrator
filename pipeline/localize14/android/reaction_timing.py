"""Recover skipped native sticker ticks from one fresh replay of the same AVD input."""
import hashlib
import time

import cv2 as cv
import numpy as np

SCENE = 'infinite_reactions'
WINDOWS = ((349, 440, 546, 1000), (719, 775, 936, 1170))


def _decoded(out, window):
    first, last, top, bottom = window
    src = out / (SCENE + '.android.en.cut.mov')
    cap = cv.VideoCapture(str(src), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
    try:
        cap.set(cv.CAP_PROP_POS_FRAMES, first)
        for i in range(first, last + 1):
            ok, frame = cap.read()
            if not ok or frame.shape != (1170, 780, 3):
                raise ValueError((src, i))
            yield frame
    finally:
        cap.release()


def read_lane(out, window):
    _, _, top, bottom = window
    return np.stack([f[top:bottom, 106:562, ::-1].copy() for f in _decoded(out, window)])


def visible_stall(out, window, overlay=None):
    # A skipped rocket phase during the menu dismissal need not be a
    # stopped frame. Measure the complete shot with the delivery thresholds.
    from continuity import flags, stops
    _, _, top, bottom = window
    thumbs = []
    for i, frame in enumerate(_decoded(out, window)):
        if overlay is not None:
            frame[top:bottom, 106:562] = overlay[i, :, :, ::-1]
        gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
        thumbs.append(cv.resize(gray, (40, 60), interpolation=cv.INTER_AREA))
    delta = np.abs(np.diff(np.asarray(thumbs, dtype='i2'), axis=0))
    motion = np.r_[0, delta.mean(axis=(1, 2))]
    # English may itself be the first capture. The rocket interval is
    # continuous, so no pre-existing film is needed as a timing reference.
    return bool(flags(stops(motion, np.ones_like(motion))))


def skipped(tiles, floor=.5):
    # Only count a pause surrounded by motion. A tap hold or a resting sticker
    # at the boundary should not trigger a second trip through the recorder.
    motion = np.array([cv.absdiff(a, b).mean() for a, b in zip(tiles, tiles[1:])])
    moving = np.flatnonzero(motion > .5)
    missing = []
    for a, b in zip(moving, moving[1:]):
        if 1 < b - a <= 13 and min(motion[a], motion[b]) > floor and max(motion[a+1:b]) < .09:
            missing.extend(range(a+2, b+1))
    return missing


def needs_replay(tiles, cropped=False):
    lost = skipped(tiles, 6.5 if cropped else .5)
    if cropped:
        # The duck is cropped and temporarily holds its pose during the
        # tap. Require a two-tick freeze inside a fast move. A channel
        # change of 6.5 across its strip is about .75 at full frame.
        return any(b - a == 1 for a, b in zip(lost, lost[1:]))
    return len(lost) >= 4 or any(b - a <= 5 for a, b in zip(lost, lost[1:]))


def bridges(original, replay, window):
    first, _, _, bottom = window
    boundaries = np.flatnonzero((original == replay).all(axis=(1, 2, 3)))
    lost = np.array(skipped(original, 6.5 if bottom == 1170 else .5))
    if bottom == 1170:
        lost = np.array([i for i in lost if i-1 in lost or i+1 in lost])
    for a, b in zip(boundaries, boundaries[1:]):
        if b <= a + 1 or not ((a < lost) & (lost <= b)).any():
            continue
        alternate = replay[a:b+1]
        if min(cv.absdiff(x, y).mean() for x, y in zip(alternate, alternate[1:])) <= .5:
            continue
        delta = (original[a:b+1] != alternate).any(axis=(0, 3))
        # No changed pixel may cross a splice. A duck may, of course, run
        # off the bottom of the actual AVD image.
        if (delta[:, :4].any() or delta[:, -4:].any() or delta[:4].any()
                or (bottom != 1170 and delta[-4:].any())):
            continue
        yield int(first + a), int(first + b), alternate


def repair(out, replay, windows=WINDOWS):
    """Request a replay lazily. Its poses are usable only on exact RGB joins."""
    import stage
    source = None
    selections = {}
    missing = {}
    for window in windows:
        first, last, top, bottom = window
        current = read_lane(out, window)
        if first == 349:
            # Localized chat height shifts the rocket. Bound the moving
            # artwork without including text or reactions from the next row.
            sample = current[392-first, :, 30:365]
            red = (sample[:, :, 0] > 210) & (sample[:, :, 1] < 80) & (sample[:, :, 2] < 76)
            rows = np.flatnonzero(red.sum(axis=1) > 14)
            rows = rows[(rows > 36) & (rows < 410)]
            center = int((rows.min() + rows.max()) // 2) if len(rows) else 208
            a, b = max(18, center-170), min(444, center+175)
            current = current[:, a:b].copy()
            top, bottom = top+a, top+b
            window = (first, last, top, bottom)
        if not needs_replay(current, bottom == 1170):
            continue
        if first == 349 and not visible_stall(out, window):
            continue
        if source is None:
            source = replay()
        second = read_lane(source, window)
        for a, b, frames in bridges(current, second, window):
            before = current[a-first:b-first+1]
            selections[a] = (frames, dict(top=top, bottom=bottom, end=b,
                original=hashlib.sha256(before.tobytes()).hexdigest(),
                selected=hashlib.sha256(frames.tobytes()).hexdigest()))
            before[:] = frames
        unresolved = (visible_stall(out, window, current) if first == 349
                      else needs_replay(current, bottom == 1170))
        if unresolved:
            missing[first] = [first + i for i in skipped(current)]
    if missing:
        raise RuntimeError(f'Native reaction replay still has gaps: {missing}')
    for a, (frames, info) in selections.items():
        np.savez_compressed(out / f'poses-{a}.npz', top=info['top'], frames=frames)
    if selections:
        stage.save(out / 'poses.json', {str(k): v[1] for k, v in selections.items()})
    return sorted(selections)


def check(dev, folder, code, normalize):
    """Use a new recording made during this call. Never scan earlier takes."""
    import stage
    out = folder / 'out'
    basename = SCENE + '.android.en.take.json'
    normalize(out / basename)

    def replay():
        root = stage.WORK / 'rejected' / code / 'reaction-replay' / str(time.time_ns())
        again = root / SCENE
        for item in folder.iterdir():
            if item.name != 'out':
                stage.clone(item, again / item.name)
        dev.transfer(again, SCENE)
        frames = again / 'out'
        frames.mkdir()
        for variant, file in stage.profiles(SCENE).items():
            dev.one(again, code, SCENE, variant, file, frames)
        normalize(frames / basename)
        return frames

    matches = repair(out, replay)
    print('Reaction replay joins', code, matches, flush=True)
