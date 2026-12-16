"""Android Effects: register the live overlay separately from the native grid.

All typography and all taps come from this take. The two short intervals use
the TGS alpha at its recorded time, so that the list can move independently
of the hearts, champagne and confetti. Input is 780x1170 RGB at 60 Hz.
"""
from pathlib import Path

import cv2 as cv
import numpy as np
from rlottie_python import LottieAnimation

from android.effect_glass import _ease, _rounded

ART = Path(__file__).resolve().parents[2] / 'clips/effects/assets/emoji'
# The iOS picker accelerates into the swipe, then settles progressively.
# Map the measured travelled distance, not the animation's frame clock.
_TRAVEL = np.cumsum([0, 1, 3, 8, 15, 21, 26, 31, 30, 31, 32, 30, 31,
                     31, 31, 30, 30, 30, 28, 27, 27, 26, 25, 24, 22, 20,
                     19, 18, 17, 16, 14, 13, 11, 10, 9, 7, 6, 4, 5, 3, 3, 1, 1, 1])
SCROLL = np.rint(541 * _TRAVEL / _TRAVEL[-1]).astype('i')
# Preserve each distinct exposure through the final pixel of travel.
SCROLL[-4:] = [538, 539, 540, 541]
FIRST = 381
PANEL = np.s_[159:652, 153:735]
CLIP = _rounded(582, 493, 39)


def _blend(target, value, opacity):
    result = target + (value.astype('f') - target) * opacity[..., None]
    target[:] = np.rint(result).clip(0, 255).astype('u1')


class Front:
    """Register the selected effect on its own clock and translated draft."""
    def __init__(self, name, frame, index, phase):
        self.animation = LottieAnimation.from_tgs(str(ART / name / 'effect.tgs'))
        self.cache = {}
        guesses = []
        for tick in range(phase-3, phase+4):
            a = self.render(tick)[::4, ::4]
            mask = np.uint8(a[:, :, 3] > 232)
            err = cv.matchTemplate(frame[368:1120:4, 180::4], a[:, :, :3],
                                   cv.TM_SQDIFF, mask=mask)
            best, _, (_, y), _ = cv.minMaxLoc(err)
            guesses.append((best / max(mask.sum(), 1), tick, 368+4*y))
        _, tick, y = min(guesses)
        loss, self.y, tick = min((self.error(frame, yy, j), yy, j)
                                 for j in range(tick-1, tick+2)
                                 for yy in range(y-5, y+6))
        if loss > 19:
            raise ValueError(('Unregistered effect', name, loss, self.y, tick))
        self.start = index - tick
        self.cache.clear()

    def render(self, tick):
        if tick not in self.cache:
            self.cache[tick] = np.asarray(
                self.animation.render_pillow_frame(tick, width=600, height=600))
        return self.cache[tick]

    def error(self, frame, y, tick):
        art = self.render(tick)[::5, ::5]
        diff = cv.absdiff(frame[y:y+600:5, 180::5], art[:, :, :3])
        active = art[:, :, 3] > 236
        return float(np.minimum(diff[active], 80).mean()) if active.any() else 80.

    def layer(self, frame, i):
        tick = i - self.start
        # The AVD can begin loading a tick later than the touch event.
        if i < 291:
            # The chat moves down with each new line of draft. Track hearts
            # in the moving preview until it reaches its stationary position.
            art = self.render(tick)[::3, ::3]
            err = cv.matchTemplate(frame[202:1141:3, 180::3], art[:, :, :3],
                                   cv.TM_SQDIFF, mask=np.uint8(art[:, :, 3] > 232))
            y = int(np.argmin(err))*3+202
            _, self.y = min((self.error(frame, yy, tick), yy) for yy in range(y-3,y+4))
        score, matched = min((self.error(frame, self.y, j), j)
                             for j in range(tick-2, tick+3))
        if score > 24:
            raise ValueError(('Unregistered foreground', i, score, matched, self.y))
        self.cache = {j: v for j, v in self.cache.items() if j >= tick-2}
        return self.render(matched)[:652-self.y, :555]

    def over(self, paper, frame, i):
        layer = self.layer(frame, i)
        src = frame[self.y:652, 180:735]
        dst = paper[self.y-159:, 27:]
        # rlottie is premultiplied. Keep native video pixels in the opaque
        # interior; only recompute the subpixel edge against the new list.
        a = layer[:, :, 3].astype('f') / 255.
        base = layer[:, :, :3] + (1.-a[:, :, None]) * dst
        copy = _ease((a-.73)/.24)
        dst[:] = np.rint(base+(src-base)*copy[:, :, None]).clip(0, 255).astype('u1')


class Palette:
    def __init__(self, take, picker):
        from overlay import engine
        from grid14 import samples
        self.picker = picker
        taps = engine.load_taps(str(take.raw/'out/effects.android.en.taps.json'), 402)
        self.rings = engine.Overlay(taps, engine.RING, 780/402, 0, 780, 1170,
                                    log=lambda *args: None)
        self.hearts = Front('03', take.frame(290), 290, 139)
        self.bottle = Front('22', take.frame(394), 394, 63)
        # Read a fully populated pose before the next tap, without the
        # compositor's blue ring. Never transfer artwork between locales.
        cut = take.raw/'out/effects.android.en.cut.mov'
        cap = cv.VideoCapture(str(cut), cv.CAP_FFMPEG, [cv.CAP_PROP_N_THREADS, 1])
        try:
            cap.set(cv.CAP_PROP_POS_FRAMES, 317)
            ok, frame = cap.read()
            if not ok:
                raise ValueError(('Missing full native palette', take.code))
            self.open = cv.cvtColor(frame[PANEL], cv.COLOR_BGR2RGB)
        finally:
            cap.release()
        self.bottom = self._lower_rows(take, samples()['strip'])
        self.final = self._stationary(take)
        self.atlas = None

    def _lower_rows(self, take, reference):
        # Recover the final three emoji rows from this take. The historical
        # grid is for registration only: it has a clipped kiss and traces
        # of the bottle, so its pixels must not appear in the new swipe.
        target = reference[438:634, 20:572]
        lower = np.full((210, 560, 3), 253, 'u1')
        candidates = []
        for i, f in enumerate(take.stream(396, 402), 396):
            corr = cv.matchTemplate(f[158:536, 153:735], target, cv.TM_CCOEFF_NORMED)
            _, score, _, (x, y) = cv.minMaxLoc(corr)
            if score > .85 and abs(x-12) <= 1:
                candidates.append((score, i, y+158-438, f))
        for start, end in ((430, 504), (504, 640)):
            # Don't use an exposure intersecting the rounded corner, edge
            # fade or any part of the live TGS at this language's height.
            valid = [c for c in candidates if c[2]+start >= 192
                     and c[2]+end <= self.bottle.y]
            if not valid:
                raise ValueError(('Unexposed lower emoji row', take.code, start))
            _, _, y, frame = max(valid, key=lambda c: c[0])
            lower[start-430:end-430] = frame[y+start:y+end, 163:723]
        return lower

    def _stationary(self, take):
        # Each translated title is uncovered before the next tap. Recover
        # occluded areas from the same idle plate as the bubbles float by.
        n = np.zeros(CLIP.shape, 'f')
        total = np.zeros((*CLIP.shape, 3), 'f')
        for i, f in enumerate(take.stream(406, 439), 406):
            layer = self.bottle.layer(f, i)
            clear = np.ones(CLIP.shape, 'f')
            clear[self.bottle.y-159:, 27:] = cv.dilate(layer[:, :, 3], np.ones((7, 7), 'u1')) < 3
            if i in self.rings.states:
                y, x = np.ogrid[159:652,153:735]
                for cx, cy, ri, ro, opacity in self.rings.states[i]:
                    clear[np.abs(np.hypot(x-cx, y-cy)-(ri+ro)*.5) < (ro-ri)*.5+3.] = 0.
            total += f[PANEL] * clear[:, :, None]
            n += clear
        if (n[90:] == 0).any():
            raise ValueError(('Obscured sticker tray', take.code, (n[90:] == 0).sum()))
        self.bottle.cache.clear()
        return np.rint(total / np.maximum(1., n[:, :, None])).astype('u1')

    def _expand(self, i, f):
        p, bottom = self.picker.opening[i] if i < self.picker.opened else (1., 652)
        if p < .24:
            return
        # The AVD keeps unloaded rows at 23% opacity while the sheet is
        # expanding. Bind each loaded cell to its expanding native centre.
        # Replace a cell's exposure once, never crossfade two different sizes.
        roi = f[PANEL]
        y, x = np.ogrid[159:652, 153:735]
        rise = 1.-p
        # The thumb-down silhouette descends below the cell by up to 8 px
        # in the spring. Its bottom must clear the first new row even on
        # captures whose two rows rise at slightly different velocities.
        upper = 234.+rise*max(60.,self.picker.center-214.)
        hand_stop = 236.+rise*(self.picker.center-199.)
        ink = np.broadcast_to(_ease((y-upper+2.)/4.), CLIP.shape).copy()
        if p < .997:
            # Keep the native finger tip without holding a strip of the
            # partially decoded smile behind it. The latter has low chroma.
            r, g, b = cv.split(roi[:145, :154].astype('f'))
            finger = _ease((r-b-47.)/31.) * _ease((g-b-14.)/20.)
            stop = cv.dilate(finger, np.ones((3, 3), 'u1'))
            ink[:145, :154] *= 1.-stop*_ease((hand_stop+2.-y[:145])/4.)
        ink = np.maximum(ink, _ease((p-.48)/.23) * _ease((x-653.+22.*rise)/7.))
        # The right edge stays fixed, while top and bottom move and the
        # original round corners must remain transparent throughout.
        cap = np.maximum(0., np.maximum(y-bottom+41., 199.+37.*rise-y))
        corner = _ease((39.-np.hypot(np.maximum(0., x-695.),cap))/2.)
        ink = ink * _ease((bottom-y)/21.) * CLIP * corner * _ease((p-.24)/.21)
        if p >= .997:
            paper = self.open.copy()
        else:
            # The scale of the seven rows trails the rising sheet, while
            # their centres track its live horizontal and vertical spread.
            paper = np.full_like(self.open, 253)
            for r, delay in enumerate((.10, .08, .24, .39, .53, .68, .815)):
                u = float(np.clip((p-delay)/(.975-delay), 0., 1.))
                if not u:
                    continue
                scale = min(1., np.sqrt(u)*1.105)
                for c in range(7 if r == 0 else 0, 8):
                    v = 5+70*r
                    h = 10+70*c
                    ax = 45.+70*c-(6.+5.*c)*rise
                    ay = 40.+70*r+(max(62.,self.picker.center-213.)-5.*r)*rise
                    if r == 1 and c < 2:
                        ay = max(ay, hand_stop + 31.*scale - 157.)
                    w = int(round(70*scale))
                    l = max(0, int(round(ax-w/2)))
                    t = max(0, int(round(ay-w/2)))
                    if t >= 493 or w < 1:
                        continue
                    tile = cv.resize(self.open[v:v+70, h:h+70], (w, w),
                                     interpolation=cv.INTER_AREA)
                    paper[t:t+w, l:l+w] = tile[:493-t, :582-l]
        self.hearts.over(paper, f, i)
        self._ring(i, paper)
        _blend(roi, paper, ink)

    def _ring(self, i, paper):
        if i in self.rings.states:
            canvas = np.zeros((1170, 780, 3), 'u1')
            canvas[PANEL] = paper
            self.rings.apply(i, canvas)
            paper[:] = canvas[PANEL]

    def _swipe(self, i, f):
        dy = int(SCROLL[i-FIRST])
        if self.atlas is None:
            # Join between rows on unprinted paper. Keep the selected bottle
            # and the optically corrected hands from the current edit.
            self.atlas = np.full((493+541, 582, 3), 253, 'u1')
            self.atlas[:235] = f[PANEL][:235]
            self.atlas[235:421] = self.open[235:421]
            self.atlas[421:631, 10:570] = self.bottom
            self.atlas[631:] = self.final[90:]
        if dy == 0 or dy == 541:
            return
        paper = self.atlas[dy:dy+493].copy()
        # Native edge fade belongs to the scrolling emoji grid, not to the
        # lower sheet of stickers when it reaches its stationary position.
        y = np.arange(493, dtype='f')[:, None]
        fade = _ease((y-442.)/48.) * _ease((541-dy)/64.)
        _blend(paper, np.full_like(paper, 253), fade)
        self.bottle.over(paper, f, i)
        self._ring(i, paper)
        _blend(f[PANEL], paper, CLIP)

    def apply(self, i, f):
        if 266 <= i <= 311:
            self._expand(i, f)
        if FIRST <= i < FIRST+len(SCROLL):
            self._swipe(i, f)
        return f
