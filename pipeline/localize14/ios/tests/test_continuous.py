import csv
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import continuous as c


class TimelineTests(unittest.TestCase):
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
