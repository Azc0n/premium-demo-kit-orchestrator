"""Synthetic matte failures and the geometry signature for a delivered release."""
import unittest
from unittest.mock import patch

import numpy as np

from edge_checks import channel, upload_controls
from verification import check_edges, check_controls, CONTROL_REPORTS


class EdgeTests(unittest.TestCase):
    def test_upload_controls_behind_departing_sheet(self):
        base = np.full((1170, 780, 3), (246, 226, 191), 'u1')
        for x in (76, 670):
            base[1054:1098, x:x+34] = 12
            base[1058:1094, x+4:x+30] = (246, 226, 191)
        covered = base.copy()
        covered[1094:] = 236
        clean = [covered, base, base, base]
        drift, limits, visible = upload_controls(clean)
        self.assertTrue(visible)
        self.assertEqual(limits, [1092, 1113, 1113, 1113])
        self.assertEqual(drift, 0)
        for x in (76, 670):
            for axis in (0, 1):
                moved = base.copy()
                area = moved[1044:1107, x-5:x+39]
                area[:] = np.roll(area, 1, axis=axis)
                moved[1094:] = 236
                drift, _, _ = upload_controls([moved, base, base, base])
                self.assertGreaterEqual(drift, 2.5, (x, axis))
        self.assertFalse(upload_controls([covered, covered, base, base])[2])
        blank = base.copy()
        blank[1054:1098, 76:110] = (246, 226, 191)
        self.assertFalse(upload_controls([blank] * 4)[2])

    def test_both_directions_and_final_scanline(self):
        wall = np.full((1170, 780, 3), (226, 151, 124), 'u1')
        for platform, stop in [('iOS', 1035), ('Android', 1017)]:
            card = wall.copy()
            card[800:1040, 24:662 if platform == 'iOS' else 539] = 253
            failures = [None, 'opening', 'return', 'last line', 'tap']
            if platform == 'Android':
                failures.extend(('missing clock', 'sharp clock', 'frozen clock'))
            for blocked in failures:
                broken = card.copy()
                broken[stop-1:] = wall[stop-1:]
                def frames():
                    for i in range(280):
                        leg = 'opening' if i < 80 else 'return' if i >= 230 else None
                        if 95 <= i <= 115:
                            sponsor = card.copy()
                            sponsor[766:1012, 30:492] = 255
                            if blocked == 'tap' and i == 96:
                                sponsor[991:] = wall[991:]
                            yield i, sponsor
                            continue
                        frame = (wall if leg is None or blocked == leg
                                 else broken if blocked == 'last line' else card)
                        if platform == 'Android' and (i < 50 or 140 <= i <= 220):
                            frame = frame.copy()
                            y = 564 - 5 * i if i < 50 else 60
                            tile = frame[y:y+33, 33:136]
                            tile[:] = 35 if i < 50 or blocked == 'frozen clock' else i - 110
                            if blocked == 'sharp clock' and i < 50:
                                tile[:6, ::2] = 115
                            if blocked != 'missing clock' or i != 24:
                                for x in (19, 38, 51, 70):
                                    tile[10:23, x:x+5] = 247
                        yield i, frame
                with patch('edge_checks.read_frames', return_value=frames()):
                    result = channel('mock', platform)
                self.assertEqual(result['status'], 'inspect' if blocked else 'ok', (platform, blocked))

    def test_stationary_cut_and_natural_motion(self):
        from mask_edges import MaskEdges
        for cut in (True, False):
            scan = MaskEdges()
            for frame in range(18):
                f = np.full((1170, 780), 100, 'u1')
                top = 213 if cut else 213 - frame * 5
                f[top:592, 100:675] = 239
                for i in range(7):
                    y = 191 + i * 20 + frame * 3
                    if y > top:
                        f[y:y+6, 114:619:2] = 180
                scan.observe(f)
            self.assertEqual(bool(scan.report()), cut)


    def test_control_reports_must_cover_the_current_edition(self):
        from pathlib import Path
        files = {name: {'fa/Android/' + scene: {'sha256': scene, 'status': 'ok'}}
                 for name, scene in CONTROL_REPORTS.values()}
        clips = {k: {'sha256': v['sha256']} for group in files.values() for k, v in group.items()}
        with patch('verification.read', side_effect=lambda p: files[p.name]):
            self.assertEqual(check_controls(Path('.'), clips, ['fa']),
                             {'infinite_reactions': 1, 'business_bots': 1, 'quick_replies': 1, 'todo': 1, 'business_links': 1,
                              'voice_to_text': 1})
            with self.assertRaisesRegex(ValueError, 'Missing or unexpected'):
                check_controls(Path('.'), clips, ['fa', 'en'])
            clips['fa/Android/business_bots']['sha256'] = 'old'
            with self.assertRaisesRegex(ValueError, 'Inspect Android control'):
                check_controls(Path('.'), clips, ['fa'])

    def test_changed_upload_cannot_be_certified(self):
        key = 'de/iOS/more_upload'
        with patch('verification.read', return_value={key: {'sha256': 'old', 'status': 'ok'}}):
            from pathlib import Path
            with self.assertRaisesRegex(ValueError, 'Inspect moving chat'):
                check_edges(Path('.'), {key: {'sha256': 'new'}}, {})


if __name__ == '__main__':
    unittest.main()
