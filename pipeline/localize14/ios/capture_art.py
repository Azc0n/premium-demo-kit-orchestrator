"""Opt-in narrative artwork over one continuous take. Timing comes from client cues."""
from pathlib import Path
from itertools import chain, islice
import math
import sys
import tempfile

import cv2 as cv
import numpy as np

from scenario import FPS


def artwork(actions, beats):
    # The client explicitly clears the ad and sticker for the animated bite.
    # Never infer an overlay from a file name or from a region of blank pixels.
    def frames(command):
        return [round(beat['actual'] * FPS) for beat in beats if actions[beat['cue']].get('name') == command]

    flips = [dict(actions[b['cue']]['screenFlip'], cue=b['cue'], at=round(b['actual'] * FPS))
             for b in beats if 'screenFlip' in actions[b['cue']]]
    if flips:
        return dict(name='screenFlip', turns=flips)
    if frames('folderTagsGeometry') and frames('playTitleEmojiStatus'):
        return dict(name='folderTags', first=3, last=178)
    hide = frames('blinkMessage')
    if not hide or not frames('openNoAdsDemo'):
        return None
    sticker = frames('playSticker')
    if len(hide) != 1 or len(sticker) != 1 or frames('openNoAdsDemo') != hide:
        raise ValueError('Missing or ambiguous cue for the hidden sticker')
    return dict(name='duckBite', frame=hide[0], sticker_start=sticker[0])


def flip_phases(turn):
    """Sample a single half-turn, with the edge between exposure centres."""
    count = turn['frames']
    if turn.get('easing') == 'easeInOutQuad':
        centre = count / 2
        def ease(t):
            return 2*t*t if t < .5 else 1 - 2*(1-t)**2
    else:
        # Keep the clock of older recordings with an explicit turn Bezier.
        from finish_clip import ease_cubic_bezier
        x1, y1, x2, y2 = turn['bezier']
        centre = (.125 + .375 * (x1 + x2)) * count
        def ease(t):
            return ease_cubic_bezier(x1, y1, x2, y2, t)
    before = round(centre)
    return before, [ease(min(1., max(0., (i + .5 + centre - before) / count))) for i in range(count)]


def screen_pose(w, h, phase, direction):
    """Project the two upright edges of a rigid display about its midline."""
    theta = math.pi * min(phase, 1. - phase)
    tilt, span = math.sin(theta), math.cos(theta)
    sign = (1 if direction == 'left' else -1) * (1 if phase < .5 else -1)
    # Units are screen widths. Both the orbit and the camera clearance
    # follow the angle. At the edge the sides meet on the optical axis.
    focal = 4.25
    depth = .50 * tilt + .16 * tilt**2
    shift = sign * .04 * tilt**2 * span
    cx, cy = (w - 1) / 2, (h - 1) / 2

    def edge(u):
        scale = focal / (focal + depth - sign * u * tilt)
        x = cx + w * (shift + u * span) * scale
        extent = h * .5 * scale
        return (x, cy - extent), (x, cy + extent)

    lt, lb = edge(-.5)
    rt, rb = edge(.5)
    return np.float32([lt, rt, rb, lb]), sign * tilt


def project_screen(frame, phase, direction):
    """One camera, one live frame. Both sides use the same lens and pivot."""
    if phase <= 0. or phase >= 1.:
        return frame
    h, w = frame.shape[:2]
    quad, slope = screen_pose(w, h, phase, direction)
    # Prefilter the foreshortened axis before the perspective warp, so
    # fine text and the narrow status icons stay stable near edge-on.
    projected = float(quad[1, 0] - quad[0, 0])
    width = max(2, min(w, math.ceil(projected * 1.35)))
    face = cv.resize(frame, (width, h), interpolation=cv.INTER_AREA)
    u = (np.arange(width, dtype=np.float32) + .5) / width - .5
    far = np.maximum(0., -2 * u * slope)
    light = 1. - .18 * far**2
    face = cv.multiply(face, np.broadcast_to(light[None, :, None], face.shape), dtype=cv.CV_8U)
    # Round the physical screen before projection. Its silhouette and
    # shadow follow the surface throughout the turn.
    radius = w * .12 * (1. - (1. - abs(slope))**3)
    rows = min(h // 2, math.ceil(radius))
    if rows:
        dy = np.maximum(0., radius - np.arange(rows, dtype=np.float32) - .5)
        inset = radius - np.sqrt(np.maximum(0., radius**2 - dy**2))
        alpha = np.clip((.5 - np.abs(u) - inset[:, None] / w) * width + .5, 0., 1.)
        face[:rows] = np.rint(face[:rows] * alpha[:, :, None])
        face[-rows:] = np.rint(face[-rows:] * alpha[::-1, :, None])
    source = np.float32([[0, 0], [width, 0], [width, h], [0, h]]) - .5
    return cv.warpPerspective(face, cv.getPerspectiveTransform(source, quad), (w, h),
                              flags=cv.INTER_LINEAR, borderMode=cv.BORDER_CONSTANT)


def screen_flips(images, report):
    """Rotate one physical screen, including iOS status chrome, at native navigation."""
    source = iter(images)
    cursor = 0
    for turn in report['artwork']['turns']:
        before, phases = flip_phases(turn)
        # The UIKit presentation can lag the open cue by several refreshes.
        # Locate the actual switch on small previews, never blend two frames.
        start = turn['at'] - before - 2
        if start < cursor:
            raise ValueError('Screen flips overlap or start before the recording')
        yield from islice(source, start - cursor)
        window = list(islice(source, before + 2 + FPS // 3))
        if len(window) < before + 3:
            raise ValueError('Truncated screen flip')
        tiny = [cv.resize(f, (32, 48), interpolation=cv.INTER_AREA) for f in window]
        changes = [cv.absdiff(a, b).mean() for a, b in zip(tiny[before:], tiny[before+1:])]
        peak = int(np.argmax(changes))
        if changes[peak] < 12:
            raise ValueError(f"No visible screen switch for {turn['cue']}")
        pivot = start + before + peak + 1
        first = pivot - before
        end = first + len(phases)
        if end > report['frames']:
            raise ValueError('Screen flip exceeds recording')
        turn.update(first=first, switch=pivot, end=end, projection='perspective')
        yield from window[:first-start]
        # Every input sample supplies exactly one output sample. The camera
        # requests only one side of the screen at any instant.
        for phase, frame in zip(phases, chain(window[first-start:], source)):
            yield project_screen(frame, phase, turn['direction'])
        yield from window[end-start:]
        cursor = max(start + len(window), end)
    yield from source


class BiteSource:
    """Map the existing artist's coordinates onto the observed ad dismissal."""
    width, height = 780, 1170

    def __init__(self, frames, offset):
        self.frames = frames
        self.offset = offset
        self.first_frame = -offset

    def frame(self, unused, index):
        n = index + self.offset
        if not 0 <= n < len(self.frames):
            raise ValueError('Insufficient footage around sticker dismissal')
        return self.frames[n]


def duck_bite(images, report, temp):
    # Register with the original artwork before adding any rings. A disk-backed
    # RGB buffer keeps the reference frames accessible without an extra encode.
    original = sys.path[:]
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'art'))
    try:
        from channel_native import NativeBite
    finally:
        sys.path[:] = original
    effect = report['artwork']
    offset = effect['frame'] - 122
    size = BiteSource.width, BiteSource.height
    count = report['frames']
    with tempfile.TemporaryFile(dir=temp) as backing:
        rgb = np.memmap(backing, mode='w+', dtype='uint8', shape=(count, size[1], size[0], 3))
        seen = 0
        for image in images:
            cv.resize(image, size, dst=rgb[seen], interpolation=cv.INTER_AREA)
            seen += 1
        if seen != count:
            raise ValueError('Incomplete effect source')
        source = BiteSource(rgb, offset)
        bite = NativeBite(None, source, count - offset, continuous=True,
                          phase_offset=offset - effect['sticker_start'])
        first, last = (n + offset for n in bite.hidden)
        effect.update(first=first, last=last, card=list(bite.rect), background=bite.background)
        for n in range(count):
            frame = rgb[n]
            if first <= n <= last:
                bite(n - offset, frame)
            yield frame


def folder_tags(images, report, temp):
    """Pulse the matching tabs and tags in the same live list."""
    from folders import highlight
    scaled = (cv.resize(frame, (780, 1170), interpolation=cv.INTER_AREA) for frame in images)
    yield from highlight(scaled, report['folder_tags'], live_tail=True)


# Additional artwork should own only its explicit window and never draw taps.
RENDERERS = {'duckBite': (BiteSource.width, BiteSource.height, duck_bite),
             'folderTags': (780, 1170, folder_tags)}
