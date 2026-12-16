"""Synchronize a document's number wheel with the live size and progress ring.

Use the glyphs already rasterized by this device. Long-running transitions
in the native text node otherwise outlive the next network tick, briefly
showing e.g. 3.5 GB before 3.0 GB and overlapping the M with the G.
"""
from functools import lru_cache
import cv2 as cv
import numpy as np
from common import soft

# x origins in the captured iOS take at the start and end of each zoom.
ZIP_IN = (222, 224, 224, 226, 228, 230, 234, 236, 240, 242, 244, 246,
          248, 250, 252, 254, 254, 256)
ZIP_OUT = (256, 256, 254, 252, 248, 244, 242, 238, 234, 230, 226, 224, 222)
PDF_IN = (316, 318, 322, 326, 332, 336, 340, 346, 350, 354, 358, 360,
          364, 366, 368, 370, 371, 372)
PDF_OUT = (372, 370, 368, 366, 362, 356, 354, 348, 342, 338, 334, 330, 324,
           322, 318, 316)


def origin(i, enter, leave, start, finish):
    if i < finish:
        return enter[min(len(enter) - 1, max(0, i - start))]
    return leave[min(len(leave) - 1, i - finish)]


class Document:
    def __init__(self, still, pdf):
        self.pdf = pdf
        self.tokens = {}

        def take(key, frame, start, end, zoom, offset=0.):
            # All positions are measured on the native crop. Recover the
            # actual coverage of the type rather than substitute a font.
            center = (1551 if pdf else 503) + (5.5 if pdf else 2.5) * zoom
            scale = 1. + (.19 if pdf else .16) * zoom
            top = round(center) - 26
            zone = still(frame)[top:top + 54, start:end]
            pixels = 252. - zone.astype('f')
            pixels = np.maximum(0., pixels)
            self.tokens[key] = (pixels, scale, center - top, offset)

        if pdf:
            take('finished', 260, 309, 498, 0, -7.)
            take('zero', 185, 365, 401, 1, -7 / 1.19)
            take('49', 208, 365, 433, 1, -7 / 1.19)
            take('141', 232, 365, 455, 1, -7 / 1.19)
            take('245', 253, 324, 409, .25, -6 / 1.0475)
            take('B', 185, 406, 444, 1)
            take('MB', 232, 463, 542, 1)
            take('total', 232, 543, 751, 1)
            self.timeline = [
                (160, 167, {'amount': ('finished', 0.)}),
                (186, 196, {'amount': ('zero', 0.), 'units': ('B', 34), 'sum': ('total', 67)}),
                (208, 218, {'amount': ('49', 0.), 'units': ('MB', 54), 'sum': ('total', 120)}),
                (231, 241, {'amount': ('141', 0.), 'units': ('MB', 77), 'sum': ('total', 144)}),
                (250, 257, {'amount': ('245', 0.), 'units': ('MB', 77), 'sum': ('total', 144)}),
                (259, 259, {'amount': ('finished', 0.)}),
            ]
        else:
            take('zero', 62, 250, 286, 1, -6 / 1.16)
            take('109', 88, 250, 343, 1, -6 / 1.16)
            take('448', 112, 250, 343, 1, -6 / 1.16)
            take('781', 134, 216, 296, 0, -6.)
            take('B', 62, 291, 328, 1)
            take('MB', 112, 345, 423, 1)
            take('total', 176, 348, 509, 0)
            take('GB', 176, 284, 348, 0)
            take('1', 176, 216, 243, 0, -6.)
            take('2', 224, 216, 243, 0, -6.)
            take('3', 257, 216, 243, 0, -6.)
            take('.', 176, 243, 254, 0)
            take('d0', 40, 219, 248, 0)
            take('d1', 154, 254, 279, 0)
            take('d5', 224, 254, 280, 0)
            take('d6', 176, 254, 280, 0)
            take('d9', 257, 254, 280, 0)

            def gb(ones, tenths, full=False):
                labels = {'amount': (ones, 0.), 'point': ('.', 21),
                          'tenths': ('d' + tenths, 30.5 if tenths == '0' else 32),
                          'units': ('GB', 62)}
                if not full:
                    labels['sum'] = ('total', 126)
                return labels

            def mb(amount):
                return {'amount': (amount, 0.), 'units': ('MB', 77), 'sum': ('total', 145)}

            self.timeline = [
                (36, 44, gb('3', '9', True)),
                (64, 75, {'amount': ('zero', 0.), 'units': ('B', 30.), 'sum': ('total', 63)}),
                (88, 99, mb('109')),
                (111, 122, mb('448')),
                (134, 145, mb('781')),
                (156, 166, gb('1', '1')),
                (179, 190, gb('1', '6')),
                (201, 212, gb('2', '0')),
                (224, 235, gb('2', '5')),
                (244, 251, gb('3', '0')),
                (251, 257, gb('3', '6')),
                (262, 262, gb('3', '9', True)),
            ]

    def put(self, f, i):
        if self.pdf:
            x = origin(i, PDF_IN, PDF_OUT, 165, 242)
            v = (x - 316.) / 56.
            center, factor = 1551 + 5.5 * v, 1. + .19 * v
        else:
            x = origin(i, ZIP_IN, ZIP_OUT, 39, 120)
            v = (x - 222.) / 34.
            center, factor = 503 + 2.5 * v, 1. + .16 * v
        width = round(329 * factor)
        x0, y0 = x - 10, round(center) - 26
        target = f[y0:y0 + 55, x0:x0 + width]
        ink = np.zeros_like(target, 'f')

        def paint(key, position, dy=0., strength=1., limit=None):
            pixels, src_scale, src_top, off = self.tokens[key]
            s = factor / src_scale
            dx = 10. + (position + off) * factor
            shift = center - y0 - src_top * s + dy * factor
            t = np.float32([[s, 0, dx], [0, s, shift]])
            layer = cv.warpAffine(pixels, t, (width, 55), flags=cv.INTER_CUBIC)
            if limit is not None:
                cols = (np.arange(width) - 10.) / factor
                layer *= soft((limit - cols) / 5.)[None, :, None]
            np.maximum(ink, layer * strength, out=ink)

        for (start, end, first), (_, _, second) in zip(self.timeline, self.timeline[1:]):
            if i >= end:
                continue
            tick = np.clip((i - start) / (end - start), 0., 1.)
            phase = soft(tick)
            # Stationary suffixes preserve the reference's left alignment.
            # Move a changing width ahead of wider digits and behind narrower
            # ones. Clip the last digit at its moving right margin.
            amount_limit = None
            shift = phase
            dual = 'sum' in first and 'sum' in second
            if dual:
                at, bt = first['sum'][1], second['sum'][1]
                if bt > at:
                    shift = soft(tick / .67)
                elif bt < at:
                    shift = soft((tick - .33) / .67)
                prev, nxt = first['units'][1], second['units'][1]
                amount_limit = prev + (nxt - prev) * shift
            for part in sorted(first.keys() | second.keys()):
                a, b = first.get(part), second.get(part)
                if a and b and a[0] == b[0]:
                    paint(a[0], a[1] + (b[1] - a[1]) * shift)
                    continue
                dx = shift * (bt - at) if dual and part == 'units' else 0.
                nx = (1. - shift) * (at - bt) if dual and part == 'units' else 0.
                limit = amount_limit if part in ('amount', 'tenths') else None
                if a:
                    paint(a[0], a[1] + dx, -31. * phase, 1. - phase ** 1.35, limit)
                if b and phase > 0:
                    paint(b[0], b[1] + nx, 31. * (1. - phase),
                          1. - (1. - phase) ** 1.35, limit)
            break
        else:
            for item in self.timeline[-1][2].values():
                paint(*item)
        y = np.arange(55, dtype='f') - (center - y0)
        mask = soft((28. - np.abs(y)) / 5.)
        target[:] = np.rint(252. - ink * mask[:, None, None]).clip(0., 255.).astype('uint8')


@lru_cache(maxsize=2)
def layout(still, pdf):
    return Document(still, pdf)


def ios(still, i, f):
    if 37 <= i <= 257:
        layout(still, False).put(f, i)
    if 161 <= i <= 257:
        layout(still, True).put(f, i)
    return f
