"""Guard against replacing the live iOS material with a precomposited button."""
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

import numpy as np

from art.channel_edge import Toolbar
from art.channel_glass import clean_pages


class ChannelGlassTest(unittest.TestCase):
    def test_only_identical_backgrounds_share_a_presentation(self):
        wall = np.zeros((1170,780,3), np.uint8)
        # No barplate or pre-rendered title should be required on iOS.
        toolbar = Toolbar(SimpleNamespace(ios=True, wall=wall))
        for shade in (10, 10, 241, 10, 241):
            shot = wall.copy()
            shot[1070:1085, 555:562] = shade
            toolbar.compose(shot, shot[952:])
        self.assertEqual(len(toolbar.surfaces), 2)
        self.assertEqual([key for _, key in toolbar.pending], [0,0,1,0,1])
        self.assertLess(toolbar.surfaces[0][122,556,0], toolbar.surfaces[1][122,556,0])

    def test_cleanup_only_owns_numbered_capture_pages(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            keep = {'source-user.png', 'next-take', 'ready-1.backup'}
            for name in keep | {'source-0.png','next-2','ready-48'}:
                (folder/name).touch()
            clean_pages(folder)
            self.assertEqual({item.name for item in folder.iterdir()}, keep)


if __name__ == '__main__':
    unittest.main()
