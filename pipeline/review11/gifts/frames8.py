"""Use the white Papakha from its first native appearance to the upgrade."""
import importlib.util
from pathlib import Path
import cv2 as cv
import numpy as np
root=Path(__file__).resolve().parents[3]
spec=importlib.util.spec_from_file_location('android10',root/'pipeline/review10/gifts/frames8.py')
prev=importlib.util.module_from_spec(spec)
spec.loader.exec_module(prev)
from edits import lead,translate
from android_render import Edit
TOP=(1111,919,760,632,523,423,363,306,275,246,225,209,196,189,182,177,175,173,171,170)
class Frames(prev.Frames):
    def still(self,i):
        if i==200 and hasattr(self,'confirm'):return self.confirm
        return super().still(i)
    def __call__(self,i,f):
        if i==61:
            path=root/'.local/review11/Android/gifts/out/gifts.android.en.cut.mov'
            self.fresh=type(self.src)(str(path)).frames(self.geo.crop,61,140)
        if 61<=i<=200:
            shot=next(self.fresh)
            # The two AVD refreshes at 62 and 65 differ by three pixels.
            if i<66:
                y=prev.GRID[i-61]-7
                d=3 if i in (62,65) else 0
                f[y:1170-d,275:505]=shot[y+d:,275:505]
                if d:f[-d:,275:505]=shot[-1:,275:505]
                if i==61:return prev.shop8.apply(self,i,f)
                return f
            if i==163:self.grid=shot.copy()
            if i==200:self.confirm=shot.copy()
            if not 164<=i<190:return shot
            p=lead((i-163.)/27.)
            bg=cv.convertScaleAbs(self.grid,alpha=1.-.20*p)
            if i==164:return bg
            origin=TOP[min(184,i)-165]
            top=max(float(origin),1170.-1000.*p)
            front=translate(shot,y=top-origin)
            dy,dx=np.ogrid[:1170,:780]
            corner=np.maximum(0.,30.-np.minimum(dx,779-dx))
            d=top+30.-np.sqrt(900.-corner**2)
            a=np.clip(dy-d+1.,0.,1.)[...,None]
            return np.uint8(.5+bg+(front.astype('f')-bg)*a)
        return super().__call__(i,f)
