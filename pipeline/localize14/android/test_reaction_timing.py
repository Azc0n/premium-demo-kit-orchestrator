"""Native replay selection tests, with no SDK, recordings or checkout cache."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import json
import shutil
import sys

import numpy as np
import reaction_timing as timing


def sequence():
    frames = np.zeros((9, 40, 40, 3), np.uint8)
    frames[:, 8:32, 8:32] = np.arange(9, dtype=np.uint8)[:, None, None, None] * 24
    return frames


def stale():
    frames = sequence()
    frames[3:5] = frames[2]
    return frames


class Timing(unittest.TestCase):
    def setUp(self):
        storage = TemporaryDirectory()
        self.addCleanup(storage.cleanup)
        self.out = Path(storage.name)
        self.replay = Mock(return_value=self.out / 'fresh')
        self.windows = [(30, 38, 140, 180), (700, 708, 1130, 1170)]

    def select(self, first, second):
        def read(folder, _):
            return (first if folder == self.out else second).copy()
        def save(path, data):
            path.write_text(json.dumps(data))
        with patch.object(timing, 'read_lane', read), patch.dict(sys.modules, stage=SimpleNamespace(save=save)):
            return timing.repair(self.out, self.replay, self.windows)

    def test_clean_take_skips_replay(self):
        self.assertEqual(self.select(sequence(), None), [])
        self.replay.assert_not_called()
        self.assertEqual(list(self.out.iterdir()), [])

    def test_no_movement_and_isolated_hold(self):
        self.assertFalse(timing.needs_replay(np.zeros_like(sequence())))
        held = sequence()
        held[3] = held[2]
        self.assertFalse(timing.needs_replay(held))
        self.assertFalse(timing.needs_replay(stale() // 8, cropped=True))

    def test_one_fresh_take_fixes_both_areas(self):
        self.assertEqual(self.select(stale(), sequence()), [32, 702])
        self.replay.assert_called_once_with()
        for key in (32, 702):
            with np.load(self.out / f'poses-{key}.npz') as lane:
                self.assertTrue(np.array_equal(lane['frames'], sequence()[2:6]))
        self.assertNotIn(str(self.out), (self.out / 'poses.json').read_text())

    def test_wrong_frame_edge_or_repeated_replay_cannot_publish(self):
        wrong_boundaries = sequence() + 1
        wrong_edge = sequence()
        wrong_edge[3, 0, 16] = 1
        for other in (wrong_boundaries, wrong_edge, stale()):
            with self.assertRaises(RuntimeError):
                self.select(stale(), other)
            self.assertEqual(list(self.out.iterdir()), [])

    def test_replay_reuses_only_staged_inputs_from_this_language(self):
        folder = self.out / 'takes' / 'be' / timing.SCENE
        (folder / 'out').mkdir(parents=True)
        (folder / 'out' / 'obsolete.npz').write_bytes(b'not part of the input')
        (folder / 'lang.xml').write_text('be')
        (folder / 'profile.json').write_text('this take')
        device = Mock()
        normalize = Mock()
        stage = SimpleNamespace(WORK=self.out,
                                profiles=lambda key: {'': 'profile.json'})

        def replay_check(out, replay):
            fresh = replay()
            self.assertNotEqual(out, fresh)
            self.assertEqual(list(fresh.iterdir()), [])
            self.assertEqual((fresh.parent/'lang.xml').read_text(), 'be')
            self.assertEqual((fresh.parent/'profile.json').read_text(), 'this take')
            device.transfer.assert_called_once_with(fresh.parent, timing.SCENE)
            device.one.assert_called_once_with(fresh.parent, 'be', timing.SCENE,
                                               '', 'profile.json', fresh)
            return []

        def clone(src, dst):
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        stage.clone = clone
        with patch.dict(sys.modules, stage=stage), patch.object(timing, 'repair', replay_check):
            timing.check(device, folder, 'be', normalize)
        self.assertEqual(normalize.call_count, 2)

    def test_cropped_duck_may_move_at_last_scanline(self):
        other = sequence()
        other[3, -1, 16] = 40
        self.windows = self.windows[1:]
        self.assertEqual(self.select(stale(), other), [702])


if __name__ == '__main__':
    unittest.main()
