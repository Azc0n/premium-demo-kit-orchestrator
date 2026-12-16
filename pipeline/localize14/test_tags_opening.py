"""Regression tests for the first visible Saved Messages transition."""
import unittest
from unittest.mock import patch

import numpy as np

from ios import adjacent


class OpeningTest(unittest.TestCase):
    def setUp(self):
        self.slots = list(range(105))
        self.images = np.zeros((105, 2, 2), dtype=float)
        self.images[60:] = 10
        self.positions = np.full(105, -1)
        self.positions[83:] = 0

    def sample(self):
        with patch.object(adjacent, 'opening_positions', return_value=self.positions):
            return adjacent.opening_phase(self.images, self.slots, True)

    def test_early_push_keeps_every_moving_sample(self):
        for i in (65, 66):
            with self.subTest(crossing=i):
                self.positions[60:83] = -1
                self.positions[i-2:i+6] = [134, 103, 84, 68, 52, 40, 29, 22]
                actual = self.sample()
                delay = 69-i
                self.assertEqual(actual[:60], self.slots[:60])
                self.assertEqual(actual[69], i)
                self.assertEqual(actual[60+delay:93], self.slots[60:93-delay])
                self.assertEqual(actual[93:], self.slots[93:])

    def test_still_moving_or_ambiguous_edge_does_not_shift(self):
        self.positions[64:70] = [95, 80, 61, 48, 38, 30]
        self.positions[90] = 4
        self.assertEqual(self.sample(), self.slots)
        self.positions[90] = 0
        self.positions[66] = 82
        self.assertEqual(self.sample(), self.slots)

    def test_on_time_push_stays_aligned(self):
        self.positions[67:73] = [123, 97, 78, 64, 49, 40]
        self.assertEqual(self.sample(), self.slots)
