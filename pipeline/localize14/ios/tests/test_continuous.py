import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import continuous as c


class TimelineTests(unittest.TestCase):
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
