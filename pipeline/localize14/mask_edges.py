"""Report long, stationary edges next to a moving image in the chat viewport.

These are review candidates. Dividers, the keyboard, real system bars and
photos sliding behind a native sheet can also produce a persistent boundary.
"""
import cv2 as cv
import numpy as np


class MaskEdges:
    def __init__(self):
        self.regions = ((75, 331), (835, 1129))
        self.rows = []

    def observe(self, luma):
        current = []
        for lo, hi in self.regions:
            # At 780 px, sample well outside the corner mask. Keep every
            # vertical pixel, since a two-pixel cut can shear a font stem.
            strip = luma[lo-1:hi+1, 48:732:12].copy()
            change = cv.absdiff(strip[2:], strip[:-2])
            jump = cv.reduce(cv.threshold(change, 27, 1, cv.THRESH_BINARY)[1],
                             1, cv.REDUCE_SUM, dtype=cv.CV_32S).ravel()
            current.append((strip, jump))
        self.rows.append(current)

    def report(self):
        if not self.rows:
            return []
        candidates = []
        for side, (lo, hi) in enumerate(self.regions):
            strips, edges = [np.stack(items) for items in zip(*(r[side] for r in self.rows))]
            # A shear must remain on one scanline for several exposures.
            strong = (edges >= 32).astype('u1')
            runs = cv.erode(strong, np.ones((5, 1), 'u1'), borderType=cv.BORDER_CONSTANT, borderValue=0)
            for c in cv.findContours(runs, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0]:
                x, y, w, h = cv.boundingRect(c)
                first, last = max(0, y-2), min(len(strips), y+h+2)
                pos = x + int(np.argmax(edges[first:last, x:x+w].mean(0)))
                a = strips[first:last, max(0,pos-20):pos]
                b = strips[first:last, pos+2:pos+22]
                if min(a.shape[1], b.shape[1]) < 8:
                    continue
                def varies(patch):
                    spread = np.ptp(patch.astype('i2'), axis=0)
                    return round(float(np.mean(spread > 38)), 3)
                above, below = varies(a), varies(b)
                # A static divider has no moving texture to truncate.
                # With a cut, the moving side is abruptly lost.
                if max(above, below) >= .14 and min(above, below) < .06:
                    candidates.append(dict(y=int(lo+pos), start=first, end=last-1,
                                           changeAbove=above, changeBelow=below))
        return candidates
