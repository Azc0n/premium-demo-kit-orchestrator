"""Scroll sampling and edge detector tests for the Android chats. No takes are needed."""
import unittest

import cv2 as cv
import numpy as np

import backdrop_check
import present14
import scroll_grid
import scrollbar_check
import translate_title
import voice_timer_check


class Grid(unittest.TestCase):
    def test_window_follows_the_script(self):
        beat = dict(t=1.5, action='scroll', target='chat', duration=.5, params={'clipGrid': True})
        still = dict(beat, t=3., params={})
        self.assertEqual(list(scroll_grid.windows(dict(beats=[beat, still]))), [(90, 120)])
        self.assertEqual(list(scroll_grid.windows(dict(beats=[beat], idleFrames=4))), [(94, 124)])

    def test_one_position_for_every_slot(self):
        # The list moves just past the middle of a slot, and the sampler may
        # run one position ahead. A movie that starts inside the list then
        # refreshes the screen at another moment and must not cost a position.
        rng = np.random.default_rng(7)
        page = rng.integers(0, 255, (1748+40*30, 804, 3), np.uint8)
        picker = present14.Picker(0, 1206, 'no_ads', [(4, 24)])
        seq, chosen = 0, []
        for tick in range(30):
            for phase in (.08, .56) if tick >= 14 else (.56,):
                top = 30*int(tick+phase+.46)
                screen = page[top:top+1748].copy()
                screen[200:420, 60:500] = rng.integers(0, 255, 3)
                picker.push(tick+phase, (seq, top, screen.tobytes()))
                seq += 1
            if tick >= 4:
                chosen.append(picker.choose(tick-4, 4)[1])
        self.assertEqual(np.diff(chosen[4:25]).tolist(), [30]*20)

    def test_profile_measures_the_list(self):
        page = np.random.default_rng(3).integers(0, 255, (1400, 780, 3), np.uint8)
        a, b = (scroll_grid.profile(page[top:top+1170]) for top in (0, 37))
        self.assertEqual(scroll_grid.step(a, b)[0], 37)


class ReturningLabel(unittest.TestCase):
    def page(self, *words):
        frame = np.full((1170, 780, 3), 238, np.uint8)
        for text, x in words:
            cv.putText(frame, text, (x, 258), cv.FONT_HERSHEY_SIMPLEX, 1., (40, 140, 220), 3, cv.LINE_AA)
        return frame

    def test_only_the_settled_label_stays(self):
        settled = self.page(('Translate', 250))
        frame = self.page(('Translate', 250), ('(Uk)', 430))
        frame[:, 660:] = (190, 80, 170)         # the chat still leaving to the right
        edit = type('Edit', (), {'still': staticmethod(lambda i: settled)})
        translate_title.returned(edit, 520, frame)
        self.assertLess(np.abs(frame[218:277, 70:640].astype(int)-settled[218:277, 70:640]).max(), 8)
        self.assertTrue((frame[:, 660:] == (190, 80, 170)).all())
        before = frame.copy()
        translate_title.returned(edit, 500, frame)
        self.assertTrue((frame == before).all())


class Indicator(unittest.TestCase):
    def shade(self, *spans):
        rows = np.random.default_rng(5).normal(0., .004, scrollbar_check.ROWS.stop-scrollbar_check.ROWS.start)
        for top, bottom, tint in spans:
            rows[top:bottom] += tint
        return rows

    def test_thumb(self):
        found = list(scrollbar_check.strips(self.shade((300, 560, scrollbar_check.THUMB))))
        self.assertEqual([(a, b) for a, b, _ in found], [(396, 656)])
        # One end may be covered by the input.
        self.assertTrue(list(scrollbar_check.strips(self.shade((700, 966, scrollbar_check.THUMB)))))

    def test_other_edges(self):
        for span in ((300, 560, -.12), (300, 560, .364), (300, 340, scrollbar_check.THUMB), (0, 966, scrollbar_check.THUMB)):
            self.assertFalse(list(scrollbar_check.strips(self.shade(span))), span)


class RecordingTimer(unittest.TestCase):
    def clip(self, *inks):
        frames = {}
        for k, ink in enumerate(inks):
            frame = np.full((1170, 780, 3), 240, np.uint8)
            cv.putText(frame, '0:01,5', (110, 1120), cv.FONT_HERSHEY_SIMPLEX, 1., (240-ink,)*3, 3, cv.LINE_AA)
            frames[voice_timer_check.WINDOW[0]+k] = frame
        return frames

    def test_timer_may_only_fade(self):
        fading = voice_timer_check.timer(self.clip(170, 136, 100, 64, 28, 12, 4, 4))
        self.assertFalse(fading['failed'])
        late = voice_timer_check.timer(self.clip(170, 136, 100, 64, 28, 117, 80, 60))
        self.assertEqual(late['failed'], [399, 400, 401])
        self.assertTrue(voice_timer_check.timer(self.clip(0, 0, 0, 0, 0, 0, 0, 0))['failed'])


class Backdrop(unittest.TestCase):
    def test_moving_wallpaper(self):
        wall = np.full((1170, 780, 3), 170, np.uint8)
        wall[::24] = 120
        wall[:, ::9] = 140
        frames = {i: wall.copy() for i in range(12)}
        self.assertFalse(backdrop_check.backdrop(frames)['failed'])
        frames[5] = np.roll(wall, 4, axis=0)
        result = backdrop_check.backdrop(frames)
        self.assertEqual((result['failed'], result['max_shift_px']), ([5], 4))


if __name__ == '__main__':
    unittest.main()
