"""Small regressions for release decisions, independent of any phone or ffmpeg."""
import sys
import struct
from pathlib import Path
import unittest
import tempfile

import cv2 as cv
import numpy as np
from continuity import timeline,flags,stops,tap_pixels
from ui.personas import names,rename_people,NON_LATIN

class TestTiming(unittest.TestCase):
    def test_reversal(self):
        from continuity import reversal
        forward=np.arange(12,dtype='u1')[:,None,None]*14
        self.assertEqual(reversal(forward)['run'][1],0)
        forward[3:8]=forward[[3,4,3,4,3]]
        self.assertGreater(reversal(forward)['run'][1],1)
        forward[3:8]=forward[2]
        self.assertEqual(reversal(forward)['run'][1],0)

    def test_holds(self):
        m=np.ones(140)
        self.assertFalse(flags(stops(m,m)))
        repeat=m.copy()
        repeat[48:53]=0
        self.assertIn('stalls',flags(stops(repeat,m)))
        # Intentional hold in both versions.
        self.assertFalse(flags(stops(repeat,repeat)))
        alternating=m.copy()
        alternating[64:90:2]=0
        self.assertIn('cadence',flags(stops(alternating,m)))
        repeat=m.copy()
        repeat[[24,26]]=0
        self.assertIn('cluster',flags(stops(repeat,m)))

    def test_timestamp_order(self):
        def atom(k,b):return struct.pack('>I4s',len(b)+8,k)+b
        def table(k,seq):return atom(k,struct.pack('>II',0,len(seq))+b''.join(struct.pack('>II',1,i) for i in seq))
        mdhd=atom(b'mdhd',struct.pack('>IIII',0,0,0,60000))
        with tempfile.TemporaryDirectory() as t:
            target=Path(t)/'probe.mp4'
            for pts,valid in [([1000,2000,0],True),([1000,1000,0],False)]:
                samples=table(b'stts',[1000]*3)+table(b'ctts',pts)
                mdia=mdhd+atom(b'minf',atom(b'stbl',samples))
                target.write_bytes(atom(b'moov',atom(b'trak',atom(b'mdia',mdia))))
                self.assertEqual(timeline(target,3),valid)

class TestRings(unittest.TestCase):
    def test_layers(self):
        class Frame:
            def __init__(self):
                self.img=np.full((1170,780,3),252,'u1')
            def set(self,*args):pass
            def read(self):return True,self.img
        capture=Frame()
        self.assertIn('missing',tap_pixels(capture))
        cv.circle(capture.img,(390,731),126,(255,235,212),43)
        self.assertIsNone(tap_pixels(capture))
        cv.circle(capture.img,(390,731),74,(255,242,228),12)
        self.assertIn('two tap',tap_pixels(capture))

class TestDisplayNames(unittest.TestCase):
    def test_peers(self):
        for lang in sorted(NON_LATIN):
            p={'contacts':[dict(firstName='Alicia',lastName='Torreaux',username='alicia',avatarPath='Alicia')],
               'members':['Alicia Torreaux'],'dialogOrder':['Alicia Torreaux']}
            s={'start':{'peer':'Alicia Torreaux'},'beats':[{'target':'chatList.row:Alicia Torreaux','params':{'burst':['videoChat.participant:Alicia Torreaux']}}]}
            n=rename_people(lang,'profile_badge',p,s)
            self.assertGreater(n,0)
            full=names(lang)['Alicia Torreaux']
            contact=p['contacts'][0]
            self.assertEqual((contact['firstName']+' '+contact['lastName']).strip(),full)
            self.assertEqual((contact['username'],contact['avatarPath']),('alicia','Alicia'))
            self.assertEqual(p['members'],[full])
            self.assertEqual(s['start']['peer'],full)
            self.assertEqual(s['beats'][0]['target'],'chatList.row:'+full)
            self.assertEqual(s['beats'][0]['params']['burst'],['videoChat.participant:'+full])
            self.assertEqual(rename_people(lang,'profile_badge',p,s),0)


class Indicators(unittest.TestCase):
    def test_only_sustained_extra_rail(self):
        import railcheck
        import numpy as np
        def take(start):
            detector=railcheck.Rails()
            y=np.full((1170,780),220,dtype='u1')
            y[342:343,35:710]=68
            y[1058:1063,219:516]=99
            for i in range(20):
                y[773:781,30:690]=159 if i>=start else 220
                detector.observe(i,y)
            return detector.report()
        en=take(20)
        self.assertEqual(len(en),1)
        self.assertEqual(list(railcheck.added(take(17),en)),[])
        rows=list(railcheck.added(take(3),en))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0][:6],[3,19,30,773,660,8])

if __name__=='__main__':unittest.main()
