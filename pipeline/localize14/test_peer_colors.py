"""Spatial checks for both localized profile palettes at capture resolution."""
from types import SimpleNamespace
import unittest
import numpy as np

from polish.page15 import NATIVE_CARD
from polish.peer_status import STATUS, STOPS, coverage, restore_status


class PeerColorsTest(unittest.TestCase):
    def test_handle_and_qr_fit_even_at_page_edge(self):
        for width in (780, 721, 83, 65):
            mask = np.ones((941, width))
            mask[NATIVE_CARD] = 0.
            self.assertFalse(mask[795:834, 64:298].any())
            self.assertFalse(mask[760:830, 676:716].any())
            self.assertTrue(mask[:700].all())

    def test_label_is_anchored_to_the_page_and_not_the_backdrop(self):
        shots = {}
        for step, contrast in zip(STOPS, (12, 16, 7, 9)):
            frame = np.full((500, 780, 3), (142, 73, 115), np.uint8)
            frame[444:469, 343:346] += contrast
            frame[444:469, 399:402] += contrast
            frame[444:469, 402] += contrast // 2
            shots[step] = frame
        # A decoration in just one anchor cannot become a white glyph.
        shots[325][450:470, 410:413] += 20
        palette = SimpleNamespace(path=range(7), surfaces=[
            np.full_like(shots[241], (90 + j * 10, 82, 145)) for j in range(7)])
        restore_status(shots, palette)
        for band in palette.surfaces:
            self.assertGreater(band[450, 400].min(), 225)
            self.assertTrue(np.all(band[450, 400] > band[450, 402]))
            self.assertTrue(np.all(band[450, 402] > band[450, 404]))
            np.testing.assert_array_equal(band[460, 411], band[460, 404])
        np.testing.assert_array_equal(shots[241][STATUS], palette.surfaces[0][STATUS])

    def test_missing_label_fails_the_take(self):
        shots = dict.fromkeys(STOPS, np.zeros((500, 780, 3), np.uint8))
        with self.assertRaises(ValueError):
            coverage(shots)


if __name__ == '__main__':
    unittest.main()
