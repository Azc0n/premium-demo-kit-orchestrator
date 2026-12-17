"""Android channel. The take is the finished list, only the bite is drawn over it.

The client scrolls on the clip grid, keeps its own wallpaper and glass, and
leaves out the sticker and the closed ad while this pass draws them.
"""
import json
import sys
import tempfile
from pathlib import Path

import cv2 as cv
import numpy as np

R = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R/'pipeline/review12/duck'))
from bite import Bite, blit, soft
from background_check import STRIPS, TOUCH, measure

REVISION = 'native-list-bite-1'
SCALE = 780 / 402.
# The movie of the returning post is on its poster with a fresh counter.
# The resting frame shows the counter after two seconds of the same poster.
COUNTER = np.s_[8:54, 26:152]


class Counters:
    """Glass under the counters of the inline movies. The client only dims what is behind them."""

    def __init__(self, home, top):
        self.template = self.ink(home[top+14:top+36])
        y, x = np.ogrid[:33, :103]
        distance = np.hypot(np.maximum(0., abs(x-51.)-35.), y-16.)
        self.plate = soft((16.55-distance)/1.15).astype('f')

    @staticmethod
    def ink(area):
        return np.clip((area[:, 44:124].min(2).astype('f')-132.)/86., 0., 1.)

    def locate(self, f):
        scan = np.pad(self.ink(f), ((15, 15), (0, 0)))
        match = cv.matchTemplate(scan, self.template, cv.TM_CCOEFF_NORMED)[:, 0]
        peaks = cv.dilate(match, np.ones((31, 1), 'u1'))[:, 0]
        return np.flatnonzero((match > .66) & (match == peaks))-21

    def frost(self, f):
        for y in self.locate(f):
            start, end = max(0, y), min(y+33, len(f))
            if end-start < 5:
                continue
            tile = f[start:end, 33:136]
            mask = self.plate[start-y:end-y]
            rgb = tile.astype('f')
            low = rgb.min(2)
            # White numerals never bleed into the tint.
            valid = mask*soft((148.-low)/48.)
            packed = cv.GaussianBlur(np.dstack((rgb*valid[..., None], valid)), (57, 57), 11.)
            material = packed[..., :3]/np.maximum(.01, packed[..., 3:])
            mix = (mask*soft((181.-low)/72.))[..., None]
            tile[:] = np.uint8(np.clip(rgb+(material-rgb)*mix+.5, 0., 255.))


def rows(f):
    return np.flatnonzero((f[:700, 50:490].min(2) > 188).mean(1) > .71)


class PixelBite(Bite):
    def __init__(self, code, src, count):
        super().__init__('Android')
        self.count = count
        self.base = src.frame(None, 123)
        self.bottom = int(rows(self.base)[-1]) + 1
        self.caption = self.base[self.bottom-96:self.bottom-2, 40:640, 1].copy()
        self.measure(src)
        self.lift, self.join = self.register(src)
        self.card(src)
        self.touch(code)
        self.counter(src)
        self.playing(src)
        strip = np.stack([src.frame(None, i)[STRIPS['Android']][:, :, 1] for i in range(count-1)])
        self.background = measure(strip, TOUCH['Android'])
        if self.background['status'] != 'ok':
            raise ValueError(('moving channel background', self.background))
        self.data = dict(underGlass=REVISION, card=list(self.rect), post=self.bottom, hidden=self.hidden,
                         lift=self.lift, join=self.join, travel=self.path[self.hidden[1]], counter=len(self.posts), background=self.background)
        print('native bite', code, self.data, flush=True)

    def measure(self, src):
        """Follow the post above the sticker while the row of the ad closes."""
        self.path, absent, offset = {}, [], 0.
        for i in range(114, 212):
            f = src.frame(None, i)
            top = self.bottom - 96 + int(round(offset))
            lane = f[top-8:top+94+60, 40:640, 1]
            match = cv.matchTemplate(lane, self.caption, cv.TM_CCOEFF_NORMED).ravel()
            k = int(match.argmax())
            if match[k] < .8:
                raise ValueError(('post beside the ad', i, float(match[k])))
            part = 0.
            if 0 < k < len(match)-1:
                a, b, c = match[k-1:k+2]
                part = .5*(a-c)/(a-2*b+c) if a-2*b+c < -1e-5 else 0.
            offset = int(round(offset)) + k - 8 + float(part)
            self.path[i] = offset
            y = self.bottom + int(round(offset))
            r, g, b = f[y+120:y+300, 90:330].astype('i2').transpose(2, 0, 1)
            if ((r > 190) & (g > 130) & (b < 120)).mean() < .2:
                absent.append(i)
        if not absent or absent != list(range(absent[0], absent[-1]+1)):
            raise ValueError(('sticker exposures', absent))
        if not (119 <= absent[0] <= 125 and 182 <= absent[-1] <= 208):
            raise ValueError(('sticker interval', absent[0], absent[-1]))
        self.hidden = [absent[0], absent[-1]]

    def register(self, src):
        """Seat the drawn sticker on the recorded one at both ends of the gap."""
        first, last = self.hidden
        loss = {}
        for lift in (-1.5, -1., -.5, 0., .5):
            total = 0.
            for shown, empty in ((first-1, first), (last+1, last)):
                live = src.frame(None, shown).astype('i2')
                drawn = src.frame(None, empty).copy()
                y = self.bottom+self.path[empty]-1.+lift
                self.actor(drawn, shown, y, full=True)
                area = np.s_[int(y)+20:int(y)+390, 10:440]
                total = max(total, float(np.abs(drawn[area].astype('i2')-live[area]).mean()))
            loss[lift] = total
        lift = min(loss, key=loss.get)
        if loss[lift] > 2.6:
            raise ValueError(('sticker join', loss))
        return lift, round(loss[lift], 2)

    def card(self, src):
        """Cut the ad out of the last frame that shows it. Its backdrop is known from the empty chat."""
        gone = next(i for i in range(120, 132) if not self.shown(src.frame(None, i)))
        self.close = gone
        shot = src.frame(None, gone-1)
        wall = src.frame(None, 170)
        delta = cv.absdiff(shot, wall).max(2)
        delta[:self.bottom+300] = 0
        delta[1016:] = 0
        mask = np.uint8((shot.min(2) > 188) & (delta > 24))
        shapes = cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]
        shape = max(shapes, key=cv.contourArea)
        x, y, w, h = cv.boundingRect(shape)
        if not (x < 24 and 470 < w < 690 and 180 < h < 380):
            raise ValueError(('sponsored card', x, y, w, h))
        x0, y0, x1, y1 = max(0, x-3), y-3, x+w+4, min(1016, y+h+4)
        matte = np.zeros((y1-y0, x1-x0), 'u1')
        cv.drawContours(matte, [shape], -1, 255, cv.FILLED, offset=(-x0, -y0))
        # The antialiased rim is a mix of white paper and the wallpaper.
        paper = shot[y0:y1, x0:x1].astype('f')
        back = wall[y0:y1, x0:x1].astype('f')
        reach = 255.-back
        rim = np.clip(((paper-back)*reach).sum(2)/np.maximum((reach*reach).sum(2), 1.), 0., 1.)
        core = cv.erode(matte, np.ones((5, 5), 'u1')) > 0
        near = cv.dilate(matte, np.ones((3, 3), 'u1')) > 0
        alpha = np.where(core, 1., np.where(near, rim, 0.)).astype('f')[..., None]
        self.ad = np.dstack((np.clip(paper-(1.-alpha)*back, 0., 255.), alpha))
        self.rect = x0, y0, x1-x0, y1-y0
        self.actions = np.s_[y0-2:y0+152, x1+2:min(780, x1+96)]
        self.buttons = shot[self.actions].copy()

    def shown(self, f):
        return (f[self.bottom+330:1000, 60:420].min(2) > 188).mean() > .3

    def touch(self, code):
        from common import engine
        from icons import taps
        tap = next(t for t in taps('Android', code, 'no_ads') if t.get('kind') == 'tap')
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'taps.json'
            path.write_text(json.dumps(dict(screen_width_pt=402, taps=[dict(kind='tap', t=2.05, x=tap['x'], y=tap['y'])])))
            self.ring = engine.Overlay(engine.load_taps(str(path), 402), engine.RING, SCALE, 0, 780, 1170)

    def counter(self, src):
        home = src.frame(None, 0)
        gap = np.flatnonzero(np.diff(np.flatnonzero((home[:990, 50:549].min(2) > 187).mean(1) > .57)) > 340)
        line = np.flatnonzero((home[:990, 50:549].min(2) > 187).mean(1) > .57)
        if len(gap) != 1:
            raise ValueError(('movie post', len(gap)))
        top = int(line[gap[0]]) + 1
        self.poster = home[top:top+356, 21:666].copy()
        # The votes of the poll above lead the movie into the frame.
        stamp = home[190:350, 40:560, 1]
        self.posts = {}
        for i in range(242, self.count):
            match = cv.matchTemplate(src.frame(None, i)[:1003, 40:560, 1], stamp, cv.TM_CCOEFF_NORMED).ravel()
            k = int(match.argmax())
            if match[k] > .97 and top+k-190+COUNTER[0].stop <= 1003:
                self.posts[i] = top+k-190
        if not self.posts or self.posts.get(self.count-2) != top:
            raise ValueError(('returning movie', self.posts.get(self.count-2), top))
        self.glass = Counters(home, top)

    def playing(self, src):
        """The second movie has to run under the bite. A player can stay on one picture in a whole take."""
        shots = [src.frame(None, i)[90:370, 60:600, 1].astype('i2') for i in (150, 165, 180, 200)]
        change = min(float(np.abs(b-a).mean()) for a, b in zip(shots, shots[1:]))
        if change < 4.:
            raise ValueError(('movie post', 'frozen', round(change, 2)))

    def __call__(self, i, f):
        first, last = self.hidden
        if first <= i <= last:
            point, cover = self.actor(f, i, self.bottom+self.path[i]-1.+self.lift, full=True)
            if i >= self.close:
                if i < 130:
                    blit(f[self.actions], self.buttons, float(soft((130.-i)/6.)))
                self.eat(f, i, point, cover)
        if i in self.posts:
            rows, cols = COUNTER
            y = self.posts[i]
            f[y+rows.start:y+rows.stop, 21+cols.start:21+cols.stop] = self.poster[COUNTER]
        self.glass.frost(f)
        self.ring.apply(i, f)
        return f
