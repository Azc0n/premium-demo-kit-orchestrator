"""Catalog, measurement and replay safeguards for a paired capture."""
import unittest
import numpy as np
import cv2 as cv
from unittest.mock import patch
import subprocess
from scene_spec import DIRS,SCENE,TOTAL_FRAMES,frames,recipe
import rebuild,provenance
import search_inset as search

class UnifiedSource(unittest.TestCase):
    def test_full_plan(self):
        jobs=list(rebuild.plan(rebuild.PLATFORMS,list(DIRS),SCENE))
        self.assertEqual(len(set(jobs)),1280)
        self.assertEqual(sum(frames(n,rebuild.PLATFORMS[p]) for _,p,n in jobs),TOTAL_FRAMES)
        self.assertEqual(list(rebuild.plan(['ios'],['de'],['no_ads'])),
                         [('en','ios','no_ads'),('de','ios','no_ads')])

    def test_wallpaper_clocks(self):
        from wall_clock import at, RAW_FRAMES, PIXEL_FRAMES, OUTPUT_FRAMES
        for platform, taps, count in [('iOS', (180,206,232,266), RAW_FRAMES),
                                      ('Android', (140,178,216,281), PIXEL_FRAMES)]:
            self.assertEqual([at(platform,tick) for tick in taps], [225,285,345,405])
            self.assertEqual(at(platform,count),OUTPUT_FRAMES)
            self.assertEqual(frames('wallpapers',platform),OUTPUT_FRAMES)
            self.assertEqual(at(platform,count-1),OUTPUT_FRAMES-1)

    def test_search_from_both_edges(self):
        self.assertEqual((search.CX,search.CY),(687,1077))
        for x in (search.W-search.CX,search.H-search.CY):
            self.assertAlmostEqual((x-search.R)/search.PX,28,delta=.1)
        for x in (687,726):
            frame=np.full((1170,780),211,dtype='u1')
            cv.circle(frame,(x,1077),18,0,3)
            if x==687:self.assertEqual(search.check(frame),(687.,1077.))
            else:
                with self.assertRaises(ValueError):search.check(frame)

    def test_stale_grade(self):
        label='de/iOS/no_ads'
        info=dict(recipe=recipe('no_ads','iOS'),frames=280,source='simulator',
                  output='movie',platform='ios',lang='de',scene='no_ads')
        registry={'iOS':{label:dict(info,version=provenance.IOS_PASSES['no_ads']['v'],takes={'no_ads':dict(changed=[])})}}
        def validate(data):return provenance.validate(tuple(label.split('/')),data,registry)
        self.assertTrue(validate(info))
        for delta in ({'lang':'en'},{'frames':300},{'recipe':'old'},{'source':'old'}):
            with self.assertRaises(ValueError):validate(dict(info,**delta))
        registry['iOS'][label]['version']-=1
        with self.assertRaisesRegex(ValueError,'superseded simulator pass'):validate(info)
        registry['iOS'][label]['version']+=1
        registry['iOS'][label]['takes']['no_ads']['changed']=['script']
        with self.assertRaises(ValueError):validate(info)


    def test_timer_retry(self):
        job=('fa','ios','emoji_status')
        failure=subprocess.CalledProcessError(75,['python','ios/rebuild.py','render'])
        with patch.object(rebuild,'reject_capture') as reject,patch.object(rebuild,'take',side_effect=[failure,None]):
            rebuild.capture(job,None)
            reject.assert_called_once_with(*job)

    def test_replies_stay_below_the_whale(self):
        from scene_checks import upload_band
        frame=np.zeros((1170,780,3),dtype='u1')
        frame[561:713,60:630]=255
        self.assertEqual(upload_band(frame),(561,0,0))
        frame[526:534,120:490]=255
        self.assertEqual(upload_band(frame),(561,2960,370))

    def test_timer_shadow_discontinuity(self):
        from scene_checks import lower_edge
        frame=np.full((1170,780,3),210,dtype='u1')
        self.assertEqual(lower_edge(frame),0)
        frame[598:]+=6
        self.assertEqual(lower_edge(frame),6)

    def test_page_registration(self):
        from layout_parity import compare
        native=np.zeros((82,60,40),dtype='u1')
        for i in range(16):native[i+24:i+25,:,:2*i]=180
        native[40:]=180
        self.assertEqual(compare(native,native),[])
        delayed=np.concatenate((native[:6],native[:-6]))
        self.assertEqual(compare(delayed,native)[0]['lag'],6)

    def test_retry_capture_only_for_missing_scroll(self):
        job=('de','ios','no_ads')
        failure=subprocess.CalledProcessError(75,['python','art/run.py'])
        with patch.object(rebuild,'reject_capture') as reject,patch.object(rebuild,'take',side_effect=[failure,None]) as take:
            rebuild.capture(job,None)
            reject.assert_called_once_with(*job)
            self.assertEqual(take.call_count,2)
        with patch.object(rebuild,'reject_capture') as reject,patch.object(rebuild,'take',side_effect=subprocess.CalledProcessError(1,['python','art/run.py'])):
            with self.assertRaises(subprocess.CalledProcessError):rebuild.capture(job,None)
            reject.assert_not_called()
