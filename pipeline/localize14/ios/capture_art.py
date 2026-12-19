"""Opt-in narrative artwork over one continuous take. Timing comes from client cues."""
from pathlib import Path
from itertools import chain, islice
from types import SimpleNamespace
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


def flip_phases(turn, camera):
    """Apply easing to the angle, preserving the original camera projection."""
    # Put the edge between samples so even the narrowest frame contains
    # the actual screen. Older receipts used the shared Stories Bezier.
    quad = turn.get('easing') == 'easeInOutQuad'
    if quad:
        centre = turn['frames'] / 2
    else:
        x1, y1, x2, y2 = turn['bezier']
        centre = (.125 + .375 * (x1 + x2)) * turn['frames']
    before = round(centre)
    # Projected widths at the artist's camera landmarks, in the original
    # 160 pt viewport. The back face starts when the width crosses zero.
    widths = [160, 158, 156, 150, 136, 104, 34, 0, -26, -72, -107, -120,
              -127, -139, -148, -154, -157, -159, -160]
    ticks = [0, 6, 8, 10, 12, 14, 16, 16.6, 18, 20, 22, 24, 26, 30, 34, 38, 42, 46, 52]
    keys = list(zip(np.arccos(np.array(widths) / 160.) / np.pi, ticks))
    phases = []
    for i in range(-before, turn['frames'] - before):
        t = min(1., max(0., (i + .5 + centre) / turn['frames']))
        if quad:
            angle = 2*t*t if t < .5 else 1 - 2*(1-t)**2
        else:
            angle = camera.ease_cubic_bezier(x1, y1, x2, y2, t)
        phases.append(float(camera._curve(keys, angle)[0]) / 52.)
    return before, phases


def screen_flips(images, report):
    """Rotate one physical screen, including iOS status chrome, at native navigation."""
    from composite import module
    from review import script
    camera = module('legacy')
    timing = [flip_phases(turn, camera) for turn in report['artwork']['turns']]
    script('review9/ios17/settings8.py').settle_flip(SimpleNamespace(effect=camera))
    source = iter(images)
    cursor = 0
    for turn, (before, phases) in zip(report['artwork']['turns'], timing):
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
        turn.update(first=first, switch=pivot, end=end)
        yield from window[:first-start]
        # Every input sample supplies exactly one output sample. The camera
        # requests only one side of the screen at any instant.
        for phase, frame in zip(phases, chain(window[first-start:], source)):
            yield camera.flip_frame(frame, frame, phase, turn['direction'])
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
