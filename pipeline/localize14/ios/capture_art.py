"""Opt-in narrative artwork over one continuous take. Timing comes from client cues."""
from pathlib import Path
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

    if frames('folderTagsGeometry') and frames('playTitleEmojiStatus'):
        return dict(name='folderTags', first=3, last=178)
    hide = frames('blinkMessage')
    if not hide or not frames('openNoAdsDemo'):
        return None
    sticker = frames('playSticker')
    if len(hide) != 1 or len(sticker) != 1 or frames('openNoAdsDemo') != hide:
        raise ValueError('Missing or ambiguous cue for the hidden sticker')
    return dict(name='duckBite', frame=hide[0], sticker_start=sticker[0])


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
