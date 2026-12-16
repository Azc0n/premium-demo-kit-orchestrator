"""Recover the Android download list between its recorded crop and the header.

The AVD clips the whole RecyclerView at 109dp (y=211). The control silhouettes
end around y=200. Reveal only the missing foreground, registered to the current
exposure from this take. The controls, wallpaper and list below stay stationary
relative to their native frames. All coordinates refer to the 780px export.
"""
import cv2 as cv
import numpy as np


def displacement(previous, current):
    # Subpixel vertical registration of the two AVD scrolls. Ignore the
    # bottom of the list where the next video enters the viewport.
    a = previous[220:868, 32:749:4, 1]
    b = current[220:768, 32:749:4, 1]
    scores = cv.matchTemplate(a, b, cv.TM_CCOEFF_NORMED).ravel()
    peak = int(scores.argmax())
    distance = float(peak)
    if 0 < peak < len(scores)-1:
        left, mid, right = map(float, scores[peak-1:peak+2])
        distance += (right-left) / max(1.e-9, 2.*(2.*mid-left-right))
    return distance, float(scores[peak])


def ticks(crop):
    r, g, b = crop.astype('f').transpose(2, 0, 1)
    return np.maximum(b-g + (b-r)*.1, 0.)


class HeaderEdge:
    def __init__(self, take):
        self.history = []
        # During the gap between the reply and the speedometer, the real
        # native wallpaper is exposed even in the three rows left over
        # from the preceding post at the loop seam.
        self.dial = take.frame(288)
        clean = min((self.dial, take.frame(289), take.frame(287)),
                    key=lambda f: int((f[210:216, :, 0] > 155).sum()))
        self.gap = clean[210:216].copy()
        if (self.gap[:, :, 0] > 155).sum() > 4:
            raise ValueError(('Missing gap behind download list', take.code))
        self.scale = ticks(self.dial[215:360, 395:503])
        y, x = np.ogrid[186:217, :780]
        dx = np.minimum(np.minimum(abs(x-56.), abs(x-724.)),
                        np.maximum(abs(x-389.5)-232., 0.))
        # Keep the native rounded button shadows, back, avatar and menu.
        self.y = y
        self.alpha = np.clip((np.hypot(dx, y-155.)-45.)/2., 0., 1.)
        self.alpha *= np.clip((y-188.)/14., 0., 1.) * np.clip((216.-y)/3., 0., 1.)

    def draw(self, i, frame):
        if i < 270 or i >= 532:
            if i == 269:
                self.history = [frame[:868].copy()]
            if (frame[212:215, :, 0] > 180).sum() > 300 or i == 269:
                frame[210:216] = self.gap
            return
        raw = frame[:868].copy()
        dial = 290 <= i <= 507
        if dial:
            # During the hold the list is at rest, but the speedometer
            # needle still moves. Use the captured scale alone, matched
            # on the blue arc that is visible in both exposures.
            part = ticks(frame[215:252, 395:503])
            if part.max() < 35.:
                return
            fit = cv.matchTemplate(self.scale, part, cv.TM_CCOEFF_NORMED)
            dy = float(fit.argmax())
            if fit.max() < .86:
                raise ValueError(('Speedometer registration', i, float(fit.max())))
            source = self.dial
            if i == 507:
                self.history = [raw]
        else:
            for source in reversed(self.history):
                dy, confidence = displacement(source, raw)
                if dy >= 23. or confidence < .85:
                    break
            if confidence < .85 or dy < 5.:
                raise ValueError(('Download list registration', i, dy, confidence))
            self.history = [*self.history[-2:], raw]
        # Register the same exposure across the old boundary. Never
        # repeat its last scanline or time-warp the actual list.
        patch = cv.warpAffine(source, np.float32([[1,0,0], [0,1,-dy-186.]]),
                              (780,43), flags=cv.INTER_LINEAR)
        if dial:
            mask = np.uint8(ticks(patch) > 24.)
            mask[:, :391] = mask[:, 686:] = 0
            mask = cv.dilate(mask, np.ones((3, 3), 'u1'))
        else:
            r, g, b = patch.astype('i2').transpose(2, 0, 1)
            mask = np.uint8((r>165) | (r<54) | (g<122) | (b<95))
            mask = cv.morphologyEx(mask, cv.MORPH_CLOSE, np.ones((7, 7), 'u1'))
            mask = cv.dilate(mask, np.ones((3, 3), 'u1'))
        alpha = mask[:31] * self.alpha * np.clip((self.y+dy-212.)/3., 0., 1.)
        dst = frame[186:217]
        dst[:] = np.uint8(.5+dst+(patch[:31].astype('f')-dst)*alpha[...,None])
