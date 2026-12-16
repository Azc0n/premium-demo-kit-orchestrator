#!/usr/bin/env python3
"""Rebuild Review 7 iOS emoji_status from the normalized i17 take.

python3 ios_status_render.py --project PROJECT --takes TAKES --out emoji_status.mp4
Usage: python3 ios_status_render.py PROJECT TAKE.MP4 OUT.MP4
Requires PROJECT/pipeline/tools/finish_clip.py, numpy, Pillow and FFmpeg.
No video is reconstructed from artwork. Only filmed glyphs are moved.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import sys
import tempfile

import numpy as np


I17_SHA256 = '175a1bce465ca076cc4b7c9f8b7ddcd243d56b9920cdbb25a4b8bb18512078aa'

# The long-press indicator contracts through the hold, then releases as
# the selected status expands. Let it disappear before the next gesture.
TOUCHES = {'screen_width_pt': 402, 'taps': [
    {'kind': 'tap', 't': 59/60, 'x': 201, 'y': 311},
    {'kind': 'tap', 't': 121/60, 'x': 86.7, 'y': 409},
    {'kind': 'tap', 't': 231/60, 'x': 260.3, 'y': 201},
    {'kind': 'press', 't': 418/60, 'x': 269.3, 'y': 386, 'hold': 34/60},
    {'kind': 'tap', 't': 501/60, 'x': 201, 'y': 473},
]}


def ease(x):
    x = min(max(0., x), 1.)
    return x*x*(3. - 2.*x)


def mix(a, b, t):
    return np.clip(a*(1. - t) + b*t + .5, 0, 255).astype(np.uint8)


def label(frame, original, goal, t):
    """Switch only the prefix. Keep 'Emoji Status' legible throughout."""
    # Coordinates in 3x screen pixels. The whole row is a native control.
    block = frame[873:993, :728]
    blank = np.broadcast_to(goal[:, 203:204], block.shape)
    block[:, 94:199] = mix(original[:, 94:199], goal[:, 94:199], ease(t))
    block[:, 213:722] = blank[:, 213:722]
    fade = ease(t/.45)
    appear = ease((t-.32)/.53)
    # Both words move together. The width difference is 100 px at 3x.
    # Keep the space between words fixed, then settle by 1 pt.
    slide = ease((t - .13)/.65)
    shift = round(103*slide - 3*ease((t - .78)/.22))
    lead = min(21, shift)
    if fade < 1:
        where = slice(228 - lead, 415 - lead)
        block[:, where] = mix(original[:, 228:415], blank[:, where], fade)
    if appear > 0:
        where = slice(324-shift, 415-shift)
        block[:, where] = mix(block[:, where], goal[:, 224:315], appear)
    # Identical text, different native subpixel hinting at each endpoint.
    block[:, 416-shift:716-shift] = mix(original[:, 416:716], goal[:, 316:616], slide)


def render(project, src, dst):
    with src.open('rb') as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1 << 20), b''):
            digest.update(chunk)
    if digest.hexdigest() != I17_SHA256:
        raise ValueError('This shot-specific edit expects i17/emoji_status/source/take.mp4')
    if dst.resolve() == src.resolve():
        raise ValueError('Choose a different output path')
    os.environ["PATH"] = str(project/"pipeline/bin") + os.pathsep + os.environ["PATH"]
    sys.path.insert(0, str(project/'pipeline/tools'))
    import finish_clip as engine

    class StatusTake(engine.VideoSource):
        def frames(self, crop, start, count):
            assert start == 0 and count == 659
            for n, frame in enumerate(super().frames(crop, start, count)):
                if n in (124, 461, 462):
                    continue  # short holds before each lift-off
                if n == 225:
                    yield frame.copy()  # return one sample in the gap between taps
                if n == 616:
                    original = frame[873:993, :728].copy()
                if n == 617:
                    goal = frame[873:993, :728].copy()
                if 617 <= n <= 629:
                    label(frame, original, goal, (n-616)/14)
                if n == 650:  # offset compensated only after the return to rest
                    yield frame.copy()
                    yield frame.copy()
                yield frame

    # Keep the standard colour pipeline, rings and decoded seam test.
    with tempfile.TemporaryDirectory() as tmp:
        taps = Path(tmp)/'taps.json'
        taps.write_text(json.dumps(TOUCHES), encoding='utf8')
        args = engine.build_parser().parse_args([
            'finish', '--in', str(src), '--out', str(dst), '--region', 'top',
            '--taps', str(taps), '--preset', 'fast', '--seam', 'force',
            '--dissolve-to-start', '15'
        ])
        stock = engine.open_source
        try:
            engine.open_source = lambda path: StatusTake(path)
            return engine.cmd_finish(args)
        finally:
            engine.open_source = stock


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('paths', type=Path, nargs='*')
    parser.add_argument('--project', type=Path)
    parser.add_argument('--takes', type=Path)
    parser.add_argument('--out', type=Path)
    args = parser.parse_args()
    if args.paths:
        if len(args.paths) != 3 or any([args.project, args.takes, args.out]):
            parser.error('Supply either three paths or --project, --takes and --out')
        raise SystemExit(render(*args.paths))
    if not all([args.project, args.takes, args.out]):
        parser.error('Supply --project, --takes and --out')
    raise SystemExit(render(args.project, args.takes/'i17/emoji_status/source/take.mp4', args.out))
