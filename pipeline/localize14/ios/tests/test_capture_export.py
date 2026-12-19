import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import av
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import continuous as c
from capture_art import artwork, BiteSource
from capture_clock import ordered_frames, select_frames
from loop_check import measure


class CaptureExportTests(unittest.TestCase):
    def test_keyboard_corner_requires_both_sync_colors_on_adjacent_ticks(self):
        def find(live, first=True, gap=1):
            times = [25, 26, 26 + gap, 27 + gap, 28 + gap]
            frames = []
            for idx, t in enumerate(times):
                image = np.full((874, 402, 3), 130, 'u1')
                if idx == 1 and first:
                    image[-16:-4, 8:22] = [255, 0, 255]
                if idx == 2:
                    image[-16:-4, 8:22] = [0, 255, 255]
                frame = av.VideoFrame.from_ndarray(image, format='rgb24').reformat(
                    format='yuv420p', dst_colorspace='ITU709')
                frame.time_base = Fraction(1, 60)
                frame.pts = t
                frames.append(frame)
            report = dict(region='top', frames=3, system_keyboard=live)
            result = list(select_frames(frames, times, Fraction(1, 60), 402, report))
            return [f.pts for f in result], report['clock']['marker_sample']
        self.assertEqual(find(True), ([26, 27, 28], 'keyboard_corner'))
        for options in [dict(live=False), dict(live=True, first=False), dict(live=True, gap=2)]:
            with self.assertRaisesRegex(c.CaptureMiss, 'No sync stripe'):
                find(**options)

    @unittest.skipUnless(shutil.which('ffmpeg'), 'Needs the ffmpeg export dependency')
    def test_encoded_loop_and_clean_export_keep_the_original_last_frame(self):
        # A small real recording with an off-crop sync stripe and a deliberate
        # end-state mismatch. The report should flag it without hiding it.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            c.write(root / 'taps.json', dict(screen_width_pt=402, taps=[dict(t=.05, x=201, y=500)]))
            source = np.full((32, 874, 402, 3), 130, 'u1')
            source[21, 4:16, 8:72] = [255, 0, 255]
            source[22, 4:16, 8:72] = [0, 255, 255]
            source[25:, 300:] = 220
            subprocess.run(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                            '-s', '402x874', '-r', '60', '-i', 'pipe:0', '-c:v', 'libx264',
                            '-pix_fmt', 'yuv420p', str(root / 'take.raw.mp4')], input=source.tobytes(), check=True)
            with patch('continuous.events', side_effect=lambda _: dict(
                    region='bottom', frames=8, stalls=[], loop_geometry_matches=True)):
                a = c.render(root, root / 'a.mp4', loop_preview=True)
                b = c.render(root, root / 'b.mp4', rings=False)
            self.assertEqual(a['source_frames'], list(range(21, 29)))
            self.assertEqual(a['source_frames'], b['source_frames'])
            self.assertEqual(a['loop_visual']['inspect'], ['full'])
            self.assertGreater(a['judder']['clean_tap_frames'], 0)
            self.assertEqual(b['judder']['clean_tap_frames'], 0)
            self.assertFalse(a['judder']['retry'])

            def pictures(name):
                with av.open(str(root / name)) as movie:
                    return [frame.to_ndarray(format='gray').tobytes() for frame in movie.decode(video=0)]

            one = pictures('a.mp4')
            self.assertNotEqual(one[-1], one[0])
            self.assertNotEqual(one[3], pictures('b.mp4')[3])
            self.assertEqual(pictures('a.loop.mp4'), one * 3)

    def test_order_and_equal_time_updates(self):
        pts = [0, 10, 11, 11, 20]
        decoded = [SimpleNamespace(pts=t, index=i) for i, t in enumerate([0, 11, 10, 11, 20])]
        clock = dict(reordered_at=[])
        self.assertEqual([f.index for f in ordered_frames(decoded, pts, clock)], [0, 2, 1, 3, 4])
        self.assertEqual(clock['reordered_at'], [1])
        with self.assertRaises(ValueError):
            list(ordered_frames(decoded[:-1], pts, clock))

    def test_clock_exact_half_tick_and_origin(self):
        base = 1 << 46
        times = [base + n for n in (0, 4, 5, 15, 20, 25, 30)]
        slots = c.slots(times, 4, time_base=Fraction(1, 600))
        self.assertEqual(slots.tolist(), [1, 2, 4, 6])

    def test_cyan_is_second_tick_and_missing_slot_is_reported(self):
        times = [50, 60, 70, 90, 100]
        frames = [SimpleNamespace(pts=t) for t in times]
        report = dict(region='top', frames=5)
        with patch('capture_clock.sync_phase', side_effect=[None, None, 1]):
            result = list(select_frames(frames, times, Fraction(1, 600), 402, report))
        self.assertEqual([f.pts for f in result], [60, 70, 70, 90, 100])
        self.assertEqual(report['repeated_source_slots'], [2])
        self.assertEqual(report['clock']['long_intervals'], [dict(frame=3, ms=33.333)])
        self.assertAlmostEqual(report['start'], .1)
        with self.assertRaises(ValueError):
            c.slots([70, 80], 2, time_base=Fraction(1, 600), phase=1)

    def test_straddling_drag_updates_are_preserved(self):
        for times, expected in [([0, 6, 14, 27, 38, 50], [0, 1, 2, 3, 4]),
                                ([0, 12, 14, 27, 38, 50], [0, 2, 2, 3, 4]),
                                ([0, 14, 14, 27, 38, 50], [0, 2, 2, 3, 4])]:
            self.assertEqual(c.slots(times, 5, time_base=Fraction(1, 600)).tolist(), expected)

    def test_recover_complete_60hz_runs_at_either_side_of_a_bin_edge(self):
        for pts in ([0, 14, 24, 35, 44, 54, 64], [0, 6, 15, 24, 34, 45, 56, 70]):
            clock = {}
            indices = c.slots(pts, 7, time_base=Fraction(1, 600), clock=clock)
            self.assertEqual(indices.tolist(), list(range(7)))
            self.assertTrue(clock['retained_cadence'])
        # A real hold followed by two sub-updates is not a continuous run.
        pts = [0, 10, 29, 30, 40]
        self.assertEqual(c.slots(pts, 5, time_base=Fraction(1, 600)).tolist(), [0, 1, 1, 3, 4])

    def test_drag_uses_sampled_client_path(self):
        track = SimpleNamespace(width=1206, height=2622)
        geo = c.geometry(track, 'bottom', 402)
        self.assertEqual(geo.crop, (0, 813, 1206, 1809))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            tap = dict(kind='drag', t=1, x=10, y=300, to=[210, 300],
                       duration=.5, progress=[0, 0, .8, 1, 1])
            c.write(path/'taps.json', dict(screen_width_pt=402, taps=[tap]))
            report = dict(frames=180)
            rings = c.touches(path, report, geo, (1206, 1809), True)
            self.assertEqual([rings.states[i][0][0] for i in range(60, 65)], [30, 30, 510, 630, 630])
            self.assertAlmostEqual(report['contacts'][0]['y'], (300 - 271) * 720 / 402, places=3)
            self.assertIsNone(c.touches(path, report, geo, (1206, 1809), False))
            for invalid in [dict(progress=[0, 1, .2]), dict(y=0, to=[210, 30]), dict(t=6)]:
                c.write(path/'taps.json', dict(screen_width_pt=402, taps=[dict(tap, **invalid)]))
                with self.assertRaises(ValueError):
                    c.touches(path, report, geo, (1206, 1809), True)
        with self.assertRaises(ValueError):
            c.geometry(SimpleNamespace(width=1206, height=1809), 'top', 402)

    def test_folder_tags_keep_the_live_tail(self):
        actions = {0: dict(name='folderTagsGeometry'), 1: dict(name='playTitleEmojiStatus')}
        rows = [dict(cue=0, actual=.1), dict(cue=1, actual=0)]
        self.assertIsNone(artwork(actions, rows[:1]))
        self.assertEqual(artwork(actions, rows)['name'], 'folderTags')
        # A late update in the client must survive the end of the pulse.
        from folders import highlight
        seq = (np.full((320, 780, 3), n, 'u1') for n in range(185))
        info = dict(tabs=[], pills=[])
        result = [int(f[0, 0, 0]) for f in highlight(seq, info, live_tail=True)]
        self.assertEqual(result[-4:], [181, 182, 183, 184])

    def test_bite_requires_client_placeholder_and_matching_ad_cue(self):
        actions = {i: dict(name=name) for i, name in enumerate(
            ['playSticker', 'openNoAdsDemo', 'blinkMessage'])}
        rows = [dict(cue=0, actual=0), dict(cue=1, actual=2.3), dict(cue=2, actual=2.3)]
        self.assertIsNone(artwork(actions, rows[:-1]))
        self.assertEqual(artwork(actions, rows), dict(name='duckBite', frame=138, sticker_start=0))
        self.assertEqual(BiteSource(range(290), 16).frame(None, 122), 138)
        with self.assertRaises(ValueError):
            artwork(actions, rows[1:])

    def test_loop_uses_adjacent_motion_instead_of_exact_frame_equality(self):
        base = np.random.default_rng(42).integers(0, 255, (90, 140, 3), dtype=np.uint8)
        frames = [np.roll(base, n, axis=1) for n in range(10)]
        self.assertFalse(measure(frames[:5], frames[5:])['inspect'])
        self.assertTrue(measure([base] * 4, [frames[8]] * 4)['inspect'])
        black = np.zeros_like(base)
        self.assertFalse(measure([black] * 4, [black + 3] * 4)['inspect'])
        self.assertTrue(measure([black] * 4, [black + 100] * 4)['inspect'])

    def test_loop_does_not_hide_unfinished_exit_behind_fast_tail(self):
        screen = np.zeros((90, 140, 3), dtype=np.uint8)
        exiting = []
        for width in (72, 54, 36, 18):
            image = screen.copy()
            image[:, -width:] = 220
            exiting.append(image)
        self.assertTrue(measure(exiting, [screen] * 4)['inspect'])
