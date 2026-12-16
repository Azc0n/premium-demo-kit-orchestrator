"""Restore hand detail from matching iOS exposures and Android picker artwork."""
import json
from functools import lru_cache
from overlay import ROOT, engine
import cv2 as cv
import numpy as np
from rlottie_python import LottieAnimation


def ease(a):
    a = np.clip(a, 0., 1.)
    return a*a*(3.-2.*a)


@lru_cache(maxsize=2)
def icon(index):
    path = ROOT/'pipeline/clips/effects/assets/emoji'/f'0{index+1}/icon.tgs'
    anim = LottieAnimation.from_tgs(str(path))
    return np.asarray(anim.render_pillow_frame(0, width=352, height=352))


@lru_cache(maxsize=32)
def android(index, dx, dy, growth):
    # The AVD shows frame zero in both the preview and the expanded tray.
    # Align its optical centre within the native slot, including the 1dp
    # correction at the contact point. The rlottie tile is premultiplied.
    side = (86.5 if not index else 87.5) + growth
    cx = 35 + dx - (1.625 if not index else .875)
    cy = 42 + dy + (.625 if not index else .5)
    s = side/352*4
    mat = np.float32([[s, 0., cx*4-.5-175.5*s], [0., s, cy*4-.5-175.5*s]])
    tile = cv.warpAffine(icon(index), mat, (280, 336))
    tile = cv.resize(tile, (70, 84), interpolation=cv.INTER_AREA)
    return tile[:, :, :3]+(255-tile[:, :, 3:])


class Raw:
    """Decode the same VFR exposure that the iOS finisher selected."""
    def __init__(self, path):
        import av
        samples = json.loads((path/'samples.json').read_text())
        if samples['region'] != 'top':
            raise ValueError(f'Unexpected effects crop under {path}')
        self.mapping = samples['mapping']
        self.source = av.open(str(path/'take.raw.mp4'))
        stream = self.source.streams.video[0]
        stream.thread_count = 1
        self.iterator = self.source.decode(stream)
        self.index = -1

    def at(self, i):
        target = self.mapping[i]
        while self.index < target:
            self.picture = next(self.iterator)
            self.index += 1
        frame = self.picture
        if self.index != target or frame.format.name != 'yuv420p':
            raise ValueError(f'Unexpected native effects exposure {target}')
        planes = [np.frombuffer(p, 'u1').reshape(p.height, p.line_size) for p in frame.planes]
        return planes, frame.width/780, frame.height/1696

    def close(self):
        self.source.close()


def native(raw, x, y, left, top, zoom):
    # Zoom the 1206px capture directly. Reading the small YUV window
    # avoids resizing or converting a full 1206×2622 frame on every tick.
    x,y = float(x),float(y)
    planes, sx, sy = raw
    yy, xx = np.indices((108, 82),dtype='f')
    xsrc = ((xx+left+.5-x)/zoom+x)*sx-.5
    ysrc = ((yy+top+.5-y)/zoom+y)*sy-.5
    def sample(k):
        return cv.remap(planes[k], (xsrc-.5)/2 if k else xsrc,
                        (ysrc-.5)/2 if k else ysrc, cv.INTER_CUBIC).astype('f')
    y = (sample(0)-16.)*(255./219.)
    u = sample(1)-128.
    v = sample(2)-128.
    return np.uint8(np.clip(cv.merge((y+1.79274*v, y-.21325*u-.53291*v, y+2.1124*u))+.5, 0, 255))


def recover(area, sharp, weight):
    # The existing menu owns all particles and touch feedback. Transfer
    # detail only where an exposed hand is visible in both images.
    r,g,b = cv.split(area.astype('f'))
    r1,g1,b1 = cv.split(sharp.astype('f'))
    hand = ease((r-b-38.)/62.) * ease((g-b-9.)/43.)
    other = ease((r1-b1-38.)/62.) * ease((g1-b1-9.)/43.)
    blurred = cv.GaussianBlur(sharp, (7, 7), 1.03)
    error = cv.GaussianBlur(cv.absdiff(blurred,area).max(2).astype('f'),(3,3),.65)
    if (hand*other).sum()<600 or np.mean(abs(hand-other))>.095:
        return False
    alpha = cv.GaussianBlur(np.minimum(hand, other), (5,5), 1.)
    alpha = ease(alpha/.92) * ease((48.-error)/24.) * weight
    src = sharp.astype('f')
    out = area+(src-area)*alpha[...,None]
    area[:] = np.uint8(np.clip(.5+out,0,255))
    return True


def paired_height(frame, floor):
    # At the start of the drag both fingers occupy the first row. The
    # smiling faces in the row below have similar colours and must not
    # enter either optical correction, even for a single exposure.
    y0 = round(floor-53)
    chroma = frame[y0:842, 70:224].astype('i2')
    r,g,b = cv.split(chroma)
    mask = np.uint8((r-b > 78) & (g-b > 34))
    pairs = []
    for column in (0, 85):
        bounds = cv.connectedComponentsWithStats(mask[:,column:column+68])[2][1:]
        keep = [y0+y+h*.5 for x,y,w,h,n in bounds
                if 28 < w < 63 and 29 < h < 62 and 790 < n < 1610]
        if not keep:
            return
        pairs.append(min(keep))
    if abs(pairs[0]-pairs[1]) < 42:
        return pairs


class NativeHands:
    def __init__(self, take, offset):
        self.raw = Raw(take.raw)
        taps = engine.load_taps(str(take.raw/'review13-taps.json'), 402)
        self.rings = engine.Overlay(taps, engine.RING, 780/402, 0, 780, 1170, log=lambda _: None)
        self.after = 328.+offset
        self.count = 0
        self.anchor = 716.+offset
        self.trace = {}

    def apply(self, i, frame):
        if i == 383:
            self.raw.close()
        if not 67 <= i < 383:
            return frame
        pair = paired_height(frame, self.after)
        measured = sum(pair)*.5 if pair is not None else None
        if measured is not None and (263 <= i <= 300 or abs(measured-self.anchor) < 40):
            self.anchor = min(measured+4.,max(self.anchor,measured-4.))
        nominal = self.anchor
        # Fade back to the real grid before the second swipe hides the
        # first line behind the search field and before auxiliary plates.
        zoom = float(ease((i-66)/6.) * ease((382-i)/9.))
        if zoom <= .001:
            return frame
        live = self.raw.at(i)
        out = frame.copy()
        self.trace[i] = float(nominal)
        for j, x in enumerate((104,189)):
            top = round(nominal)-54
            left = x-41
            roi = out[top:top+108, left:left+82]
            if not roi.size:
                continue
            factor = 1.+(.31+.016*j)*zoom
            # The two glyphs rotate in opposite directions. Scale each
            # around its actual pose so the downstroke clears the tray and
            # the upstroke stays below the caption as the menu expands.
            delta = 0 if pair is None else max(-21., min(21., (pair[j]-nominal)*1.62))
            # Keep the upper outline clear of the rising search text.
            reveal = ease((i-261)/5.)*ease((278-i)/7.)
            pivot = nominal+delta*(1.-reveal)-16.*reveal
            extended = native(live, x, pivot, left, top, factor)
            r,g,b = cv.split(extended.astype('f'))
            warm = ease((r-b-34.)/65.) * ease((g-b-9.)/43.)
            if (warm > .5).sum()<370:
                continue
            # Retain the tap at its actual screen coordinates above the
            # replacement, including the translucent arc across the cuff.
            for cx,cy,ri,ro,opacity in self.rings.states.get(i, ()):
                engine.composite_ring(extended, cx-left, cy-top, ri, ro,
                                      opacity, self.rings.style.colour)
            shield = 0.
            # Fill the cuff and any subpixel holes through a single,
            # contiguous silhouette in the uncompressed working buffer.
            kernel = cv.getStructuringElement(cv.MORPH_ELLIPSE,(5,5))
            a = cv.GaussianBlur(cv.dilate(warm,kernel),(5,5),.9)
            # Incoming red hearts are in the foreground in this take.
            if 180 <= i <= 265:
                red = ease((95.-roi[:,:,1].astype('f'))/28.)
                shield = np.maximum(shield, cv.GaussianBlur(red,(5,5),.7))
            if 256 <= i <= 280:
                oldr,oldg,oldb = cv.split(roi.astype('f'))
                teal = ease((oldg-oldr-90.)/33.) * ease((oldg-oldb-18.)/20.)
                shield = np.maximum(shield, cv.GaussianBlur(teal,(3,3),.6))
            w = a * (1.-shield)
            roi[:] = np.uint8(.5+roi+(extended.astype('f')-roi)*w[:,:,None])
            self.count += 1
        return out


def apply_android(i, out, state):
    if not state or not (69 <= i <= 394 or 555 <= i <= 602):
        return
    x, y, gap, weight, top = state
    growth = round(np.clip((77.-gap)/7.,0.,1.)*8)/8.
    for j in (0,1):
        if j and 555 <= i < 580:
            continue
        cx = x + j*gap
        l, t = round(cx)-35, round(y)-42
        region = out[t:t+84,l:l+70]
        tile = android(j,round((cx-l-35)*8)/8,round((y-t-42)*8)/8,growth)
        recover(region,tile,weight)
