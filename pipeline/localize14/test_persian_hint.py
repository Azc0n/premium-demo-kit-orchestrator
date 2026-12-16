import unittest
import cv2 as cv
import numpy as np
from persian_hint import Placeholder, needed, HOLDS, PRECISION_SCENES


class AndroidHint(unittest.TestCase):
    def scene(self, x, y, quotes=True):
        plane = np.full((1170,780), 228, np.uint8)
        if quotes:
            for d in (0,5,70,75):
                plane[y:y+8,x+d:x+d+2] = 132
        # A distinctive test pattern stands in for a word.
        plane[y+4:y+32,x+12:x+56] = np.random.default_rng(16).integers(
            110,225,(28,44),dtype=np.uint8)
        return plane

    def test_follows_both_axes_preserving_original_text(self):
        hint = Placeholder.__new__(Placeholder)
        a = self.scene(113,1095)
        hint.prepare(a,113,1095)
        for i,(x,y) in enumerate(((113,1095),(113,528),(512,1095),(79,1095))):
            image = self.scene(x,y)
            hint.apply(image,i)
            np.testing.assert_array_equal(image,self.scene(x,y,False))

    def test_unquoted_text_and_partial_matches_are_preserved(self):
        hint = Placeholder.__new__(Placeholder)
        hint.prepare(self.scene(113,1095),113,1095)
        for x in (113,230):
            image = self.scene(x,1095,False)
            image[1095:1103,x:x+2]=132
            original = image.copy()
            hint.apply(image,0)
            np.testing.assert_array_equal(image,original)

    def test_preview_preserves_ink_and_rejects_one_mark(self):
        hint = Placeholder.__new__(Placeholder)
        source = self.scene(113,1095)
        hint.prepare(source,113,1095)
        hint.scene = 'pm_noforwards'
        for width in (75, 82, 86):
            def inset(image):
                frame = np.full_like(image, 228)
                tile = cv.resize(image[1085:1135,103:203], (width,width//2),
                                 interpolation=cv.INTER_AREA)
                frame[992:992+len(tile),168:168+width] = tile
                return frame
            image = inset(source)
            clean = inset(self.scene(113,1095,False))
            hint.apply(image,730)
            np.testing.assert_array_equal(image,clean)
            one = source.copy()
            one[1095:1103,183:190] = 228
            single = inset(one)
            self.assertFalse(hint.preview(single))
            np.testing.assert_array_equal(single,inset(one))

    def test_one_mark_behind_message_and_dimmed_transition(self):
        hint = Placeholder.__new__(Placeholder)
        hint.prepare(self.scene(113,1095),113,1095)
        for i,x,y in ((607,111,752),(608,112,771),(887,113,1098)):
            hint.scene = 'effects' if i<887 else 'emoji_status'
            image = self.scene(x,y)
            expected = self.scene(x,y,False)
            if i<887:
                # Moving artwork in front of the right side is preserved.
                expected[:,x+61:] = image[:,x+61:] = 43
            else:
                image //= 4
                expected //= 4
            hint.apply(image,i)
            np.testing.assert_array_equal(image,expected)

    def test_panel_preserves_shadow(self):
        hint = Placeholder.__new__(Placeholder)
        hint.prepare(self.scene(113,1095),113,1095)
        hint.scene = 'business_links'
        image = self.scene(113,1068,False)
        image[1072:1076] = np.array([215,207,198,211],np.uint8)[:,None]
        expected = image.copy()
        for x in (113,118,183,188):
            image[1073:1076,x:x+2] -= 27
        hint.apply(image,428)
        np.testing.assert_array_equal(image,expected)

    def test_only_expected_captures(self):
        self.assertEqual(PRECISION_SCENES,
                         {'pm_noforwards','effects','business_links','emoji_status'})
        for scene in HOLDS:
            self.assertTrue(needed('fa','Android',scene))
            self.assertFalse(needed('fa','iOS',scene))
            self.assertFalse(needed('en','Android',scene))
        self.assertFalse(needed('fa','Android','message_privacy'))
