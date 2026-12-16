#!/usr/bin/env python3
"""Refine three iOS transitions before the final crop and H.264 encode."""
import os
import sys
from pathlib import Path
import cv2 as cv
import numpy as np
import argparse
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'current'),str(HERE)]

def smooth(t):
    t=min(1.,max(0.,t))
    return t*t*(3.-2.*t)

def mix(a,b,t):
    return cv.addWeighted(a,1.-t,b,t,0.)

class GiftEdges:
    def __init__(self):
        self.closed=None

    def __call__(self,src,geo,i,image):
        # On returning from the sheet, the corners of the profile stay white for
        # several display cycles. Ease them to the seated profile during the spring.
        if 659<=i<=676:
            if self.closed is None:
                self.closed=src.frame(geo.crop,681)
                h,w=image.shape[:2]
                y,x=np.ogrid[:h,:w]
                edge=np.minimum(x,w-1-x)
                self.mask=((edge+y<200)|(edge<12)) & (y<295)
            mask=self.mask & (image[:,:,1]>self.closed[:,:,1].astype('i')+25)
            mask=cv.dilate(mask.astype('u1'),np.ones((3,3),'u1'))
            amt=cv.GaussianBlur(mask.astype('f'),(7,7),1.)*smooth((i-658)/13)
            image[:295]=np.uint8(image[:295]+(self.closed[:295].astype('f')-image[:295])*amt[:295,:,None]+.5)
        return image

def render(project,takes,key,out):
    sys.path.insert(0,str(project/'pipeline/tools'))
    os.environ['PATH']=str(project/'pipeline/bin')+os.pathsep+os.environ['PATH']
    import finish_clip as engine
    cv.setNumThreads(1)
    if key=='gifts':
        import ios_timing
        original=engine.cmd_finish
        def finish(args):
            args.edit_frame=GiftEdges()
            return original(args)
        engine.cmd_finish=finish
        try:
            return ios_timing.render(project,takes/'i15/gifts',out,HERE.parent/'current/ios_gifts.json')
        finally:
            engine.cmd_finish=original
    if key=='animated_emoji':
        import ios_emoji_render as emoji
        base=emoji.Edit
        class Keyboard(base):
            def prepare(self,src,crop):
                super().prepare(src,crop)
                self.previous=src.frame(crop,135)[900:].copy()
            def process(self,i,image):
                f=super().process(i,image)
                # Change the blurred material below the keyboard over the same
                # interval as the focus halo. The positions of the keys match.
                if 132<=i<=143:
                    f[900:]=mix(self.previous,self.keys,smooth((i-132)/11.))
                return f
        emoji.Edit=Keyboard
        try:
            return emoji.render(project,takes,out)
        finally:
            emoji.Edit=base
    raise ValueError(key)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('project',type=Path)
    p.add_argument('takes',type=Path)
    p.add_argument('key')
    p.add_argument('dest',type=Path)
    a=p.parse_args()
    sys.exit(render(a.project.resolve(),a.takes.resolve(),a.key,a.dest.resolve()))
