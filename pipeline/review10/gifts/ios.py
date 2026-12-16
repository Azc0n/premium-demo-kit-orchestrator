"""Combine the clean tall profile and the 603 pt sheet pass of the same build."""
import sys
from pathlib import Path
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'pipeline/review9/studio'))
import grade
from common import np,cv,soft,blit,engine,read
from sample8 import encode

media=root/'.local/review10/iOS/gifts'
# Registration of the gift grid against the unobscured row above the button.
SCROLL=(381,360,340,320,300,281,262,243,225,208,190,174,159,144,130,116,104,92,81,
        70,61,52,44,37,30,25,20,15,12,9,6,4,3,2,1,0)
PUSH=(1,31,78,133,187,232,264,289,308,322,333,340,346,350,353,355,357,358,359,360,361,361,362,362,362)
edge=(1203,1102,946,762,581,431,323,242,179,132,96,70,52,38,28,22,16,12,9,7,5,4,3,2,1)
sheet={129:1722,130:1640,131:1558,132:1464,484:1608,485:1724}
class Papakha(grade.Grade):
    def gifts(self,i,f):
        # The VFR take supplied two slots for the first movement of
        # the market. Keep the extra slot on the preceding resting page.
        if i==878:return self.still(877).copy()
        f=super().gifts(i,f)
        if i>=1131:
            # By now the avatar is registered to within a pixel. Finish
            # releasing the nav shadow before the seamless loop boundary.
            return cv.addWeighted(f,1-soft((i-1131)/8.),self.still(0),soft((i-1131)/8.),0)
        if not (80<=i<=132 or 484<=i<=520):return f
        if i==80:
            other=media/'high/gifts'
            if not (other/'sample.mp4').exists():
                encode(other,read(other/'slots.json'),other/'sample.mp4')
            self.collection=engine.VideoSource(str(other/'sample.mp4')).frame(self.geo.crop,120)
        dy=SCROLL[i-80] if i<115 else 0
        dx=PUSH[i-496] if i>=496 else 0
        # Y varies only during the first scroll. On return the entire page
        # moves sideways and darkens independently of the foreground.
        y0=1530
        limit=1206-dx
        a=f[y0:,:limit]
        source=self.collection[y0-dy:len(f)-dy,dx:dx+limit]
        y,x=np.ogrid[y0:len(f),:limit]
        weight=soft((y-y0)/24.)*np.ones((1,limit),np.float32)
        if i in sheet:
            r=89.
            rim=r-np.sqrt(np.maximum(0.,r*r-np.maximum(0.,r-np.minimum(x,1205-x))**2))
            weight*=soft((sheet[i]+rim-y)/2.)
        if i>=496:
            left=edge[i-496]
            r=102.
            lip=r-np.sqrt(np.maximum(0.,r*r-np.maximum(0.,r-1807+y)**2))
            weight*=soft((left+lip-x)/3.)
            scale=1.-.16*(1.-left/1206.)
            scale=scale*(1.-.085*np.exp(np.minimum(0.,x-left)/42.))
        else:
            scale=np.clip(float(np.median(f[1339:1385,10:26,1]))/236.5,.78,1.)
        if i>=484:
            # Retain the native foreground confetti across the button and
            # the blank margin under it, excluding its text and blue fill.
            rr,gg,bb=np.int16(a).transpose(2,0,1)
            mask=((rr-gg>46)|(gg-bb>33)|(gg-rr>52)&(gg-bb>-30)|
                  (bb-gg>45)&(rr-gg>23))
            coverage=cv.GaussianBlur(np.float32(mask),(3,3),.58)
            weight*=1.-coverage*soft((y-1561.)/22.)
        light=scale[:,:,None] if isinstance(scale,np.ndarray) else scale
        blit(a,source*light,weight)
        return f
if __name__=='__main__':
    Papakha(media/'pass3/gifts',Path(sys.argv[1])).finish()
