from pathlib import Path
import sys
R=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(R/'pipeline/review12/duck'),str(R/'pipeline/review13')]
from overlay import render,D
from bite import Bite

class Duck(Bite):
    def __call__(self,src,geo,i,raw):
        if self.ios and 81<=i<=83:
            # At the boundary of the continuation frame, restore the
            # last three scanlines of the button from the exact wallpaper.
            if not hasattr(self,'wall'):self.setup(src,geo)
            raw=raw.copy()
            top=(940,905,875)[i-81]
            raw[top:top+69,411:488]=self.wall[top:top+69,411:488]
        if self.ios and 124<=i<=199:
            if not hasattr(self,'wall'):self.setup(src,geo)
            row=round(float(self.glide[i-119])+301.5)
            self.share=self.wall[row:row+83,407:493]
        return super().__call__(src,geo,i,raw)

if __name__=='__main__':
    for p in sys.argv[1:] or ['iOS','Android']:
        rel=Path(p)/'no_ads.mp4'
        render(D/'ads'/rel,D/'edits'/rel,280,dict(taps=[]),Duck(p))
