import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import continuous as c


class TimelineTests(unittest.TestCase):
    def test_checklist_uses_the_stored_members_and_live_emoji(self):
        plan = dict(warmup=True, beats=[dict(cue=dict(id='done'), task=dict(item=1, member='Martin Lee'))])
        lines = [
            'beat ' + json.dumps(dict(action='type', target='todo.title', text='Party')),
            'beat ' + json.dumps(dict(action='type', target='todo.item[0]', text='🎂 Cake', emoji=1, emojiDrawn=1)),
            'message ' + json.dumps(dict(cue='done', event='received', ids=['42:0:102'], at=5.5)),
            'command remoteTodoCompletion: task 1 by Martin Lee -> service 102 (asked 5.5, stored 5.5)',
            'message ' + json.dumps(dict(cue='cleanup', event='removed', ids=['42:0:101', '42:0:102']))]
        live = '\n'.join(lines)
        cold = '\n'.join('warmup ' + line for line in lines).replace('"emojiDrawn": 1', '"emojiDrawn": 0') + '\n'
        result = c.check_checklist(cold + live, plan)
        self.assertEqual(result['emoji_drawn'], 1)
        self.assertEqual(result['completions'][0]['at'], 5.5)
        for bad in (live.replace('Martin Lee', 'Alice'), live.replace('service 102', 'service 112'),
                    live.replace('"emojiDrawn": 1', '"emojiDrawn": 0'), live.replace('"42:0:101", ', ''),
                    live + '\nbeat {"action":"command","name":"freezeHistory"}'):
            with self.assertRaises(ValueError):
                c.check_checklist(cold + bad, plan)

    def test_tag_selection_requires_two_native_swaps_on_the_pressed_chip(self):
        plan = dict(warmup=True, checks=dict(savedTags=dict(chip='t05✅', scrollTo='t03🔑')))
        rows = [dict(cue='browse', action='scroll', toItem='t03🔑', to=98, actual=4.9, duration=1,
                     **{'from': 0})]
        for suffix, start in [('On', 6.15), ('Off', 7.65)]:
            rows.extend([dict(cue='prepare' + suffix, action='command', actual=start),
                         dict(cue='filter' + suffix, action='tap', actual=start+.25,
                              target='searchTags.item:t05✅', x=183)])
        rows.append(dict(cue='return', action='command', actual=9.45))
        lines = ['beat ' + json.dumps(b, ensure_ascii=False) for b in rows]
        for start in (6.15, 7.65):
            lines += [f'command tagFilterCrossfade at {start}: picture 402x874 pt in 5 ms, chip t05✅ at x 183,',
                      f'tagFilterCrossfade at {start+.4} (attempt 0): grows from 0.885 over 21 frames, '
                      '2 f after the fade’s start about (183.1, 142.0)']
        live = 'beat ' + json.dumps(dict(cue='apply', action='tap', target='reactions.item:t05✅'))
        log = '\n'.join(['warmup ' + line for line in lines] + [live] + lines)
        report = c.check_saved_tags(log, plan)
        self.assertEqual([result['selected'] for result in report['filters']], [True, False])
        for bad in (log.replace(live, ''), log.replace('183.1', '190.0'), log.replace('grows', 'no growth'),
                    log.replace('t03🔑', 't05✅'), 'warmup ' + live + '\n' + log):
            with self.assertRaises(ValueError):
                c.check_saved_tags(bad, plan)

        plan['beats'] = [dict(cue=dict(id='apply'), reactionFlightFrames=30)] + [
            dict(cue=dict(id='prepare' + suffix), tagReveal=dict(frames=32, hold=2, reverse=suffix == 'Off'))
            for suffix in ('On', 'Off')]
        stage = dict(cue='apply', properties=['reactionBarTravel', 'reactionFlight', 'reactionGlyph', 'position.y'],
                     longest=.5)
        for start, state in ((6.15, 'on'), (7.65, 'off')):
            log = log.replace(f'tagFilterCrossfade at {start+.4} (attempt 0): grows from 0.885 over 21 frames, '
                              '2 f after the fade’s start about (183.1, 142.0)',
                              f'tagFilterReveal at {start+.4} {state} over 32 frames, hold 2 about (183.1, 142.0) pinned true')
        log += '\nstage ' + json.dumps(stage) + '\ntagFilterPlaceholder\nwarmup tagFilterPlaceholder' * 2
        # Rehearsal does not add the tag, so it has no common bottom message.
        log = '\n'.join(line.replace('pinned true', 'pinned false') if line.startswith('warmup ') else line
                        for line in log.splitlines())
        result = c.check_saved_tags(log, plan)
        self.assertEqual(result['flight_frames'], 30)
        self.assertEqual(result['filters'][1]['frames'], 32)
        self.assertAlmostEqual(result['filters'][0]['start'], 6.55 + 2 / 60)
        for bad in (log.replace('reactionFlight', 'position'), log.replace('0.5}', '0.2}'),
                    log.replace('reactionGlyph', 'opacity'), log.replace('tagFilterPlaceholder', ''),
                    log.replace('off over', 'on over'), log.replace('32 frames', '20 frames'),
                    log.replace('pinned true', 'pinned false'), log.replace('hold 2', 'hold 0')):
            with self.assertRaises(ValueError):
                c.check_saved_tags(bad, plan)

        plan['beats'] = [plan['beats'][0]] + [
            dict(cue=dict(id='prepare' + suffix), name='observeTagFilter') for suffix in ('On', 'Off')]
        for prefix in ('', 'warmup '):
            for start, state in ((6.15, 'on'), (7.65, 'off')):
                stage = dict(cue='filter' + state.title(), properties=['list.opacity', 'list.transform.scale'],
                             longest=.375)
                log += '\n' + prefix + 'stage ' + json.dumps(stage)
                log += '\n' + prefix + f'nativeTagFilter {state} at {start+.4} rows 5'
                log += '\n' + prefix + 'observeTagFilter chip t05✅ at x 183'
        log = '\n'.join(line for line in log.splitlines() if 'tagFilterReveal' not in line
                        and 'command tagFilterCrossfade' not in line)
        result = c.check_saved_tags(log, plan)
        self.assertEqual(result['transition'], 'ListView.AnimateFullTransition')
        self.assertNotIn('pinned_last_message', result)
        for bad in (log.replace('rows 5', 'rows 0'), log.replace('on at', 'off at'),
                    log.replace('at x 183', 'at x 163'), log.replace('list.', 'other.'),
                    log + '\ntagFilterReveal at 6.5'):
            with self.assertRaises(ValueError):
                c.check_saved_tags(bad, plan)

    def test_story_turn_detects_occlusion_but_allows_dark_corners(self):
        import numpy as np
        turn = dict(id='preview')
        image = np.full((180, 120, 3), 140, dtype=np.uint8)
        image[:42] = image[-42:] = 0
        c.check_story_turn(image, turn, 70)
        self.assertEqual(turn['max_black_fraction'], 0)
        image[:, :85] = 0
        with self.assertRaisesRegex(ValueError, 'Obscured Stories transition preview'):
            c.check_story_turn(image, turn, 71)

    def test_localizations_keep_only_whole_movies_in_delivery_folder(self):
        def capture(base, dest, lang, scene, device, **options):
            self.assertEqual((scene, device, options), ('effects', 2, dict(directed=True, retakes=2)))
            if lang == 'missing':
                raise ValueError('incomplete')
            dest.write_text(lang)
            c.write(dest.with_suffix('.json'), dict(lang=lang))
            return dict(frames=1182)
        with tempfile.TemporaryDirectory() as work, patch.object(c, 'record_best', capture), patch.object(c, 'verify_export'):
            folder = Path(work) / 'delivery'
            with self.assertRaisesRegex(RuntimeError, 'missing'):
                c.record_languages(Path(work), folder, 'effects', 2, ['en', 'missing', 'pt-br'], retakes=2)
            self.assertEqual(sorted(f.name for f in folder.iterdir()), ['effects-en.mp4', 'effects-pt-br.mp4'])
            self.assertEqual(c.read(Path(work) / 'delivery.reports/effects-pt-br.json')['lang'], 'pt-br')

    def test_preview_requires_warmup_and_cached_60hz_playback(self):
        plan = dict(checks=dict(effectPreviews=['spark']), warmup=True)
        lines = ['beat {"action":"tap","cue":"spark","actual":3.0}',
                 'previewEffect {"at":3.016,"frames":180,"fps":60}']
        log = '\n'.join(['warmup ' + line for line in lines] + lines)
        self.assertEqual(c.check_previews(log, plan)[0]['id'], 'spark')
        for bad in (log.replace('warmup previewEffect ', 'warmup '), log.replace('3.016', '3.55'),
                    log.replace('180', '0'), log.replace('60', '30')):
            with self.assertRaises(ValueError):
                c.check_previews(bad, plan)

    def test_batch_uses_whole_directed_stories_and_reports_incomplete_runs(self):
        complete = dict(frames=180, selection=dict(attempts=[{}], winner=1, needs_review=False),
                        judder=dict(flagged=0))
        with tempfile.TemporaryDirectory() as work, patch.object(c, 'record_best') as record:
            record.side_effect = [ValueError('missing marker')] + [complete] * 31
            with self.assertRaisesRegex(RuntimeError, 'Recording failed for'):
                c.record_set(Path(work), Path(work), 'en', 3, retakes=2)
            keys = [call.args[3] for call in record.call_args_list]
            self.assertEqual(len(keys), 32)
            self.assertEqual(set(keys), {key.split('/')[0] for key in c.read(c.P/'catalog.json')})
            for call in record.call_args_list:
                self.assertEqual(call.kwargs, dict(directed=True, retakes=2))
                self.assertEqual(call.args[1].name, call.args[3] + '.mp4')
            with (Path(work) / 'recordings.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(rows[0]['error'], 'missing marker')
            self.assertEqual(rows[-1]['winner'], '1')

    def test_grid_logging_does_not_hide_unparseable_message_receipts(self):
        for prefix in ('message ', 'warmup message '):
            text = prefix + 'grid: [90, 180] frames ready\n' + prefix + '{"event":"received"}'
            self.assertEqual(c.log_rows(text, prefix), [{'event': 'received'}])
            with self.assertRaises(ValueError):
                c.log_rows(text + '\n' + prefix + '{', prefix)

    def test_gift_sheet_and_collection_taps(self):
        entry = c.read(c.P / 'catalog.json')['gifts']
        script = entry['script']
        plan = c.apply_timeline(script, entry['profile'], motion_profile='expressive')
        self.assertEqual(script['windowHeight'], 603)
        actions = {b['cue']['id']: b for b in plan['beats'] if b.get('name') == 'giftCollection'}
        self.assertEqual(len(actions), 2)
        beats = [dict(cue=k, actual=i) for i, k in enumerate(actions)]
        taps = [dict(t=i, x=250+i*80, y=197, kind='tap') for i in range(2)]
        c.verify_touches(actions, beats, taps)
        for bad in (taps[:1], taps+taps[:1], [dict(taps[0], kind='drag'), taps[1]]):
            with self.assertRaises(ValueError):
                c.verify_touches(actions, beats, bad)

    def setUp(self):
        scene = c.read(c.P / 'catalog.json')[c.FEATURE]
        self.script = scene['script']
        self.profile = scene['profile']

    def test_localized_controls_and_caption(self):
        self.script['beats'][6]['target'] = 'sheet.button:Файл'
        c.apply_timeline(self.script, self.profile)
        beats = self.script['beats']
        self.assertTrue(all('cue' in beat and 't' not in beat for beat in beats))
        actions = {beat['cue']['id']: beat for beat in beats}
        self.assertEqual(actions['files']['cue']['settled'], 'sheet.button:Файл')
        self.assertEqual(actions['size']['cue']['settled'], actions['send']['target'])
        self.assertEqual(actions['send']['cue']['after'], 'size')
        self.assertNotIn('return', actions)
        self.assertEqual(actions['cleanup']['cue']['when'], 'confirm')
        self.assertTrue(actions['cleanup']['cue']['checkBottom'])
        self.assertLess(actions['cleanup']['cue']['latest'], actions['restore']['cue']['earliest'])

    def test_reject_preloaded_file(self):
        self.profile['groups'][0]['messages'].append({'from': 'me', 'text': 'Presets.zip'})
        with self.assertRaises(ValueError):
            c.apply_timeline(self.script, self.profile)

    def test_reject_changed_script(self):
        self.script['beats'].pop(1)
        with self.assertRaises(ValueError):
            c.apply_timeline(self.script, self.profile)

    def test_partial_updates_and_equal_timestamps(self):
        # Both 9 and 12 ticks belong to frame one. The scroll updates on 12.
        self.assertEqual(c.slots([t / 600 for t in (0, 9, 12, 19, 20)], 3).tolist(), [0, 2, 4])
        self.assertEqual(c.slots([0, .0167, .0167, .0334], 3).tolist(), [0, 2, 3])

    def test_clock_gaps_are_visible(self):
        self.assertEqual(c.slots([0, .0167, .049, .0667], 5).tolist(), [0, 1, 1, 2, 3])
        self.assertEqual(c.slots([1 + i/120 for i in range(781)], 390).tolist(), list(range(0, 780, 2)))
        with self.assertRaises(ValueError):
            c.slots([0, .0167], 3)
        with self.assertRaises(ValueError):
            c.slots([0, .4, .1, 7], 4)


if __name__ == '__main__':
    unittest.main()
