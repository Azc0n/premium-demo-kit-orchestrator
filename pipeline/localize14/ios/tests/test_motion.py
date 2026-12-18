import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import continuous as c
from motion import apply_motion, verify_motion


class MotionTests(unittest.TestCase):
    def setUp(self):
        scene = c.read(c.P / 'catalog.json')[c.FEATURE]
        self.script = scene['script']
        self.profile = scene['profile']
        self.motion = c.read(c.P / 'timelines' / 'more_upload.motion.json')

    def test_legacy_defaults(self):
        c.apply_timeline(self.script, self.profile)
        self.assertTrue(all('motion' not in beat for beat in self.script['beats']))
        verify_motion({}, [{'cue': 'attach'}], [])

    def test_motion_by_cue_after_localization(self):
        self.script['beats'][6]['target'] = 'sheet.button:Файл'
        c.apply_timeline(self.script, self.profile, self.motion)
        beats = {b['cue']['id']: b for b in self.script['beats']}
        self.assertEqual(beats['files']['target'], 'sheet.button:Файл')
        self.assertEqual({k: v['motion'] for k, v in beats.items() if 'motion' in v}, self.motion)
        self.assertNotIn('by', beats['return'])
        self.assertNotIn('historyTravel', beats['return']['params'])
        self.assertTrue(beats['return']['params']['topAtStart'])
        self.assertTrue(beats['return']['params']['track'])

    def test_gesture_controls(self):
        drag = {'action': 'swipe'}
        config = {'settle': .05, 'move': self.motion['return']['move'], 'release': .1}
        apply_motion({'drag': drag}, {'drag': config})
        self.assertEqual(drag['motion'], config)
        with self.assertRaises(ValueError):
            apply_motion({'drag': drag}, {'drag': {'hold': .25}})

    def test_invalid_motion(self):
        for config in [
            {'typo': {}}, {'start': {'hold': 1}}, {'attach': {'flight': {}}},
            {'send': {'sheet': {'duration': .2}}}, {'files': {'bounce': {'distance': 2}}},
            {'size': {'scale': True}}, {'badge': {'hold': float('nan')}},
            {'return': {'move': {'duration': 0, 'bezier': [0, 0, 1, 1]}}},
            {'return': {'move': {'duration': 1, 'bezier': [-1, 0, 0, 1]}}},
            {'return': {'move': {'duration': 1, 'bezier': [0, 0, 1, 1], 'spring': {}}}},
            {'return': {'move': {'duration': 1, 'spring': {'mass': 1, 'stiffness': 0, 'damping': 10}}}},
            {'stickers': {'stickers': {'🦆': {'phase': 1, 'rate': 1}}}},
        ]:
            with self.subTest(config=config), self.assertRaises(ValueError):
                scene = c.read(c.P / 'catalog.json')[c.FEATURE]
                c.apply_timeline(scene['script'], scene['profile'], config)

    def test_missing_native_events(self):
        config = {'send': self.motion['send']}
        beats = [{'cue': 'send', 'motionDuration': .033}]
        parts = [{'id': 'send', 'part': 'flight', 'duration': .333333},
                 {'id': 'send', 'part': 'sheetOut', 'duration': .316667}]
        actions = {'send': {'action': 'tap', 'cue': {'native': ['sheetOut', 'flight']}}}
        verify_motion(config, beats, parts, actions)
        with self.assertRaisesRegex(ValueError, 'timing mismatch'):
            verify_motion(config, beats, [parts[0], dict(parts[1], duration=.7)])
        with self.assertRaisesRegex(ValueError, 'sheetOut'):
            verify_motion(config, beats, parts[:1], actions)
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            verify_motion(config, [{'cue': 'send'}], parts)

    def test_sticker_clocks(self):
        beats = [{'cue': 'stickers', 'motionDuration': 0}]
        config = {'stickers': self.motion['stickers']}
        clocks = [dict(part='sticker', emoji=k, **v) for k, v in config['stickers']['stickers'].items()]
        verify_motion(config, beats, clocks)
        with self.assertRaisesRegex(ValueError, 'sticker clock'):
            verify_motion(config, beats, clocks[:-1])


if __name__ == '__main__':
    unittest.main()
