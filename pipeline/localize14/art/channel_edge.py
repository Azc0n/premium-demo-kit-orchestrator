"""Extend the registered channel list through the two floating controls.

The source under a button is already composited. Use the same post while it
is in the clear, with the measured scroll displacement of this exact take.
The wallpaper, buttons and system gesture indicator stay in screen space.
"""
import hashlib

import cv2 as cv
import numpy as np


def ease(x):
    x = np.clip(x, 0., 1.)
    return x * x * (3. - 2. * x)


def continuation(images, path, i, wall, anchor=None, *, caption=False):
    # The exposed list ends just before the baked-in toolbar. Near the
    # sponsored hold, only the ad remains and there is no following item.
    top = 952
    shot = images[i]
    # Register the overhanging caption against one static post exposure.
    # Matching each animated duck frame independently moves the baseline
    # even while the surrounding list is at rest.
    ref = i if anchor is None else anchor
    j = int(np.searchsorted(path, path[ref] + 224))
    j = max(i, min(len(images) - 1, j))
    shift = int(path[j] - path[ref])
    if shift <= 0:
        result = wall[top:].copy()
        result[:1013-top] = shot[top:1013]
        return result
    future = images[j]
    # Match the shared, visible rows. Two anti-aliased scroll steps can
    # differ by a fraction of a pixel even when both timestamps are exact.
    if caption:
        # The iOS movie ends just above this join. Its independent clock
        # gives a convincing but false match, splicing two baselines into
        # the first line. Register only the exposed ink of the caption.
        shift -= int(path[i] - path[ref])
        line = shot[top:995, 32:634, 1]
        band = future[top-shift-8:995-shift+8, 32:634, 1]
        scores = cv.matchTemplate(band, line, cv.TM_CCOEFF_NORMED)
        correction = 8 - int(scores.argmax())
        if float(scores.max()) > .90 and abs(correction) < 8:
            shift += correction
    else:
        lo = max(0, 721 - shift - 18)
        hi = min(998, 953 - shift + 18)
        roi = np.s_[:, 30:610:3, 1]
        scores = cv.matchTemplate(future[lo:hi][roi], images[ref][721:953][roi],
                                  cv.TM_CCOEFF_NORMED)
        peak = int(scores.argmax())
        measured = 721 - lo - peak
        if float(scores.max()) > .65 and abs(measured - shift) < 12:
            shift = measured
        shift -= int(path[i] - path[ref])
    # A fixed seam can cross a moving glyph. Put the join where both
    # observations agree, retaining one uninterrupted copy of each line.
    height = min(1170, 1013 + shift) - top
    strip = future[top-shift:top-shift+height]
    below = wall[top:].copy()
    below[:height] = strip
    delta = cv.absdiff(shot[top:995], below[:995-top]).mean((1, 2))
    seam = int(np.argmin(np.convolve(delta, np.ones(7), mode='valid'))) + 3
    k = np.arange(len(below), dtype='f')[:, None]
    # Embedded gameplay is animated independently of the scrolling
    # message. Keep its real exposure down to the lip of the control.
    # A quiet-row splice here would cut across different movie phases.
    if np.median(delta) > 12.:
        ramp = ease((k-5.) / 48.)
    else:
        ramp = ease((k-seam+3.) / 6.)
    live = np.broadcast_to(ramp, below.shape[:2])
    return cv.blendLinear(below, shot[top:], live.copy(), (1.-live).copy())


class VideoClock:
    """Keep the two native movie counters legible through list movement."""
    def __init__(self, image):
        from gameplay import boundary
        y = boundary(image, 556)
        if y is None:
            raise ValueError('Missing Android video counter')
        # The first frame supplies the localized numerals and mute glyph.
        # Registration is independent of both the poll's line wrapping and
        # the time remaining. Two counters can be visible at once.
        self.template = self.ink(image[y+14:y+36])
        yy, xx = np.ogrid[:33, :103]
        distance = np.hypot(np.maximum(0., abs(xx-51.)-35.), yy-16.)
        self.plate = ease((16.55-distance)/1.15).astype('f')

    @staticmethod
    def ink(rows):
        return np.clip((rows[:, 44:124].min(2).astype('f')-132.)/86., 0., 1.)

    def locate(self, image):
        scan = np.pad(self.ink(image), ((15, 15), (0, 0)))
        match = cv.matchTemplate(scan, self.template, cv.TM_CCOEFF_NORMED)[:, 0]
        peaks = cv.dilate(match, np.ones((31, 1), 'u1'))[:, 0]
        return np.flatnonzero((match > .66) & (match == peaks))-21

    def frost(self, image):
        for y in self.locate(image):
            start, end = max(0, y), min(y+33, len(image))
            if end-start < 5:
                continue
            tile = image[start:end, 33:136]
            mask = self.plate[start-y:end-y]
            rgb = tile.astype('f')
            low = rgb.min(2)
            # Normalized convolution only within the dark native material.
            # White numerals never bleed into the tint, even when the timer
            # changes from 0:01 to 0:00 or exits through the upper edge.
            valid = mask*ease((148.-low)/48.)
            packed = np.dstack((rgb*valid[:, :, None], valid))
            filtered = cv.GaussianBlur(packed, (57, 57), 11.)
            material = filtered[:, :, :3]/np.maximum(.01, filtered[:, :, 3:])
            mix = (mask*ease((181.-low)/72.))[:, :, None]
            tile[:] = np.uint8(np.clip(rgb+(material-rgb)*mix+.5, 0., 255.))


class Toolbar:
    def __init__(self, effect):
        self.wall = effect.wall[952:]
        self.ios = effect.ios
        self.pending = []
        self.surfaces = []
        self.exposures = {}
        self.gutter = 983 - 952
        y = np.arange(952, 1170, dtype='f')[:, None]
        lip = 1037 if self.ios else 1019
        # Match the native direction of the wallpaper tint. The text is
        # still visible at the upper edge, and behind the floating buttons.
        self.dim = np.broadcast_to(.87 * ease((y-lip+44.)/148.),
                                   self.wall.shape[:2]).copy()
        if not self.ios:
            self.plate = effect.barplate.copy()
            self.controls = effect.bar.astype('f')
            self.tint = ease((self.plate.min(2).astype('f') - 163.)/60.)
            self.tint[139:] = 0.  # Android gesture bar is fixed opaque ink

    def compose(self, image, moving):
        field = cv.blendLinear(self.wall, moving, self.dim, 1.-self.dim)
        if self.ios:
            # All type, glass and shadows are composed by UIKit in one pass.
            # Reuse an exposure only for a byte-identical static background.
            key = hashlib.sha256(field).digest()
            if key not in self.exposures:
                self.exposures[key] = len(self.surfaces)
                self.surfaces.append(field)
            self.pending.append((image, self.exposures[key]))
            return
        out = image.copy()
        under = field[self.gutter:]
        # Only the inside of the translucent material transmits a little
        # of the current scene colour. Do not blur the exposed chat.
        colour = cv.resize(under.astype('f')-self.wall[self.gutter:], (78, 18),
                           interpolation=cv.INTER_AREA)
        residual = cv.resize(colour, (780, len(under)), interpolation=cv.INTER_LINEAR)
        glass = np.clip(self.plate+.125*residual*self.tint[:, :, None]+.5, 0, 255).astype('u1')
        field[self.gutter:] = cv.blendLinear(glass, under, self.controls, 1.-self.controls)
        out[952:] = field
        return out


def baseline(shots, path, start, effect):
    # Track the *same* line of localized type from the still into each
    # scroll. The game, sticker and poll all have independent clocks.
    end = (318 if effect.ios else 285) + effect.dy
    stamp = shots[111][end-94:end-2, 40:541, 1]

    def locate(tick):
        scores = cv.matchTemplate(shots[tick][:1001, 40:541, 1], stamp, cv.TM_CCOEFF_NORMED)
        return int(scores.argmax())+94 if scores.max() > .60 else None

    travel = (path[-1]-path[start:]).astype(int)
    arrival = end + travel
    anchor = int(np.argmin(abs(arrival-901)))
    y = locate(anchor)
    if y is None or abs(y-arrival[anchor]) > 32:
        raise ValueError(('unregistered game caption', anchor, y, arrival[anchor]))
    arrival += y-arrival[anchor]
    for tick in range(anchor, 114):
        actual = locate(tick)
        if actual is not None and abs(actual-arrival[tick]) < 18:
            arrival[tick] = actual
    last = locate(225)
    if last is None:
        raise ValueError('missing caption at end of bite')
    return arrival, last


def incoming(out, tick, y, effect):
    # Use the real media frame even for the portion that was behind the
    # toolbar. Adjacent list exposures have a different movie timestamp.
    game = effect.game
    bottom = y - len(effect.cap)
    top = bottom-game.h2
    height = len(out)
    lo, hi = max(0, top), min(height, bottom)
    if hi > lo:
        out[lo:hi, game.left2:game.right2] = game.picture(tick)[lo-top:hi-top]
    if bottom >= height:
        return
    out[bottom:] = effect.wall[bottom:]
    stop = min(y, height)
    out[bottom:stop, :effect.cap.shape[1]] = effect.cap[:stop-bottom]
    if y-96 < stop:
        out[y-96:stop, 670:] = effect.stop[effect.post-96:effect.post+stop-y, 670:]
    # One TGS pose per frame, down to the actual display edge.
    effect.actor(out, tick, y-1., full=True)
    top = y + effect.card_gap-4
    if top >= height:
        return
    x, _, w, h = effect.rect
    n = min(h, height-top)
    a = effect.ad[:n, :, 3:4]
    crop = out[top:top+n, x:x+w]
    offset = effect.card_y-4
    crop[:] = np.uint8(.5 + crop*(1.-a) + effect.plate[offset:offset+n, x:x+w]*a)
    n = min(152, height-top)
    out[top:top+n, effect.actions] = effect.plate[offset:offset+n, effect.actions]


def through_glass(frames, effect):
    from scroll import trajectory
    shots = list(frames)
    split = 225
    start = len(shots)-split
    sweep = shots[split:] + shots[:115]
    path = np.maximum.accumulate(trajectory(sweep))
    arrival, last = baseline(shots, path, start, effect)
    toolbar = Toolbar(effect)
    # The first native iOS exposure still has the bottom arc of the
    # preceding share action above the poll. This arc must not travel
    # back onto the display with the poll when the loop closes.
    if effect.ios:
        from poll_loop import first_row
        for shot in shots[:96]:
            top = first_row(shot)
            if top < 4:
                break
            shot[:top-2] = effect.wall[:top-2]
    home = shots[0].copy()
    home[952:] = continuation(sweep, path, start, effect.wall, caption=effect.ios)
    clock = None if effect.ios else VideoClock(home)
    change = cv.absdiff(home, effect.wall).max(2)
    mask = cv.dilate(np.uint8(change > 27), np.ones((5, 5), 'u1'))
    matte = cv.GaussianBlur(mask.astype('f'), (5, 5), .8)
    # The first scanlines of the native viewport can still contain
    # subpixel residue of the preceding post. The moving layer starts
    # with the rounded poll itself, including the antialiased outline.
    from poll_loop import first_row
    matte[:max(0, first_row(home)-1)] = 0.
    # The poll returns with the first movie poster. Sampling a future
    # frame of that movie would make its logo flash just before the loop.
    gap = 390 if effect.ios else 412
    for tick, shot in enumerate(shots):
        out = shot.copy()
        if tick < 114:
            travel = path[start+tick] - path[start]
            anchor = start if effect.ios and travel < 58 else None
            out[952:] = continuation(sweep, path, start+tick, effect.wall, anchor,
                                     caption=effect.ios and travel < 145)
            incoming(out, tick, int(arrival[tick]), effect)
            if tick >= 96:
                effect.ring.apply(tick, out)
        elif tick < split:
            out[1013:] = effect.wall[1013:]
        else:
            i = tick-split
            distance = int(path[start]-path[i])
            y = last-int(path[i])
            # Keep at least one message gap between the trailing sticker
            # and the next poll, even with a short RTL poll. Converge to
            # the opening pose only after the last part of the duck exits.
            y -= round(max(0, last+gap-int(path[start])) * ease((100.-y)/472.))
            out[max(0, y):] = effect.wall[max(0, y):]
            effect.actor(out, tick, y-1., full=True)
            offset = max(distance, y+gap) + round(199.*(1.-ease(i/13.)))
            if not offset:
                out = home
            elif offset < len(out):
                a = matte[:-offset]
                out[offset:] = cv.blendLinear(home[:-offset], out[offset:], a, 1.-a)
        if clock is not None:
            if out is home:
                out = home.copy()
            clock.frost(out)
        finished = toolbar.compose(out, out[952:])
        if not effect.ios:
            yield finished
    if effect.ios:
        from channel_glass import render
        glass = []
        render(toolbar.surfaces, effect.language, glass)
        if len(glass) != len(toolbar.surfaces):
            raise RuntimeError('Incomplete UIKit channel recording')
        effect.data['glassExposures'] = len(glass)
        # Keep the unresampled post above the shadow of the controls.
        alpha = ease((np.arange(218,dtype='f')-47.)/26.)[:,None]
        alpha = np.broadcast_to(alpha,(218,780)).copy()
        for image, k in toolbar.pending:
            result = image.copy()
            result[952:] = cv.blendLinear(glass[k], toolbar.surfaces[k], alpha, 1.-alpha)
            yield result
    effect.data['pollStart'] = first_row(home)-1
    effect.data['underGlass'] = 'native-channel-glass-7' if effect.ios else 'registered-list-5-clock'
