"""Pull the three navigation controllers from an uncropped iPhone capture."""
from pathlib import Path
import importlib.util
import sys

ROOT=Path(__file__).resolve().parents[3]
LOCAL=ROOT/'.local'
TAKES=LOCAL/'create13/gifts/ios'
spec=importlib.util.spec_from_file_location('gifts12',ROOT/'pipeline/review12/gifts/ios.py')
r12=importlib.util.module_from_spec(spec)
spec.loader.exec_module(r12)
from common import cv,np,engine,blit,mix,render,soft

# Register the same market page in two simulator windows using the left
# margin of the first gift, then retain the unfolded page through the pop.
RETURN=(9,136,251,395,533,651,762,854,925,971,1009,1041,1069,1091,1127,
        1152,1167,1177,1183,1187,1190,1194,1197,1199,1201,1203,1204,1205)

class Tall(r12.Status):
    def sync(self):
        super().sync()
        for tap in self.taps['taps'][4:6]:
            tap.update(y=500.)

    def gifts(self,i,f):
        f=super().gifts(i,f)
        if i==494:
            self.tall=engine.VideoSource(str(TAKES/'high2/gifts/sample.mp4'))
            self.base=engine.VideoSource(str(TAKES/'clean/gifts/sample.mp4')).frame(self.geo.crop,102)
        if 494<=i<518:
            # The first transition is still behind the real upgrade
            # confetti. At the fold only the new page has to be taller.
            x=r12.LEAD[i-494]
            view=f[1438:,x:]
            clean=self.base[1438:,:1206-x]
            alpha=soft(np.arange(len(view),dtype='f')[:,None]/40.)
            confetti=r12.particles(view)
            # Do not key the identically blue pixels along the CTA's rim.
            confetti[110:][view[110:,:,2].astype('i')-view[110:,:,0]>125]=0.
            blit(view,clean,alpha*(1.-confetti))
        if i==518:
            self.appearance=self.tall.frames((0,0,1206,1860),518,373)
        if 518<=i<=890:
            raw=next(self.appearance)
            t=raw[:1809]
            if 521<=i<=525:
                # Two late refreshes at scroll start followed by a missing
                # pose at 525. Recover the native trajectory from the row
                # registered against Reset Profile Color, including the newly
                # exposed margin outside the final 603 pt crop.
                start=1137
                dy=(9,23,19,25,30)[i-521]
                t[start:]=raw[start+dy:1809+dy].copy()
            if i<553:
                # Leave the original particles floating over the portrait.
                # The new live grid is lower, so it slides clear of the tabs.
                u=soft((i-538.)/15.)
                v=soft((np.arange(1809,dtype='f')[:,None]-1110.)/23.)
                blit(f,t,u+(1.-u)*v)
            elif i>=720:
                # Collections have their own native tracked top transitions.
                # Below the last row keep the tall controller at both corners.
                f=mix(t,f,soft((i-720.)/8.))
                for side in [slice(None,136),slice(-136,None)]:
                    f[1490:,side]=t[1490:,side]
            else:
                f=t
        if i==886:
            self.market=self.tall.frames(self.geo.crop,886,220)
        if 886<=i<=1105:
            t=next(self.market)
            if i<894:f=mix(f,t,soft((i-886.)/8.))
            elif i>1085:
                f=mix(t,f,soft((i-1085.)/9.))
                f[1650:]=t[1650:]
            else:f=t
        if i==1105:
            self.foot=f[1676:].copy()
        if 1106<=i<=1138:
            x=RETURN[i-1106] if i-1106<len(RETURN) else 1206
            offset=round(.3*(1206-x))
            strip=self.still(0)[1536:,offset:offset+x]
            # The original recording's standard-height root controller was
            # also rounded on the return. Restore the unmasked native row.
            light=np.median(f[1666:1672,:max(1,x-24),1])/236.
            edge=cv.convertScaleAbs(strip,alpha=min(1.,light))
            f[1675:,:x]=edge[139:]
            if i>=1113:
                f[1536:1675,:56]=edge[:139,:56]
                if x>1032:f[1536:1675,1032:x]=edge[:139,1032:x]
            w=1206-x
            f[1676:,x:x+w]=self.foot[:,:w]
        return f

if __name__=='__main__':
    a=Tall(LOCAL/'review10/iOS/gifts/pass3/gifts',Path(sys.argv[1]).resolve())
    render(a.path/'sample.mp4',a.output,a.n,a.taps,a,a.region)
