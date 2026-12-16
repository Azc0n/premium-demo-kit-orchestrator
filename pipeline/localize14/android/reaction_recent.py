"""Keep one column per native recent reaction while the eighth enters.

The AVD assigns the fifth and sixth cells their original slots during
the horizontal swipe, although the seventh has already scrolled left.
Re-layout the native cells as a group before the full picker takes over.
"""
import cv2 as cv
import numpy as np


def smooth(t):
    q = max(0., min(1., t))
    return q*q*(3.-2.*q)


def anchor(frame):
    # Red heart is centered on the fourth slot, in all twenty locales.
    r, g, b = cv.split(frame[186:349, 230:328])
    red = (r > 178) & (g < 87) & (b < 98)
    boxes = cv.connectedComponentsWithStats(np.uint8(red))[2][1:]
    candidates = [(n, x+230+w//2, y+186+h//2+1) for x, y, w, h, n in boxes
                  if h > 27 and w >= 9 and n > 315]
    if not candidates:
        raise ValueError('No red heart in recent reactions')
    _, x, y = max(candidates)
    return int(x), int(y)


def tile(frame, x, y):
    return frame[y-35:y+35, x-34:x+34].copy()


class FirstCell:
    """Keep the Duck Emoji from the first selection in the next menu.

    The AVD rebuilds the recent list before loading its first image. Even
    the first nonempty frame is a tiny thumbnail. Use the very same TGS
    at 60 fps across the reveal, horizontal swipe and picker expansion.
    """
    def __init__(self, e):
        from rlottie_python import LottieAnimation
        path = e.path/'assets/packsnight/DuckEmoji/04-duck.tgs'
        self.duck = LottieAnimation.from_tgs(str(path))
        self.start = max(496, round(60*e.taps[3]['t']) + 1)
        e.prefetch([514, 518, 522, 526, 531, 625])
        x, y = anchor(e.still(531))
        self.x = 70 if x < 288 else 85
        self.y = 263 if y < 280 else 300
        # The AVD can coalesce several of the original entrance ticks.
        # Hand back to the live row as soon as both sides have settled.
        self.ready = 526
        for tick in (514, 518, 522):
            strip = e.still(tick)[self.y-14:self.y+14, self.x-43:self.x-35]
            if np.min(strip) > 218:
                self.ready = tick
                break
        # Unoccupied glass of this exact cell before its receiver fires.
        self.glass = tile(e.still(531), self.x, self.y)

    def draw(self, frame, i, x, y, clear=False):
        if clear:
            yy,xx = np.ogrid[-35:35,-34:34]
            weight = np.clip(34.-np.hypot(xx,yy),0.,1.).astype('f')
            cell = frame[y-35:y+35,x-34:x+34]
            cv.blendLinear(self.glass,cell,weight,1.-weight,cell)
        art = np.asarray(self.duck.render_pillow_frame(i-self.start,width=64,height=64))
        target = frame[y-32:y+32, x-32:x+32]
        alpha = art[:, :, 3:].astype('f')/255.
        target[:] = np.uint8(.5 + art[:, :, :3]*alpha + target*(1.-alpha))


def enter(e, i, frame):
    # Android can scale the glyphs around a different pivot than the
    # bubble, leaving them floating over the message. Scale a complete
    # native compact row as a single layer from the touch side instead.
    second = i >= 496
    if second:
        if not hasattr(e,'first_cell'):
            e.first_cell = FirstCell(e)
        cell = e.first_cell
        age = i-cell.start
        if age < 0:
            return frame
        cy = cell.y
        if age >= 16 and i >= cell.ready:
            cell.draw(frame, i, cell.x, cy, clear=True)
            return frame
        plate = e.still(cell.ready).copy()
        cell.draw(plate, i, cell.x, cy)
    else:
        cy = 252
        age = i-36
        plate = e.still(53)
    x0 = 20 if e.rtl else 35
    p = 1.-max(0., 1.-(age+1)/14.)**3
    left = x0*p if e.rtl else x0 + 508.*(1.-p)
    right = left + 590.*p
    y0 = cy-54
    center = 54.+17.*(1.-p)
    # Follow the small spring overshoot of the original capsule.
    bloom = smooth(1.-abs(age-11.)/5.)
    left -= 10.*bloom
    right += 10.*bloom
    radius = 46.*p + 2.*bloom
    y,x = np.ogrid[:108,:644]
    edge = np.hypot(np.maximum(0.,np.maximum(left-x,x-right)+radius),y-center)
    mask = np.clip(radius+.5-edge,0.,1.).astype('f')
    sx = (right-left)/590.
    sy = radius/46.
    transform = np.float32([[sx,0.,left-sx*x0],[0.,sy,center-sy*54.]])
    # Keep the captured bevel outside the transformed edge, including
    # when a subpixel shift could otherwise reveal it as a second line.
    src = plate[y0:y0+108,:644].copy()
    corners = np.clip(x,x0+46,x0+544)
    length = np.hypot(x-corners,y-54.)
    row_y,row_x = np.where((length>41.) & (length<51.))
    cx = corners[0,row_x]
    src[row_y,row_x] = src[54+np.rint((row_y-54)*.8).astype(int),
                           cx+np.rint((row_x-cx)*.8).astype(int)]
    row = cv.warpAffine(src,transform,(644,108),flags=cv.INTER_CUBIC)
    region = frame[y0:y0+108,:644]
    if e.rtl:
        # The native RTL view clips glyphs at x=12 while expanding around
        # the opposite edge. Restore only the exposed wallpaper gutter.
        empty = e.still(495 if second else 35)[y0:y0+108,:40]
        gain = np.median(region[:, :8]/np.maximum(1,empty[:, :8]))
        region[17:93,:40] = np.uint8(np.clip(.5+gain*empty[17:93],0,255))
    cv.blendLinear(row, region, mask, 1.-mask, region)
    return frame


def present(frame, im, x, y, scale):
    # Preserve opaque inner whites and dark neutral gesture strokes.
    low = im.min(axis=2)
    mask = np.uint8(low < 203)
    contours, _ = cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    cv.drawContours(mask, contours, -1, 1, -1)
    a = cv.GaussianBlur(cv.dilate(mask, np.ones((3,3),'u1')).astype('f'), (3,3), .54)
    left, top = round(x)-36, y-36
    transform = np.float32([[scale,0.,x-left-34*scale],[0.,scale,36.-35*scale]])
    rgba = cv.warpAffine(np.dstack([im*a[...,None],a]), transform, (72,72),
                         flags=cv.INTER_CUBIC)
    dst = frame[top:top+72, left:left+72]
    dst[:] = np.uint8(np.clip(.5+rgba[:,:,:3]+dst*(1.-rgba[:,:,3:]),0,255))


class Recents:
    def __init__(self, e):
        self.first_cell = e.first_cell
        marks = list(range(554,582))
        e.prefetch([*marks, 625, 660])
        self.pairs = []
        for t in marks:
            f = e.still(t)
            x, y = anchor(f)
            self.pairs.append((tile(f, x+140, y), tile(f, x+210, y)))
        original = e.still(625)
        x, _ = anchor(original)
        self.left = 70 if x < 288 else 85
        self.start = 629 if self.left == 70 else 636
        # The first native tray has seven reaction cells, so its last
        # fully expanded grin never collides with the disclosure arrow.
        self.grin = tile(e.still(154), 506, 272)
        self.grin[:, :3] = self.grin[0, 14]

    def unfold(self, e, i):
        """Open the recorded tray on the same tick as the registered scroll.

        On a slow image-receiver tick the second swipe can already be
        scrolling before the app has laid out the tabs. Use the actual
        localized compact and open states from this take. Move the same
        eight native reaction cells through the expanding rounded mask.
        """
        if i == 626:
            self.small = self.draw(625, e.still(625).copy())
            self.open = e.still(698).copy()
            self.cy = anchor(e.still(625))[1]
            self.cells = [tile(e.still(625), self.left+k*70, self.cy) for k in range(1,5)]
            # The settled first tray supplies the search localized in
            # this recording. Keep the native unselected tabs on entry.
            self.open[132:226,40:620] = e.still(154)[132:226,40:620]
            for cx,icon in e.grid_tabs:
                self.open[70:122,cx-28:cx+28] = icon
            paper = e.still(154)[228:233,40:620].mean(0)
            self.open[226:316,40:620] = np.uint8(paper+.5)
            self.open[316:644,40:620] = e.bunnies[0]
            from reaction_grid import clean_open
            clean_open(e, self.open)
        s = smooth((i-625)/26.)
        cy = round(self.cy+(272-self.cy)*s)
        width = 60.+10.*s
        x0 = self.left+(83.-self.left)*s
        # Keep a single centerline for all cells throughout the opening.
        surface = self.open.copy()
        top = self.cy-57+(61.-self.cy+57.)*s
        bottom = self.cy+57+(644.-self.cy-57.)*s
        left = self.left-50+(90.-self.left)*s
        right = left+590.-10.*s
        radius = 45.-29.*s
        if cy != 272:
            surface[140:639,40:620] = self.open[412-cy:911-cy,40:620]
        if left < 39:
            surface[164:444,19:40] = surface[164:444,40:41]
        # The selected cell is already static during the press. The other
        # two animated poses are sampled from this very menu on each tick.
        cells = [*self.cells,*self.pairs[abs((i-596)%54-27)],self.grin]
        self.first_cell.draw(surface, i, round(x0), cy)
        for k,cell in enumerate(cells, 1):
            present(surface,cell,x0+k*width,cy,width/70.)
        if i == 651:
            return surface
        y,x = np.ogrid[:652,:630]
        d = np.hypot(np.maximum(np.maximum(left-x,x-right)+radius,0),
                     np.maximum(np.maximum(top-y,y-bottom)+radius,0))
        mask = np.clip(radius+.5-d,0.,1.).astype('f')
        # Keep the compact menu until enough room has opened for the
        # eighth column. Fade the old actions outside the tray only.
        out = self.small.copy() if i<631 else e.still(i).copy()
        t = smooth((i-643)/8.)
        out[645:] = cv.addWeighted(out[645:],1.-t,surface[645:],t,0)
        mask[:,622:] = np.maximum(mask[:,622:],t)
        mask[:,:38] = np.maximum(mask[:,:38],t)
        mask[645:] = 0.
        mask *= smooth((i-625)/6.)
        m = mask[...,None]
        target = out[:652,:630]
        target[:] = np.uint8(.5+target+(surface[:652,:630].astype('f')-target)*m)
        out[:,630:] = cv.addWeighted(out[:,630:],1.-t,surface[:,630:],t,0)
        return out

    def draw(self, i, frame):
        x, y = anchor(frame)
        travel = smooth((i-596)/18.)
        expand = smooth((i-self.start)/(651.-self.start))
        step = 70.-10.*travel*(1.-expand)
        size = step/70.
        first = self.left+(83.-self.left)*expand
        cells = [tile(frame, round(first+70.*k), y) for k in range(1,5)]
        offset = abs((i-596)%54-27)
        cells.extend(self.pairs[offset])
        # Sample the actual translucent paper in this row, without copying
        # a label, search field or arrow from another language.
        a = round(first)+31
        # Keep the native expander and its closing animation. The width
        # varies in RTL and also while the menu springs open.
        scan = frame[y-25:y+25, 490:609].astype('i2')
        warm = (scan[:,:,0]-scan[:,:,2] > 50) & (scan[:,:,0] > 162)
        extent = np.flatnonzero(warm.any(axis=0))
        b = 493+int(extent[-1]) if extent.size else self.left+458
        strip = frame[y-36:y+36, a:b]
        mask = strip.min(2)>224
        weights = cv.GaussianBlur(mask.astype('f'),(0,0),16.)
        sheet = cv.GaussianBlur(strip*mask[...,None].astype('f'),(0,0),16.)
        sheet = sheet/np.maximum(weights[...,None], .01)
        strip[:] = np.uint8(np.clip(sheet+.5,0,255))
        # Withdraw the disclosure before the eighth slot fills the space
        # it occupied. Follow its own neutral tint; do not erase the menu
        # edge, wallpaper or search field in the same rectangle.
        if i > self.start:
            region = frame[y-46:y+46, 519:610]
            channel = region.astype('i2')
            gray = ((channel.max(2)-channel.min(2) < 14) &
                    (channel.min(2) > 150) & (channel.min(2) < 237))
            shape = np.zeros_like(gray, 'u1')
            contours, _ = cv.findContours(np.uint8(gray), cv.RETR_EXTERNAL,
                                         cv.CHAIN_APPROX_SIMPLE)
            for outline in contours:
                u, v, w, h = cv.boundingRect(outline)
                if 528 < 519+u+.5*w < 592 and h > 7 and w > 4:
                    cv.drawContours(shape, [outline], -1, 1, -1)
            ink = cv.dilate(shape, np.ones((3,3),'u1')).astype('f')
            fade = cv.GaussianBlur(ink, (3,3), .75)*smooth((i-self.start)/6.)
            paper = np.median(sheet[:,-12:],axis=(0,1))
            region[:] = np.uint8(.5+region+(paper-region)*fade[...,None])
        for k, cell in enumerate(cells, 1):
            present(frame, cell, first+k*step, y, size)
        if travel > .001:
            present(frame, self.grin, first+7*step-41.*(1.-travel),
                    y, travel*size)
        self.first_cell.draw(frame, i, self.first_cell.x, self.first_cell.y, clear=True)
        return frame


def draw(e, i, frame):
    if not hasattr(e, 'recent_cells'):
        e.recent_cells = Recents(e)
    if i >= 626:
        return e.recent_cells.unfold(e,i)
    return e.recent_cells.draw(i, frame)
