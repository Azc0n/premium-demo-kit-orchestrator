"""Draw the duck's bite over an otherwise untouched native channel.

Posts, wallpaper, glass controls and edge fades all come from one exposure
of the simulator. The client hides the sponsored card and the sticker for
the bite. Only these two are drawn here, at their recorded positions.
"""
import json
import tempfile
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R/'pipeline/review12/duck'))
from bite import Bite, blit, soft
from background_check import STRIPS, measure

REVISION = 'native-list-bite-1'
# The sticker's bottom edge, measured from the post above it.
DROP = 372


class NativeBite(Bite):
    def __init__(self, code, src, count, *, continuous=False, phase_offset=0):
        super().__init__('iOS')
        # Measured on the native sticker on both sides of the bite.
        self.clock, self.side, self.left, self.drop = 20 + phase_offset, 349., 37., 22.
        self.count = count
        base = src.frame(None, 117)
        # A continuous source can return a view into its RGB buffer. Keep
        # the reference clean when the exporter later draws the approach ring.
        self.base = base.copy()
        self.bottom, self.caption = self.post(base)
        self.card(base)
        self.ring = None if continuous else self.touch(code)
        self.path, self.hidden = self.measure(src)
        self.tone = self.colour(src, interiors_only=continuous)
        self.ramp = self.fade(src)
        self.check(src)
        self.data = dict(underGlass=REVISION, card=list(self.rect), post=self.bottom,
                         hidden=self.hidden, travel=self.path[self.hidden[1]] - self.path[self.hidden[0] - 1],
                         background=self.background)
        print('native bite', code, self.data, flush=True)

    @staticmethod
    def post(f):
        rows = np.flatnonzero((f[:700, 50:490].min(2) > 188).mean(1) > .71)
        bottom = int(rows[-1]) + 1
        return bottom, f[bottom - 96:bottom - 2, 40:640, 1].copy()

    def card(self, base):
        # The first white shape below the sticker. The next post follows
        # after a six pixel gap of wallpaper.
        mask = np.uint8(base[:1040].min(2) > 188)
        mask[:self.bottom + DROP] = 0
        shapes = cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]
        boxes = sorted((cv.boundingRect(s)[1], cv.contourArea(s), i) for i, s in enumerate(shapes)
                       if cv.contourArea(s) > 20000)
        shape = shapes[boxes[0][2]]
        x, y, w, h = cv.boundingRect(shape)
        if not (x < 20 and 470 < w < 690 and 180 < h < 360):
            raise ValueError(('sponsored card', x, y, w, h))
        x0, y0, x1, y1 = max(0, x - 3), y - 3, x + w + 4, y + h + 4
        matte = np.zeros((y1 - y0, x1 - x0), 'u1')
        cv.drawContours(matte, [shape], -1, 255, cv.FILLED, offset=(-x0, -y0))
        matte = cv.dilate(matte, np.ones((3, 3), 'u1'))
        alpha = cv.GaussianBlur(matte, (5, 5), .7).astype('f')[:, :, None] / 255.
        self.ad = np.dstack((base[y0:y1, x0:x1] * alpha, alpha))
        self.rect = x0, y0, x1 - x0, y1 - y0
        self.actions = np.s_[y0 - 2:y0 + 152, x1 + 2:min(780, x1 + 92)]

    def touch(self, code):
        from common import engine
        from icons import taps
        tap = next(t for t in taps('iOS', code, 'no_ads') if t.get('kind') == 'tap')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'taps.json'
            y = tap['y'] - 526. * 402. / 780.
            path.write_text(json.dumps(dict(screen_width_pt=402, taps=[dict(kind='tap', t=2.05, x=tap['x'], y=y)])))
            return engine.Overlay(engine.load_taps(str(path), 402), engine.RING, 780 / 402, 0, 780, 1170)

    def measure(self, src):
        """The post above the sticker while the ad's row closes."""
        path, absent = {}, []
        offset = 0
        for i in range(112, 200):
            f = src.frame(None, i)
            top = self.bottom - 96 + offset
            area = f[max(0, top - 16):top + 94 + 110, 40:640, 1]
            match = cv.matchTemplate(area, self.caption, cv.TM_CCOEFF_NORMED)
            if match.max() < .8:
                raise ValueError(('post beside the ad', i, float(match.max())))
            offset += int(match.argmax()) - min(16, top)
            path[i] = offset
            y = self.bottom + offset
            r, g, b = f[y + 120:y + 330, 90:330].astype('i2').transpose(2, 0, 1)
            if ((r > 190) & (g > 130) & (b < 120)).mean() < .2:
                absent.append(i)
        if not absent or absent != list(range(absent[0], absent[-1] + 1)):
            raise ValueError(('sticker exposures', absent))
        if not (119 <= absent[0] <= 126 and 181 <= absent[-1] <= 192):
            raise ValueError(('sticker interval', absent[0], absent[-1]))
        return path, [absent[0], absent[-1]]

    def colour(self, src, *, interiors_only=False):
        """Map the sticker's own colours to the recording of the same poses."""
        size, x, y = int(self.side), int(self.left), int(self.bottom + self.drop)
        art, seen = [], []
        for i in (112, 115, 118):
            pose = np.asarray(self.duck.render_pillow_frame((i + self.clock) % 180, width=size, height=size))
            solid = cv.erode(np.uint8(pose[:, :, 3] > 250), np.ones((5, 5), 'u1')) > 0
            # At a resampled colour edge the native HEVC chroma blends two
            # paints. Fit the transfer on solid interiors with unambiguous colour.
            if interiors_only:
                gradient = cv.morphologyEx(pose[:, :, :3], cv.MORPH_GRADIENT, np.ones((5, 5), 'u1'))
                solid &= gradient.max(2) < 64
            live = src.frame(None, i)[y:y + size, x:x + size]
            art.append(pose[solid][:, :3])
            seen.append(live[solid])
        art, seen = np.concatenate(art).astype('f'), np.concatenate(seen).astype('f')
        base = np.c_[art, np.ones(len(art), 'f')]
        keep = np.ones(len(art), bool)
        for limit in (40., 18., 10.):
            matrix = np.linalg.lstsq(base[keep], seen[keep], rcond=None)[0]
            error = np.abs(np.einsum('ij,jk->ik', base, matrix) - seen).max(1)
            keep = error < limit
        if keep.mean() < .7:
            raise ValueError(('sticker exposures', 'colour', round(float(keep.mean()), 3)))

        def apply(picture):
            out = picture.astype('f')
            out[:, :, :3] = np.clip(cv.transform(out[:, :, :3], matrix.T.astype('f')), 0., 255.)
            return out
        return apply

    def fade(self, src):
        # Opacity of a white card in the native fade above the controls.
        # This column lies between the two buttons. The narrow poll below
        # the sticker leaves its wallpaper clear during the bite.
        wall = src.frame(None, 150)[940:1170, 618:650].astype('f')
        seen = np.zeros(len(wall), 'f')
        for i in range(40, 112, 2):
            live = src.frame(None, i)[940:1170, 618:650].astype('f')
            part = np.median(((live - wall) / np.maximum(255. - wall, 8.)).min(2), axis=1)
            seen = np.maximum(seen, part)
        seen = np.minimum.accumulate(np.clip(seen / max(seen[:30].max(), .5), 0., 1.))
        ramp = np.ones(1170, 'f')
        ramp[940:] = cv.GaussianBlur(seen[:, None], (1, 5), 1.)[:, 0]
        return ramp[:, None, None]

    def check(self, src):
        strip = np.stack([src.frame(None, i)[STRIPS['iOS']][:, :, 1]
                          for i in range(getattr(src, 'first_frame', 0), self.count - 1)])
        self.background = measure(strip)
        if self.background['status'] != 'ok':
            raise ValueError(('moving channel background', self.background))

    def __call__(self, i, f):
        first, last = self.hidden
        if first <= i <= last:
            clean = f.copy()
            point, cover = self.actor(f, i, self.bottom + self.path[i], full=True)
            # The same fade as the rest of the list above the toolbar.
            f[940:] = np.rint(clean[940:] + (f[940:].astype('f') - clean[940:]) * self.ramp[940:])
            if i < 130:
                blit(f[self.actions], self.base[self.actions], float(soft((130. - i) / 6.)))
            self.eat(f, i, point, cover)
        if self.ring is not None:
            self.ring.apply(i, f)
        return f
