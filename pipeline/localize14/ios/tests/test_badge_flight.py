import sys
import runpy
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from badge_flight import STUDIO, appearance, verify
from native import P, read
from scenario import apply_timeline


class BadgeFlightTests(unittest.TestCase):
    def setUp(self):
        take = read(P/'catalog.json')['profile_badge']
        self.script = take['script']
        self.plan = apply_timeline(self.script, take['profile'], directed=True)
        self.cues = {b['cue']['id']: b for b in self.script['beats']}

    def test_translucent_source_touching_the_moving_badge(self):
        from check_badge import check_outline
        for header in (True, False):
            resting = np.zeros((46, 54), np.int16)
            resting[12:34, 16:38] = 180
            moving = np.roll(resting, (5, 3), axis=(0, 1))
            check_outline([resting, moving], 1, 1, 0, header)
            # A connected-components check still sees a single shape.
            doubled = np.maximum(moving, resting // 2)
            with self.assertRaisesRegex(ValueError, 'outline on frame 1'):
                check_outline([resting, doubled], 1, 1, 0, header)

    def test_gloss_at_rest_with_identical_outline(self):
        from check_badge import check_flat
        badge = np.full((32, 32, 3), 255, np.int16)
        badge[8:24, 8:24] = [240, 145, 20]
        glossy = badge.copy()
        glossy[8:16, 8:24] = [240, 190, 85]
        check_flat([badge, badge + 2], 1, 1, 0, False)
        with self.assertRaisesRegex(ValueError, 'colour changed'):
            check_flat([badge, glossy], 1, 1, 0, False)

    def test_measure_first_crossing_even_on_reverse_and_plateau(self):
        from compare_badge import landmarks
        travel = np.array([0, 20, 50, 50, 48, 80, 100])
        for series in (travel, 100 - travel):
            np.testing.assert_allclose(landmarks(series, 27), [27.5, 29, 32.5])
        with self.assertRaises(ValueError):
            landmarks([30, 30, 30], 27)

    def test_native_shape_and_colour_return_on_separate_envelopes(self):
        ease = runpy.run_path(str(STUDIO/'flight8.py'))['ease']
        for way, colour, outline, end in [(0, 47, 51, 58), (1, 44, 48, 51)]:
            samples = [appearance(way, n, ease) for n in range(end + 1)]
            self.assertEqual(samples[0], (1, 1))
            self.assertTrue(0 < samples[3][0] < samples[3][1] < 1)
            self.assertEqual(samples[6][0], 0)
            self.assertEqual(samples[8], (0, 0))
            self.assertTrue(0 < samples[colour][0] < samples[colour][1] == 1)
            self.assertEqual(samples[outline:], [(1, 1)] * (end - outline + 1))

    def test_both_transitions_and_sticker_share_the_five_second_clock(self):
        self.assertEqual(self.plan['frames'], 300)
        self.assertEqual(self.plan['checks']['loop'], ['t0', 'tEnd'])
        taps = [b['target'] for b in self.script['beats'] if b['action'] == 'tap']
        self.assertEqual(taps, ['nav.back', 'chatList.row:' + self.script['start']['peer']])
        for name, kind, tap, frame in [('toList', 'pop', 'backToChats', 27),
                                       ('toHeader', 'push', 'premiumChat', 149)]:
            arm, gesture = self.cues[name], self.cues[tap]
            self.assertTrue(arm['hidden'])
            self.assertEqual(arm['params']['row'], self.script['start']['peer'])
            self.assertEqual(arm['params']['kind'], kind)
            self.assertEqual(arm['cue']['settled'], gesture['target'])
            self.assertEqual(gesture['cue']['overlap'], name)
            contact = round(60 * arm['cue']['earliest'])
            self.assertEqual(contact + gesture['cue'].get('ringDelayFrames', 0), 23 if kind == 'pop' else 143)
            launch = 60 * (arm['cue']['earliest'] + arm['params']['delay'])
            self.assertAlmostEqual(launch, frame, places=4)
        duck, resume = self.cues['duckStart'], self.cues['duckReturn']
        self.assertEqual(resume['cue']['overlap'], 'premiumChat')
        start = duck['params']['frame'] - round(duck['cue']['at'] * 60)
        reset = round((self.cues['toHeader']['cue']['earliest'] + resume['cue']['delay']) * 60)
        self.assertEqual(reset, 140)
        self.assertEqual((resume['params']['frame'] + 300 - reset) % 180, start % 180)

    def test_only_accept_two_complete_cached_flights_with_reciprocal_anchors(self):
        lines = ['warmup starFlight: joined native header and row']
        for prefix, mode in [('warmup ', 'prepared'), ('', 'cached')]:
            start = 'frame 0' if prefix else 'scheduled'
            for kind, count, src, dst in [('pop', 59, 'header', 'row'), ('push', 52, 'row', 'header')]:
                for msg in [f'{kind} {mode} {count} poses',
                            f'{start} at +70 ms, {count} frames, source {src}, target {dst}',
                            f'done ({count} frames)']:
                    lines.append(prefix + 'starFlight: ' + msg)
        log = '\n'.join(lines)
        self.assertEqual([f['frames'] for f in verify(log, self.plan)], [59, 52])
        for invalid in [log.split('\n', 1)[1], log.replace('push cached', 'push prepared'), log.rsplit('\n', 1)[0],
                        log.replace('target header', 'target other'), log.replace('scheduled', 'frame 0')]:
            with self.assertRaises(ValueError):
                verify(invalid, self.plan)
