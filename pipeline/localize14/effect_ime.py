"""Protect the Android composer while the numeric IME closes after Send."""
import numpy as np


class Composer:
    # The approved keyboard plate starts at y=904. For one or two frames the
    # system number row can rise above it, even over the voice button. At
    # both margins the wallpaper is saturated and the keyboard is neutral.
    # Keep only the strip hidden by that row from the last exposed input
    # of the same capture, never the surrounding chat or the animation clock.
    first = 798
    end = 904

    def __init__(self):
        self.previous = None

    @staticmethod
    def planes(data):
        flat = np.frombuffer(data, dtype=np.uint8)
        n = 780 * 1170
        return (flat[:n].reshape(1170, 780),
                flat[n:n+n//4].reshape(585, 390),
                flat[n+n//4:].reshape(585, 390))

    def apply(self, data, i):
        if not 618 <= i < 633:
            return
        y, u, v = self.planes(data)
        chroma = slice(self.first // 2, self.end // 2)
        strip = y[self.first:self.end], u[chroma], v[chroma]
        edges = np.stack([c[:, (1, 2, -3, -2)] for c in strip[1:]])
        neutral = (np.abs(edges.astype(np.int16) - 128) < 10).all(axis=(0, 2))
        bright = np.minimum(strip[0][::2, 3], strip[0][::2, -4]) > 180
        covered = np.flatnonzero(neutral & bright)
        if covered.size:
            if self.previous is None:
                raise ValueError('Missing exposed composer before IME switch')
            # Include the antialiased edge on the 4:2:0 chroma grid.
            top = max(0, int(covered[0]) - 2)
            for plane, source, start in zip(strip, self.previous, (2*top, top, top)):
                plane[start:] = source[start:]
        self.previous = tuple(plane.copy() for plane in strip)
