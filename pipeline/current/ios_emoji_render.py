#!/usr/bin/env python3
"""Rebuild the i11 iOS animated_emoji take from the simulator capture.

python3 ios_emoji_render.py --project PROJECT --takes TAKES --out animated_emoji.mp4
Uses only the recorded screen for the picture, plus standard touch rings.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

import numpy as np


SHA256 = '4d7c136cd263a8b0e591ca5156c596194c196e84d80b193340a93bd641702c0b'
TOUCHES = [{'kind': 'tap', 't': 2.3, 'x': 328, 'y': 545}, {'kind': 'tap', 't': 2.984, 'x': 225.7, 'y': 632}, {'kind': 'tap', 't': 3.833, 'x': 134, 'y': 564}, {'kind': 'tap', 't': 4.884, 'x': 374.7, 'y': 689}, {'kind': 'tap', 't': 5.634, 'x': 371, 'y': 511}]


def mix(a, b, t):
    return np.clip(a.astype('f') + t*(b.astype('f') - a), 0, 255).round().astype('uint8')


def smooth(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3. - 2.*x)


class Edit:
    # Vertical offsets in the simulator's native capture, measured from
    # the same keys and the text field as the keyboard rises.
    KEYBOARD = [412,336,251,192,141,105,78,58,34,28,20,15,10,7,5,4,3,2,1,0]
    FIELD = [-53,-39,-28,-22,-16,-12,-9,-7,-4,-3,-2,-2,-1,-1,-1,0]

    # Relative positions of the messages returning behind the composer.
    ROWS = [266,224,188,137,108,61,50,34,14,6,1,0,0,0,0,0]
    CHIP = [678,681,679,674,651,636,606,569,524,477,430,
            384,332,264,222,186,135,106,59,48,32,12,4,-1,0,0,0,0,0]

    def prepare(self, src, crop):
        import finish_clip as engine
        # Replay the 16 real 60 Hz phases preceding the start marker.
        raw = Path(src.path).with_name('take.raw.mp4')
        if hashlib.sha256(raw.read_bytes()).hexdigest() != '5e0aaca478cb117369340b5856f61b6affa318e1db0937da4f4a013f2eb69488':
            raise ValueError('Expected the i11 simulator pre-roll')
        self.lead = [frame[441:713,238:477].copy()
                     for frame in engine.VideoSource(str(raw)).frames(crop,315,16)]
        # The date marker is clipped at the top of the demonstration
        # window. Restore the pattern at those exact screen coordinates.
        self.wall = src.frame(crop,0)[:743,513:693].copy()
        for i,lo,hi in [(170,0,77),(433,332,511),(431,511,743)]:
            self.wall[lo:hi] = src.frame(crop,i)[lo:hi,513:693]

        # The system exchanges the globe and emoji keys just before
        # the picker covers them. Keep the original key layout in place
        # until the moving top edge of the recorded picker passes it.
        self.keys = src.frame(crop, 140)[900:].copy()
        self.clean = src.frame(crop, 449)

    def process(self, i, image):
        if 142 <= i <= 153:
            edge = (1809, 1809, 1809, 1734, 1536, 1391, 1265, 1160, 1074, 1006, 973, 940)[i-142]
            image[900:edge] = self.keys[:edge-900]
        if i <= 151:
            image[:48,513:693] = self.wall[:48]
        if 420 <= i <= 448:
            y = self.CHIP[i-420]
            top = max(y-43, 0)
            if i <= 423:
                top = [694,681,665,642][i-420]
            stop = min(y+43,737)
            image[top:stop,513:693] = self.wall[top:stop]
        if 433 <= i <= 448:
            # Both message rows stay intact. Only their five animated
            # glyphs need to continue on the original loop boundary.
            dy = self.ROWS[i-433]
            original = self.lead[i-433]
            for y0,y1,x0,x1 in [(447,526,310,473),(621,712,238,477)]:
                end = min(y1+dy,756)
                if y0+dy >= end:
                    continue
                region = image[y0+dy:end,x0:x1]
                donor = original[y0-441:end-dy-441,x0-238:x1-238]
                visible = smooth((756-np.arange(y0+dy,end,dtype='f'))/35.)
                region[:] = mix(region, donor, visible[:,None,None])
        if not 416 <= i <= 444:
            return image
        # The old tabs briefly show through the new keyboard on dismissal.
        # Restore the same photographed surfaces under the original motion.
        k = i - 416
        field = self.FIELD[min(k, len(self.FIELD)-1)]
        keys = self.KEYBOARD[min(k, len(self.KEYBOARD)-1)]
        top = 744 + field
        low = 890 + field
        high = 903 + keys
        plate = image[top:].copy()
        plate[:low-top] = self.clean[744:890]
        rows = np.rint(np.linspace(890,902,high-low)).astype(int)
        plate[low-top:high-top] = self.clean[rows]
        plate[high-top:] = self.clean[903:image.shape[0]-keys]
        y = np.arange(top, image.shape[0], dtype='f')
        cover = smooth((y-top)/22.)
        weight = smooth((i-416)/6.)*smooth((445-i)/5.)
        image[top:] = mix(image[top:], plate, weight*cover[:,None,None])
        return image



def render(project, takes, output):
    src = takes/'i11/animated_emoji/source/take.mp4'
    if output.resolve() == src.resolve() or hashlib.sha256(src.read_bytes()).hexdigest() != SHA256:
        raise ValueError('Choose the i11 normalized recording and a distinct output path')
    pipeline = project.resolve()/'pipeline'
    os.environ['PATH'] = str(pipeline/'bin') + os.pathsep + os.environ['PATH']
    sys.path.insert(0, str(pipeline/'tools'))
    import finish_clip as engine

    class Capture(engine.VideoSource):
        def frames(self, crop, start, count):
            shot = Edit()
            shot.prepare(self, crop)
            for index, frame in enumerate(super().frames(crop, start, count)):
                yield shot.process(index, frame)

    with tempfile.TemporaryDirectory() as tmp:
        taps = Path(tmp)/'taps.json'
        taps.write_text(json.dumps(dict(screen_width_pt=402, taps=TOUCHES)))
        args = engine.build_parser().parse_args([
            'finish', '--in', str(src), '--out', str(output), '--region', 'bottom',
            '--taps', str(taps), '--preset', 'fast', '--seam', 'force', '--dissolve-to-start', '2'
        ])
        stock = engine.open_source
        try:
            engine.open_source = lambda path: Capture(path)
            return engine.cmd_finish(args)
        finally:
            engine.open_source = stock


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('--project', '--takes', '--out'):
        parser.add_argument(key, type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(render(args.project, args.takes, args.out))
