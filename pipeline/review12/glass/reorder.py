"""Refract the moving folder under All, preserving the clients' actual type."""
import numpy as np
import cv2 as cv


def smooth(x):
    t = np.clip(x, 0., 1.)
    return t*t*(3.-2.*t)


def mix(a, b, w):
    return a + (b-a)*w


def cover(a, b, alpha):
    return mix(a, b, alpha[..., None])


def sdf(x, y, cx, cy, width, height):
    return np.hypot(np.maximum(abs(x-cx)-.5*(width-height), 0.), y-cy)-height*.5


def label(source, x, y, w, h, background):
    patch = source[y-h:y+h, x-w:x+w].astype('f')
    # The Y plane contains the native antialias mask at full resolution.
    luma = cv.cvtColor(patch, cv.COLOR_RGB2GRAY)
    bg = np.median(luma[:3])
    assert abs(bg-background) < 10, (bg, background)
    black = np.quantile(luma, .017)
    ink = np.median(patch[luma < black+2.], axis=0)
    alpha = np.clip((bg-1.-luma)/(bg-black-1.), 0., 1.)
    return alpha, ink


def coverage(mask, px, py, scale, w, h, sigma=0.):
    if sigma > .07:
        mask = cv.GaussianBlur(mask, (0, 0), sigma)
    # Pixel centres in the original recording are at +0.5.
    mat = np.float32([[scale, 0, px-.5-.5*scale*(mask.shape[1]-1.)],
                      [0, scale, py-.5-.5*scale*(mask.shape[0]-1.)]])
    return cv.warpAffine(mask, mat, (w, h), flags=cv.INTER_CUBIC).clip(0., 1.)


class Lift:
    def __init__(self, edit, ios):
        self.ios = ios
        start, middle, end = [edit.still(i) for i in (92, 120, 180)]
        if ios:
            # iPhone simulator, original 3x crop
            self.y, self.bottom, self.width = 486, 656, 522
            self.x0, self.x1, self.y0 = 152., 386., 575.
            self.family_x = 369., 174.
            self.first = label(start, 152, 575, 37, 26, 229)
            self.float = label(middle, 274, 563, 44, 32, 231)
            self.last = label(end, 386, 575, 37, 26, 250)
            self.left = label(start, 369, 578, 79, 31, 250)
            self.right = label(end, 174, 578, 79, 31, 232)
            self.family_y, self.height = 578., 102.
        else:
            # Android emulator, native 780-pixel cut
            self.y, self.bottom, self.width = 282, 404, 375
            self.x0, self.x1, self.y0 = 116., 259., 343.
            self.family_x = 273., 102.
            self.first = label(start, 116, 343, 64, 18, 241)
            self.float = label(middle, 156, 342, 91, 22, 255)
            self.last = label(end, 259, 343, 64, 18, 255)
            self.left = label(start, 273, 346, 47, 20, 255)
            self.right = label(end, 102, 346, 47, 20, 241)
            self.family_y, self.height = 346., 54.
        self.roi = np.s_[self.y:self.bottom, :self.width]
        self.top = start[self.roi].astype('f')
        self.end = end[self.roi].astype('f')
        self.h = self.bottom-self.y
        self.xx = np.arange(self.width, dtype='f')[None, :]+.5
        self.yy = np.arange(self.y, self.bottom, dtype='f')[:, None]+.5
        self.under0 = self.clean(self.top)
        self.under1 = self.clean(self.end)

    def clean(self, plate):
        # Retain the native tab strip and its side wall; recover the
        # surface at each scanline from the empty gap before Work.
        x, y = self.xx, self.yy
        cx = 174. if self.ios else 102.
        w = 235. if self.ios else 146.
        d = sdf(x, y, cx, self.y0, w, self.height)
        mask = np.maximum(smooth((4.-d)/3.),
                          smooth((x-cx)/8.) * smooth((self.height/2.+3.-abs(y-self.y0))/4.))
        region = plate[:, -52:-20]
        return cover(plate, np.median(region, axis=1, keepdims=True), mask)

    def place(self, mask, x, y, scale=1., sigma=0.):
        return coverage(mask, x, y-self.y, scale, self.width, self.h, sigma)

    def lens(self, base, cx, cy, width, height, amount):
        # The optical normal changes steeply at the rolled lip. In the
        # clear centre use mild magnification. The bevel produces the
        # larger, curved displacement as Family crosses the two rims.
        x, y = self.xx, self.yy
        radius = height*.5
        dx = x-cx
        dy = y-cy
        vx = dx-np.clip(dx, radius-width*.5, width*.5-radius)
        length = np.hypot(vx, dy)
        d = length-radius
        nx = vx/np.maximum(length, 1.)
        ny = dy/np.maximum(length, 1.)
        ins = smooth((.75-d)/1.5)
        s = 1.546 if self.ios else 1.
        bevel = np.maximum(0., 1.-np.maximum(0., -d)/(18.*s))
        bend = amount*(18.*s*bevel**1.45)
        sx = x-.5-nx*bend-.075*dx*amount
        sy = y-.5-self.y-ny*bend-.09*dy*amount
        crisp = cv.GaussianBlur(base, (0, 0), s*.95)
        soft = cv.GaussianBlur(base, (0, 0), s*3.8)
        field = cover(soft, crisp, .38+.55*bevel)
        glass = cv.remap(field, sx.astype('f'), sy.astype('f'),
                         cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)
        # Diffuse slightly more behind the moving word, leaving the
        # refracted edges visible all the way around the label.
        tint = np.float32([242., 244., 248.] if self.ios else [228., 244., 255.])
        transmit = .22+.40*bevel+.11*smooth((abs(dy)-5.*s)/(18.*s))
        transmit += .15*smooth((abs(dx)-.28*width)/(.15*width))
        glass = cover(tint, glass, transmit*(.76 if self.ios else 1.))
        rimlight = (-.53*nx-.85*ny)
        bright = np.exp(-((d/s+1.1)/1.0)**2)*(.56+.43*abs(rimlight))
        glass = cover(glass, np.float32(255.), bright)
        glass -= ((5.+4.*ny)*np.exp(-((d/s+2.9)/1.5)**2))[..., None]
        # Two soft lobes, the broader one shifted in Y with the lift.
        shadow = sdf(x, y, cx, cy+s*(1.+amount*3.5), width, height)
        falloff = .085*np.exp(-np.maximum(shadow, 0.)**2/(2.*(8.*s)**2))
        falloff += .065*np.exp(-np.maximum(d, 0.)/(2.1*s))
        lit = base*(1.-amount*(falloff*smooth((d/s+1.)/2.))[..., None])
        return cover(lit, glass, amount*ins)

    def draw(self, i, output):
        # Fit two smooth ease curves to each native drag. Keep separate
        # scale and lateral clocks, including the small iOS overshoot.
        back = i > 195
        if self.ios:
            if not back:
                contact = smooth((i-99.)/10.)*smooth((148.-i)/13.)
                journey = smooth((i-104.)/30.) + .031*np.exp(-((i-134.)/5.5)**2)
                family = smooth((i-110.)/21.)
                lift = smooth((i-100.)/11.)*smooth((143.-i)/14.)
            else:
                contact = smooth((i-218.)/10.)*smooth((266.-i)/13.)
                journey = 1.-smooth((i-224.)/27.)-.033*np.exp(-((i-251.)/4.4)**2)
                family = 1.-smooth((i-229.)/20.)
                lift = smooth((i-219.)/11.)*smooth((260.-i)/13.)
        else:
            if not back:
                contact = smooth((i-101.)/12.)*smooth((166.-i)/20.)
                journey = smooth((i-105.)/40.)
                family = smooth((i-116.)/24.)
                lift = smooth((i-104.)/11.)*smooth((148.-i)/11.)
            else:
                contact = smooth((i-214.)/14.)*smooth((281.-i)/26.)
                journey = 1.-smooth((i-221.)/40.)
                family = 1.-smooth((i-230.)/24.)
                lift = smooth((i-219.)/11.)*smooth((262.-i)/11.)
        x, y = self.xx, self.yy
        cx = mix(self.x0, self.x1, journey)
        cy = self.y0 - lift*((10. if back else 13.) if self.ios else 1.)
        fx = mix(*self.family_x, family)
        # Selected track: keep its position continuous across the pickup
        # and release. The original first Android overlay was solid white
        # starting on the very first frame, and stayed so after landing.
        # Search changes brightness at pickup, before the actual tab
        # exchange. Recover its backing with its own exposure curve.
        lighting = smooth((i-101.)/10.)*smooth((234.-i)/12.) if self.ios else family
        base = mix(self.under0, self.under1, lighting)
        if self.ios:
            w = mix(195., 234., family)
            tint = mix(np.float32([228., 228., 229.]), np.float32([232., 232., 233.]), family)
            depth = 1.
        else:
            w = mix(174., 146., family)
            tint = np.float32([231., 242., 250.])
            depth = 1.-.76*lift
        d = sdf(x, y, (57. if self.ios else 29.)+w*.5, self.y0+.5, w, self.height)
        base = cover(base, tint, depth*smooth((.96-d)/1.92))
        fam = self.place(mix(self.left[0], self.right[0], family), fx, self.family_y)
        base = cover(base, mix(self.left[1], self.right[1], family), fam)
        if self.ios:
            width = mix(mix(195., 153., family), 201., lift)
            height = mix(104., 135., lift)
            zoom = 1.31
        else:
            width = mix(mix(174., 162., family), 238., lift)
            height = mix(54., 82., lift)
            zoom = 1.50
        base = self.lens(base, cx, cy, width, height, contact)
        # Native large labels are used at 1:1 during the whole crossing.
        # Switch to the unscaled resting glyphs while settling in place.
        m = smooth((lift-.025)/.38)
        size = mix(1., zoom, lift)
        rest = mix(self.first[0], self.last[0], family)
        large = self.place(self.float[0], cx, cy, size/zoom, .48*(1.-lift))
        small = self.place(rest, cx, cy, size)
        ink = mix(mix(self.first[1], self.last[1], family), self.float[1], contact)
        tile = cover(base, ink, mix(small, large, m))
        # The stable device exposures are authoritative wherever the
        # moving layer has not yet appeared or already come to rest.
        plate = mix(self.top, self.end, family)
        t = min(1., contact*3.+lift)
        tile = mix(plate, tile, t)
        edge = (smooth((self.width-x)/24.)*smooth((y-self.y)/8.)
                *smooth((self.bottom-y)/9.))
        out = output[self.roi]
        out[:] = (cover(out.astype('f'), tile, edge)+.5).clip(0, 255).astype('u1')
        return output


def reorder(edit, frame, i, ios):
    active = (99 < i < 149 or 218 < i < 267) if ios else (101 < i < 167 or 214 < i < 282)
    if active:
        if not hasattr(edit, 'lift'):
            edit.lift = Lift(edit, ios)
        return edit.lift.draw(i, frame)
    return frame
