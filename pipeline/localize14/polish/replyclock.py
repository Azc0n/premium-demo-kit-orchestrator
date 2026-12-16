"""Localize the recorded slash-command filtering onto the English sheet timing."""
import cv2 as cv
import numpy as np


def lip(frame):
    # Upper corners leave these two wallpaper columns exposed even on
    # profiles where the first speech bubble stretches all the way across.
    rim = frame[280:1054, (10, 769), 0] > 225
    return int(np.rint(np.median(np.argmax(rim, axis=0)))) + 280 - 36


def mug(frame, x, template):
    band = frame[830:1056, x:x+90]
    response = cv.matchTemplate(band, template, cv.TM_CCOEFF_NORMED)
    _, quality, _, (_, y) = cv.minMaxLoc(response)
    if quality < .75:
        raise ValueError(('Missing reservation icon', quality))
    return y+830-14


class FilterClock:
    # The English lip and the moving fourth row, independently tracked.
    TOP = (307, 357, 434, 524, 617, 697, 772, 835, 876, 902, 941)
    ROW = (590, 596, 612, 638, 675, 719, 769, 823, 878)

    def __init__(self, e):
        e.prefetch(range(165, 220))
        raw = {i:e.still(i) for i in range(165, 220)}
        rest = int(np.median([lip(raw[i]) for i in range(165, 170)]))
        # A short command triggers native filtering up to 12 frames early.
        onset = next(i for i in range(170, 196) if lip(raw[i]) >= rest+4)
        self.shift = onset-184
        if not 294 <= rest <= 305 or not -14 <= self.shift <= 8:
            raise ValueError(('Unknown command sheet timing', e.code, rest, onset))
        self.raw = raw
        self.rtl = e.rtl
        x = 654 if e.rtl else 32
        icon = raw[166][604:669, x:x+90]
        self.row = mug(self.still(192), x, icon)
        self.arrival = mug(self.still(194), x, icon)
        if abs(self.row-878)>60 or abs(self.arrival-942)>39:
            raise ValueError(('Unknown row position', self.row, self.arrival))
        self.first = self.ink(raw[166], 590)
        self.last = self.ink(self.still(192), self.row)

    def still(self, i):
        return self.raw[i+self.shift]

    @staticmethod
    def ink(f, y):
        import r8quick
        band = f[y:y+95]
        # Derive the command and its mug from the real row. Remove the
        # low frequency glass in both directions for mirrored scripts.
        after = np.ascontiguousarray(band[:, ::-1])
        field = r8quick._glass(band)
        field[:, 632:] = r8quick._glass(after)[:, ::-1][:, 632:]
        glyph = band.astype('f')-field
        glyph[:, :35] = glyph[:, 744:] = 0
        glyph[:5] = glyph[88:] = 0
        return glyph

    def slider(self, i, frame, shot):
        import r8quick
        step = i-184
        # Top and surviving row use one clock. Register the last few pixels
        # to the actual native spring before handing it back to the client.
        t = r8quick.ease(step/10.)
        y = round(self.TOP[step]+(self.arrival-942)*t)
        if step < 8:
            row = round(self.ROW[step]+(self.arrival-942)*t)
        else:
            row = y+2
        row = max(y, row)
        # The moving plate uncovers the real chat at the back. Keep the
        # hand's own clock as soon as it is fully above the plate.
        floor = self.raw[217]
        raised = max(296, lip(shot))
        if i < 189 and self.shift > 0:
            frame[:430] = shot[:430]
        if i < 187 and y > raised:
            frame[raised:y] = self.still(187)[raised:y]
        frame[430:1062] = floor[430:1062]
        h = 1056-y
        # Match the existing English glass pass, but restrict its footprint
        # to the exact moving card. No chat or photo can enter this blur.
        panel = shot[raised:1056]
        if self.rtl:
            field = r8quick._glass(np.ascontiguousarray(panel[:, ::-1]))[:, ::-1]
        else:
            field = r8quick._glass(panel)
        field = cv.resize(field[7:-7,29:750],(59,max(3,h//10)),interpolation=cv.INTER_AREA)
        field = cv.resize(cv.GaussianBlur(field,(9,9),2.2),(780,h),interpolation=cv.INTER_CUBIC)
        j = row-y
        v = r8quick.ease(step/8.)
        field[j:j+95] += (self.first*(1.-v)+self.last*v)[:h-j]
        yy,xx=np.ogrid[:h,:780]
        left=np.maximum(0.,np.maximum(54.-xx,xx-725.))
        cap=np.maximum(0.,np.maximum(44.-yy,yy-h+45.))
        mask=np.clip(44.5-np.hypot(left,cap),0.,1.)[...,None]
        pane=frame[y:1056]
        pane[:] = np.clip(.5+pane+(field-pane)*mask,0,255).astype('u1')

    def draw(self, i, frame):
        import r8quick
        source = max(165, min(219, i+self.shift))
        shot = self.raw[source]
        if i<184:
            frame[296:1062] = self.raw[166][296:1062]
            if self.rtl:
                r8quick._filter(self, i, frame[:, ::-1])
            else:
                r8quick._filter(self, i, frame)
        elif i<=194:
            self.slider(i, frame, shot)
        else:
            frame[430:1062] = shot[430:1062]
        if 170 <= i <= 184:
            # Distribute the exact native glyph reveals over the typing
            # interval, preserving ligatures and the client caret position.
            stamp = 169 + round((i-169)*(15+self.shift)/15.)
            frame[1062:] = self.raw[stamp][1062:]
        elif i > 184:
            frame[1062:] = shot[1062:]
        return frame


def refresh_menu(e, i, frame):
    # During reopening, a stale reservation can briefly be drawn in the first
    # row together with the new shortcut. Fit an actual mug, not a fixed y.
    # The uppermost match belongs to /menu, the next mugs are other replies.
    e.prefetch([400])
    reference = e.still(400)
    if e.rtl:
        reference, frame = reference[:, ::-1], frame[:, ::-1]
    ref = reference[615:738, 32:122]
    dark = np.flatnonzero((ref.mean(2)<55).sum(1)>10)
    if dark.size == 0:
        raise ValueError(('Missing menu icon', e.code))
    start = int(dark[0])+615
    model = reference[start:start+22, 32:122]
    scores = cv.matchTemplate(frame[597:1056, 32:122], model, cv.TM_CCOEFF_NORMED)
    rows = np.flatnonzero(scores[:, 0]>.91)
    if rows.size:
        a = int(rows[0])
        y = a+597+int(scores[a:a+5,0].argmax())
        height = min(71,1055-y)
        live = frame[y:y+height, 125:737]
        source = reference[start:start+height, 125:737]
        kernel = np.ones((17,23),'u1')
        def background(layer):
            low = cv.morphologyEx(layer, cv.MORPH_CLOSE, kernel).astype('f')
            narrow = cv.resize(low,(32,3),interpolation=cv.INTER_AREA)
            return cv.resize(narrow,(layer.shape[1],height),interpolation=cv.INTER_CUBIC)
        # Retain the active local blur under the glyphs and restore only
        # their high-frequency detail. Do not touch the mug or list edges.
        layer = source.astype('f') - background(source)
        strength = (.67,.76,.86,.94,.99,1.)[i-383]
        live[:] = np.clip(.5+background(live)+strength*layer,0,255).astype('u1')
    return frame[:, ::-1] if e.rtl else frame
