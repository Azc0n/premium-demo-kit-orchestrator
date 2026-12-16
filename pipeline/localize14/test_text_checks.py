"""Regression tests for detectable losses. Run with python -m unittest test_text_checks."""
import unittest
from unittest.mock import patch

import cv2 as cv
import numpy as np

from text_checks import channel, gallery, retention, selector, edge_ellipsis


class GlassTest(unittest.TestCase):
    def test_sides_are_independent(self):
        ref = np.ones((24, 500), dtype=bool)
        partial = ref.copy()
        partial[:, -12:] = False
        left, total, right = retention(ref, partial)
        self.assertGreater(total, .95)
        self.assertLess(right, .5)
        self.assertEqual(left, 1.)

    def test_incomplete_gallery_label_even_for_one_frame(self):
        source = np.full((1170, 780, 3), 232, np.uint8)
        cv.putText(source, 'Create your wallpaper here', (115, 1090),
                   cv.FONT_HERSHEY_SIMPLEX, 1.2, (245, 128, 8), 3)
        def movie(lost):
            for i in range(245, 267):
                u = min(1., (i - 231) / 21.)
                dy = round((39 + round(1595 * (1 - u) ** 3.7 * (1 + 2.7 * u))) * 130 / 201)
                image = np.roll(source, dy, axis=0)
                if i == lost:
                    image[:, :195] = 238
                yield i, image
        with patch('text_checks.read_frames', return_value=movie(None)):
            self.assertEqual(gallery(None, source)['status'], 'ok')
        with patch('text_checks.read_frames', return_value=movie(261)):
            self.assertEqual(gallery(None, source)['status'], 'inspect')

    def test_gallery_preview_must_wait_for_the_tap(self):
        from ios.gallery_frames import gallery_timing
        source = np.full((1170, 780, 3), 232, np.uint8)
        source[1130:, 295:534] = 65
        cv.putText(source, 'Set a Color as Wallpaper', (115, 1090),
                   cv.FONT_HERSHEY_SIMPLEX, 1.2, (245, 128, 8), 3)
        early = source.copy()
        early[1131:] = 235
        self.assertEqual(gallery_timing({276: source}), (276, 0))
        self.assertEqual(gallery_timing({275: source, 276: early}), (275, 3))
        image = np.roll(source, 25, axis=0)
        covered = np.roll(early, 25, axis=0)
        sequence = [(i, covered if i == 261 else image) for i in range(252, 267)]
        with patch('text_checks.read_frames', return_value=iter(sequence)):
            result = gallery(None, source, 275)
            self.assertEqual(result['status'], 'inspect')
            self.assertEqual(result['worstFooterFrame'], 261)
            self.assertEqual(result['minimumCoverage'], [1., 1., 1.])

    def test_clipped_native_source_is_not_a_valid_reference(self):
        caption = np.zeros((57, 600), np.uint8)
        cv.putText(caption, 'Choisir dans la galerie', (20, 34),
                   cv.FONT_HERSHEY_SIMPLEX, 1., 255, 2)
        self.assertFalse(edge_ellipsis(caption))
        for x in (465, 474, 483):
            cv.circle(caption, (x, 32), 2, 255, -1)
        self.assertTrue(edge_ellipsis(caption))
        self.assertTrue(edge_ellipsis(caption[:, ::-1]))

    def test_two_native_previews_and_localized_button(self):
        source = np.full((1170, 780, 3), 244, np.uint8)
        cv.putText(source, 'Choose a photo', (177, 1080), cv.FONT_HERSHEY_SIMPLEX,
                   1.2, (246, 124, 12), 3)

        def movie(fault):
            for i in range(175, 232):
                f = np.roll(source, 14, axis=0)
                active = 180 <= i < 216
                phase = max(0., min(1., (i-180)/14., (222-i)/16.))
                if fault == 'wall' or fault == 'flash' and i == 190:
                    phase = 0.
                f[320:400, 697:758] = (145, 175, 134 + 84*phase)
                x = 565 if active and fault != 'selection' else 390
                f[835:970, x-79:x-76] = (209, 90, 118)
                f[835:970, x+77:x+80] = (209, 90, 118)
                if i == 206 and fault == 'ink':
                    f[1060:1123, :215] = 244
                yield i, f

        for failure in (None, 'wall', 'selection', 'ink', 'flash'):
            with patch('text_checks.read_frames', return_value=movie(failure)):
                result = selector(None, source)
                self.assertEqual(result['status'], 'inspect' if failure else 'ok')

    def test_sponsor_edge_and_toolbar(self):
        source = np.zeros((1170, 780, 3), np.uint8)
        source[722:995, 20:631] = 255
        source[1035:1117] = 235
        cv.putText(source, 'Notifications', (270, 1090),
                   cv.FONT_HERSHEY_SIMPLEX, 1., (0, 0, 0), 3)
        master = source.copy()
        master[1060:1075, 135:160] = 0  # next post, outside the button
        for fault in ('none', 'card', 'label', 'leak'):
            bad = source.copy()
            cv.circle(bad, (683, 1077), 15, (0, 0, 0), 3)
            if fault == 'card':
                bad[877:950, 552:631] = 0
            if fault == 'label':
                bad[1045:1100, 265:305] = 225
            if fault == 'leak':
                bad[1060:1075, 135:160] = 0
            with patch('text_checks.read_frames', side_effect=[
                    iter([(122, master)]), iter([(108, source), (109, bad)])]):
                self.assertEqual(channel(None, None, True)['status'],
                                 'ok' if fault == 'none' else 'inspect')


if __name__ == '__main__':
    unittest.main()
