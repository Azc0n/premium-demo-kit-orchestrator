"""Register the closing emoji sheet and the system keyboard to one input bar."""
import cv2 as cv
import numpy as np


class Keyboard:
    revision = 'linked-picker-v1'

    def __init__(self, src):
        # UIKit and Telegram animate in separate windows. The final keyboard
        # in a take can still show the old picker through its glass. The
        # first frame of the loop has this exact keyboard over clean wallpaper.
        keys = src.frame(None, 0)
        # Use the last resting input, before the native toggle stretches
        # its glass and temporarily shifts the localized placeholder.
        emoji = src.frame(None, 404)
        # Some locales have an additional row of keys. Measure the top lip
        # on both surfaces, preserving the native gap below the composer.
        def lip(frame, lo):
            rows = frame[lo:lo+24, 230:565].mean((1, 2))
            return lo + int(np.diff(rows).argmax())
        self.start = lip(emoji, 507)
        self.end = lip(keys, 570)
        if not 518 <= self.start <= 520 or not 574 <= self.end <= 586:
            raise ValueError(('Unregistered keyboard', src.path, self.start, self.end))
        self.pin = emoji[self.start-90:self.start-20, 24:76, 1].copy()
        self.tray = src.frame(None, 410)[self.start:].copy()
        self.deck = keys[self.end:].copy()
        self.up = emoji[self.start-100:self.start].copy()
        self.down = keys[self.end-100:self.end].copy()
        # The glyphs on the two right-hand controls change with the input
        # mode. Fade each to its own glass before showing its replacement.
        self.neutral = []
        for pose in (self.up, self.down):
            patch = pose[:, 580:]
            mask = np.zeros(patch.shape[:2], 'u1')
            cv.rectangle(mask, (23, 24), (83, 70), 255, -1)
            cv.ellipse(mask, (146, 47), (26, 29), 0, 0, 360, 255, -1)
            self.neutral.append(cv.inpaint(patch, mask, 3, cv.INPAINT_TELEA))
        self.begin = None
        self.previous = self.start
        y, x = np.ogrid[:55, :780]
        r = np.hypot(np.maximum(0, 51-y), np.maximum(0, 50-np.minimum(x, 779-x)))
        self.corners = np.clip(r-49., 0., 1.).astype('f')

    def paint(self, i, f):
        if not 405 <= i < 445:
            return
        # Track the paperclip in this exposure. The chat and the paperclip
        # move together even if the keyboard opened a few refreshes late.
        start = self.start-93
        scores = cv.matchTemplate(f[start:self.end-16, 24:76, 1], self.pin, cv.TM_CCOEFF_NORMED)
        if scores.max() < .85:
            raise ValueError(('Missing paperclip', i, scores.max()))
        # Coalesced refreshes in the accelerated takes can otherwise jump
        # the controls by more than a quarter of their height in one tick.
        top = min(self.end, self.previous+14, max(self.previous, start+int(scores.argmax())+90))
        self.previous = top
        if top > self.start and self.begin is None:
            self.begin = i
        if self.begin is None and i >= 419:
            raise ValueError('Missing keyboard transition')
        # Keep the two native input states registered at the same baseline,
        # including the shadow and gutter. The incoming messages above stay live.
        p = (top-self.start)/(self.end-self.start)
        t = p*p*(3.-2.*p)
        bar = cv.addWeighted(self.up, 1.-t, self.down, t, 0.)
        if 0. < t < 1.:
            blank = cv.addWeighted(self.neutral[0], 1.-t, self.neutral[1], t, 0.)
            glyph = self.up if t < .5 else self.down
            k = abs(1.-2.*t)
            bar[:, 580:] = cv.addWeighted(blank, 1.-k, glyph[:, 580:], k, 0.)
        # Above the original picker lip the moving chat remains available
        # through the native glass. Retain it as the loop scrolls back, with
        # a feather that finishes before the first contaminated scanline.
        if t > .90:
            h = self.start-(top-100)
            ramp = np.clip((h-1-np.arange(h, dtype='f'))/15., 0., 1.)
            fade = np.clip((580.-np.arange(580, dtype='f'))/90., 0., 1.)
            a = ramp[:,None] * fade[None,:] * min(1., (t-.90)*10.)
            cv.blendLinear(f[top-100:self.start, :580], bar[:h, :580],
                           a, 1.-a, bar[:h, :580])
        f[top-100:top] = bar
        if i <= 410:
            return
        elapsed = 0 if self.begin is None else i-self.begin+1
        q = min(1., elapsed/18.)
        visible = max(self.end-top, round((len(f)-top)*(1.-q)**4*(1.+4.*q)))
        edge = top+visible
        f[top:edge] = self.tray[:visible]
        if edge < len(f):
            # Reveal the clean key deck in front of the retreating picker.
            # As their top edges meet, return to the real wallpaper in both
            # rounded corners, leaving no coloured dots under the keys.
            n = min(55, len(f)-edge)
            a = self.corners[:n]*min(1., visible/55.)
            cv.blendLinear(self.tray[visible:visible+n], self.deck[:n],
                           a, 1.-a, f[edge:edge+n])
            f[edge+n:] = self.deck[n:len(f)-edge]


def current_keyboard(meta):
    notes = meta.get('notes')
    return (isinstance(notes, dict) and
            notes.get('registration', {}).get('keyboard') == Keyboard.revision)
