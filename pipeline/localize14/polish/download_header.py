"""Register the scrolling iOS list behind the navigation glass."""
import cv2 as cv
import numpy as np

def ease(x):
    x=np.clip(x,0.,1.)
    return x*x*(3.-2.*x)

class Header:
    def __init__(self,t):
        # The outgoing video above the ZIP is fully visible on the return.
        # Its original bottom edge is still visible in the opening shot.
        first=t.frame(0)
        donor=t.frame(515)
        stamp=first[266:299,141:412,1]
        match=cv.matchTemplate(donor[:,141:412,1],stamp,cv.TM_CCOEFF_NORMED)
        dy=int(match.argmax())-266
        if not 181<=dy<=324 or match.max()<.75:
            raise ValueError(('Unregistered download return',dy,match.max()))
        self.home=donor[dy:dy+244].copy()
        self.layer=self.home.copy()
        self.previous=first[244:459].copy()
        y,x=np.ogrid[:244,:780]
        # Measure the two ends of the title capsule in this language.
        shade=first[161:175].mean((0,2))
        left=152+int(np.flatnonzero(np.diff(shade[152:390])>14)[0])
        right=390+int(np.flatnonzero(np.diff(shade[390:637])<-14)[-1])
        if abs(left+right-779)>5:raise ValueError(('Download glass edges',left,right))
        self.opacity=np.broadcast_to(ease((y-76.)/166.)**2,(244,780)).copy()
        for a,b in [(32,147),(left,right),(662,750)]:
            radius=np.hypot(np.maximum(0.,np.maximum(a+43.-x,x-b+43.)),y-167.)
            self.opacity*=.05+.95*ease((radius-43.)/3.)
        self.opacity=self.opacity.astype('f')
        self.fraction=0.
        print('Downloads header',dy,left,right,flush=True)

    def render(self,i,f,motion):
        # Use the existing measured y displacement after counter compositing.
        # Carry scanlines across the mask once, retaining both their original
        # horizontal position and the moving sticker's own frame.
        rows=motion.rows
        if rows and rows[-1][0]==i:
            self.fraction+=max(0.,-rows[-1][1])
            step=round(self.fraction)
            self.fraction-=step
            if step>0:
                self.layer=np.vstack((self.layer[step:],self.previous[:step]))
        if i==495:self.fraction=0.
        if 253<=i<=307 or i>=495:
            self.previous=f[244:459].copy()
        over=self.layer
        if i>=522:
            amount=float(ease((i-522.)/4.))
            over=cv.addWeighted(self.layer,1.-amount,self.home,amount,0.)
        f[:244]=cv.blendLinear(over,f[:244],self.opacity,1.-self.opacity)
