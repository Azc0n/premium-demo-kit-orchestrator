"""Regression fixtures for localized moving lists and periodic seams."""
import unittest
from unittest.mock import patch
import numpy as np
import cv2 as cv
from panel_motion import offsets, stalls, compare
from art.scroll import registration
from art.poll_loop import locate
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

    def test_location(self):
        rng=np.random.default_rng(257)
        home=np.zeros((1170,780,3),dtype='u1')
        home[24:460,20:640]=255
        home[81:199,40:526]=rng.integers(0,255,(118,486,3),dtype='u1')
        for top in (484,602,708):
            f=np.zeros_like(home)
            f[top:top+280,20:640]=255
            f[top+93:top+211,40:526]=home[81:199,40:526]
            self.assertEqual(locate(f,home),top)

    def test_motion_boundaries(self):
        ref=np.cumsum([0]*9+[5,12,20]+[32]*18+[20,12,5]+[0]*9).astype('f')
        take=ref.copy()
        take[18]=take[17]
        stable=take+registration(take,ref)
        np.testing.assert_allclose(stable[[0,-1]],ref[[0,-1]])
        self.assertLess(float(np.max(abs(np.diff(stable[14:22])-32))),.8)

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
