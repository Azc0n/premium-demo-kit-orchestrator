"""Cache only device glyph samples used by Review 13 (no translated video frames)."""
from pathlib import Path
import cv2 as cv
import numpy as np
from speed.continuous import Rolling
from wheel import Wheel
from plate import Plate

def samples(ios):
    # Only the individual digit, unit, mute and spinner masks are needed.
    # The compact atlases contain no reference video or complete UI frames.
    dest=Path(__file__).with_name('assets')/('counters-ios.npz' if ios else 'counters-android.npz')
    with np.load(dest,allow_pickle=False) as data:
        d=dict(data)
    return lambda k,i:d[k+str(i)]

if __name__=='__main__':
    cv.setNumThreads(1)
    for ios in (True,False):
        get=samples(ios)
        doc=Wheel(ios,False,get)
        vid=Wheel(ios,True,get)
        for w in (doc,vid):
            parts=[]
            for glyph in '0123456789. GB MB /'.replace('GB',' G ').replace('MB',' M ').split():
                for g in glyph:
                    if g in ('G','M'):g+='B'
                    m,mid=w.cells[g];q=np.zeros((60,m.shape[1]+3),'f');q[30-round(mid):30-round(mid)+len(m),1:1+m.shape[1]]=m
                    parts.append(q)
            mask=np.hstack(parts)
            cv.imwrite(str(Path.cwd()/('glyphs-%d-%d.png'%(ios,w.video))),cv.resize(np.uint8(mask*255),None,fx=2,fy=2))
