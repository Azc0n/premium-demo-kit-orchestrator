#!/usr/bin/env python3
"""Replay the iOS profile-video take from the simulator capture.

python3 ios_userpics_render.py --project PROJECT --takes TAKES --out animated_userpics.mp4
python3 ios_userpics_render.py PROJECT TAKE_DIR OUTPUT.MP4
TAKE_DIR is the folder named animated_userpics holding source/take.raw.mp4.
Keep IOS_USERPICS.json next to this file. The i6 and i3 simulator recordings
can live under their original sibling take folders or alongside the raw file
as i6.mp4 and i3.mp4.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

import numpy as np


def mix(a, b, t):
    return (a.astype('f')*(1. - t) + b.astype('f')*t + .5).astype('uint8')


def render(project, directory, output):
    recipe = json.loads(Path(__file__).with_name('IOS_USERPICS.json').read_text())
    project = project.resolve()
    pipeline = project / 'pipeline'
    os.environ['PATH'] = str(pipeline/'bin') + os.pathsep + os.environ['PATH']
    sys.path[:0] = [str(pipeline/'review5-ios/post'), str(pipeline/'tools')]
    import normalize
    import finish_clip as engine
    raw = directory/'source/take.raw.mp4'
    if raw.resolve() == output.resolve():
        raise ValueError('Choose a different output path')
    if hashlib.sha256(raw.read_bytes()).hexdigest() != recipe['rawSha256']:
        raise ValueError('Expected the selected simulator recording')
    slots = recipe['mapping']
    if len(slots) != 480 or any(a > b for a, b in zip(slots, slots[1:])):
        raise ValueError('Bad frame map')

    # The main simulator stopped delivering frames twice. Two other
    # recordings have the very same phases, enough to bridge those gaps.
    def restore():
        for segment in recipe['recordedInserts']:
            batch = segment['batch']
            path = directory/'source'/(batch+'.mp4')
            if not path.exists():
                path = directory.parents[1]/batch/'animated_userpics/source/take.mp4'
            if hashlib.sha256(path.read_bytes()).hexdigest() != segment['sha256']:
                raise ValueError('Wrong supplementary source for '+batch)
            src = engine.VideoSource(str(path))
            yield segment, src

    donors = list(restore())
    class AvatarTake(engine.VideoSource):
        def inserted(self, crop, start, count):
            for i, image in enumerate(super().frames(crop, start, count)):
                for segment, other in donors:
                    lo, hi = segment['out']
                    if i == lo:
                        block = other.frames(crop, segment['begin'], hi-lo+1)
                    if lo <= i <= hi:
                        image = next(block)
                        if i == hi:
                            block.close()
                yield image

        def frames(self, crop, start, count):
            # The tiny video and native status-bar glyphs can update at
            # different times. Limit temporal smoothing to the given area.
            # The expanding photo briefly covers the contact name on
            # the simulator. Put its own title strip above the photo.
            anchor = recipe['caption']
            title = self.frame(crop, anchor['reference'])[966:1314].copy()
            y = np.arange(966,1314, dtype='f')
            mask = np.clip(np.minimum((y-966)/134, (1314-y)/80), 0, 1)
            mask = (mask*mask*(3-2*mask))[:,None,None]
            stream = self.inserted(crop, start, count)
            prev = current = next(stream)
            for index in range(count):
                after = next(stream) if index+1 < count else current
                img = current.copy()
                for n0, n1, x, y, w, h, weight in recipe['smoothing']:
                    if n0 <= index <= n1:
                        roi = np.s_[y*3:(y+h)*3, x*3:(x+w)*3]
                        img[roi] = mix(current[roi], mix(prev[roi], after[roi], .5), weight)
                # The sticker scrolls upwards. Unstick two recorded
                # phases by moving only the interior of the card, keeping
                # its time badge, edge pixels and context entirely native.
                delta = recipe['stickerOffsets'].get(str(index), 0)
                if delta:
                    for top, bottom, x0, x1 in [(1016,1033,658,826),
                                                 (1033,1513,630,1090),
                                                 (1513,1553,658,826)]:
                        for y in range(top, bottom):
                            source_y = y-delta
                            if source_y >= 1553:
                                line = after[source_y-10]
                            elif source_y < 1016:
                                line = prev[source_y+13]
                            else:
                                line = current[source_y]
                            img[y, x0:x1] = line[x0:x1]
                k = index - anchor['start']
                if 0 <= k < len(anchor['left']):
                    dx = anchor['left'][k]
                    width = img.shape[1]-dx
                    ramp = min(1., (k+1)/4., (len(anchor['left'])-k)/5.)
                    left = np.clip(np.arange(width,dtype='f')/60.,0,1)
                    amt = mask * left[None,:,None] * ramp
                    area = img[966:1314, dx:]
                    area[:] = mix(area, title[:, :width], amt)
                yield img
                prev, current = current, after

    with tempfile.TemporaryDirectory() as tmp:
        movie = Path(tmp)/'take.mp4'
        taps = Path(tmp)/'taps.json'
        taps.write_text(json.dumps(dict(screen_width_pt=402, taps=recipe['touches'])))
        if normalize.encode(str(raw), normalize.probe(str(raw)), slots, str(movie)) != len(slots):
            raise RuntimeError('Incomplete decode')
        args = engine.build_parser().parse_args([
            'finish', '--in', str(movie), '--out', str(output), '--region', 'top',
            '--taps', str(taps), '--preset', 'fast', '--seam', 'force',
            '--dissolve-to-start', str(recipe['tail'])
        ])
        stock = engine.open_source
        try:
            engine.open_source = lambda path: AvatarTake(path)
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
    raise SystemExit(render(args.project, args.takes/'i8/animated_userpics', args.out))
