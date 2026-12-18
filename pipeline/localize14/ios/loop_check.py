"""Compare the encoded loop boundary to real neighbouring frame transitions."""
import av
import cv2 as cv
import numpy as np

from scenario import FPS


def transition(before, after):
    # A local update can be lost in a frame-wide mean. Ignore slight changes in
    # quantization at the IDR frame, then measure both area and tracked motion.
    difference = cv.absdiff(before, after)
    changed = np.max(difference, axis=2) > 24
    a, b = (cv.cvtColor(picture, cv.COLOR_RGB2GRAY) for picture in (before, after))
    points = cv.goodFeaturesToTrack(a, 100, .02, 6)
    motion = None
    if points is not None:
        moved, found, error = cv.calcOpticalFlowPyrLK(a, b, points, None, winSize=(15, 15), maxLevel=2)
        good = (found.ravel() != 0) & (error.ravel() < 15)
        if good.sum() >= 5:
            distance = np.linalg.norm((moved - points).reshape(-1, 2)[good], axis=1)
            motion = float(np.percentile(distance, 90))
    return float(changed.mean() * 100), motion


def measure(tail, head):
    """The last and first frames should be one frame apart, including moving media."""
    def steps(sequence):
        return [transition(a, b) for a, b in zip(sequence, sequence[1:])]

    outgoing, incoming = steps(tail), steps(head)
    adjacent = outgoing + incoming
    changed, motion = transition(tail[-1], head[0])
    area_limit = max(value for value, _ in adjacent)
    motion_limit = max((value for _, value in adjacent if value is not None), default=0.)
    # Conservative review flags, not a resampling rule. Text rasterization
    # and a ping-pong animation at rest can cause small differences.
    # A screen can still be leaving the frame at the cut. In that case the
    # last few steps mask a large jump into a nearly stationary first shot.
    # Keep ordinary movement through the seam, including embedded movies.
    quiet_side = min(max(area for area, _ in side) for side in (outgoing, incoming))
    inspect = (changed > max(1., 2 * area_limit + .25)
               or changed > max(7., 3 * quiet_side + .5)
               or (motion is not None and motion > max(1.5, 2 * motion_limit + .5)))
    return dict(changed_pct=round(changed, 3), nearby_max_pct=round(area_limit, 3),
                motion_p90_px=None if motion is None else round(motion, 3),
                nearby_max_motion_px=round(motion_limit, 3), inspect=inspect)


def inspect_loop(path, count, regions=None):
    """Read both ends from the delivered MP4, after taps, colour conversion and encoding."""
    length = min(7, count // 2)
    if length < 2:
        raise ValueError('Insufficient loop frames')
    with av.open(str(path)) as movie:
        track = movie.streams.video[0]

        def sample(start):
            if start:
                movie.seek(int(start / FPS / track.time_base), stream=track)
            result = []
            for frame in movie.decode(track):
                n = round(frame.time * FPS)
                if n < start:
                    continue
                if n != start + len(result):
                    raise ValueError('Non-contiguous loop frames')
                result.append(cv.GaussianBlur(frame.to_ndarray(format='rgb24'), (3, 3), .7))
                if len(result) == length:
                    return result
            raise ValueError('Missing loop frames')

        head, tail = sample(0), sample(count - length)
    checks = {'full': measure(tail, head)}
    for name, (x, y, w, h) in (regions or {}).items():
        if name == 'full' or min(x, y) < 0 or min(w, h) < 16 or x + w > 720 or y + h > 1080:
            raise ValueError(f'Invalid loop region {name}')
        area = np.s_[y:y+h, x:x+w]
        checks[name] = measure([image[area] for image in tail], [image[area] for image in head])
    return dict(regions=checks, inspect=[name for name, check in checks.items() if check['inspect']])
