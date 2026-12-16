"""The message moves above the field and above the send affordance as a unit."""
import numpy as np,cv2 as cv

def ease(t): t=min(1.,max(0.,t));return t*t*(3.-2*t)

def fix(self,i,f):
 night=self.key=='away_message';j=i-(91 if night else 90)
 if j<1 or j>19:return f
 card=self.still(116);base=self.still(0);draft=self.still(90 if night else 89)
 h,w=f.shape[:2];s=w/402.
 q=min(1.,j/15.);p=1-(1-q)**3*(1+1.8*q)
 left0=(193 if night else 189)+getattr(self,"short_time_adjustment",0)
 x0=round((left0-2)*s);x1=round(397*s)
 y0=round(505*s);y1=round(542*s)
 x=round((44+(left0-2-44)*p)*s)
 y=round((555-50*ease(j/13.)-2.65*np.sin(np.pi*min(j/16.,1.)))*s)
 tile=card[y0:y1,x0:x1];th,tw=tile.shape[:2]
 # Composer underneath remains unoccupied; the bubble covers the placeholder
 # before it is allowed to reappear. Keep the control on its own z plane.
 z=round(461*s)
 f[z:]=base[z:]
 sep=round(505*s)
 a=ease((j-2.)/9.)
 f[z:sep]=cv.addWeighted(base[z:sep],1.-a,card[z:sep],a,0.)
 k=ease((j-4)/6.)
 if k<1.:
  l=round(49*s);r=round(151*s);t=round(560*s);b=round(583*s)
  blank=base[t:b,round(173*s):round(174*s)]
  f[t:b,l:r]=np.uint8(.5+(1.-k)*cv.resize(blank,(r-l,b-t))+k*f[t:b,l:r])
 k=ease((j-6.)/2.)
 m=round(282*s);t=round(543*s)
 f[t:,m:]=cv.addWeighted(draft[t:,m:],1.-k,base[t:,m:],k,0.)
 yy,xx=np.ogrid[:th,:tw]
 rr=16.4*s
 dx=np.maximum(rr-np.minimum(xx-1.5*s,tw-xx-6*s),0).astype('f')
 dy=np.maximum(rr-np.minimum(yy-.7*s,th-yy-1.3*s),0).astype('f')
 alpha=np.clip(rr+.5-np.hypot(dx,dy),0,1)
 # The little tail and shadow settle only once the bubble reaches the chat.
 alpha+=ease((j-11.)/5.)*(1.-alpha)
 q=f[y:y+th,x:x+tw]
 q[:]=np.uint8(.5+q+(tile.astype('f')-q)*alpha[...,None])
 if j>=14:f[z:]=cv.addWeighted(f[z:],1-ease((j-14)/5),card[z:],ease((j-14)/5),0.)
 return f
