"""Register the Review 12 glass lens to localized tab labels on Android."""
import cv2 as cv
import numpy as np
from reorder import Lift, label, mix, smooth, coverage, cover, sdf

class LocalLift(Lift):
    def __init__(self,edit):
        self.ios=False
        home,away=[edit.still(j) for j in (92,180)]
        a,b,c=[np.array(k['px'])*780/1206 for k in edit.start['folderTags']['tabs'][:3]]
        self.x0=round(a[0]+a[2]/2.)
        family0=round(b[0]+b[2]/2.)
        self.f1=round(a[0]+b[2]/2.)
        # Reordering keeps the right edge of the first pair stationary.
        # The first label's original width need not match the second one.
        self.x1=round(b[0]+b[2]-a[2]/2.)
        self.neighbor=c[0]
        self.f0=family0
        self.wa=2*(self.x0-29)
        self.wb=max(62,2*(self.f1-29))
        self.a=label(home,self.x0,344,round(a[2]/2)+2,19,241)
        self.b=label(home,self.f0,344,round(b[2]/2)+2,19,255)
        self.az=np.float32([42.,149.,217.])
        self.gz=np.float32([129.,130.,133.])
        self.y=280
        self.bottom=402
        self.width=780
        self.h=self.bottom-self.y
        self.xx=np.arange(self.width,dtype='f')[None,:]+.5
        self.yy=np.arange(self.y,self.bottom,dtype='f')[:,None]+.5
        self.roi=np.s_[self.y:self.bottom,:self.width]
        self.home=home[self.roi].astype('f')
        self.away=away[self.roi].astype('f')
        frame=self.home.copy()
        gap=round((b[0]+b[2]+c[0])/2)
        zone=frame[:,max(0,gap-4):gap+4]
        clean=np.median(zone,axis=1,keepdims=True)
        x,y=self.xx,self.yy
        mask=smooth((x-25)/5)*smooth((gap+5-x)/6)*smooth((32.-np.abs(y-344.))/3.)
        self.base=cover(frame,clean,mask)
    def draw(self,i,output):
        if i>195:
            contact=smooth((i-214.)/14.)*smooth((281.-i)/26.)
            journey=1.-smooth((i-221.)/40.)
            family=1.-smooth((i-230.)/24.)
            lift=smooth((i-219.)/11.)*smooth((262.-i)/11.)
        else:
            contact=smooth((i-101.)/12.)*smooth((166.-i)/20.)
            journey=smooth((i-105.)/40.)
            family=smooth((i-116.)/24.)
            lift=smooth((i-104.)/11.)*smooth((148.-i)/11.)
        cx=mix(self.x0,self.x1,journey)
        fx=mix(self.f0,self.f1,family)
        w=mix(self.wa,self.wb,family)
        d=sdf(self.xx,self.yy,29.+w/2.,344.,w,54.)
        base=cover(self.base,np.float32([231.,242.,250.]),(1.-.76*lift)*smooth((.96-d)/1.92))
        base=cover(base,mix(self.gz,self.az,family),self.place(self.b[0],fx,344))
        # Keep the lifted lens off the following tab on long translations.
        grow=min(lift,max(0.,(self.neighbor-cx-8.-self.wa*.5)/(.16*self.wa)))
        layer=self.lens(base,cx,344-lift,mix(self.wa,self.wa*1.32,grow),mix(54.,82.,lift),contact)
        ink=mix(self.az,self.gz,family*(1.-contact))
        layer=cover(layer,ink,self.place(self.a[0],cx,344-lift,1+.39*grow))
        alpha=smooth((self.width-self.xx)/12)*smooth((self.yy-self.y)/8)*smooth((self.bottom-self.yy)/9)
        native=mix(self.home,self.away,family)
        layer=mix(native,layer,min(1.,contact*3+lift))
        roi=output[self.roi]
        roi[:]=np.uint8(.5+cover(roi.astype('f'),layer,alpha).clip(0,255))
        return output
