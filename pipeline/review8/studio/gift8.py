"""Horizontal gift paging on the native iOS profile."""
import cv2 as cv
import numpy as np

# Captured leading edges in source pixels, including late repaints. The two
# recordings have the same spring. One misses a tick near 645 and the other
# near 602. Keep the acceleration envelope and the duration of both gestures.
PEPE = (0, 82, 151, 218, 290, 374, 462, 645, 724, 879, 971, 1027, 1069,
        1102, 1126, 1145, 1159, 1169, 1177, 1184, 1192, 1198, 1202, 1204, 1205, 1206)
INDIGO = (0, 10, 66, 135, 199, 259, 331, 407, 602, 699, 797, 946, 998, 1039,
          1090, 1110, 1138, 1150, 1166, 1173, 1184, 1191, 1195, 1199, 1203, 1205, 1205, 1206)


def curve(displacements):
    speed = np.diff(displacements)
    k = cv.getGaussianKernel(11, 1.68)[:, 0]
    smooth = np.convolve(speed, k, 'same')
    smooth[:3] *= (.19, .55, .88)
    return np.r_[0., np.cumsum(smooth) * displacements[-1] / smooth.sum()]


class Pages:
    def __init__(self):
        self.strip = None
        self.timing = None

    def switch(self, still, i, f):
        for start, path in ((736, PEPE), (824, INDIGO)):
            end = start + len(path) - 1
            if start < i < end:
                area = np.s_[645:1497]
                if i == start + 1:
                    # These grids are flat until a tile is opened. Use the
                    # complete device pages, including their shadows, to avoid
                    # a placeholder showing while the next row is decoded.
                    self.strip = np.hstack((still(start)[area], still(end)[area]))
                    self.timing = curve(path)
                position = self.timing[i - start]
                transform = np.float32([[1, 0, -position], [0, 1, 0]])
                f[area] = cv.warpAffine(self.strip, transform, (f.shape[1], 852),
                                       flags=cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)
        return f


def upgrade(still, i, f):
    from common import blit, soft, mix
    # The title and cost panels change at different rates. Use the native
    # sheet positions, keeping only one generation of text legible at a time.
    if 186 <= i <= 194:
        area = f[936:1521]
        fresh = still(196)[936:1521]
        base = np.median(fresh[:, :44], axis=1).astype('f')
        opacity = soft((i - 185) / 10.)
        dy = (16, 14, 11, 8, 6, 4, 3, 2, 1)[i - 186]
        area[:-dy] = np.rint(base[dy:, None] + opacity * (fresh[dy:] - base[dy:, None]))
    if 182 <= i <= 198:
        note = f[1534:1598, 240:965]
        clear = still(205)[1534:1598, 240:965]
        # Release the old hint with the rest of the departing table.
        blit(note, clear, soft((i - 181) / 6.) * soft((199 - i) / 4.))
    if 182 <= i <= 193:
        target = f[1616:1748, 288:920]
        # Shrink the outgoing label at its own centre, let the next one
        # rise from below. Both pieces are extracted from this same button.
        first = i <= 185
        ref = still(181 if first else 199)[1616:1748, 288:920]
        progress = soft((i - 181) / 4.8) if first else 1. - soft((i - 185.8) / 8.2)
        scale = 1. - .19 * progress
        shift = (-16. if first else 23.) * progress
        mat = np.float32([[scale, 0., 315 * (1. - scale)],
                          [0., scale, 66 * (1. - scale) + shift]])
        clean = np.broadcast_to(ref[:, :14].mean(1)[:, None], ref.shape).astype('uint8')
        label = cv.warpAffine(ref, mat, (632, 132), flags=cv.INTER_CUBIC, borderMode=cv.BORDER_REPLICATE)
        target[:] = mix(label, clean, progress)
    return f


def reels(i, f):
    """Taper each of the three moving attributes separately before it stops."""
    if i < 254 or i > 480:
        return f
    from common import soft
    # On dismissal the separator lines stay attached to the sheet. Tracking
    # the white table works even with particles crossing the centre.
    top = 1077
    if i > 470:
        g = f[906:, 380:1120].min(2)
        lines = np.flatnonzero((g < 229).sum(1) > 642)
        stops = [int(run[0] + 906) for run in np.split(lines,
                 np.flatnonzero(np.diff(lines) > 3) + 1) if 0 < len(run) < 5]
        starts = [y for y in stops if y > 1072 and any(115 <= y - a <= 118 for a in stops)]
        if not starts:
            return f
        top = min(starts)
    for line, freeze in enumerate((423, 379, 330)):
        y = top + line * 120
        if y + 117 > len(f):
            continue
        rect = f[y + 4:y + 117, 368:945]
        h, w = rect.shape[:2]
        weight = soft((i - 253) / 7.)
        rate = soft((freeze - i) / 27.) * weight
        # This strip is blank right up to the table's outside border.
        paper = np.median(f[y + 4:y + 117, 965:1111], axis=(0, 1)).astype('f')
        distance = np.abs(np.arange(h, dtype='f') - 56.)
        opacity = soft((32 + 14 * rate - distance) / (10 + 12 * rate))
        if rate > 0.:
            moving = cv.GaussianBlur(rect, (1, 31), 0., sigmaY=.13 + 5.5 * rate)
        else:
            moving = rect
        result = paper + opacity[:, None, None] * (moving - paper)
        if i >= 419:
            # Colourful confetti is a front layer. Limit the fade to the
            # residual fragments of each neighbouring gray or blue label.
            rgb = np.float32(rect)
            saturation = rgb.max(2) - rgb.min(2)
            keep = cv.dilate(np.uint8(saturation > 98), np.ones((3, 3), 'uint8'))
            alpha = np.float32(1 - keep)[:, :, None] * weight
        else:
            alpha = weight
        rect[:] = np.rint(rect + alpha * (result - rect))
    return f
