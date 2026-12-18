import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from capture_art import artwork
from channel_scroll import calibrate, offsets
import load
from native import P, capture, read
from scenario import apply_timeline
from sticker_flight import samples, verify


class FlightTests(unittest.TestCase):
    def test_retry_reuses_capture_slot_without_a_second_lease(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(load, '_lease', None):
            root = Path(temp)
            with patch('load.time.sleep'):
                load.pace(root, 'ar', 'no_ads')
            slot = load._lease
            try:
                with patch('load.time.sleep'):
                    load.pace(root, 'ar', 'no_ads')
                self.assertIs(load._lease, slot)
                self.assertFalse(list((root / 'waiting').iterdir()))
            finally:
                slot.close()

    def test_stalled_scroll_cannot_poison_language_offsets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'channel-travel.json').write_text('{"ar":[6,-18]}')
            log = ('beat {"action":"scroll","actual":0.6,"duration":1.16,"motionDuration":1.46}\n'
                   'stall: 114.56 ms before 1.94\n'
                   'beat {"kind":"ad close button","y":766.5}\ngeometry end: msg1008=3,681,338,305\n')
            self.assertFalse(calibrate(root, 'ar', log))
            self.assertEqual(offsets(root, 'ar'), [6, -18])

    def test_localized_scroll_retry_keeps_capture_settings(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            log = root / 'autopilot.log'
            options = dict(timeline=root, motion_profile='expressive', capture_codec='hevc')
            positions = iter([(666.7, 563), (660.7, 575)])
            def record(*args, **kwargs):
                self.assertEqual(kwargs, options)
                close, home = next(positions)
                log.write_text(f'beat {{"kind":"ad close button","y":{close}}}\ngeometry end: msg1008=3,{home},338,305\n')
                return root
            with patch('native.I', root), patch('native.record', side_effect=record) as take:
                self.assertEqual(capture('ar', 'no_ads', 1, **options), root)
                self.assertEqual(take.call_count, 2)
            self.assertEqual(read(root / 'channel-travel.json'), {'ar': [6, -18]})

    def test_native_sticker_is_visible_and_in_phase_after_retiming(self):
        for style, tap in [(None, 122), ('expressive', 139)]:
            take = read(P / 'catalog.json')['no_ads']
            script, profile = take['script'], take['profile']
            sponsored = profile['channels'][0]['sponsored']
            sponsored['text'] = 'Локализованное объявление'
            plan = apply_timeline(script, profile, motion_profile=style)
            spec = plan['checks']['stickerFlight']
            commands = {b.get('name'): b for b in script['beats']}
            self.assertNotIn('blinkMessage', commands)
            self.assertTrue(commands['openNoAdsDemo']['warmup'])
            self.assertEqual((tap + commands['playSticker']['params']['frame']) % 180, 22)
            self.assertEqual(spec['frames'], 72)
            self.assertEqual(profile['channels'][0]['sponsored']['text'], 'Локализованное объявление')
            media = [m['media'] for m in profile['channels'][0]['messages']
                     if m.get('media', {}).get('type') == 'sticker']
            self.assertEqual(len(media), 3)
            self.assertEqual(len({m['path'] for m in media}), 1)
            with gzip.open(media[0]['path']) as f:
                data = json.load(f)
            layers = data['layers']
            ids = {l['ind'] for l in layers}
            self.assertTrue(all('parent' not in l or l['parent'] in ids for l in layers))
            names = [l.get('nm', '') for l in layers]
            self.assertFalse(any(n.startswith(('sponsored', 'screen', 'phone', 'messages')) for n in names))
            self.assertTrue({'mouth', 'beak', 'glasses 2', 'wing 7'} <= set(names))

    def test_monotone_swallow_and_flat_holds(self):
        keys = read(P / 'timelines/no_ads.json')['stickerFlight']['poses']
        track = samples(keys)
        for a, b in zip(keys, keys[1:]):
            self.assertEqual(track[a[0]], a[1:])
            for pose in track[a[0]:b[0]]:
                self.assertTrue(all(min(x, y) <= z <= max(x, y) for x, y, z in zip(a[1:], b[1:], pose)))
        self.assertTrue(all(0 < b[4] < a[4] and 0 < b[5] < a[5] for a, b in zip(track[55:], track[56:])))
        with self.assertRaises(ValueError):
            samples([keys[0]] + keys)

    def test_export_requires_native_lift_release_and_completion(self):
        take = read(P / 'catalog.json')['no_ads']
        spec = apply_timeline(take['script'], take['profile'], motion_profile='expressive')['checks']['stickerFlight']
        actions = {0: dict(name='playSticker'), 1: dict(name='openNoAdsDemo')}
        beats = [dict(cue=0, actual=0), dict(cue=1, actual=2.317)]
        log = ('warmup sticker flight: prepared\ncommand playSticker allStickers: frame 63 at 0.0\n'
               'sticker flight: lifted rect to sticker\nsticker flight: released 19\nsticker flight: finished 72\n')
        self.assertIsNone(artwork(actions, beats))
        self.assertEqual(verify(spec, log, True, actions, beats, 60)['last'], 210)
        for invalid in ('', log.replace('prepared', 'missing'), log.replace('19', '18'), log.replace('72', '71')):
            with self.assertRaises(ValueError):
                verify(spec, invalid, True, actions, beats, 60)
        beats[1]['actual'] += 1 / 60
        with self.assertRaisesRegex(ValueError, 'phase'):
            verify(spec, log, True, actions, beats, 60)
