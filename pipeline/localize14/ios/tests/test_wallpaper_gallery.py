"""Regression cases for the simulator photo order and live wallpaper card."""
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from continuous import CaptureMiss, check_wallpaper_chat
from wallpaper_gallery import gallery, remaining, tower_score


class WallpaperTests(unittest.TestCase):
    def test_seed_resumes_and_does_not_duplicate_a_complete_roll(self):
        photos = gallery()
        with tempfile.TemporaryDirectory() as work:
            media = Path(work) / '100APPLE'
            media.mkdir()
            (media/'IMG_0001.HEIC').write_bytes(b'existing')
            self.assertEqual(remaining(media.parent, photos), photos[::-1])
            for i, original in enumerate(photos[::-1], 2):
                shutil.copyfile(original, media / f'IMG_{i:04d}.JPG')
                self.assertEqual(remaining(media.parent, photos), photos[::-1][i-1:])
            self.assertEqual((media/'IMG_0001.HEIC').read_bytes(), b'existing')

    def test_tower_must_be_in_the_tapped_cell(self):
        image = np.zeros((540, 360, 3), np.uint8)
        self.assertLess(tower_score(image), .8)
        pic = cv.imread(str(gallery()[4]))
        y = (pic.shape[0] - pic.shape[1]) // 2
        image[245:365, 120:240] = cv.resize(pic[y:y + pic.shape[1]], (120, 120))[:, :, ::-1]
        self.assertGreater(tower_score(image), .8)

    def test_check_card_before_and_after_the_reply(self):
        log = ('geometry t0: msg10=193,342,200,200\n'
               'geometry card: msg16=88,370,226,172 msg10=193,165,200,200\n'
               'geometry heart: msg17=-1,400,152,152 msg16=88,233,226,172 msg10=193,28,200,200\n'
               'command playEmojiEffect heart: prerendered at 14.350, message 17, frame -1,-129,396,396\n')
        beats = [dict(cue='paris', actual=6.75)]
        events = [dict(cue='reply', event='received', ids=['100:0:17'])]
        result = check_wallpaper_chat(log, beats, events)
        self.assertEqual(result['card_y'], [370, 233])
        for bad in (log.replace('msg17=-1,400', 'msg17=-1,205'),
                    log.replace('message 17', 'message 10'),
                    log.replace('geometry card:', 'warmup geometry card:')):
            with self.assertRaises(CaptureMiss):
                check_wallpaper_chat(bad, beats, events)
