"""Native Highland King status take over the carousel and the appearance screen."""
import importlib.util
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
LOCAL=ROOT/'.local'
TAKE=LOCAL/'create12/gifts/ios/try1/gifts/sample.mp4'
spec=importlib.util.spec_from_file_location('gifts11',ROOT/'pipeline/review11/gifts/ios.py')
r11=importlib.util.module_from_spec(spec)
spec.loader.exec_module(r11)
from common import engine,soft,mix,blit,cv,np
from grade import Grade

# Native sheet edge and horizontal displacement in the new simulator pass.
TOP=(552,720,904,1006,1190,1356,1508,1642,1732,1794)
LEAD=(1203,1121,992,851,712,578,457,362,280,215,167,128,96,73,55,42,33,25,20,15,12,8,7,5,3,2,1)
SHIFT=(1,25,64,106,148,188,224,253)+tuple(round(.3*(1206-v)) for v in LEAD[8:])


def particles(pixels):
    # Native confetti is above both moving sheets. Ignore matching broad fills,
    # for example the blue control which is absent in the tall phone capture.
    opacity=np.zeros(pixels.shape[:2],'f')
    for color in ((94,223,110),(242,127,42),(197,124,203),(41,158,247)):
        d=cv.absdiff(pixels,tuple(int(c) for c in color)+(0,)).max(2)
        n,labels,boxes,_=cv.connectedComponentsWithStats(np.uint8(d<22))
        keep=(boxes[:,4]>=7)&(boxes[:,2]<=40)&(boxes[:,3]<=40)
        keep[0]=False
        a=cv.dilate(keep[labels].astype('u1'),np.ones((3,3),'u1')).astype('f')
        opacity=np.maximum(opacity,cv.GaussianBlur(a,(5,5),.72)*soft((70.-d)/38.))
    return opacity

def reveal(f,i,grid):
    # The preview must have the collectible selected in the first slot. On
    # the previous page, keep the *actual* upgrade slot (8) as in Review 11.
    # Otherwise offline seeding would show the crown twice during dismissal.
    dx,edge=(SHIFT[i-494],LEAD[i-494]) if i>=494 else (0,1206)
    y1=TOP[i-477] if i<487 else len(f)
    h=min(len(f),y1+88)
    w=min(1206-dx,edge+102)
    # Match brightness at the left of the phone, away from moving content.
    if i<494:
        light=np.clip(np.median(f[418:461,6:110,1])/236.5,.74,1.)
    else:
        x=np.arange(w,dtype='f')
        light=(1.-.16*(1.-edge/1206.))*(1.-.085*np.exp(np.minimum(0.,x-edge)/42.))
    y,x=np.ogrid[455:h,:w]
    page=f[455:h,:w]
    if i<487:
        r=89.
        lip=r-np.sqrt(np.maximum(0.,r*r-np.maximum(0.,r-np.minimum(x,1205-x))**2))
        alpha=soft((y1+lip-y)/2.)
    else:
        r=102.
        lip=r-np.sqrt(np.maximum(0.,r*r-np.maximum(0.,r-1807+y)**2))
        alpha=soft((edge+lip-x)/3.)
    mat=alpha*soft((y-455.)/14.)
    rgb=grid[455:h,dx:dx+w]*(light[None,:,None] if isinstance(light,np.ndarray) else light)
    mat*=1.-particles(page)
    blit(page,rgb,mat)
    return f


class Status(r11.Papakha):
    def gifts(self,i,f):
        if i==407:
            self.shots=engine.VideoSource(str(TAKE)).frames(self.geo.crop,407,319)
        if not 407<=i<=725:
            return super().gifts(i,f)
        frame=next(self.shots)
        if i<414:
            # Join at the last shared carousel pose. The small owner status
            # changes on the result, after the original ruby in the intro.
            before=f[965:1074,543:635].copy()
            f=mix(f,frame,soft((i-406)/5.))
            f[965:1074,543:635]=mix(before,frame[965:1074,543:635],soft((i-408)/6.))
        elif i>717:
            f=mix(frame,f,soft((i-717)/8.))
        else:
            f=frame
        f=Grade.gifts(self,i,f)
        if i==477:
            path=LOCAL/'review11/iOS/gifts/after/gifts/sample.mp4'
            self.grid=engine.VideoSource(str(path)).frames(self.geo.crop,120,44)
        if 477<=i<=520:
            reveal(f,i,next(self.grid))
        return f


if __name__=='__main__':
    Status(LOCAL/'review10/iOS/gifts/pass3/gifts',Path(sys.argv[1]).resolve()).finish()
