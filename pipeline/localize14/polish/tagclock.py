"""Register Android Saved Messages navigation to the English recording."""
import cv2 as cv
import numpy as np

# Track the leading edge of the patterned wallpaper. Use the measured time
# of the English opening, averaging only the uneven sampling of its spring.
START = 68
# English status ink starts fading at F64, as the tap ring expands. Its
# transition finishes before the incoming wallpaper reaches the clock.
FADE = (0.0, .33, .59, .78, .89, .95, .98, 1.0)
EDGE = (740, 689, 637, 588, 545, 503, 459, 414, 367, 318, 269, 221,
        177, 138, 106, 81, 61, 47, 36, 29, 24, 19, 15, 12, 10, 8, 6, 4, 3, 2, 1)


def edge(f):
    r, g, b = cv.split(f[212:1145:6].astype(np.int16))
    hits = np.flatnonzero(((g-r > 18) & (g-b > 7)).sum(0) > 56)
    return int(hits[0]) if len(hits) else 780


class Entrance:
    def __init__(self, e):
        # Decode the cropped native frames once. e.prefetch uses exactly
        # the same colors and crop as the main stream, before the tap pass.
        e.prefetch(range(58, 128))
        raw = {i: e.still(i) for i in range(58, 128)}
        x = {i: edge(frame) for i, frame in raw.items()}
        self.start = next(i for i, u in x.items() if u < 780)
        self.end = next(i for i, u in x.items() if u == 0)
        if not (60 <= self.start < 77 and 78 <= self.end <= 127):
            raise ValueError(('Unregistered tag entrance', e.code, self.start, self.end))
        self.list = raw[self.start-1].copy()
        self.list[:84] = raw[58][:84]
        self.header = self.clean_header(raw, x)
        self.final = raw[127]
        ink = self.list[30:72].mean(2)
        self.ink = np.clip((249.-ink) / 149., 0., 1.)
        self.old = cv.dilate(np.uint8(self.ink>.025), np.ones((3,3),np.uint8)).astype(bool)
        self.views = {}
        # Wait for a full-width native exposure. During the entrance the
        # list can still move vertically beneath the incoming menu, so a
        # strip from the settled page cannot complete a narrower shot.
        for i in range(START, max(START+len(EDGE), self.end)):
            target = EDGE[i-START] if i < START+len(EDGE) else 0
            j = next(k for k in range(i, 128) if x[k] <= target)
            self.views[i] = (target, x[j], raw[j])
        # Drop the extra decoded frames not used by the moving window.
        for i in raw:
            e.samples.pop(i, None)

    @staticmethod
    def clean_header(raw, x):
        # Reconstruct only the two small strips of wallpaper obscured by
        # system glyphs. The very same header passes through unobscured
        # positions in earlier frames. Keep those real pixels at 1:1 scale.
        clean = raw[127][:84].copy()
        occluded = np.zeros(780, bool)
        occluded[49:137] = True
        occluded[663:737] = True
        for i in reversed(raw):
            u = x[i]
            if not 2 <= u < 640:
                continue
            src = np.arange(780) + u
            available = (src < 780) & ((src < 48) | ((src > 138) & (src < 662)) | (src > 737))
            keep = occluded & available
            clean[30:72, keep] = raw[i][30:72, src[keep]]
            occluded[keep] = False
        if occluded.any():
            raise ValueError('Unable to register the localized status bar')
        return clean

    def draw(self, i, frame):
        if i < START:
            out = frame.copy() if i < self.start else self.list.copy()
            out[:84] = self.list[:84]
            alpha = FADE[max(0, i-63)]
            ink = out[30:72]
            ink[:] = np.rint(ink + (255.-ink.astype(float))*alpha)
            return out
        if i not in self.views:
            return frame
        view = self.views[i]
        x, offset, shot = view
        out = self.list.copy()
        n = 780 - x
        out[:, x:] = shot[:, offset:offset+n]
        # Status icons stay fixed. They are already white at the first
        # incoming exposure and become visible over the moving wallpaper.
        area = out[30:72, :x]
        alpha = FADE[min(len(FADE)-1, i-63)]
        area[:] = np.rint(area + (255.-area.astype(float))*alpha)
        if x != offset:
            # The moving text under the material is left intact. Only
            # uncover the pixels previously occupied by the system ink.
            area = out[30:72, x:x+n]
            old = self.old[:, offset:offset+n]
            area[old] = self.header[30:72, :n][old]
            area = out[30:72, x:]
            area[:] = np.rint(area + (255.-area)*self.ink[:, x:, None])
        return out


# The final pop has no touch indicator. Both pages have settled at F563,
# but the app sometimes delivers the swipe itself unevenly or much later.
RETURN = (0, 130, 250, 365, 461, 538, 598, 646, 683, 708, 727, 741,
          752, 760, 766, 771, 774, 776, 778, 779, 780)


def return_edge(f):
    hits = np.flatnonzero(f[11:21].mean((0, 2)) < 220.)
    return int(hits[0]) if len(hits) else 780


class Dismissal:
    def __init__(self, e):
        marks = (566, 567, 569, 571, 573, 576, 581)
        e.prefetch(marks)
        x = {i:return_edge(e.still(i)) for i in marks}
        self.use = max(abs(x[i]-RETURN[i-566]) for i in marks) > 80
        if not self.use:
            return
        e.prefetch((563, 598))
        self.clear = e.still(563)
        self.chat = self.clear.copy()
        self.back = e.still(598)
        # If the final pixel of the chat is still on-screen, sample the
        # next genuine exposure. Keep both endpoint checks strict.
        self.late = return_edge(self.back) != 780
        if self.late:
            self.back = e.still(599)
        if return_edge(self.chat) != 0 or return_edge(self.back) != 780:
            raise ValueError(('Expected two settled pages', e.code))
        # Real wallpaper passing underneath the fixed system time. The Wi-Fi
        # and battery on the right are off-screen from the first exposure.
        j = next((i for i in marks if 103 < x[i] < 494), None)
        if j is None:
            raise ValueError(('Missing moving search header', e.code, x))
        u = x[j]
        self.chat[29:73, 43:144] = e.still(j)[29:73, u+43:u+144]
        self.coverage = np.clip((255.-self.back[29:73].astype('f'))/155., 0., 1.)

    def draw(self, i, frame):
        if not self.use or (i == 598 and not self.late):
            return frame
        if i <= 566:
            return frame if return_edge(frame) == 0 else self.clear.copy()
        if i >= 586:
            return self.back.copy()
        x = RETURN[i-566]
        out = self.back.copy()
        out[:, x:] = self.chat[:, :780-x]
        # Reproduce the status-ink fade separately in fixed screen space.
        alpha = (0.33, .60, .78, .88, .96, 1.)[min(i-567,5)]
        band = out[29:73]
        band[:, :x] = 255
        ink = 255.*(1.-alpha) + band*(100./255.*alpha)
        band[:] = np.clip(.5+band+(ink-band)*self.coverage, 0, 255).astype('u1')
        return out


class MenuExit:
    """Respect the localized menu bounds and the checkmark's real trajectory."""

    def __init__(self, e):
        self.reference = e.still(209)
        # The incoming chat is dimmed. The two raised surfaces stay bright.
        whites = np.uint8(self.reference.min(2) > 210)
        stats = cv.connectedComponentsWithStats(whites)[2][1:]
        menu = [(x,y,w,h) for x,y,w,h,n in stats if
                360 < w < 420 and 440 < h < 490 and 550 < y < 620]
        strip = [(x,y,w,h) for x,y,w,h,n in stats if
                 555 < w < 613 and 130 < h < 168 and 400 < y < 459]
        if len(menu) != 1 or len(strip) != 1:
            raise ValueError(('Saved Messages overlay geometry', e.code, menu, strip))
        x,y,w,h = menu[0]
        self.menu = (x-1, y-2, x+w+1, y+h+2)
        x,y,w,h = strip[0]
        self.strip = (x, y-2, x+w+1, y+h-11)
        # Use the local copy of the checkmark. Chroma correlation recognizes
        # the moving icon even at low opacity over the action list.
        self.checkmark = self.reference[y+59:y+114, x+302:x+357]
        self.template = self.chroma(self.checkmark)

    @staticmethod
    def chroma(image):
        r,g,b = cv.split(image.astype('f'))
        return g-.5*(r+b)

    def locate(self, frame):
        plane = self.chroma(frame[545:1098, 90:395])
        def match(n):
            t = cv.resize(self.template,(n,n),interpolation=cv.INTER_AREA)
            scores = cv.matchTemplate(plane,t,cv.TM_CCOEFF_NORMED)
            _,quality,_,(x,y) = cv.minMaxLoc(scores)
            return quality,x+90,y+545,n
        return max(match(n) for n in (46,49,52))

    def draw(self, i, frame):
        from frost8 import frost_card, ease
        strength = (.976,.863,.85,.767,.658,.59,.49,.33,.252,.156,.086,.03)[i-213]
        dy = -max(0,i-214)
        out = frame.copy()
        frost_card(out,self.menu,36.,dy,strength,self.reference)
        frost_card(out,self.strip,51.,dy,strength,self.reference)
        if 214 <= i <= 218:
            score,x,y,n = self.locate(frame)
            if score > .74:
                yy,xx = np.ogrid[-1:n+1,-1:n+1]
                ax = np.maximum(np.abs(xx+.5-n/2.)-n*.311,0.)
                ay = np.maximum(np.abs(yy+.5-n/2.)-n*.311,0.)
                alpha = ease((n*.191+1.3-np.hypot(ax,ay))/2.5)
                roi = np.s_[y-1:y+n+1, x-1:x+n+1]
                area = out[roi]
                # The live glyph can be partly buried under the old action
                # text. Use its unobscured local image at the measured size.
                clean = cv.resize(self.checkmark, (n,n), interpolation=cv.INTER_AREA)
                clean = cv.copyMakeBorder(clean,1,1,1,1,cv.BORDER_REPLICATE)
                alpha *= (.46,.74,.90,.96,1.)[i-214]
                area[:] = np.rint(area+(clean.astype('f')-area)*alpha[:,:,None])
        return out
