import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import continuous as c
import judder as j


class JudderTests(unittest.TestCase):
    def test_badge_first_moving_pose_requires_a_new_source_slot(self):
        steps = [0, 0, 0, 0, 0, 0, 3, 10, 25, 30]
        report = dict(beats=[dict(cue='toList', actual=1/60)], repeated_source_slots=[3, 4, 5],
                      badge_flights=[dict(cue='toList', scheduled_delay_ms=50, frames=6)])
        self.assertEqual([h['frame'] for h in j.effect_holds(steps, report)], [5])
        self.assertFalse(j.effect_holds(steps, dict(report, repeated_source_slots=[3, 4])))
        self.assertFalse(j.effect_holds([0]*len(steps), report))

    def test_badge_uses_scheduled_liftoff_and_ignores_the_static_list(self):
        steps = [0, 34, 32, 0, 51, 45, 37, 0, 60, 53, 38, 0, 55, 39]
        report = dict(beats=[dict(cue='toHeader', actual=1/60)],
                      badge_flights=[dict(cue='toHeader', scheduled_delay_ms=50, frames=7)])
        holds = j.effect_holds(steps, report)
        self.assertEqual([(h['id'], h['frame'], h['held_frames']) for h in holds], [('toHeader', 7, 1)])

    def test_short_native_reaction_hold_requires_repeated_moving_samples_and_gap(self):
        steps = [0, 57, 55, 53, 0, 0, 0, 0, 120, 0, 0, 108, 67, 74]
        report = dict(reaction_windows=[[0, 14/60]], repeated_source_slots=[4, 5, 6, 7, 9, 10],
                      clock=dict(capture_gaps=[dict(at=.05, ms=100), dict(at=.14, ms=51.67)]))
        holds = j.effect_holds(steps, report)
        self.assertEqual([(h['frame'], h['held_frames']) for h in holds], [(4, 4), (9, 2)])
        self.assertFalse(j.effect_holds(steps, dict(report, clock={})))
        self.assertFalse(j.effect_holds(steps, dict(report, repeated_source_slots=[])))
        self.assertFalse(j.effect_holds(steps, dict(report, reaction_windows=[[0, 7/60]])))
        self.assertFalse(j.effect_holds(steps, dict(report, reaction_windows=[])))
        # A nearby capture gap can corroborate an optical jump, but it
        # cannot explain a hold that occurred entirely after it.
        self.assertFalse(j.effect_holds(steps, dict(report, clock=dict(capture_gaps=[dict(at=0, ms=69)]))))

    def test_long_capture_freeze_in_a_live_reaction(self):
        steps = [0, 52, 59, 58] + [0] * 6 + [115, 96, 71]
        report = dict(repeated_source_slots=list(range(4, 10)),
                      clock=dict(capture_gaps=[dict(at=.05, ms=116.667)]))
        holds = j.capture_holds(steps, report)
        self.assertEqual([(h['frame'], h['held_frames']) for h in holds], [(4, 6)])
        report['judder'] = dict(flagged=0, events=[], excess_px=0, capture_holds=holds)
        self.assertEqual(c.take_rank(report)[0], 6)
        self.assertFalse(j.capture_holds([0]*10 + steps[10:], report))
        self.assertFalse(j.capture_holds(steps[:10] + [53], report))
        self.assertFalse(j.capture_holds(steps, dict(report, clock={})))
        self.assertFalse(j.capture_holds(steps, dict(report, repeated_source_slots=[4,5,6,8,9])))

    def test_effect_hold_needs_motion_on_both_sides_in_one_play(self):
        steps = [0, 0, 25, .6, 0, 19, 17, 7, 2, 1, 0, 1, 2, 7, 0, 0, 0, 0, 0, 15, 0, 21, 0]
        report = dict(previews=[dict(id='preview', at=0, frames=20, fps=60)],
                      playback=[dict(id='arrival', at=20/60, frames=180, fps=60)])
        holds = j.effect_holds(steps, report)
        self.assertEqual([(h['id'], h['frame'], h['held_frames']) for h in holds], [('preview', 3, 2)])
        report['judder'] = dict(flagged=0, events=[], excess_px=0, effect_holds=holds)
        self.assertEqual(c.take_rank(report)[0], 2)
        report['judder'].update(flagged=1, events=[dict(first=3, last=5, retry=True)])
        self.assertEqual(c.take_rank(report)[0], 1)

    def setUp(self):
        rng = np.random.default_rng(42)
        noise = rng.integers(10, 242, (1600, 900), dtype=np.uint8)
        self.page = cv.GaussianBlur(noise, (3, 3), .65)

    def scroll(self, positions, video=False):
        rng = np.random.default_rng(0)
        for q in positions:
            frame = cv.getRectSubPix(self.page, (j.W, j.H), (300., 300.+float(q)))
            if video:
                frame[:180] = rng.integers(0, 255, (180, j.W), dtype=np.uint8)
            yield frame

    def test_motion_curves_pause_and_reverse(self):
        profile = c.read(c.P / 'motion_profiles.json')['expressive']
        for name in ('large', 'text', 'accent'):
            peak = profile['curves'][name]['quint']
            t = np.linspace(0, 1, 25)
            progress = np.where(t < peak, t**5/peak**4, 1-(1-t)**5/(1-peak)**4)
            path = np.r_[np.zeros(6), progress, np.ones(12), progress[::-1]]
            result = j.measure(self.scroll(path*220), dict(
                repeated_source_slots=list(range(32, 42)),
                stalls=[dict(before=.6, ms=50)], clock=dict(capture_gaps=[dict(at=.6, ms=110)])))
            self.assertGreater(result['moving_frames'], 5)
            self.assertEqual(result['events'], [], name)

    def test_repeated_frame_with_video_and_clock_evidence(self):
        times = np.arange(15)
        times[7] = 6
        timing = dict(stalls=[dict(before=.13, ms=42), dict(before=.23, ms=27)],
                      clock=dict(capture_gaps=[dict(at=.1, ms=34)],
                                 long_intervals=[dict(frame=8, ms=33)]),
                      repeated_source_slots=[7, 12])
        report = j.measure(self.scroll(times*6, video=True), timing)
        self.assertEqual(report['flagged'], 1)
        hit, = report['events']
        self.assertEqual((hit['first'], hit['last'], hit['frame']), (7, 8, 8))
        self.assertEqual(hit['clock'], dict(client_ms=[42], capture_ms=[34],
                                            selected_ms=[33], repeated_slots=[7]))
        self.assertGreater(hit['region'][1], 300)
        self.assertAlmostEqual(hit['jump_px'], 24, delta=1)
        self.assertAlmostEqual(hit['local_step_px'], 12, delta=1)

    def test_drop_during_deceleration_and_high_speed_scroll(self):
        for steps in ([12, 10.5, 9, 14.5, 5.75, 4.9, 4], [32]*4 + [64] + [32]*5):
            report = j.measure(self.scroll(np.cumsum([0]+steps)))
            self.assertEqual(report['flagged'], 1)
            self.assertEqual(report['events'][0]['kind'], 'jump')
        # A hold can precede or follow the skipped positions.
        for group in ([12, 0, 0], [0, 0, 12]):
            report = j.measure(self.scroll(np.cumsum([0]+[4]*4+group+[4]*4)))
            self.assertEqual(report['flagged'], 1)
            self.assertEqual(report['events'][0]['held_frames'], 2)

    def test_ring_does_not_hide_a_local_freeze(self):
        clean = j.UnderRings()
        def covered():
            for n, gray in enumerate(self.scroll([0, 3, 6, 9, 12, 12, 18, 21, 24, 27])):
                image = np.full((j.H, j.W, 3), 110, 'u1')
                image[235:305, 145:215] = gray[235:305, 145:215, None]
                touch = (180+n, 270, 20+n, 62+n, .95)
                clean.save(n, image, [touch])
                c.clip.composite_ring(image, *touch, c.clip.RING.colour)
                result = cv.cvtColor(image, cv.COLOR_RGB2GRAY)
                clean.apply(n, result)
                np.testing.assert_array_equal(result[240:300, 150:210], gray[240:300, 150:210])
                yield result
        report = j.measure(covered())
        self.assertEqual(report['flagged'], 1)
        self.assertEqual(report['events'][0]['frame'], 6)

    def test_cannot_pass_an_incomplete_export(self):
        with self.assertRaises(ValueError):
            j.measure(self.scroll(range(10)), dict(frames=11))

    def test_no_measurable_motion_needs_review_but_never_retries(self):
        report = j.measure(self.scroll([0]*12), dict(repeated_source_slots=list(range(1, 12))))
        self.assertEqual(report['status'], 'review')
        self.assertFalse(report['retry'])

    def test_regular_local_freezes_and_scroll_are_distinct(self):
        def events():
            return [dict(local=True, frame=n, held_frames=1, region=[50, 100, 160, 110],
                         clock={}, retry=True) for n in (10, 14, 18, 22)]
        local = events()
        j.local_cadence(local, (720, 1080))
        self.assertTrue(all(not e['retry'] and e['cadence_frames']==4 for e in local))
        for change in (dict(local=False), dict(clock={'repeated_slots': [14]}),
                       dict(frame=15), dict(region=[400, 900, 200, 120])):
            other = events()
            other[1].update(change)
            j.local_cadence(other, (720, 1080))
            self.assertTrue(all(e['retry'] for e in other))


class RetakeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.dest = self.base / 'output' / 'scene.mp4'

    def run_passes(self, results, scene='scene/detail', **options):
        def capture(lang, key, device, *, timeline, **settings):
            self.assertEqual((lang, key, device), ('ar', scene, 1))
            self.assertEqual(settings, dict(motion_profile='expressive', capture_codec='hevc'))
            root = timeline/'raw'/lang/key
            root.mkdir(parents=True)
            (root/'take.raw.mp4').write_text(timeline.name)
            return root

        def export(root, path, *, rings, loop_preview):
            self.assertTrue(rings and loop_preview)
            number = (root/'take.raw.mp4').read_text()
            result = results[int(number)-1]
            if result == 'error':
                raise ValueError('incomplete timeline')
            if result == 'miss':
                raise c.CaptureMiss('No sync stripe')
            count, excess, *repeats = result
            status = 'retry' if count else ('review' if excess else 'clear')
            motion = dict(flagged=count, excess_px=excess, events=[{}]*(count or int(bool(excess))),
                          retry=bool(count), status=status)
            path.write_text(number)
            path.with_suffix('.loop.mp4').write_text(number*3)
            report = dict(judder=motion, stalls=[], clock=dict(capture_gaps=[]), repeated_source_slots=repeats)
            if scene == 'translations':
                report['sticker_windows'] = [[4.2, 8.9]]
                for event in motion['events']:
                    event['frame'] = 347
            c.write(path.with_suffix('.json'), report)
            return report

        with patch.object(c, 'record', side_effect=capture), patch.object(c, 'render', side_effect=export):
            return c.record_best(self.base, self.dest, 'ar', scene, 1, loop_preview=True,
                                 motion_profile='expressive', capture_codec='hevc', **options)['selection']

    def test_folder_reorder_retries_a_detached_selection_even_when_flow_is_clear(self):
        def export(root, path, **settings):
            path.write_text(root.name)
            return dict(judder=dict(flagged=0, events=[], excess_px=0, retry=False, status='clear'),
                        stalls=[], clock=dict(capture_gaps=[]), repeated_source_slots=[], folder_reorder={})

        visual = dict(max_list_change_pct=0.0)
        with patch.object(c, 'record', side_effect=lambda *args, **kw: kw['timeline']), \
                patch.object(c, 'render', side_effect=export), \
                patch('folder_reorder.inspect_export', side_effect=[ValueError('detached selection'), visual]):
            report = c.record_best(self.base, self.dest, 'en', 'advanced_chat_management', 2, directed=True)
        self.assertIn('detached selection', report['selection']['attempts'][0]['error'])
        self.assertEqual(report['selection']['winner'], 2)
        self.assertEqual(self.dest.read_text(), '02')
        self.assertEqual(c.read(self.dest.with_suffix('.json'))['folder_reorder']['visual'], visual)

    def test_english_checklist_retries_a_missed_landing_even_when_flow_is_clear(self):
        def capture(lang, scene, device, *, timeline, **settings):
            self.assertEqual((lang, scene, device), ('en', 'todo', 2))
            return timeline

        def export(root, path, **settings):
            path.write_text(root.name)
            return dict(judder=dict(flagged=0, events=[], excess_px=0, retry=False, status='clear'),
                        stalls=[], clock=dict(capture_gaps=[]),
                        repeated_source_slots=[235] if root.name == '03' else [], checklist={})

        def arrival(gap, phases):
            return dict(comparison=dict(paperclip_minus_card_frames=gap, phase_gaps_frames=phases))

        landed = arrival(0, [0, 0, 1])
        for off in (arrival(-1, [0, 0, 0]), arrival(0, [0, 2, 0])):
            checks = [ValueError('abrupt final card step'), off, landed, landed]
            with self.subTest(off=off), patch.object(c, 'record', side_effect=capture), \
                    patch.object(c, 'render', side_effect=export), \
                    patch('checklist_arrival.inspect_export', side_effect=checks):
                report = c.record_best(self.base, self.dest, 'en', 'todo', 2, directed=True, retakes=3)
                self.assertIn('abrupt final card step', report['selection']['attempts'][0]['error'])
                self.assertEqual(report['selection']['winner'], 4)
                self.assertFalse(report['selection']['needs_review'])
                self.assertEqual(self.dest.read_text(), '04')
                self.assertEqual(c.read(self.dest.with_suffix('.json'))['checklist']['arrival'], landed)

    def test_review_in_translated_replies_uses_the_same_retake_budget(self):
        selection = self.run_passes([(0, 1), (0, 0)], scene='translations')
        self.assertEqual(selection['winner'], 2)
        self.assertFalse(selection['needs_review'])
        self.assertEqual(self.dest.read_text(), '02')

    def test_repeat_during_chat_push_retries_even_with_clear_flow(self):
        selection = self.run_passes([(0, 0, 255), (0, 0, 180)], scene='translations')
        self.assertEqual(selection['winner'], 2)
        self.assertFalse(selection['needs_review'])
        self.assertEqual(self.dest.read_text(), '02')

    def test_repeat_in_sticker_window_after_last_try_needs_review(self):
        selection = self.run_passes([(0, 0, 255)], scene='translations', retakes=0)
        self.assertTrue(selection['needs_review'])

    def test_select_whole_pass_and_stop_at_first_clear_result(self):
        selection = self.run_passes([(1, 16), (0, 0)])
        self.assertEqual(selection['winner'], 2)
        self.assertFalse(selection['needs_review'])
        self.assertEqual(self.dest.read_text(), '02')
        self.assertEqual(self.dest.with_suffix('.loop.mp4').read_text(), '02'*3)
        self.assertEqual(c.read(self.dest.with_suffix('.json'))['selection'], selection)
        raw = self.base/'raw/ar/scene/detail/take.raw.mp4'
        self.assertEqual(raw.read_text(), '02')
        run = Path(selection['run'])
        self.assertEqual(c.read(run/'selection.json'), selection)
        self.assertEqual((run/'01/take.mp4').read_text(), '01')
        second = self.run_passes([(0, 0)])
        self.assertNotEqual(second['run'], str(run))
        self.assertEqual(raw.read_text(), '01')
        self.assertEqual((run/'02/raw/ar/scene/detail/take.raw.mp4').read_text(), '02')

    def test_budget_and_review_when_no_pass_is_clean(self):
        selection = self.run_passes([(2, 12), (1, 14), (1, 14), (1, 25)])
        self.assertEqual(len(selection['attempts']), 4)
        self.assertEqual(selection['winner'], 2)
        self.assertTrue(selection['needs_review'])
        self.assertEqual(self.dest.read_text(), '02')
        self.assertTrue(self.run_passes([(1, 12)], retakes=0)['needs_review'])
        self.assertTrue(self.run_passes([(0, 1)])['needs_review'])

    def test_capture_miss_needs_fresh_pass_in_same_budget(self):
        selection = self.run_passes(['miss', (2, 4), 'miss'], retakes=2)
        self.assertEqual(selection['winner'], 2)
        self.assertEqual([a['status'] for a in selection['attempts']], ['failed', 'retry', 'failed'])
        self.assertEqual(self.dest.read_text(), '02')
        with self.assertRaises(c.CaptureMiss):
            self.run_passes(['miss', 'miss'], retakes=1)
        with self.assertRaisesRegex(ValueError, 'incomplete timeline'):
            self.run_passes(['error'], retakes=2)

    def test_calibration_shares_budget_and_incomplete_passes_cannot_win(self):
        with patch.object(c, 'calibrated', side_effect=[False, True, True]):
            selection = self.run_passes([None, (1, 12), 'error'], scene='no_ads', retakes=2)
        self.assertEqual([a['status'] for a in selection['attempts']], ['calibration', 'retry', 'failed'])
        self.assertEqual(selection['winner'], 2)
        with patch.object(c, 'calibrated', return_value=False), self.assertRaises(ValueError):
            self.run_passes([None], scene='no_ads', retakes=0)
        self.assertEqual(self.dest.read_text(), '02')
