"""Use both native keyboard layers while the shelf reveals its emoji."""
import cv2 as cv, numpy as np
def ease(k):
 t=min(1.,max(0.,k));return t*t*(3.-2.*t)
KY=(0.,5.,18.,56.,98.,119.,156.,188.,201.,224.,241.,254.,267.,278.,285.,290.,294.)
BAR=(293,293,293,293,291,286,281,277,273,270,268,266,264,264,262,262,261,261,261,261,260,260,260,260,260,260)
def fix(self,i,f):
 if not 144<=i<=168:return f
 h,w=f.shape[:2];s=w/390.
 def p(x):return round(x*s)
 prev=self.still(146)
 panel=self.still(169).copy()
 # The underlying glass material is sampled in the gaps of this
 # capture, so exposing a smaller icon never cuts a square around it.
 plate=cv.resize(panel[p(329):p(331)],(w,h),interpolation=cv.INTER_LINEAR)
 plate=cv.GaussianBlur(plate,(0,0),s*3.)
 if i<152:
  strip=panel[p(270):p(297)]
  amount=ease((i-144.)/7.)
  strip[:]=cv.addWeighted(strip,amount,plate[p(270):p(297)],1.-amount,0.)
 # Expansion is staggered from top-left, just as in the original selection.
 # Sample every cell and both keyboard backgrounds from the simulator.
 for j in range(4):
  for k in range(8):
   u=(i-145.-1.36*k-1.58*j)/10.
   y0=349.5+47*j; x0=26.2+48.1*k
   r=p(22.65)
   y=p(y0);x=p(x0)
   tile=panel[y-r:y+r,x-r:x+r]
   a=ease(u)
   if a>.997:continue
   side=int(round(a*r))
   part=cv.resize(tile,(2*side,2*side),interpolation=cv.INTER_AREA) if side else None
   # Sample the gap at the left of this cell as its clear material.
   ground=plate[y-r:y+r,x-r:x+r]
   tile[:]=ground
   if side:
    tile[r-side:r+side,r-side:r+side]=part
 # The two partially covered rows beneath iOS glass follow the full
 # rows. Keep the captured floating controls and their material intact.
 if i<168:
  lo=p(511.)
  area=panel[lo:]
  yy,xx=np.ogrid[lo:h,:w]
  y=yy.astype('f')/s
  x=xx.astype('f')/s
  dist=np.minimum(np.minimum(np.abs(x-52.5),np.abs(x-337.5)),np.maximum(0.,np.abs(x-195.)-65.5))
  lens=np.clip(20.3-np.hypot(dist,y-533.),0.,1.)
  vis=np.clip((i-151.-x/44.-(y-511.)/28.)/6.4,0.,1.)
  vis=vis*vis*(3.-2.*vis)
  a=np.maximum(vis,lens)[...,None]
  area[:]=np.uint8(plate[lo:]+(area.astype('f')-plate[lo:])*a+.5)
 # The panel rests just below the real, moving composer edge.
 y=p(BAR[i-143]);ya=p(260)
 n=h-y
 layer=panel[ya:ya+n].copy()
 oldtop=p(293)
 if i<=159:
  key=oldtop+p(KY[i-143]);height=h-key
  if height>0:
   # Preserve the motion and the rounded glass corners independently.
   cap=prev[oldtop:oldtop+height]
   edge=np.minimum(np.arange(w),w-1-np.arange(w)).astype('f')
   r=27*s
   trim=r-np.sqrt(np.maximum(0,r*r-np.maximum(0,r-edge)**2))
   alpha=np.clip(np.arange(height,dtype='f')[:,None]+.5-trim,0,1)[...,None]
   area=layer[key-y:]
   area[:]=np.uint8(area+(cap.astype('f')-area)*alpha+.5)
 f[y:]=layer
 return f
