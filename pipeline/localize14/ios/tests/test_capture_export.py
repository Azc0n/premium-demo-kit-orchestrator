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
from capture_art import artwork, BiteSource, project_screen, screen_flips, screen_pose
from capture_clock import distinct_samples, motion_frames, motion_window, ordered_frames, recover_bursts, recover_phase_runs, select_frames
from loop_check import measure


class CaptureExportTests(unittest.TestCase):
    def test_return_preserves_the_header_and_row_spacing(self):
        from folder_reorder import list_positions

        original = np.random.default_rng(42).integers(0, 256, (1080, 720), dtype=np.uint8)
        current = original.copy()
        for offset in (408, 275, 120, 0):
            # Rows that scrolled in from below must not duplicate Mom.
            current[1080-offset:] = 255
            current[520:1080-offset] = original[520+offset:1080]
            self.assertEqual(list_positions(original, current), (408-offset, 0))
        current[550:630] = original[546:626]
        with self.assertRaisesRegex(ValueError, 'independently'):
            list_positions(original, current)
        current[401:436] = 255
        with self.assertRaisesRegex(ValueError, 'pinned archive'):
            list_positions(original, current)

    def test_folder_selection_follows_all_in_both_slots(self):
        from folder_reorder import inspect_order

        def strip(all_x, family_x, selected_x):
            pixels = np.full((142, 365, 3), 250, dtype=np.uint8)
            pixels[48:105, selected_x-48:selected_x+48] = 231
            pixels[67:86, all_x-13:all_x+13] = 20
            pixels[70:81, family_x-36:family_x+36] = 20
            return pixels

        initial = strip(91, 220, 91)
        frames = {0: initial, 1: strip(231, 104, 231), 2: initial}
        self.assertEqual(len(inspect_order(frames, [0, 1, 2])), 3)
        for bad in (initial, strip(231, 104, 104), strip(91, 220, 231)):
            frames[1] = bad
            with self.assertRaisesRegex(ValueError, 'selected All'):
                inspect_order(frames, [0, 1, 2])

    def test_folder_reorder_requires_both_drops_on_one_page_before_restoring_rows(self):
        events = ['archiveFly: prepared 3 cards in 10 ms', 'archiveFly: 3 rows, one transaction, rise 228.0 pt',
                  'tabs drop: ids 2,-2147483648,3', 'tabs drop saved true',
                  'tabs drop: ids -2147483648,2,3', 'tabs drop saved true',
                  'archiveList: 3 rows in one strip, travel 228 pt over 40 frames',
                  'archiveList: restored 3 rows in one transaction', 'archiveList: aligned true']
        log = '\n'.join(['warmup ' + line for line in events] + events)
        plan = dict(warmup=True, beats=[dict(dragRing=True, dragDuration=2/60)] * 2)
        taps = [dict(kind='drag', duration=2/60, x=x, y=170, to=[end, 170],
                     path=[[x, 170], [95, 166], [end, 170]]) for x, end in [(60, 130), (130, 60)]]
        self.assertEqual(c.check_folder_reorder(log, plan, taps)['lift_pt'], [4, 4])
        for bad in (log.replace('warmup tabs drop saved true', 'warmup tabs drop saved false'),
                    log.replace(events[4], events[2]), log.replace('travel 228', 'travel 152'),
                    log.replace('aligned true', 'aligned false'), log.replace(events[6], ''),
                    log + '\nunarchiveFly: card 1 unarchived at +330 ms',
                    log + '\npage slide to filter(2), list top 212',
                    log + '\nwarmup archiveFly: restored 3 rows while Family is visible'):
            with self.assertRaises(c.CaptureMiss):
                c.check_folder_reorder(bad, plan, taps)
        with self.assertRaises(ValueError):
            c.check_folder_reorder(log, plan, taps[::-1])

    def test_drag_ring_preserves_lift_and_overshoot_from_the_client(self):
        arc = [[60, 170], [78, 166], [133, 168], [130, 170]]
        drag = dict(kind='drag', t=.5, duration=3/60, x=60, y=170, to=[130, 170], path=arc)
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / 'taps.json'
            c.write(path, dict(taps=[drag]))
            tap, = c.clip.load_taps(str(path), 390)
            self.assertEqual(tap.path_pt, [tuple(p) for p in arc])
            for bad in (dict(path=arc[:-1]), dict(to=[125, 170]), dict(progress=[0, 1]),
                        dict(path=[arc[0], [1, float('inf')], *arc[2:]])):
                c.write(path, dict(taps=[dict(drag, **bad)]))
                with self.assertRaisesRegex(ValueError, 'sampled path'):
                    c.clip.load_taps(str(path), 390)

    def test_voice_chat_checks_target_ids_hint_landing_and_sticker_period(self):
        messages = [dict(event=e, ids=['9:0:' + str(i)]) for i, e in
                    enumerate(('received', 'received', 'confirmed'), 1)]
        beats = [dict(name='voiceTranscriptionHint', action='command', actual=1.35)]
        beats.extend(dict(action='tap', actual=t, x=255, y=489, kind=f'transcribe button id={i}')
                     for i, t in enumerate((2.45, 4.9, 7.8), 1))
        log = '\n'.join(['playSticker renderServer: 180 frames, a table of 720 clip frames, at -0.5',
                         'playSticker renderServer: attached at -0.5',
                         'voiceTranscriptionHint live button from (255.0, 489.0) for 0.75 s',
                         *[f'pressControl: transcribe button id={i}' for i in range(1, 4)],
                         'command addReaction 👍 from Lane on 3: stored 15 ms after the command'])
        self.assertEqual(c.check_voice_chat(log, beats, messages, 720)['transcribed'], ['1', '2', '3'])
        for bad in ['720 clip', '255.0', '0.75 s', 'attached at -0.5', 'pressControl: transcribe button id=2']:
            with self.subTest(bad=bad), self.assertRaises(c.CaptureMiss):
                c.check_voice_chat(log.replace(bad, '999.0'), beats, messages, 720)
        with self.assertRaisesRegex(ValueError, 'thumbs-up'):
            c.check_voice_chat(log.replace('on 3:', 'on 2:'), beats, messages, 720)
        beats[2]['kind'] = beats[1]['kind']
        with self.assertRaisesRegex(ValueError, 'Transcription'):
            c.check_voice_chat(log, beats, messages, 720)

    def test_group_sticker_must_use_the_attached_layer_from_the_recorded_pass(self):
        beats = [dict(name='playSticker', actual=4.2), dict(name='pop', actual=8.9)]
        warm = 'warmup playSticker renderServer: attached at 4.6\n'
        start = 'playSticker renderServer: attached at '
        self.assertEqual(c.chat_sticker_window(warm + start + '4.233\n', beats), [4.233, 8.9])
        for log in (warm, start + '3.2', start + '9.0'):
            with self.assertRaises(c.CaptureMiss):
                c.chat_sticker_window(log, beats)

    def test_sheet_check_requires_travel_and_a_settled_paperclip(self):
        from checklist_arrival import sheet_close

        blank = np.zeros((1080, 189, 3), np.uint8)
        opened = blank.copy()
        opened[215:985] = 250
        midway = blank.copy()
        midway[680:985] = 250
        early = blank.copy()
        early[300:985] = 250
        closed = blank.copy()
        closed[1001:1059, 19:77] = np.random.default_rng(42).integers(
            0, 255, (58, 58, 3), dtype=np.uint8)
        frames = {i: opened if i < 242 else closed for i in range(235, 277)}
        with self.assertRaisesRegex(ValueError, 'gradually'):
            sheet_close(frames)
        frames.update({242: early, 243: midway, 244: blank})
        result = sheet_close(frames)
        self.assertEqual([result[k] for k in ('start', 'midpoint', 'end', 'paperclip')], [242, 243, 244, 245])
        # A light patch of the chat avatar cannot count as a second sheet.
        frames[269] = closed.copy()
        frames[269][255:290, 15:30] = 250
        self.assertEqual(sheet_close(frames)['paperclip'], 245)
        # A dimmed message touching the top of the white sheet should
        # not delay the measured edge until the two shapes separate.
        frames[242] = early.copy()
        frames[242][225:300, 90:180] = 211
        self.assertEqual(sheet_close(frames)['top_y_from_235'][242-235], 300)
        frames[269] = blank
        with self.assertRaisesRegex(ValueError, 'final paperclip'):
            sheet_close(frames)

    def test_dense_sheet_updates_share_the_boundary_picture_without_a_skip(self):
        # One native update followed by three during the glass return.
        stamps = [0, 10, 18, 25, 29, 33, 40]
        clock = {}
        def selected(pts, interval):
            return c.slots(pts, 5, time_base=Fraction(1, 600), clock=clock, dismissals=interval).tolist()

        self.assertEqual(selected(stamps, []), [0, 1, 2, 5, 6])
        self.assertEqual(selected(stamps, [(1, 4)]), [0, 1, 3, 5, 6])
        self.assertEqual(clock['balanced_midpoints'], [2])
        self.assertEqual(selected([0, 10, 18, 26, 29, 33, 40], [(1, 4)]), [0, 1, 2, 5, 6])
        self.assertEqual(selected([0, 10, 18, 25, 25, 33, 40], [(1, 4)]), [0, 1, 2, 5, 6])
        self.assertEqual(selected([0, 10, 18, 25, 33, 40], [(1, 4)]), [0, 1, 2, 4, 5])

    def test_joint_motion_checks_the_middle_even_when_both_ends_match(self):
        from checklist_arrival import joint_motion

        # Measured at 60 Hz. The surfaces move in opposite directions.
        y = [215] * 9 + [248, 314, 390, 471, 549, 622, 686, 742, 790, 831,
                        865, 894, 918, 938, 954, 967, 977, 984] + [985] * 9
        offsets = [556, 523, 481, 431, 378, 325, 275, 229, 189, 154, 124, 98,
                   76, 58, 43, 30, 20, 13, 7, 3, 0]
        sheet = dict(top_y_from_235=y, travel_frames=13, peak_step_px=81, paperclip=261, paperclip_settled=263)
        card = dict(first=243, settled=263, top_offsets_px=offsets, last_step_px=3)
        motion = joint_motion(dict(sheet=sheet, card=card))
        self.assertLessEqual(max(map(abs, motion['phase_gaps_frames'])), 1)
        for faulty, reason in [
                (dict(sheet, top_y_from_235=y[:6] + y[10:] + [985] * 4), 'out of phase'),
                (dict(sheet, travel_frames=6), 'duration'),
                (dict(sheet, peak_step_px=255), 'Jump'),
                (dict(sheet, paperclip_settled=259), 'out of phase'),
                (dict(sheet, paperclip_settled=None), 'blurred')]:
            with self.assertRaisesRegex(ValueError, reason):
                joint_motion(dict(sheet=faulty, card=card))
        with self.assertRaisesRegex(ValueError, 'Abrupt'):
            joint_motion(dict(sheet=sheet, card=dict(card, last_step_px=25)))

    def test_checklist_and_paperclip_must_land_together_with_easing(self):
        from checklist_arrival import check_arrival, ENGLISH

        sheet = ENGLISH['sheet']
        card = dict(ENGLISH['card'], previous_step_px=40)
        original = dict(sheet=sheet, card=card)
        actual = dict(sheet=dict(sheet, paperclip=253), card=dict(card, title=246))
        self.assertEqual(check_arrival(actual, original)['paperclip_minus_card_frames'], 1)
        stalled = card['top_offsets_px'].copy()
        stalled[5] = stalled[3]
        jump = [572, 540, 500, 421, 384, 337, 217, 142, 102, 46, 8, 0]
        for invalid, reason in [
                (dict(original, card=dict(card, top_offsets_px=jump)), 'jumped'),
                (dict(original, card=dict(card, title=247)), 'timing'),
                (dict(original, card=dict(card, top_offsets_px=stalled)), 'card outside'),
                (dict(actual, card=dict(card, settled=251)), 'frames apart'),
                (dict(original, card=dict(card, previous_step_px=38, last_step_px=48)), 'abrupt'),
                (dict(original, card=dict(card, previous_step_px=6, last_step_px=6)), 'abrupt')]:
            with self.assertRaisesRegex(ValueError, reason):
                check_arrival(invalid, original)

    def test_checklist_dissolve_is_independent_of_the_hold_before_it(self):
        from check_todo import dissolve

        def sweep(hold, frames):
            return dissolve([1.] * hold + np.linspace(1., 0., frames + 1).tolist() + [0.] * 12, 490)

        short = sweep(20, 10)
        delayed = sweep(35, 10)
        slow = sweep(20, 25)
        self.assertEqual(delayed['start'] - short['start'], 15)
        self.assertEqual(short['frames'], delayed['frames'])
        self.assertEqual(short['frames'], 8)
        self.assertEqual(slow['frames'], 20)
        with self.assertRaisesRegex(ValueError, 'cut'):
            sweep(20, 1)

    def test_blocked_screenshot_covers_reset_in_both_passes(self):
        lines = [
            'beat {"cue":"confirm","actual":4.983}',
            'sharingNotice wave+glint 1.0 s at 5.79',
            'beat {"cue":"menu","actual":6.667}',
            'removeRestrictedItems: 4 rows to the dust (speed 1.42); menu id set',
            'removeRestrictedItems: collapsed+footer in place',
            'beat {"cue":"hideMessages","actual":10.7}',
            'blockedScreenshot {"state":"redacted","at":11.35}',
            'beat {"cue":"resetNoForwards","actual":11.5}',
            'beat {"cue":"showMessages","actual":12.8}',
            'blockedScreenshot {"state":"restored","at":13.3}',
        ]
        log = '\n'.join(['warmup ' + line for line in lines] + lines)
        plan = dict(frames=828, warmup=True)
        self.assertEqual(c.blocked_screenshot(log, plan)['restored'], 13.3)
        for old, new in [('11.5', '10.9'), ('in place', 'by a new list'), ('5.79', '6.5'),
                         ('redacted', 'restored'), ('13.3', '14.2')]:
            with self.assertRaises(ValueError):
                c.blocked_screenshot(log.replace(old, new, 1), plan)

    def test_blocked_screenshot_checks_only_the_hold(self):
        card = dict(redacted=1, reveal=2, checked_frames=0)
        rgb = np.full((600, 400, 3), [221, 130, 195], np.uint8)
        rgb[:120] = [89, 49, 112]
        c.check_redacted_frame(rgb, card, 59)
        with self.assertRaisesRegex(ValueError, 'title'):
            c.check_redacted_frame(rgb, card, 60)
        rgb[80:90, 150:250] = 255
        c.check_redacted_frame(rgb, card, 60)
        rgb[300:370, 230:290] = [55, 215, 72]
        with self.assertRaisesRegex(ValueError, 'chat'):
            c.check_redacted_frame(rgb, card, 119)
        c.check_redacted_frame(rgb, card, 120)
        self.assertEqual(card['checked_frames'], 1)

    def test_perspective_turn_shares_the_pivot_and_depth_in_both_directions(self):
        frame = np.full((300, 200, 3), 242, np.uint8)
        for t in (0., 1.):
            np.testing.assert_array_equal(project_screen(frame, t, 'left'), frame)
        spans, heights, travel = [], [], []
        for i in range(24):
            phase = 2 * ((i + .5) / 48) ** 2
            quad, slope = screen_pose(200, 300, phase, 'left')
            back, reverse = screen_pose(200, 300, 1 - phase, 'right')
            np.testing.assert_allclose(quad, back, atol=1e-4)
            self.assertAlmostEqual(slope, reverse)
            np.testing.assert_allclose(quad[:2, 1] + quad[3:1:-1, 1], 299, atol=1e-4)
            spans.append(quad[1, 0] - quad[0, 0])
            travel.append(quad[:2, 0].mean() - 99.5)
            heights.append(quad[2, 1] - quad[1, 1])
            visible = project_screen(frame, phase, 'left').max(axis=2) > 24
            mask = visible[:, visible.any(axis=0)]
            self.assertTrue(mask.size)
            self.assertLessEqual(np.abs(mask.argmax(axis=0) - mask[::-1].argmax(axis=0)).max(), 1)
        self.assertTrue(np.all(np.diff(spans) < 0))
        self.assertTrue(np.all(np.diff(heights) <= 0))
        self.assertGreater(min(heights), .95 * len(frame))
        self.assertTrue(3 < max(travel) < 12)
        self.assertLess(abs(travel[-1]), 2)

    def test_list_scroll_retry_uses_the_measured_native_interval(self):
        log = ('warmup command itemListScroll: by 635.0 over 1.466667 s at 2.45\n'
               'command itemListScroll: bottom inset +200.0, offset -1.0, scrolled false\n'
               'command itemListScroll: by 635.0 over 1.466667 s at 2.5\n'
               'command itemListScroll: from 0.0 to 192.0 over 0.75 s bezier [0.31, 0, 0.26, 1] at 5.0\n')
        windows = c.list_scroll_intervals(log)
        self.assertEqual(windows, [(2.5, 1.466667), (5, .75)])
        report = dict(direction=dict(continuous=True), source_frames=[0, 1],
                      judder=dict(events=[]), list_scrolls=windows, repeated_source_slots=[168, 266])
        self.assertEqual(c.skipped_scrolls(report), [[150, (2.5 + 1.466667) * 60]])

    def test_device_flip_tracks_the_live_switch_and_keeps_each_source_frame(self):
        track = dict(frames=48, easing='easeInOutQuad')
        actions = {key: dict(screenFlip=dict(track, direction=direction))
                   for key, direction in [('visitor', 'left'), ('return', 'right')]}
        beats = [dict(cue='visitor', actual=.5), dict(cue='return', actual=1.5)]
        report = dict(artwork=artwork(actions, beats), frames=136)
        # A different presentation delay on each side, plus a frame counter.
        original = [np.full((120, 80, 3), (30 if 35 <= n < 92 else 228, n, 80), np.uint8)
                    for n in range(report['frames'])]
        with patch('capture_art.project_screen', wraps=project_screen) as project:
            result = list(screen_flips(iter(original), report))
        turns = report['artwork']['turns']
        self.assertEqual([t['switch'] for t in turns], [35, 92])
        self.assertEqual([t['end'] - t['first'] for t in turns], [48, 48])
        self.assertEqual([t['switch'] - t['first'] for t in turns], [24, 24])
        self.assertEqual(len(result), len(original))
        changed = [n for turn in turns for n in range(turn['first'], turn['end'])]
        self.assertEqual(project.call_count, len(changed))
        for call, n in zip(project.call_args_list, changed):
            self.assertIs(call.args[0], original[n])
            self.assertTrue(np.any(result[n]))
        for n in set(range(len(original))) - set(changed):
            np.testing.assert_array_equal(result[n], original[n])
        with self.assertRaisesRegex(ValueError, 'visible screen switch'):
            list(screen_flips(iter([original[0]] * len(original)), report))

    def test_slide_must_finish_after_async_delete_before_cut(self):
        plan = dict(frames=450, beats=[dict(cue=dict(id='reset'), slideDuration=.43)])
        beats = [dict(cue='reset', actual=6.917)]
        log = "command slideReset: the session's messages deleted, the slide starts {} ms after the command\n"
        warmup = 'warmup ' + log.format(180)
        self.assertEqual(c.check_history_slides(warmup + log.format(12.5), plan, beats)[0]['delay_ms'], 12.5)
        for bad in (warmup, log.format(140), log.format(1) * 2):
            with self.assertRaises(c.CaptureMiss):
                c.check_history_slides(bad, plan, beats)
        self.assertEqual(c.check_history_slides('', dict(beats=[]), beats), [])

    def test_composer_glass_stretches_once_per_send(self):
        def replay(values, scale=1):
            check = dict(cue='send', frame=90, gap=[87,425,7,10], samples=[])
            image = np.full((1080*scale,720*scale,3), 198, dtype=np.uint8)
            for frame, value in enumerate([198,198] + values + [198]*(31-len(values)), start=88):
                image[425*scale:435*scale,87*scale:94*scale] = value
                c.track_composer_press(image, check, frame)
            return check['start'], check['end']

        # A dark rim on release and small highlights are normal. A whole
        # frame at rest between two presses is visible even at 60 fps.
        self.assertEqual(replay([198,205,234,238,235,227,182,193], 2), (92, 95))
        self.assertEqual(replay([198,160,154,166,202]), (91, 93))
        with self.assertRaisesRegex(c.CaptureMiss, 'Double glass press'):
            replay([198,198,230,198,235,235,234,230,228,182,187])
        with self.assertRaisesRegex(c.CaptureMiss, 'Missing glass press'):
            replay([197,198,202,196,198])
        with self.assertRaisesRegex(c.CaptureMiss, 'did not release'):
            replay([235]*31)

    def test_composer_return_does_not_pass_below_the_docked_height(self):
        check = dict(frame=562, icon=[0,454,88,74], samples=[])
        icon = np.random.default_rng(42).integers(0, 256, size=(74,88,3), dtype=np.uint8)
        template = None
        for frame, y in [(0,454), (562,392), (563,424), (564,454)]:
            image = np.full((1080,720,3), 202, dtype=np.uint8)
            image[y:y+74,:88] = icon
            template = c.track_composer_return(image, check, frame, template)
        self.assertEqual([s['y'] for s in check['samples']], [392,424,454])
        with self.assertRaisesRegex(c.CaptureMiss, 'dock'):
            c.track_composer_return(np.roll(image, 300, axis=0), check, 565, template)

    def test_emoji_must_land_on_the_new_attachment_in_both_passes(self):
        plan = dict(checks=dict(inlineEmoji=['fox', 'partyFox']), warmup=True)
        lines = ['beat {"action":"tap","cue":"fox","actual":7}',
                 'emojiLanding {"at":7.38,"errorPt":0}',
                 'beat {"action":"tap","cue":"partyFox","actual":7.5}',
                 'emojiLanding {"at":7.88,"errorPt":0}']
        log = '\n'.join(['warmup ' + line for line in lines] + lines)
        self.assertEqual([e['cue'] for e in c.check_emoji_landings(log, plan)], ['fox', 'partyFox'])
        for prefix in ('warmup ', ''):
            broken = log.replace(prefix + lines[-1], prefix + lines[-1].replace('Pt":0', 'Pt":220'))
            with self.assertRaisesRegex(c.CaptureMiss, 'partyFox'):
                c.check_emoji_landings(broken, plan)
        with self.assertRaisesRegex(ValueError, 'landing'):
            c.check_emoji_landings(log.rsplit('\n', 1)[0], plan)

    def test_deletion_after_keyboard_waits_for_the_actual_return(self):
        cleanup = dict(id='cleanup', after='keys')
        plan = dict(checks={'keyboard': {'return': 'keys', 'top': 573}},
                    beats=[dict(cue=cleanup, nativeDust=True)])
        beats = [dict(cue='keys', actual=6.75), dict(cue='cleanup', actual=7.38)]
        notices = [dict(at=-3.2, top=573, duration=.38), dict(at=6.82, top=573, duration=.38)]
        self.assertAlmostEqual(c.check_keyboard_return(plan, beats, notices), 7.2)
        with self.assertRaisesRegex(ValueError, 'Missing iOS keyboard return'):
            c.check_keyboard_return(plan, beats, notices[:1])
        notices.append(dict(at=7.05, top=573, duration=.38))
        with self.assertRaisesRegex(c.CaptureMiss, 'during the keyboard return'):
            c.check_keyboard_return(plan, beats, notices)
        cleanup['overlap'] = cleanup.pop('after')
        self.assertAlmostEqual(c.check_keyboard_return(plan, beats, notices), 7.43)

    def test_keyboard_and_picker_must_both_travel_on_each_switch(self):
        rng = np.random.default_rng(42)
        keys, picker = [rng.integers(0, 250, size=(46,660,3), dtype=np.uint8) for _ in range(2)]

        def replay(short=None):
            def row(start, y):
                return dict(frame=start, row=[30,y,660,46], samples=[])
            check = dict(row(138,570), picker_in=row(138,502), picker_out=row(562,502), keys_in=row(562,570))
            samples = None
            for start, leaving, arriving, old_y, new_y, old, new in [
                    (138, keys, picker, 570, 502, 'keys_out', 'picker_in'),
                    (562, picker, keys, 502, 570, 'picker_out', 'keys_in')]:
                for i in range(31):
                    image = np.full((1080,720,3), 202, dtype=np.uint8)
                    if i < 10:
                        y = old_y + i * (6 if old == short else 28)
                        image[y:y+46,30:690] = leaving
                    else:
                        y = new_y + max(20-i, 0) * (6 if new == short else 26)
                        image[y:y+46,30:690] = arriving
                    samples = c.track_keyboard(image, check, start+i, samples)
            return check
        ok = replay()
        self.assertEqual(ok['picker_in']['samples'][0]['dy'], 260)
        self.assertEqual(ok['picker_out']['samples'][-1]['dy'], 252)
        for short in ('keys_out', 'picker_in', 'picker_out', 'keys_in'):
            with self.subTest(short=short), self.assertRaises(c.CaptureMiss):
                replay(short)

    def test_keyboard_must_move_before_it_disappears(self):
        def replay(offsets):
            check = dict(frame=130, row=[36,570,648,56], cue='showEmoji', samples=[])
            row = np.random.default_rng(42).integers(0, 240, size=(56,648,3), dtype=np.uint8)
            template = None
            for i in range(31):
                image = np.full((1080,720,3), 202, dtype=np.uint8)
                if i < len(offsets):
                    y = 570 + offsets[i]
                    image[y:y+56,36:684] = row
                template = c.track_keyboard(image, check, i+130, template)
            return check['samples']
        with self.assertRaisesRegex(c.CaptureMiss, 'slide down'):
            replay([0]*20)
        with self.assertRaisesRegex(c.CaptureMiss, 'slide down'):
            replay([0,160])
        with self.assertRaisesRegex(c.CaptureMiss, 'reversed direction'):
            replay([0,24,110,24,0])
        self.assertEqual(len(replay([0,24,110,104,100,140])), 6)
        self.assertEqual([s['dy'] for s in replay([0,0,8,24,52,84])], [0,0,8,24,52,84])

    def test_light_keyboard_handoff_rejects_wallpaper_only_frames(self):
        image = np.full((1080, 720, 3), (236, 190, 218), dtype=np.uint8)
        report = {'light_keyboard_region': [12, 628, 696, 338]}
        image[:530] = 0  # dark chat content must not hide a missing keyboard
        with self.assertRaisesRegex(c.CaptureMiss, 'frame 142'):
            c.check_light_keyboard(image, report, 142)
        image[650:690, 80:160] = 32
        c.check_light_keyboard(image, report, 143)
        self.assertGreater(report['min_keyboard_ink_pct'], .1)

    def test_direct_capture_retains_distinct_samples_without_retiming_a_gap(self):
        # A late update in the previous slot is still within half a frame.
        ticks = np.array([0., .9, 1.4, 2.7, 4.])
        self.assertEqual(distinct_samples(ticks, np.array([0, 2, 2, 3, 4])).tolist(),
                         [0, 1, 2, 3, 4])
        # Do not replace a real gap with a duplicate timestamp or distant sample.
        missing = np.array([0., 1., 1., 3., 4.])
        self.assertEqual(distinct_samples(missing, np.array([0, 2, 2, 3, 4])).tolist(),
                         [0, 2, 2, 3, 4])

    def test_native_scroll_and_sticker_use_motion_sampling_without_message_effects(self):
        times = list(range(8))
        scroll = [dict(part='scroll', at=.02, duration=.08)]
        sticker = [[.02, .10]]
        for continuous, events, windows in [(True, scroll, {}), (False, scroll, {}), (True, [], {}),
                                            (True, [], dict(sticker_windows=sticker)),
                                            (False, [], dict(sticker_windows=sticker)),
                                            (True, [], dict(motion_windows=[[0, 8/60]])),
                                            (False, [], dict(motion_windows=[[0, 8/60]]))]:
            report = dict(region='bottom', frames=8, playback=[], transitions=events,
                          direction=dict(continuous=continuous), **windows)
            frames = []
            for t in times:
                frame = av.VideoFrame(120, 200, 'yuv420p')
                frame.planes[0].update(bytes(frame.planes[0].buffer_size))
                frame.pts = t
                frames.append(frame)
            with patch('capture_clock.sync_phase', return_value=0):
                result = list(select_frames(frames, times, Fraction(1, 60), 402, report))
            self.assertEqual([f.pts for f in result], times)
            self.assertEqual('motion_resampled' in report['clock'], continuous and bool(events or windows))

    def test_retry_only_confirmed_scroll_jumps_over_recorded_pictures(self):
        events = [dict(frame=f, retry=True, kind='jump') for f in (2, 4, 5, 6)]
        events[2]['retry'] = False
        report = dict(direction=dict(continuous=True), source_frames=[0, 1, 3, 5, 6, 8, 10],
                      judder=dict(events=events),
                      transitions=[dict(at=i/60, duration=2/60, part='scroll') for i in (0, 2, 4)])
        self.assertEqual(c.skipped_scrolls(report), [[2, 4]])
        events[0]['kind'] = 'hold'
        self.assertEqual(c.skipped_scrolls(report), [])
        report['beats'] = [dict(action='scroll', actual=.1, motionDuration=.5)]
        events[3]['kind'] = 'freeze_jump'
        self.assertEqual(c.skipped_scrolls(report), [[6, 36]])
        events[0]['kind'] = 'jump'
        report['direction']['continuous'] = False
        self.assertEqual(c.skipped_scrolls(report), [])

    def test_repeat_inside_scroll_can_be_removed_without_changing_loop_or_motion_rank(self):
        baseline = dict(direction=dict(continuous=True), source_frames=[0, 1, 1, 2, 4],
                        repeated_source_slots=[2], judder=dict(events=[], flagged=0, excess_px=0),
                        beats=[dict(action='scroll', actual=0, motionDuration=.5)])
        windows = c.skipped_scrolls(baseline)
        self.assertEqual(windows, [[0, 30]])
        restored = dict(baseline, source_frames=list(range(5)), repeated_source_slots=[])
        self.assertTrue(c.better_scroll_sample(baseline, restored, windows))
        self.assertFalse(c.better_scroll_sample(restored, baseline, windows))
        worse = dict(restored, judder=dict(events=[], flagged=1, excess_px=12))
        self.assertFalse(c.better_scroll_sample(baseline, worse, windows))
        self.assertEqual(c.skipped_scrolls(restored), [])

    def test_scroll_retry_keeps_one_whole_export_and_matching_loop(self):
        def encode(root, dest, *, extended_scrolls=(), tight_scroll_search=False, **kwargs):
            trial = bool(extended_scrolls)
            if trial and still_bad is None:
                raise c.CaptureMiss('incomplete trial')
            for suffix in ('.mp4', '.json', '.loop.mp4'):
                label = 'tight' if tight_scroll_search else ('second' if trial else 'first')
                dest.with_suffix(suffix).write_text(label)
            failed = not tight_scroll_search if still_bad == 'wide' else still_bad
            return dict(direction=dict(continuous=True), source_frames=[0, 1, 3],
                        transitions=[dict(at=0, duration=1, part='scroll')],
                        judder=dict(events=[dict(frame=2, retry=True, kind='jump')],
                                    flagged=int(not trial or failed), excess_px=10),
                        loop_visual=dict(inspect=['edge'] if trial and bad_loop else []))
        with tempfile.TemporaryDirectory() as temp, patch.object(c, '_encode', side_effect=encode):
            dest = Path(temp) / 'test.mp4'
            for still_bad, bad_loop, selected in ((None, False, 'first'), (True, False, 'first'),
                                                   (False, True, 'first'),
                                                   (False, False, 'second'), ('wide', False, 'tight')):
                c.render(Path(temp), dest, loop_preview=True)
                for suffix in ('.mp4', '.json', '.loop.mp4'):
                    self.assertEqual(dest.with_suffix(suffix).read_text(), selected)

    def test_native_burst_rejoins_before_the_next_touch(self):
        ticks = np.r_[0., 1., 2., np.arange(5., 19.), 18.2, 18.4, 19., 20.]
        original = c.slots(ticks/60, 21)
        alone = original.copy()
        runs = recover_bursts(ticks, alone, [dict(frame=2)])
        self.assertTrue(runs and runs[0]['until'] > 14)
        self.assertTrue(np.all(np.diff(alone) > 0))
        protected = original.copy()
        recover_bursts(ticks, protected, [dict(frame=2), dict(frame=12)])
        self.assertEqual(protected.tolist(), original.tolist())

    def test_tap_can_use_its_first_late_update_without_moving_either_neighbour(self):
        ticks = np.array([0., 1., 1.9, 3.6, 3.9, 4.3, 4.9, 6.])
        selected = c.slots(ticks / 60, 7)
        self.assertEqual(selected.tolist(), [0, 1, 2, 2, 5, 6, 7])
        taps = [dict(frame=3)]
        for t in (3.9, 3.85):
            late = ticks.copy()
            late[3] = t
            unchanged = selected.copy()
            self.assertEqual(recover_bursts(late, unchanged, taps), [])
            self.assertEqual(unchanged.tolist(), selected.tolist())
        self.assertEqual(recover_bursts(ticks, selected, taps), [dict(first=3, until=4)])
        self.assertEqual(selected.tolist(), [0, 1, 2, 3, 5, 6, 7])

    def test_native_deletion_can_rejoin_the_clock_after_snapshot_capture(self):
        ticks = np.array([0., 1., 2.2, 7.6, 8.1, 9., 10., 10.3, 11.1, 12.1, 13., 13.3,
                          14., 14.4, 15., 15.4, 16., 17., 18.])
        initial = c.slots(ticks / 60, 19)
        self.assertEqual(recover_bursts(ticks, initial.copy()), [])
        self.assertEqual(recover_bursts(ticks, initial.copy(), dust_starts={1}), [])
        self.assertEqual(recover_bursts(ticks, initial.copy(), [dict(frame=11)], dust_starts={2}), [])
        restored = initial.copy()
        self.assertEqual(recover_bursts(ticks, restored, dust_starts={2}), [dict(first=3, until=15)])
        self.assertEqual(restored.tolist(), list(range(19)))
        # The first update reaches the screen more than five frames late.
        # Recover only a verified native onset and stay inside the 100 ms bound.
        burst = np.array([0., 1., 2.1, 8.3, 9.1, 9.5, 10., 10.4, 10.8, 11.1,
                          11.5, 12., 12.3, 13., 14.])
        for arrival, recover in [(8.3, True), (9., True), (9.05, False)]:
            burst[3] = arrival
            sample = c.slots(burst/60, 15)
            self.assertEqual(recover_bursts(burst, sample.copy()), [])
            self.assertEqual(bool(recover_bursts(burst, sample, dust_starts={2})), recover)
            if recover:
                self.assertEqual(sample.tolist(), list(range(15)))
        # Without a real catch-up the gap must remain visible.
        missing = np.delete(ticks, 10)
        self.assertEqual(recover_bursts(missing, c.slots(missing/60, 19), dust_starts={2}), [])

    def test_native_scroll_preserves_distance_between_real_updates(self):
        rng = np.random.default_rng(42)
        page = rng.integers(0, 230, (620, 360), dtype=np.uint8)
        offsets = [0, 3, 6, 9, 11, 12, 15, 18, 21]
        scroll = {i: page[y:y+540].copy() for i, y in enumerate(offsets)}
        # Isolate the direction check when the low-resolution proxies tie.
        proxies = {i: np.zeros((180, 120), np.uint8) for i in scroll}
        ticks = np.array([0., 1., 2., 2.8, 3.2, 4., 5., 6., 7.])
        selected = np.array([0, 1, 2, 4, 5, 6, 7, 8])
        self.assertEqual(motion_window(proxies, ticks, selected, 0).tolist(), selected.tolist())
        for scroll_only in (False, True):
            aligned = motion_window(proxies, ticks, selected, 0, scroll=scroll, scroll_only=scroll_only)
            self.assertEqual([offsets[i] for i in aligned], list(range(0, 22, 3)))

    def test_text_reflow_prefers_travel_to_changes_in_ink_coverage(self):
        rng = np.random.default_rng(42)
        page = rng.integers(0, 230, (620, 360), dtype=np.uint8)
        offsets = [0, 3, 6, 9, 11, 12, 15, 18, 21]
        scroll = {i: page[y:y+540].copy() for i, y in enumerate(offsets)}
        proxies = {i: np.zeros((180, 120), np.uint8) for i in scroll}
        proxies[3][:45] = 80
        ticks = np.array([0., 1., 2., 2.8, 3.2, 4., 5., 6., 7.])
        selected = np.array([0, 1, 2, 4, 5, 6, 7, 8])
        normal = motion_window(proxies, ticks, selected, 0, scroll=scroll)
        self.assertEqual(normal.tolist(), selected.tolist())
        aligned = motion_window(proxies, ticks, selected, 0, scroll=scroll, text_motion=True)
        self.assertEqual([offsets[i] for i in aligned], list(range(0, 22, 3)))
        self.assertTrue(np.all(np.diff(aligned) > 0))

    def test_fast_grid_recovers_an_intermediate_commit_when_point_tracking_fails(self):
        rng = np.random.default_rng(42)
        grid = rng.integers(0, 230, (780, 360), dtype=np.uint8)
        offsets = [0, 15, 30, 45, 54, 60, 75, 90, 105]
        scroll = {i: grid[y:y+540].copy() for i, y in enumerate(offsets)}
        images = {i: np.zeros((180, 120), np.uint8) for i in scroll}
        ticks = np.array([0., 1., 2., 2.8, 3.2, 4., 5., 6., 7.])
        selected = np.array([0, 1, 2, 4, 5, 6, 7, 8])
        def lost(left, right, xy, *args, **kwargs):
            return xy, np.zeros((len(xy), 1)), np.zeros((len(xy), 1))
        with patch('cv2.calcOpticalFlowPyrLK', side_effect=lost):
            aligned = motion_window(images, ticks, selected, 0, scroll=scroll, scroll_only=True)
            self.assertEqual([offsets[i] for i in aligned], list(range(0, 106, 15)))
            for picture in scroll.values():
                picture.fill(128)
            unchanged = motion_window(images, ticks, selected, 0, scroll=scroll, scroll_only=True)
            self.assertEqual(unchanged.tolist(), selected.tolist())

    def test_long_phase_drift_keeps_every_real_frame(self):
        ticks = np.arange(30, dtype=float)
        ticks[2] += .3
        ticks[3:25] += np.tile([.65, .35], 11)
        selected = np.array([0, 1, 2, *range(2, 24), *range(25, 30)])
        self.assertEqual(recover_phase_runs(ticks, selected), [dict(first=3, until=25)])
        self.assertEqual(selected.tolist(), list(range(30)))
        selected[3:25] -= 1
        ticks[10] = ticks[9]
        self.assertEqual(recover_phase_runs(ticks, selected), [])

    def test_keyboard_slide_keeps_last_late_update_before_tick_boundary(self):
        ticks = np.array([0., 1.4, 2.5, 3.6, 4.6, 5.6, 6.5, 7.5, 8.6, 9.0, 9.8])
        initial = np.array([0, 1, 1, 2, 3, 4, 5, 6, 7, 9, 10])
        fixed = initial.copy()
        self.assertEqual(recover_phase_runs(ticks, fixed), [dict(first=2, until=9)])
        self.assertEqual(fixed.tolist(), list(range(len(ticks))))
        for index, value in [(8, 8.7), (4, 4.1), (6, 5.6)]:
            burst = ticks.copy()
            burst[index] = value
            self.assertEqual(recover_phase_runs(burst, initial.copy()), [])

    def test_isolated_repeat_uses_a_real_intermediate_picture_only(self):
        ticks = np.array([0., 1., 2.4, 3.5, 3.9, 5., 6.])
        images = {i: np.full((180, 120), i * 22, np.uint8) for i in range(len(ticks))}
        initial = np.array([0, 1, 2, 2, 4, 5, 6])
        fixed = motion_window(images, ticks, initial, 0, scroll_only=True)
        self.assertEqual(fixed.tolist(), list(range(len(ticks))))
        ticks[3] = ticks[4]
        self.assertEqual(motion_window(images, ticks, initial, 0, scroll_only=True).tolist(), initial.tolist())
        ticks[3] = 3.5
        images[3] = images[2]
        self.assertEqual(motion_window(images, ticks, initial, 0, scroll_only=True).tolist(), initial.tolist())

    def test_catch_up_after_picker_open_uses_all_real_frames(self):
        ticks = np.array([0., 1., 2.2, 5.4, 6., 6.4, 6.8, 7.1, 7.7, 8.8])
        mapping = c.slots(ticks/60, 9)
        self.assertEqual(recover_bursts(ticks, mapping), [dict(first=3, until=7)])
        self.assertEqual(mapping.tolist(), [0, 1, 2, 3, 4, 5, 6, 7, 8])
        for sample in ([0., 1., 2., 5., 6., 7., 8., 9.], [0., 1., 2., 5., 5., 5., 6., 7., 8.]):
            times = np.array(sample)
            self.assertEqual(recover_bursts(times, c.slots(times/60, 8)), [])

    def test_motion_uses_real_skipped_update_before_a_duplicate(self):
        ticks = np.array([0., 1., 2., 3., 3.4, 4.7, 5.25, 6., 7., 8.])
        images = {i: np.full((180, 120), v * 20, np.uint8)
                  for i, v in enumerate([0, 1, 2, 3, 4, 4, 5, 6, 7, 8])}
        selected = np.array([0, 1, 2, 4, 4, 6, 7, 8, 9])
        fixed = motion_window(images, ticks, selected, 0)
        self.assertEqual(fixed.tolist(), [0, 1, 2, 3, 4, 6, 7, 8, 9])
        self.assertEqual(selected[3], 4)
        # A nearby scroll must not change the clock of the send that follows it.
        original = motion_window(images, ticks, selected, 0, scroll={0: images[0]}, scroll_only=True)
        self.assertEqual(original.tolist(), selected.tolist())
        # A native burst may supply a second commit. Its window is half-open.
        burst = motion_window(images, ticks, selected, 0, scroll_only=True, effects=[(3, 5)])
        self.assertEqual(burst.tolist(), fixed.tolist())
        outside = motion_window(images, ticks, selected, 0, scroll_only=True, effects=[(1, 3)])
        self.assertEqual(outside.tolist(), selected.tolist())

    def test_reaction_phase_can_cross_a_block_boundary(self):
        # A real intermediate picture and its matching repeat are 15 ticks apart.
        ticks = np.r_[np.arange(7.), 6.5, 7.5, 8.1, 9.5, 10.6, 11.6, 12.7, 13.5,
                      14.6, 15.8, 16.8, 17.3, 18.7, 19.7, 20.7, 21.7, 22.2, 23.7,
                      np.arange(25., 42.)]
        frames = []
        for i in range(len(ticks)):
            pixels = np.full((80, 48, 3), (i * 18) % 245, 'u1')
            frames.append(av.VideoFrame.from_ndarray(pixels, format='rgb24').reformat(format='yuv420p'))
        mapping = c.slots(ticks / 60, len(ticks))
        self.assertNotIn(8, mapping)
        output = list(motion_frames(enumerate(frames), ticks, mapping, 'top', {},
                                    scroll_only=True, effects=[(4, 38)]))
        self.assertEqual(mapping.tolist(), list(range(len(ticks))))
        self.assertTrue(all(original is selected for original, selected in zip(frames, output)))

    def test_video_arrival_recovers_one_slot_only_for_dense_updates(self):
        times = np.array([0., 1., 2.3, 4.2, 4.5, 4.8, 4.9, 5.4, 6.1, 7.])
        selected = np.array([0, 1, 2, 2, 3, 7, 8, 9])
        self.assertEqual(recover_bursts(times, selected), [dict(first=3, until=5)])
        self.assertEqual(selected.tolist(), [0, 1, 2, 3, 4, 7, 8, 9])
        self.assertEqual(recover_bursts(times, np.array([0, 1, 2, 2, 3, 5])), [])

    def test_phase_crossing_just_before_stall_keeps_first_picker_update(self):
        ticks = np.array([0., 1.3, 2.4, 3.5, 4.3, 8.6, 9.1, 9.5, 10., 10.4, 10.7, 11.1, 11.3, 11.4, 12.1, 13.])
        selected = c.slots(ticks/60, 13)
        self.assertEqual(selected[2], selected[3])
        self.assertEqual(recover_bursts(ticks, selected), [dict(first=3, until=11)])
        self.assertEqual(selected.tolist(), list(range(11)) + [13, 14])
        self.assertLessEqual(np.max(np.abs(ticks[selected] - np.arange(13))), 4.5)

    def test_motion_selection_keeps_source_order_sync_and_real_gaps(self):
        rng = np.random.default_rng(124)
        for region in ('top', 'bottom'):
            ticks = np.cumsum(rng.uniform(.25, 1.6, size=94))
            ticks -= ticks[0]
            ticks[25:29] = ticks[25]
            ticks[53:] += 6
            ticks[70:] += 18
            mapping = c.slots(ticks / 60, int(ticks[-1]))
            before = mapping.copy()
            frames = []
            for i in range(len(ticks)):
                pixels = np.full((80, 48, 3), (i * 13) % 255, 'u1')
                frames.append(av.VideoFrame.from_ndarray(pixels, format='rgb24').reformat(format='yuv420p'))
            clock = {}
            output = list(motion_frames(enumerate(frames), ticks, mapping, region, clock))
            self.assertEqual(len(output), len(before))
            self.assertTrue(all(image is frames[i] for image, i in zip(output, mapping)))
            self.assertTrue(np.all(np.diff(mapping) >= 0))
            self.assertTrue(np.all((np.diff(ticks[mapping]) != 0) | (np.diff(ticks[before]) == 0)))
            self.assertEqual(mapping[:2].tolist(), before[:2].tolist())
            self.assertEqual(mapping[-2:].tolist(), before[-2:].tolist())
            for i in clock['motion_resampled']:
                self.assertLessEqual(abs(ticks[mapping[i]] - i), .951)

    def test_keyboard_image_fills_crop_and_is_present_on_both_passes(self):
        image = 'keyboardInCrop: (0.0, 488.0, 402.0, 290.0)\n'
        plan = dict(checks=dict(keyboardImage=dict(top=488, width=402)), warmup=True)
        log = 'warmup ' + image + image
        c.check_keyboard_image(log, plan)
        for bad in [image, log + image, log.replace('488.0', '490.0'),
                    log.replace('290.0', '40.0'), log + 'command openKeyboard at -1.2\n']:
            with self.assertRaisesRegex(ValueError, '(?i)keyboard image'):
                c.check_keyboard_image(bad, plan)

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

            # A direct take uses the same touch indicators as every other
            # scene, without changing its timestamp-only frame selection.
            with patch('continuous.events', side_effect=lambda _: dict(
                    region='bottom', frames=8, stalls=[], loop_geometry_matches=True,
                    direct_capture=True, direction=dict(continuous=True), sticker_windows=[[0, 1]])):
                direct = c.render(root, root / 'direct.mp4')
                clean = c.render(root, root / 'clean.mp4', rings=False)
            self.assertTrue(direct['rings_enabled'])
            self.assertFalse(clean['rings_enabled'])
            self.assertEqual(direct['contacts'], clean['contacts'])
            self.assertEqual(direct['source_frames'], clean['source_frames'])
            self.assertNotIn('motion_resampled', direct['clock'])
            self.assertEqual(pictures('direct.mp4'), one)
            self.assertEqual(pictures('clean.mp4'), pictures('b.mp4'))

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

    def test_ring_leaves_native_contact_and_capture_clock_intact(self):
        track = SimpleNamespace(width=1206, height=2622)
        geo = c.geometry(track, 'top', 402)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            taps = [dict(kind='tap', t=t, x=201, y=351) for t in (1, 2)]
            c.write(path/'taps.json', dict(screen_width_pt=402, taps=taps))
            baseline = dict(frames=180)
            report = dict(frames=180, ring_delays={'1': 4})
            c.touches(path, baseline, geo, (1206, 1809), True)
            c.touches(path, report, geo, (1206, 1809), True)
            self.assertEqual(report['contacts'][0], baseline['contacts'][0])
            self.assertEqual(report['contacts'][1]['frame'], 120)
            self.assertEqual(report['contacts'][1]['ring_frame'], 124)
            for key in ('first', 'last'):
                self.assertEqual(report['contacts'][1][key], baseline['contacts'][1][key] + 4)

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

    def test_held_drag_follows_both_legs_without_lifting_at_turn(self):
        track = SimpleNamespace(width=1206, height=2622)
        geo = c.geometry(track, 'top', 402)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            out = dict(kind='drag', t=1, x=255, y=442, to=[126, 442],
                       keepDown=True, progress=[0, .5, 1])
            back = dict(kind='drag', t=1.1, x=126, y=442, to=[255, 442],
                        resumeDrag=True, progress=[0, .25, 1])
            def draw(taps):
                c.write(path/'taps.json', dict(screen_width_pt=402, taps=taps))
                report = dict(frames=180)
                result = c.touches(path, report, geo, (1206, 1809), True)
                self.assertEqual(len(report['contacts']), 1)
                return result
            rings = draw([out, back])
            for frame, x in enumerate([255, 190.5, 126, 126, 126, 126, 126, 158.25, 255], 60):
                state, = rings.states[frame]
                self.assertEqual(state[:2], (x * 3, 442 * 3))
                self.assertEqual(state[2:], rings.states[60][0][2:])
            self.assertEqual(rings.states[69][0][:2], (255 * 3, 442 * 3))
            for taps in ([out], [back], [out, dict(back, x=128)], [out, dict(back, t=1)],
                         [out, dict(back, resumeDrag=False)]):
                with self.assertRaises(ValueError):
                    draw(taps)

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
