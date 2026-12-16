"""Use the localized native theme selector between the profile and Photos."""
import json

import cv2 as cv
import numpy as np

from accelerate import decode


def ease(x):
    p = max(0., min(1., x))
    return p*p*(3.-2.*p)


def record(root):
    # The client rebuilds its navigation view on selection. Use the settled
    # palette on each side, including the translucent navigation controls.
    # All the labels, themes and animation poses come from this same locale.
    source = root.parent / 'plate' / 'wallpapers'
    mapping = json.loads((source / 'samples.json').read_text())['mapping']
    times = [*range(189, 214), 231, 240, 288, 300]
    path = source / 'take.raw.mp4'
    poses = {}
    colors = []
    for t, image in zip(times, decode(path, [mapping[i] for i in times], 'top')):
        if t >= 231:
            colors.append(image)
            continue
        # Lock the two native cards to the visible centres. The scripted
        # recording also scrolls to the end of the shelf, which would move
        # the house offscreen before the second touch.
        r, g, b = image[778:985].astype('i').transpose(2, 0, 1)
        outline = (r > 81) & (r < 157) & (b > 184) & (g < 124) & (b-r > 70)
        edge = np.flatnonzero(outline.sum(0) > 110)
        if not len(edge) or not 154 <= np.ptp(edge) <= 159:
            continue
        center = int((edge[0]+edge[-1]+1)//2)
        if not 266 <= center <= 570:
            continue
        pair = image[772:995, center-260:center+85].copy()
        # Choose the original real exposures by the growth of the heart,
        # independent of when the simulator delivered a refresh.
        r, g, b = pair[90:205, 204:308].astype('i').transpose(2, 0, 1)
        size = int(((r > 102) & (b > 159) & (r-g > 46) & (b-g > 72)).sum())
        poses[size] = pair
    def warmth(f):
        r, g, _ = f[320:400, 697:758].mean((0, 1))
        return r-g
    pink = max(colors[:2], key=warmth)
    green = min(colors[2:], key=warmth)
    if warmth(pink) < 29 or warmth(green) > -26 or len(poses) < 4:
        raise ValueError(('Incomplete theme recording', root, warmth(pink), warmth(green), len(poses)))
    return green, pink, poses


def menu(frame, purple, offset, active, poses, phase):
    # Use the white gaps to reserve space for the complete last bubble.
    # Move each native control as a unit. Keep the entire title of the
    # Photos button even in languages using all of its available width.
    sheet = frame[635:].copy()
    sheet[132:] = frame[1002, 13]
    sheet[:4, 68:-68] = frame[1002, 13]
    y = 137-round(13*offset)
    sheet[y:y+223] = frame[772:995]
    if phase > 0:
        size = min(poses) + phase*(max(poses)-min(poses))
        pair = poses[min(poses, key=lambda n: abs(n-size))]
        sheet[y:y+223, 305:650] = pair
    y = 373-round(25*offset)
    h = len(sheet)-y
    h = min(h, 162)
    sheet[y:y+h] = cv.addWeighted(frame[1008:1008+h], 1.-active,
                                 purple[1008:1008+h], active, 0.)
    return sheet


def put(image, sheet, top):
    region = image[top:]
    source = sheet[:len(region)]
    # The native sheet has continuous corners. Do not transplant the
    # wallpaper captured outside them over the other theme's live pixels.
    yy, xx = np.ogrid[:67, :780]
    edge = np.minimum(xx, 779-xx)
    alpha = np.clip((source[:67].min(2).astype('f')-209.)/39., 0., 1.)
    alpha[(edge > 68) | (yy > 52) | ((edge > 21) & (yy > 18))] = 1.
    # Only the right corner is backed by wallpaper in the native
    # exposure. The opposite corner is over a white incoming bubble.
    alpha[:, :70] = alpha[:, -70:][:, ::-1]
    corner = (yy < 26) | (xx[:, :70] < 25)
    left = source[:67, :70]
    left[corner] = source[:67, -70:][:, ::-1][corner]
    region[67:] = source[67:]
    cv.blendLinear(source[:67], region[:67], alpha, 1.-alpha, region[:67])


class Preview:
    def __init__(self, root, seq, shift):
        self.seq = seq
        self.shift = shift
        self.green, self.pink, self.poses = record(root)
        # Use the common green header and apply the palette difference.
        # The additional recording can have an earlier timestamp. Never
        # cross-fade two different sets of text or minute digits.
        self.base = seq[192]
        # The glass may complete the last 1–2 px of its entrance while
        # the theme changes. Register the new foreground to the original
        # letter baselines instead of fading two baselines together.
        def ink(f):
            return f[:, :, 2].astype('f')-f[:, :, 0]
        stamp = ink(self.base[1044:1106, 67:713])
        offsets = cv.matchTemplate(ink(self.pink[1038:1112, 67:713]), stamp,
                                   cv.TM_CCOEFF_NORMED)
        dy = int(offsets.argmax())-6
        if offsets.max() < .83:
            raise ValueError(('Theme action label differs', root, offsets.max()))
        if dy:
            self.pink[1008:] = np.roll(self.pink[1008:], -dy, axis=0)
        self.chat = self.base.copy()
        self.chat[574:] = seq[163+shift][574:]
        # Register the live vertical velocity on the last two recorded
        # positions. Rendering against a single hard-coded entrance frame
        # would jump ahead on a slower simulator.
        stamp = self.base[651:760, 645:765, 1]
        def top(j):
            match = cv.matchTemplate(seq[j+shift][635:, 645:765, 1], stamp,
                                     cv.TM_CCOEFF_NORMED)
            if match.max() < .68:
                raise ValueError(('Missing theme sheet', root, j, match.max()))
            return 619 + int(match.argmax())
        start = top(164)
        self.remain = max(1., start-674.)
        self.power = float(np.clip((top(163)-start)*11./self.remain, 2., 4.))
        print('Theme pickup', start, round(self.power, 2), flush=True)
        delta = cv.subtract(self.pink[:635], self.green[:635], dtype=cv.CV_16S)
        self.changed = self.chat.copy()
        self.changed[:635] = cv.add(self.chat[:635], delta, dtype=cv.CV_8U)
        # The final few pixels under the last bubble were occluded in the
        # selector exposure. Extend only the wallpaper colour difference.
        below = self.chat[606:743]
        r, g, b = below.astype('f').transpose(2, 0, 1)
        wall = np.clip((g-r-3.)/15., 0., 1.) * np.clip((g-b-4.)/15., 0., 1.)
        left, right = (np.median(delta[560:604, x], axis=(0, 1))
                       for x in (slice(0, 11), slice(720, 780)))
        tint = np.linspace(left, right, 780, dtype='f')
        continuation = np.clip(below + wall[..., None]*tint, 0, 255).astype('u1')
        mix = np.broadcast_to(np.clip(np.arange(len(below), dtype='f')/26., 0., 1.)[:, None], wall.shape)
        target = self.changed[606:743]
        cv.blendLinear(continuation, target, mix, 1.-mix, target)
        self.hold = self.chat.copy()

        put(self.hold, menu(self.base, self.pink, 1., 0., self.poses, 0.), 674)

    def render(self, i):
        if i < 165:
            return self.seq[i+self.shift].copy()
        if i >= 222:
            return self.hold.copy()
        entrance = 1.-(max(0., (175-i)/11.))**2
        active = ease((i-180)/14.)*ease((222-i)/16.)
        phase = ease((i-179)/10.)*ease((216-i)/10.)
        f = cv.addWeighted(self.chat, 1.-active, self.changed, active, 0.)
        put(f, menu(self.base, self.pink, entrance, active, self.poses, phase),
            674+round(self.remain*max(0., (175-i)/11.)**self.power))
        return f


def register_taps(overlay):
    # Maintain a single finger. On the two fast consecutive touches the
    # long default approach would start over the previous, still moving
    # controller. Sample the same approach and release at a shorter pace.
    taps = (180, 206, 232, 266)
    centers = {tap.frame: (tap.x_pt*(780/402), tap.y_pt*(780/402))
               for tap in overlay.taps if tap.frame in taps}
    source = overlay.states
    updated = {}
    for i, rings in source.items():
        for state in rings:
            if state[:2] in centers.values():
                continue
            updated.setdefault(i, []).append(state)
    for t in taps:
        before, after = (15, 10) if t != 266 else (23, 16)
        x, y = centers[t]
        for k in range(-before, after+1):
            u = k*27/before if k < 0 else k*16/after
            l, r = int(np.floor(u)), int(np.ceil(u))
            def sample(step):
                return next(s for s in source[t+step] if s[:2] == (x, y))
            state = tuple(a+(b-a)*(u-l) for a, b in zip(sample(l), sample(r)))
            updated.setdefault(t+k, []).append(state)
    overlay.states = updated
