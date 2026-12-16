#!/usr/bin/env python3
"""Rebuild the i11 iOS voice_to_text take from the simulator capture.

python3 ios_voice_render.py --project PROJECT --takes TAKES --out voice_to_text.mp4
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


SHA256 = 'ac722653826ca49b0d33d37c0918858638d1b6c4d47b4e9bd7b3f52d6b0037e7'
TOUCHES = [{'kind': 'tap', 't': 2.334, 'x': 274, 'y': 493.7}, {'kind': 'tap', 't': 4.534, 'x': 235, 'y': 525.7}]


def mix(a, b, t):
    return np.clip(a.astype('f') + t*(b.astype('f') - a), 0, 255).round().astype('uint8')


def smooth(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3. - 2.*x)


class Edit:
    def __init__(self):
        self.samples = {}
        self.second = {}

    def prepare(self, src, crop):
        self.caption = src.frame(crop, 216)[:, 730:865].copy()

    def process(self, i, image):
        # Native speech animation, 132 frames per cycle. Learn the new
        # wallpaper under the transparent portions from earlier cycles.
        if 74 <= i <= 146:
            self.samples[i] = image[907:1382, 48:580].copy()
        if 338 <= i <= 387:
            self.second[i-264] = image[275:750, 48:580].copy()

        # On expansion the original timestamp passes through the last
        # word of the first line. Fade it away, then put it back under
        # the transcript. The last word follows the native rise.
        if i == 195:
            self.stamp = image[1575:1608, 730:865].copy()
            self.white = np.broadcast_to(image[1588,701].copy(), self.stamp.shape)
        if 196 <= i <= 198 or 206 <= i <= 210:
            t = smooth((199-i)/4.) if i <= 198 else smooth((i-205)/6.)
            image[1575:1608, 730:865] = mix(self.white, self.stamp, t)
        elif 199 <= i <= 205:
            dy, alpha = [(0,0.), (0,0.), (97,.090), (83,.222), (66,.351),
                         (50,.494), (37,.637)][i-199]
            suffix = self.caption[1575-dy:1608-dy]
            image[1575:1608, 730:865] = mix(self.white, suffix, alpha)

        if 388 <= i <= 409:
            self.continue_sticker(i, image)
        return image

    def continue_sticker(self, i, image):
        base = self.samples[123]
        replacement = self.samples[i-264]
        if i == 388:
            # For each pixel the blank pattern stays unchanged longest.
            # Compare raw colours of matching phases at both heights.
            delta = np.stack([self.second[j].astype('i2')-self.samples[j]
                              for j in range(78,124,3)])
            self.shift = np.median(delta, axis=0).astype('f')
            self.samples = {j: a for j,a in self.samples.items() if j >= 123}
            self.second.clear()
        # The purple wallpaper has a constrained colour range. Keep the
        # duck, writing and outlines in the original filmed colours.
        x = replacement.astype('f')
        r,g,b = np.moveaxis(x,2,0)
        paper = smooth((r-b+17)/27.)*smooth((b-g-6)/26.)*smooth((232-r)/18.)
        corrected = np.clip(x + self.shift*paper[:,:,None], 0, 255)
        shift = 0 if i < 402 else [5,19,44,79,124,181,248,326][i-402]
        cutoff = max(0, shift-275)
        view = image[275+cutoff-shift:750-shift,48:580]
        yy = np.arange(275,750)[:,None]
        xx = np.arange(48,580)[None,:]
        # Respect the navigation blur and the original time badge.
        from PIL import Image, ImageFilter
        alpha = smooth((yy-shift-307)/26.)*smooth((749-yy)/17.)
        alpha = alpha*(1 - smooth((xx-422)/16.)*smooth((yy-690)/19.))
        change = np.max(np.abs(x-base),axis=2)
        alpha *= smooth((change-4)/15.)
        proxy = np.uint8(np.clip(corrected,0,255))
        blur = np.asarray(Image.fromarray(proxy).filter(ImageFilter.GaussianBlur(7.)))
        paint = mix(blur, proxy, smooth((yy-shift-320)/47.)[:,:,None])
        view[:] = mix(view, paint[cutoff:], alpha[cutoff:,:,None])


def render(project, takes, output):
    src = takes/'i11/voice_to_text/source/take.mp4'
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
            'finish', '--in', str(src), '--out', str(output), '--region', 'top',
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
