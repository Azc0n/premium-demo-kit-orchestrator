"""Finish the certified iOS takes using only their recorded pixels."""
import argparse
import os
from pathlib import Path
import sys
import cv2 as cv
import numpy as np

class Disclosure:
    """Slide the address below the weekday list, clipping both at the same boundary."""
    def __init__(self):
        self.closed = None

    def __call__(self, src, geo, i, frame):
        if self.closed is None:
            self.closed = src.frame(geo.crop, 4)
            self.open = src.frame(geo.crop, 99)
            if frame.shape[:2] != (1809,1206):
                raise ValueError('Use the 402 pt Profile v2 take at 3x')
        # Measured pin displacement (780 px V4), normalized to Profile v2.
        # The panel clips the text while the glyphs fade up together.
        if i <= 29 or i >= 168:
            return self.closed.copy()
        opening = i < 149
        motion = (0,26,64,103,146,190,234,271,301,324,343,358,369,378,386,391,396,399,402,404,406)
        opacity = (0,.072,.194,.307,.442,.562,.686,.784,.882,.93,.986,1)
        t = i - (29 if opening else 148)
        q = motion[min(t,len(motion)-1)] / 406.
        alpha = opacity[min(t,len(opacity)-1)]
        if not opening:
            q,alpha = 1.0-q,1.0-alpha
        if q == 1:
            return self.open.copy()
        height = round(522*q)
        f = self.closed.copy()
        y = 889
        strip = self.open[y:y+height]
        if alpha < 1:
            # The uninterrupted background lies between the rule and Wednesday.
            strip = cv.addWeighted(strip,alpha,self.open[y:y+1].repeat(height,axis=0),1-alpha,0)
        f[y:y+height] = strip
        f[y+height:] = self.closed[y:len(f)-height]
        y0,y1,x0,x1 = 816,846,1068,1116
        patch = self.closed[y0:y1,x0:x1]
        h,w = patch.shape[:2]
        rotate = cv.getRotationMatrix2D(((w-1)*.5,(h-1)*.5),180*q,1.)
        f[y0:y1,x0:x1] = cv.warpAffine(patch,rotate,(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        return f


class BakeryHeader:
    """Extra diffusion for the action icons under the fixed Profile v2 header.

    The clock, signal and text stay sharp. When the map slides over the header,
    only the uncovered part of the bakery profile receives this adjustment.
    """
    def __init__(self, hours):
        self.disclose = Disclosure() if hours else None
        self.delta = None

    def __call__(self, src, geo, i, frame):
        if self.disclose:
            frame = self.disclose(src, geo, i, frame)
        elif 52 <= i <= 147:
            return frame
        if self.delta is None:
            header = src.frame(geo.crop,0)[:335].astype('f')
            if header.shape[1] != 1206:
                raise ValueError('Expected a 402 pt capture at 3x')
            self.header = header
            y,x = np.mgrid[:335,:1206].astype('f') * (780./1206.)
            mask = np.zeros_like(y)
            for l,r,t,b in [(62,118,43,116),(215,280,43,116),(501,575,46,116),
                            (640,710,53,111),(112,150,133,174),(218,268,130,174),
                            (511,572,130,174),(335,439,141,179)]:
                mask[(x>l)&(x<r)&(y>t)&(y<b)]=1
            soft=cv.GaussianBlur(mask,(0,0),5)
            ink=np.uint8(header.min(2)<173)
            edge=cv.dilate(ink,np.ones((5,5),np.uint8))
            soft[edge>0] = 0
            base=np.median(header[35:90,10:80],axis=(0,1))
            self.delta=soft[:,:,None]*(base-header)*.95
        top=frame[:335].astype('f')
        if self.disclose:
            weight = 1.
        else:
            # During map presentation the background is uniformly dimmed.
            ratio=np.clip(top[:,10:39].mean((1,2))/self.header[:,10:39].mean((1,2)),.5,1.03)
            diff=np.abs(top-self.header*ratio[:,None,None]).mean(2)
            w=np.clip((12.-cv.blur(diff,(11,11)))/8.,0.,1.)
            weight=(ratio[:,None]*w)[:,:,None]
        result=frame.copy()
        result[:335]=np.clip(.5+top+self.delta*weight,0,255).astype(np.uint8)
        return result


def render(project, directory, dest):
    sys.path.insert(0,str(project/'pipeline/tools'))
    os.environ['PATH'] = str(project/'pipeline/bin') + os.pathsep + os.environ['PATH']
    import finish_clip
    feature = directory.name
    if feature not in ('business_hours', 'business_location'):
        raise ValueError(feature)
    args = finish_clip.build_parser().parse_args(['finish','--in',str(directory/'source/take.mp4'),
        '--out',str(dest),'--taps',str(directory/'current-taps.json'),'--region','top',
        '--frames','210','--seam','force','--preset','fast'])
    args.edit_frame = BakeryHeader(feature == 'business_hours')
    return args.func(args)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('project',type=Path)
    p.add_argument('directory',type=Path)
    p.add_argument('dest',type=Path)
    a=p.parse_args()
    sys.exit(render(a.project.resolve(),a.directory.resolve(),a.dest.resolve()))
