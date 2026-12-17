"""The native channel list: exposure selection, the still wallpaper and the device corners."""
from pathlib import Path
import sys
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE/'art'), str(HERE/'ios'), str(HERE.parent/'tools')]
import background_check
import channel_scroll
import device_corners


class ChannelTest(unittest.TestCase):
    def test_every_output_frame_gets_its_own_list_position(self):
        # Four recordings of each 60 Hz position, two positions lost.
        ticks = np.arange(0, 84)
        place = 1600. * channel_scroll.ease((ticks / 60. - .1) / 1.168)
        path = np.repeat(place, 4)
        path = np.delete(path, np.r_[160:164, 240:244])
        nominal = np.arange(84) * 4.
        goal = 1600. * channel_scroll.ease((ticks / 60. - .1) / 1.168)
        chosen, error = channel_scroll.assign(path, np.arange(len(path)), goal, nominal)
        self.assertTrue(np.all(np.diff(chosen) > 0))
        self.assertLessEqual(np.count_nonzero(error > 1.), 2)

    def test_wallpaper_shift_patch_and_compression(self):
        rng = np.random.default_rng(17)
        base = np.full((870, 41), 178.)
        for y, x in zip(rng.integers(5, 860, 160), rng.integers(1, 36, 160)):
            base[y:y+3, x:x+4] -= 22
        base += np.linspace(0, 30, 870)[:, None]
        still = np.stack([np.uint8(np.clip(base + rng.normal(0, 1.5, base.shape), 0, 255)) for _ in range(36)])
        self.assertEqual(background_check.measure(still)['status'], 'ok')
        moved = still.copy()
        moved[14] = np.roll(moved[14], 3, axis=0)
        self.assertEqual(background_check.measure(moved)['shiftFrame'], 14)
        self.assertEqual(background_check.measure(moved)['status'], 'inspect')
        patched = still.copy()
        patched[20, 300:380] += 14
        self.assertEqual(background_check.measure(patched)['status'], 'inspect')

    def test_viewfinder_is_concentric_with_the_screen(self):
        for name, scale in (('iOS', .68), ('Android', .74)):
            corner = device_corners.load(HERE/'bootstrap/bezels'/f'{name} Top.png', 780)
            width = round(780 * scale)
            card = device_corners.card(corner, width, 900, 780)
            points, extent = device_corners.contour(card)
            # The curve of the same mask, reduced with the screen.
            diagonal = points[np.abs(points[:, 0] - points[:, 1]).argmin()].mean()
            self.assertAlmostEqual(diagonal / scale, {'iOS': 35, 'Android': 32}[name], delta=1.2)
            frame = np.asarray(device_corners.viewfinder(card, 34, 1., 340), 'f')
            y, x = np.nonzero(frame[:150, :150] > 120)
            points = points[:len(points) // 4]
            for py, px in list(zip(y, x))[::40]:
                gap = np.hypot(points[:, 0] + 34 - px - .5, points[:, 1] + 34 - py - .5).min()
                if min(py, px) < 34 + extent - 8:
                    self.assertAlmostEqual(gap, 11.5, delta=2.6)


if __name__ == '__main__':
    unittest.main()
