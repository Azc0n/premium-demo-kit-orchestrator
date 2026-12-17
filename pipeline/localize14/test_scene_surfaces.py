"""Regression checks for native motion sampling and localized preview surfaces."""
from types import SimpleNamespace
import unittest

import numpy as np

from android import effect_glass, effect_sampling, wallpaper_presets
from polish.thumb_check import check_preview


class Surfaces(unittest.TestCase):
    def test_wallpaper_needs_two_changes_beyond_localized_bubbles(self):
        from android.gallery_check import wallpaper_colours
        a = np.full((1170,780,3),150,np.uint8)
        b = a.copy()
        b[397:650] = 255
        self.assertEqual(wallpaper_colours(a,b,a),[0,0,0])
        b[:92] = 85
        self.assertEqual(wallpaper_colours(a,b,a),[0,0,0])
        b[651:699] = 95
        self.assertEqual(wallpaper_colours(a,b,a),[55,55,0])
        self.assertEqual(wallpaper_colours(a,b,b),[55,0,65])

    def test_draft_visible_throughout_the_entire_hold(self):
        frame = np.full((1170,780,3), 249, np.uint8)
        frame[674:746,66:638] = (192,253,226)
        def read():
            nonlocal step
            step += 1
            if step==478:
                # A second regression moved the message with the closing tray.
                return True, np.roll(frame, 7, axis=0)
            if step==104:
                # Leave a narrow strip of bubble visible beside an overlapping grid.
                occluded = frame.copy()
                occluded[145:748,148:735] = 251
                return True,occluded
            return True,frame
        step = 0
        errors = {}
        out = check_preview(SimpleNamespace(set=lambda *_:None, read=read),
                            lambda i,message: errors.update({i:message}))
        self.assertEqual(step,519)
        self.assertEqual(list(errors),[184,558])
        self.assertEqual(out['min_gap'],22)
        self.assertEqual(out['max_gap'],29)
        self.assertEqual(out['count'],518)

    def test_glass_keeps_glyphs_and_surroundings(self):
        canvas = np.full((1170,780,3), 224, np.uint8)
        chip=canvas[735:769,33:133]
        chip[:]=[96,161,151]
        chip[:,::4]-=10
        chip[9:24,35:41]=255
        original=canvas.copy()
        effect_glass._glass(chip,(96,161,151),1.,effect_glass._rounded(100,34,17))
        self.assertTrue(np.array_equal(canvas[:735],original[:735]))
        self.assertTrue(np.array_equal(canvas[769:],original[769:]))
        self.assertTrue(np.array_equal(canvas[:,133:],original[:,133:]))
        self.assertEqual(int(chip[9:24,35:41].min()),255)
        self.assertLess(chip[6:28,10:28,0].std(),1.5)
        self.assertTrue(np.array_equal(chip[:2,:2],original[735:737,33:35]))

    def test_gallery_follows_both_previews(self):
        choices=wallpaper_presets.PRESETS
        self.assertEqual(len(set(emoji for _,emoji in choices)),2)
        times = [i for i,_ in choices] + [wallpaper_presets.GALLERY,wallpaper_presets.PHOTO]
        self.assertTrue(all(b-a>=30 for a,b in zip(times,times[1:])))
        self.assertLess(wallpaper_presets.SETTLED,wallpaper_presets.PHOTO)

    def test_picker_uses_a_real_exposure_even_if_one_column_is_obscured(self):
        rng = np.random.default_rng(17)
        a=rng.integers(0,255,size=(488,145),dtype=np.uint8)
        b=np.roll(a,-69,axis=0)
        b[:,32:53]=252
        self.assertAlmostEqual(effect_sampling.delta(a,b),69.*780./804.)
        self.assertIsNone(effect_sampling.delta(a,np.full_like(a,251)))


if __name__ == '__main__':
    unittest.main()
