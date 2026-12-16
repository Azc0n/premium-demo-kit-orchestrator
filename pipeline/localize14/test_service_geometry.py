"""Service tint checks on wide Android labels without device recordings."""
import unittest

import numpy as np

from android.geometry_check import service_rows


def labels(count):
    frame = np.full((1170, 780, 3), (198, 166, 210), 'u1')
    # BGR samples of the rose-to-violet gradient at either end of a wide
    # translated label. Red on the right overlaps raw wallpaper values.
    gradient = np.linspace((151, 91, 180), (145, 88, 143), 580, dtype='u1')
    for i in range(count):
        top = 1004 - 58*i
        frame[top:top+44, 100:680] = gradient
        frame[top+12:top+32, 130:650:8] = 250
    return frame


class ServiceGeometry(unittest.TestCase):
    def test_wide_violet_edge(self):
        for count in (1, 5):
            self.assertEqual(service_rows(labels(count), count), (count, 0.))

    def test_native_stripe_on_either_side(self):
        for count in (1, 5):
            for x, color in ((106, (123, 103, 134)), (632, (116, 99, 117)),
                             (210, (122, 101, 151)), (400, (141, 112, 145))):
                with self.subTest(count=count, x=x):
                    frame = labels(count)
                    frame[1004:1048, x:x+40] = color
                    found, fraction = service_rows(frame, count)
                    self.assertEqual(found, count)
                    self.assertGreater(fraction, .05)

    def test_missing_row(self):
        frame = labels(5)
        frame[1004:1048] = 255
        self.assertEqual(service_rows(frame, 5)[0], 4)


if __name__ == '__main__':
    unittest.main()
