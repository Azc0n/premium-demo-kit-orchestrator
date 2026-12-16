"""Keep one native movie through the flight, chat, profile and return."""
import cv2 as cv
import numpy as np

import grade
from common import engine, read
from portrait_flight import ease, restore
from sample8 import encode


def register_expansion(i, f):
    # The header photo, independently of the incoming panel, stalls at
    # x=734 for two consecutive display refreshes. Match its tangents to
    # the exposures on both sides of the stall, keeping the status bar,
    # page edge and controls at their original screen positions.
    left, right, top, target = {
        243: (808., 1176., 140., 821.),
        244: (734., 1179., 128., 761.),
        245: (734., 1179., 128., 699.),
        246: (656., 1182., 114., 635.),
        247: (576., 1185., 100., 567.)
    }[i]
    x0 = int(min(target, left))-171
    y0 = 76
    x, y = np.meshgrid(np.arange(x0, 1206, dtype='f'), np.arange(y0, 899, dtype='f'))
    # A single similarity transform inside the photographed square.
    # Its falloff only crosses unmarked material outside that square.
    scale = (right-left)/(right-target)
    width = right-target
    bottom = top+width
    w = ease((x-target+151.)/104.) * ease((bottom+131.-y)/116.)
    w *= np.maximum(ease((y-124.)/7.), ease((x-1094.)/14.))
    xf = x + w*(x-right)*(scale-1.)
    yf = y + w*(y-top)*(scale-1.)
    f[y0:899, x0:] = cv.remap(f, xf, yf, cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)
    return f


def rim(i, f):
    # The full-screen player brings back a grey controller corner over
    # the already expanded movie. The colour behind the profile is
    # featureless at that tangent. Extend only that same exposure's
    # unoccluded edge, preserving its moving native top vignette.
    y, x = np.ogrid[:195, :201]
    matte = ease((210.-x-y)/26.)
    for right in (False, True):
        if i > 447 and right:
            continue
        offset = (8, 164)[i-447] if i >= 447 and not right else 0
        a = f[:, ::-1] if right else f[:, offset:]
        side = a[:195, :201]
        color = np.median(a[:195, 215:229], axis=1).astype('f')
        # Avoid pulling status glyphs into the fill. The animated top
        # vignette is smooth between the two clean exposed scanlines.
        color[60:129] = np.linspace(color[59], color[129], 71)[1:-1]
        phase = ease((i-260.)/4.)
        if i >= 447 and not right:
            # The original leading bevel grows as the page pulls away.
            phase *= ease((449.-i)/2.8)
        weight = phase*matte
        # Preserve actual control and status pixels at the tangents.
        weight *= ease((180.-y)/16.)
        if right:
            weight *= np.maximum(ease((108.-x)/8.), ease((67.-y)/9.))
        elif i == 448:
            weight *= np.maximum(ease((63.-y)/8.), ease((y-130.)/9.))
        weight = weight.astype('f')
        side[:] = cv.blendLinear(np.broadcast_to(color[:, None, :], side.shape).copy().astype('u1'),
                                  np.ascontiguousarray(side), weight, 1.-weight)
    return f


class Portrait(grade.Grade):
    def __init__(self, path, dest, media):
        super().__init__(path, dest, media)
        # Keep the header on ap3 while the chat sticker advances on ap7.
        # ap7 contains a second, delayed avatar over its live portrait in
        # slots 185–187. The two clean runs meet at matching poses again.
        root = path / 'passes/ap3'
        sample = path / 'header.mp4'
        encode(root, read(root / 'slots.json')[185:201], sample)
        self.headers = list(engine.VideoSource(str(sample)).frames((894, 134, 312, 340), 0, 16))

    def animated_userpics(self, i, f):
        f = super().animated_userpics(i, f)
        if 121 <= i <= 148:
            f = restore(self.still, i, f)
        if 185 <= i < 201:
            window = f[134:474, 894:]
            y, x = np.ogrid[134:474, 894:1206]
            matte = ease((y-134.)/22.) * ease((x-894.)/29.) * ease((474.-y)/47.)
            w = (matte*ease((201.-i)/6.)).astype('f')
            cv.blendLinear(self.headers[i-185], window, w, 1.-w, window)
        if 243 <= i <= 247:
            f = register_expansion(i, f)
        if 260 <= i <= 448:
            f = rim(i, f)
        return f
