"""Hold the native Android emoji poses while previewing name colours."""
import cv2 as cv
import numpy as np
from slide15 import clean


class Poses:
    def __init__(self, edit, shots, take):
        # Use the first settled card, including its two reaction chips.
        # Their vertical position depends on the localized caption, the
        # size of the article and whether the timestamp has its own line.
        name = edit.name
        entry = shots[56].copy()
        rows, cols = name.span
        text = name.preserve[-1][0]
        caption = np.s_[rows.start + text.start:rows.start + text.stop, cols]
        # AVD can leave the inline fox empty or half transparent on entry.
        # Prefer the entry pose to avoid a jump, then the first completely
        # decoded pose from this same localized caption.
        self.poster = None
        self.lift = edit.lift
        for index in (56, 91, 141, 188):
            crop = shots[index][caption]
            r, g, b = crop.transpose(2, 0, 1)
            ink = (r > 152) & (g > 24) & (g < 171) & (b < 90)
            if index == 56:
                missing = not ink.any()
            if ink.sum() > 420:
                entry[caption] = crop
                break
        else:
            raise ValueError('Missing complete inline fox in Android caption')

        if missing:
            # Some takes start with an empty inline slot. Isolate the first
            # decoded emoji from the white line without copying adjacent text.
            _, labels = cv.connectedComponents(np.uint8(crop.min(axis=2) < 218))
            component = np.bincount(labels[ink]).argmax()
            if not component:
                raise ValueError('Missing inline emoji contour')
            mask = cv.dilate(np.uint8(labels == component), np.ones((3, 3), 'u1'))
            y, x = np.where(mask)
            if np.ptp(x) > 54 or np.ptp(y) > 54:
                raise ValueError('Inline emoji touches caption')
            self.poster = np.zeros_like(entry)
            self.poster[caption] = (255 - crop) * mask[..., None]

        # On frame 188 the original tap crosses the link and fire reaction.
        # At 207 it has contracted back inside the avatar. Take only the
        # cleared article and title from this final exposure. Some takes
        # already show the edge of the profile there, so step back to the
        # last frame with an unobstructed chat at the right of the card.
        edge = np.s_[rows, 560:780]
        before = shots[188][edge].astype('f')
        for index in range(207, 197, -1):
            last = take.frame(index)
            if np.abs(last[edge]-before).mean((0, 2)).max() < 12.:
                break
        else:
            raise ValueError('The profile covers the last name colour')
        name.surfaces[name.path[-1]] = last[name.span].copy()
        self.name = name
        self.finger = edit.slide.finger
        edit.lift.last = entry
        self.entry = edit.lift.stable(entry)
        self.final = self.entry.copy()
        name.apply(self.final, 192)
        edit.slide.name = clean(self.final)

    def preload(self, i, frame):
        if self.poster is None or i >= 45:
            return frame
        # Use the same transform as the card throughout the long press.
        # Multiply only inside the blank glyph so the blue tap remains visible.
        overlay = cv.warpAffine(self.poster, self.lift.placement(self.lift.progress(i)), (780, 1170))
        return cv.multiply(frame, 255 - overlay, scale=1./255)

    def apply(self, i, frame):
        if not 56 <= i < 208:
            return
        # Use the finished card when the colour animation fades away. One
        # tap spans the entire card and continues onto the next page.
        held = self.final if i >= self.finger.first_frame else self.entry
        frame[:] = held
        self.name.apply(frame, i)
        self.finger.apply(i, frame)
        return frame
