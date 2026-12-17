"""Regression fixtures for localized moving lists."""
import unittest
from unittest.mock import patch
import numpy as np
from panel_motion import offsets, stalls, compare
from release15 import approved_cast
from pathlib import Path

class Gestures(unittest.TestCase):
    def test_masked_stutter(self):
        # An independent movie continues to play at the top of the screen.
        # The list underneath pauses, then moves by two ticks at once.
        rng=np.random.default_rng(153)
        page=rng.integers(0,255,(330,130),dtype=np.uint8)
        def analyze(steps):
            exposures=[]
            for top in np.cumsum([0]+steps):
                screen=page[top:top+195].copy()
                screen[:55]=rng.integers(0,255,(55,130),dtype=np.uint8)
                exposures.append(screen)
            flow=np.array([offsets(a,b) for a,b in zip(exposures,exposures[1:])])
            return stalls(flow)
        base=analyze([5]*16)
        self.assertFalse(base)
        self.assertFalse(analyze([5]*6+[0]*7+[5]*6))
        for missing in ([0,10],[10,0]):
            hits=analyze([5]*6+missing+[5]*8)
            self.assertEqual(len(compare(hits,base)[0]['panels']),2)
            self.assertFalse(compare(hits,hits))

    def test_cast_digest(self):
        job=('ru','iOS','profile_badge')
        receipt={'input':'newgrade'}
        roster={'/'.join(job):{'output':'newgrade','source':'newmaster'}}
        with patch('release15.source',return_value=Path('clip.mp4')):
            with patch('release15.read',return_value={'source':'newmaster'}):
                self.assertTrue(approved_cast(job,receipt,roster))
                self.assertFalse(approved_cast(job,{'input':'oldgrade'},roster))
                self.assertFalse(approved_cast(job,receipt,{}))
            with patch('release15.read',return_value={'source':'oldmaster'}):
                self.assertFalse(approved_cast(job,receipt,roster))
if __name__=='__main__':unittest.main()
