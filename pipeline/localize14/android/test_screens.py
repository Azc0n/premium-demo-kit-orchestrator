"""Motion and detector tests for the Review 17 Android scenes. No takes are needed."""
import unittest

import cv2 as cv
import numpy as np

# Grading modules share the import path of the main Android finisher.
import grade14  # noqa: F401
import article14
import screen_beats
import status_icons


def bar(icons, noise=0.):
    """A light system bar with Wi-Fi wedges at the given left edges and a battery."""
    frame = np.full((1170, 780, 3), 236., 'f')
    for left in icons:
        wedge = np.float32([[left, 43], [left+29, 43], [left+14.5, 62]])
        cv.fillPoly(frame, [np.int32(wedge)], (96, 96, 96))
    cv.rectangle(frame, (711, 38), (725, 62), (96, 96, 96), -1)
    frame += np.random.default_rng(4).normal(0., noise, frame.shape)
    return np.uint8(np.clip(frame, 0, 255))


class Article(unittest.TestCase):
    def test_one_smooth_journey(self):
        path = article14.journey()
        self.assertEqual(len(path), article14.END-article14.START+1)
        self.assertEqual((path[0], path[-1]), (0., 1.))
        speed = np.diff(path)*4600.
        self.assertGreaterEqual(speed.min(), 0.)
        # Both insertions happen while the page keeps moving.
        for frame in range(320, 420):
            self.assertGreater(speed[frame-article14.START], 3.)
        self.assertLess(np.abs(np.diff(speed)).max(), .6)
        self.assertLess(speed[-1], .3)


class StatusIcons(unittest.TestCase):
    def test_second_radio_icon(self):
        self.assertTrue(status_icons.duplicated(bar((635, 669))))
        self.assertFalse(status_icons.duplicated(bar((669,))))

    def test_missing_radio_icon(self):
        self.assertTrue(status_icons.incomplete(bar(())))
        self.assertFalse(status_icons.incomplete(bar((669,))))
        # No bar at all is not a fault, some takes start below it.
        self.assertFalse(status_icons.incomplete(np.full((1170, 780, 3), 236, 'u1')))

    def test_wallpaper_is_not_an_icon(self):
        self.assertFalse(status_icons.duplicated(bar((669,), noise=9.)))


class Beats(unittest.TestCase):
    def test_lock_opens_with_the_ios_pair(self):
        script = dict(beats=[dict(t=0., action='command', name='logGeometry')])
        profile = {}
        screen_beats.apply(None, 'message_privacy_legacy', 'B', profile, script)
        beat = next(b for b in script['beats'] if b.get('name') == 'playPremiumLock')
        self.assertEqual(round(beat['t']*60)+script['idleFrames'], 512)

    def test_first_pass_is_untouched(self):
        script = dict(beats=[])
        screen_beats.apply(None, 'message_privacy_legacy', 'A', {}, script)
        self.assertEqual(script, dict(beats=[]))


if __name__ == '__main__':
    unittest.main()
