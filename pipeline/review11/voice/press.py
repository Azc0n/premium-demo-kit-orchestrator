"""Play the original MINI press in place on both native reaction buttons."""
from pathlib import Path
import hashlib
import os

import cv2 as cv
import numpy as np
from rlottie_python import LottieAnimation


ROOT = Path(__file__).resolve().parents[3]
TGS = ROOT / 'pipeline/localize14/bootstrap/thumb-press.tgs'
DIGEST = '57087a6603baa47b6c33c53098b7041d232376a251a7c307b113d926f50326ec'
START = 544


def smooth(x):
    u = np.clip(x, 0., 1.)
    return u * u * (3. - 2. * u)


def mix(dst, src, fraction):
    t = np.asarray(fraction, dtype=np.float32)[..., None]
    dst[:] = np.uint8(np.clip(.5 + dst + (src.astype('f') - dst) * t, 0., 255.))


class Press:
    def __init__(self, source, ios):
        path = Path(os.getenv('MINI_THUMB_TGS', TGS))
        if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
            raise ValueError(f'Expected MINI thumbs-up press in {path}')
        self.lottie = LottieAnimation.from_tgs(str(path))
        assert self.lottie.lottie_animation_get_totalframe() in (61, 62)
        assert self.lottie.lottie_animation_get_framerate() == 60
        self.scale = source.shape[1] / 780.
        # Use the glass button and its avatar *after* the reaction settled.
        # Clear the static placeholder only. The chip's edges and avatar
        # remain in native pixels, including on the scroll out.
        if ios:
            self.l, self.r, self.t, self.b = 480, 696, 1516, 1613
            self.x, self.y = 541., 1564.5
            plate = source[self.t:self.b, self.l:self.r].copy()
            plate[19:77, 38:96] = np.median(source[1555:1574, 502:518], axis=(0, 1))
            paper = source[1510:1550, 704:742]
        else:
            self.l, self.r, self.t, self.b = 344, 460, 976, 1036
            self.x, self.y = 378., 1006.
            plate = source[self.t:self.b, self.l:self.r].copy()
            paper = source[975:1034, 471:493]
            # Original oversized static thumb obscured both curved edges.
            # Reconstruct only the covered area from the two sampled fills.
            tint = np.median(plate[10:16, 55:63], axis=(0, 1))
            y, x = np.ogrid[976:1036, 354:409]
            rim = np.clip(25.5 - np.hypot(np.minimum(x - 373., 0.), y - 1006.5), 0., 1.)
            area = plate[:, 10:65]
            area[:] = np.median(paper, axis=(0, 1))
            mix(area, tint, rim)
        self.paper = np.median(paper, axis=(0, 1))
        self.plate = plate

    def show(self, f, i, dy=0):
        if i < START:
            return
        age = min(60, i - START)
        # Start with the native button emerging inside the growing bubble.
        # Its bottom edge remains inside the bubble throughout the spring.
        grow = 1. - (1. - min(1., (age + 1.) / 14.)) ** 3
        opacity = smooth((age + 1.) / 6.)
        zoom = .57 + .43 * grow
        dx = 4. * (1. - grow) * self.scale
        drift = 11. * (1. - grow) * self.scale
        x0 = (self.plate.shape[1] - 1.) / 2.
        y0 = (self.plate.shape[0] - 1.) / 2.
        dest = f[self.t + dy:self.b + dy, self.l:self.r]
        if zoom < 1.:
            m = np.float32([[zoom, 0, dx + x0 * (1. - zoom)],
                            [0, zoom, drift + y0 * (1. - zoom)]])
            plate = cv.warpAffine(self.plate, m, (dest.shape[1], dest.shape[0]),
                                  flags=cv.INTER_CUBIC, borderValue=tuple(self.paper))
            # The text is still moving through the future button's
            # bounding rectangle. Composite the difference to the empty
            # paper so no glyph dims before the rounded button arrives.
            dest[:] = np.uint8(np.clip(.5 + dest + (plate - self.paper) * opacity, 0., 255.))
        elif dy == 0:
            dest[:] = self.plate
        else:
            # On exit the clean chip is already present in the native
            # recording, tinted by the profile glass above. Keep that
            # lighting and replace just the old icon underneath it.
            if self.scale > 1.:
                area = dest[19:77, 38:96]
                area[:] = np.median(dest[19:77, 96:105], axis=1)[:, None, :]
            else:
                dest[:, 10:65] = self.plate[:, 10:65]

        # The TGS has a transparent canvas twice the height of the thumb.
        # Keep the supplied finger motion at 1:1, 60 ticks/s. Give its
        # first upward stroke room over the chip without passing the avatar.
        lift = smooth((age - 6.) / 12.) * smooth((30. - age) / 10.)
        xpos = self.x + (1. - zoom) * (x0 + self.l - self.x) + dx - 2.8 * self.scale * lift
        ypos = self.y + drift + dy - 1.3 * self.scale * lift
        side = 86. * self.scale * zoom * (1. + .23 * lift)
        # rlottie writes premultiplied BGRA even through the Pillow adapter.
        # Retain coverage at the edges when sampling on a 4x subpixel grid.
        sprite = np.asarray(self.lottie.render_pillow_frame(age, width=512, height=512))
        x = round(xpos - .5 * side)
        y = round(ypos - .5 * side)
        n = int(np.ceil(side)) + 2
        ratio = side * 4. / 512.
        affine = np.float32([[ratio, 0, (xpos - x + .5) * 4. - .5 - ratio * 255.5],
                             [0, ratio, (ypos - y + .5) * 4. - .5 - ratio * 255.5]])
        over = cv.warpAffine(sprite, affine, (4 * n, 4 * n), flags=cv.INTER_LINEAR)
        rgba = cv.resize(over, (n, n), interpolation=cv.INTER_AREA).astype('f')
        dst = f[y:y+n, x:x+n]
        dst[:] = np.clip(.5 + dst * (1. - rgba[:, :, 3:] * (opacity / 255.))
                         + rgba[:, :, :3] * opacity, 0., 255.).astype('u1')
