"""Register the Papakha sheets and new market before applying native touch rings."""
from pathlib import Path
import importlib.util
import sys
import numpy as np
import cv2 as cv
path=Path(__file__).resolve().parents[2]/'review9/droid13'
sys.path.insert(0,str(path))
spec=importlib.util.spec_from_file_location('legacy',path/'frames8.py')
base=importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
import gifts8,shop8
from edits import mix,lead,ease,translate

# The new AVD refreshes are slightly earlier on frame 38. Register this
# take independently using the settings and grid cells between y=410..1070.
shop8.STEP=np.float32((0.,.707,1.279,2.639,3.928,4.569,5.857,9.049,7.097,9.739,
  10.995,12.252,16.136,12.247,16.141,20.041,15.525,19.372,20.73,21.307,21.99,
  22.666,27.135,20.039,23.94,23.247,25.19,23.942,23.246,26.522,19.377,24.601,18.093))

# The unpacked gift in the profile is an erroneous seed. Use the animated
# parcel from its actual details sheet all the way through opening.
TOP=(1087,877,733,579,494,401,349,301,265,240,218,204,193,187,181,177,174,172,171,170)
GRID=(1153,1128,1110,1090,1069,1053,1036,1021,1005,994,982,971,962,954,947,941,937,934,932,931)

def parcel(e,i,f):
    if i==61:
        e.bow=[]
        for j,frame in enumerate(e.src.frames(e.geo.crop,170,29),170):
            top=TOP[min(184,j)-165]
            item=frame[top+6:top+318,234:546]
            e.bow.append(cv.resize(item,(151,151),interpolation=cv.INTER_AREA))
    phase=28.-abs(28.-(i-61)%56)
    if phase<4:phase=phase**2*(8.-phase)/16.
    elif phase>24:
        a=28.-phase
        phase=28.-a*a*(8.-a)/16.
    idx=int(phase)
    gift=mix(e.bow[idx],e.bow[min(28,idx+1)],phase-idx)
    y=GRID[min(80,i)-61]-6
    out=f.copy()
    h=min(151,1170-y)
    yy,xx=np.ogrid[:h,:151]
    visible=(xx<111+yy)&((xx>3)|(yy>9))
    out[y:y+h,315:466][visible]=gift[:h][visible]
    return out

def received(e,i,f):
    p=lead((i-163.)/27.)
    background=parcel(e,i,e.still(163))
    background=cv.convertScaleAbs(background,alpha=1.-.20*p)
    if i==164:return background
    origin=TOP[min(184,i)-165]
    y=1170.-1000.*p
    top=max(float(origin),y)
    front=translate(f,y=top-origin)
    dy,dx=np.ogrid[:1170,:780]
    corner=np.maximum(0.,30.-np.minimum(dx,779-dx))
    d=top+30.-np.sqrt(900.-corner**2)
    a=np.clip(dy-d+1.,0.,1.)[...,None]
    return np.uint8(.5+background+(front.astype('f')-background)*a)

def dismiss(e,i,f):
    p=ease((i-464)/29.)
    y=85+1085*p
    j=int(y)
    q=ease((i-464)/39.)
    bg=e.still(503).copy()
    out=translate(bg,y=19*(1-q))
    out[:85]=bg[:85]
    light=1.-(1.-q)*.14-.08*np.exp((np.arange(j,dtype=np.float32)-j)/23.)*(1.-ease((i-490)/4.))
    out[:j]=np.rint(out[:j]*light[:,None,None]).astype('u1')
    if i<493:
        src=f if i<=490 else e.still(490)
        edge=85 if i<480 else (141,262,383,512,622,719,804,890,974,1058,1114)[min(i,490)-480]
        out[j:]=translate(src,y=y-edge)[j:]
    if i<471:out[:85]=mix(f[:85],out[:85],ease((i-464)/7.))
    if i>=493:
        # The page is now visible. Rejoin its live models as the last
        # movement in the AVD title and icons resolves.
        shifted=translate(f,x=-(5,4,3,2,1,1,0,0,0,0)[i-493],y=19*(1-q))
        out[350:]=mix(out[350:],shifted[350:],ease((i-492)/10.))
    return out

def market(e,i,profile):
    # Use the full native Papakha page once loaded, never the market that
    # followed the older Jennifer collection records.
    if i==885:
        e.newMarket=e.still(916).copy()
        e.collectionEnd=profile.copy()
    u=(i-884.)/32.
    pos=780.*(1.-lead(u))
    speed=780./32.*12.*u*(1.-u)**2
    front=translate(e.newMarket,x=pos)
    if speed>7.:front=cv.GaussianBlur(front,(15,1),speed*.063)
    x=np.arange(780,dtype='f')
    under=np.clip(pos-x,0.,1.)[None,:,None]
    shade=1.-.085*ease(u*9.)*np.exp(np.minimum(0.,x-pos)/21.)
    out=np.uint8(.5+front+(e.collectionEnd*shade[None,:,None]-front)*under)
    out[:78]=e.clock
    return out
gifts8.market=market
class Frames(base.Frames):
    def __call__(self,i,f):
        if 61<=i<164:
            frame=parcel(self,i,f)
            return shop8.apply(self,i,frame) if i==61 else frame
        if 164<=i<190:return received(self,i,f)
        if 465<=i<503:
            import glass8
            return glass8.change_ink(self,i,dismiss(self,i,f))
        if i==686:return f
        if 917<=i<=930:return f
        return super().__call__(i,f)
