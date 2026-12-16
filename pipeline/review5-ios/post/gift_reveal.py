"""Lift the real appearance controller behind the dismissing gift sheet."""
import numpy as np
import cv2 as cv

def smooth(t):
 t=np.clip(t,0.,1.)
 return t*t*(3.-2.*t)
def reveal(self,i,src):
 if i<472 or i>=550:return src
 h,w=src.shape[:2]
 s=w/402.
 y0=round(368*s) if i>=526 else 0
 edge=(65.,69.,77.,102.7,140.5,186.,240.3,301.,360.1,424.5,479.3,526.5,564.7,588.8)[i-472] if i<486 else 680.
 y1=round((edge+29)*s) if i<486 else h
 y1=min(y1,h)
 if not hasattr(self,'_appearance'):
  # All views are from this exact take. Use the unoccluded pixels of
  # three resting frames for the tray, where the last confetti lands.
  a,b,c=[self.still(t) for t in (551,560,566)]
  plate=c.copy()
  clean=np.maximum(np.minimum(a,b),np.minimum(np.maximum(a,b),c))
  plate[round(383*s):]=clean[round(383*s):]
  badge=np.s_[round(295*s):round(341*s),round(259*s):round(303*s)]
  plate[badge]=self.still(525)[badge]
  self._appearance=plate
 plate=self._appearance[y0:y1]
 f=src[y0:y1]
 if i in (492,493,494,495,497,518):
  a,b,dy=(491,496,45.) if i<=495 else (496,498,19.) if i==497 else (517,519,13.)
  return carry(plate,self.still(a),self.still(b),s,(i-a)/(b-a),dy)
 # The model slides down on its own UIKit curve. Retain the edge and
 # match its rounded top, including the first 3 pt of the outer shadow.
 if i<486:
  radius=28.*s
  y,x=np.ogrid[y0:y1,:w]
  dx=np.maximum(0,radius-np.minimum(x+.5,w-.5-x))
  dy=np.maximum(0,radius+edge*s-y-.5)
  sd=np.hypot(dx,dy)-radius
  mask=smooth((sd-0.05*s)/(1.05*s)).astype('f')
 else:mask=np.ones((y1-y0,w),np.float32)
 # Preserve every projected confetti disc through the transition. The
 # four pigments in the app's confetti emitter are isolated in RGB and
 # clipped to the native particle size. Avoid sampling the old navigation.
 flakes=np.zeros((y1-y0,w),np.uint8)
 for col in [(28,151,253),(83,203,105),(204,137,204),(255,133,33)]:
  lo=tuple(n-15 for n in col);hi=tuple(n+15 for n in col)
  cv.bitwise_or(flakes,cv.inRange(f,lo,hi),dst=flakes)
 count,labels,bb,_=cv.connectedComponentsWithStats(flakes)
 good=(bb[:,4]>=max(2,s*s*1.25))&(bb[:,4]<s*s*181)&(bb[:,2]<=s*17)&(bb[:,3]<=s*17)
 hit=good[labels].astype('f')
 r=max(1,round(.64*s))
 hit=cv.dilate(hit,cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*r+1,2*r+1)))
 hit=cv.GaussianBlur(hit,(0,0),s*.50)
 mask*=1.-hit
 if i<489:
  shade=(.601,.603,.607,.612,.633,.656,.686,.722,.755,.792,.830,.865,.897,.925,.947,.968,.981)[i-472]
  # The status bar already belongs to the interface, never the sheet.
  # Bring it over slowly into the exact same glyph positions.
  if i<478: mask[:round(60*s)]*=float(smooth((i-472)/6.))
  plate=cv.convertScaleAbs(plate,alpha=shade)
 if 522<=i<526:
  mask[:round(368*s)]*=1.-float(smooth((i-522)/4.))
 if i>=548:
  mask*=1.-float(smooth((i-548)/2.))
 m=mask[...,None]
 f[:]=np.clip(f+(plate.astype('f')-f)*m+.5,0,255).astype('u1')
 return src

def carry(plate,left,right,s,u,dy):
 # Match the same confetti pieces by colour, size and nearby centres.
 # Translate the real component pixels, changing only their coordinates.
 dst=plate.copy()
 for col in [(28,151,253),(83,203,105),(204,137,204),(255,133,33)]:
  def isolate(img):
   n,labels,stats,centroids=cv.connectedComponentsWithStats(cv.inRange(img,tuple(n-15 for n in col),tuple(n+15 for n in col)))
   good=(stats[:,4]>1.5*s*s)&(stats[:,4]<181*s*s)&(stats[:,2]<s*17)&(stats[:,3]<s*17)
   return labels,stats,centroids,np.flatnonzero(good)
  l,b,a,ix=isolate(left); _,bb,c,jx=isolate(right)
  if not len(jx):continue
  for j in ix:
   diff=(c[jx]-a[j])/s
   d2=diff[:,0]**2+(diff[:,1]-dy)**2
   best=int(np.argmin(d2))
   dx,delta=diff[best] if d2[best]<(.36*dy+1.5)**2 else (0,dy)
   r=round(2*s)
   x,y,w,h,_=b[j];x0=max(0,x-r);y0=max(0,y-r)
   sl=np.s_[y0:y+h+r,x0:x+w+r]
   m=cv.dilate((l[sl]==j).astype('f'),np.ones((2*(r//5)+1,2*(r//5)+1),'u1'))
   m=cv.GaussianBlur(m,(0,0),max(.6,.50*s))[...,None]
   tx=x0+round(s*dx*u);ty=y0+round(s*delta*u)
   if tx<0 or ty>=len(dst) or tx>=dst.shape[1]:continue
   part=dst[ty:ty+m.shape[0],tx:tx+m.shape[1]]
   yy,xx=part.shape[:2]
   part[:]=np.uint8(part+(left[sl][:yy,:xx].astype('f')-part)*m[:yy,:xx]+.5)
 return dst
