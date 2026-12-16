import unittest

import numpy as np

from effect_ime import Composer


class TestKeyboardSwitch(unittest.TestCase):
    @staticmethod
    def packet():
        data = bytearray(780 * 1170 * 3 // 2)
        y, u, v = Composer.planes(data)
        y[:] = 198
        u[:] = 98
        v[:] = 108
        y[828:855,114:130] = 123
        return data

    def test_rescue_only_obscured_input(self):
        patch = Composer()
        clean = self.packet()
        patch.apply(clean, 622)
        for index, start in ((623, 818), (624, 860)):
            data = self.packet()
            y, u, v = patch.planes(data)
            y[start:904] = 216
            y[start+10:start+29,34:51] = 27
            u[start//2:452] = v[start//2:452] = 128
            y[801:810, 495:515] = 90 + index % 2
            y[906:] = 99
            expected = self.packet()
            reference = patch.planes(expected)[0]
            reference[801:810, 495:515] = y[801:810, 495:515]
            reference[906:] = 99
            patch.apply(data, index)
            self.assertEqual(expected, data)

    def test_unobstructed_frames_stay_intact(self):
        patch = Composer()
        data = self.packet()
        patch.apply(data, 618)
        y, u, v = patch.planes(data)
        y[834:870] = 225
        u[417:435, :180] = v[417:435, :180] = 128
        original = bytes(data)
        patch.apply(data, 624)
        self.assertEqual(data, original)
        u[:] = v[:] = 128
        original = bytes(data)
        patch.apply(data, 645)
        self.assertEqual(data, original)


class TestGridReadiness(unittest.TestCase):
    def test_single_faded_cell(self):
        from polish.thumb_check import picker_ink
        frame = np.full((1170, 780, 3), 249, dtype=np.uint8)
        for n in range(32):
            row, col = divmod(n, 8)
            y, x = 250 + 70*row, 180 + 70*col
            if n != 7:
                frame[y:y+30, x:x+30, 0] = 60
        self.assertTrue((picker_ink(frame) == 900).all())
        for n in (0, 1, 4, 10, 13, 22, 23, 31):
            row, col = divmod(n, 8)
            y, x = 250 + 70*row, 180 + 70*col
            frame[y:y+30, x:x+30, 0] = 201
            self.assertEqual(np.flatnonzero(picker_ink(frame) < 150).tolist(),
                             [n - int(n > 7)])
            frame[y:y+30, x:x+30, 0] = 60
