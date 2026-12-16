"""Compact physical viewport. Keep native unloaded theme cells offscreen."""
import cv2 as cv,numpy as np
from walls6 import lift,ease
def fix(self,i,f):
 if i in (129,):f=cv.addWeighted(self.still(i-1),.5,self.still(i+1),.5,0)
 if 96<=i<=150:
  if i<=98:return f
  if i<120:
   y=[551.5,515.9,473.1,446.3,421.6,402.,385.5,374.7,367.5,362.8,357.2,354.1,352.,349.9,348.4,347.9,346.9,346.3,346.3,346.3,345.8][i-99]
  else:y=345.8
  return lift(f.copy(),self.still(159),y,345.8)
 n=self.n
 if i>=n-30:
  f=f.copy()
  u=ease((i-(n-30))/18.)
  a=self.still(0)
  f[1116:]=cv.addWeighted(f[1116:],1-u,a[1116:],u,0)
  if i>=n-6:
   v=ease((i-n+6)/5.)
   f=cv.addWeighted(f,1.-v,a,v,0.)
  return f
 return f

_native=fix
def fix(self,i,f):
 f=_native(self,i,f)
 end=516 if self.n==720 else 480
 if 278<=i<end+10:
  # Use the stationary glyph silhouette from this preview's daytime mode.
  f=f.copy()
  a=self.still(261)[:78].astype('f')
  mask=np.clip((250.-a)/166.,0,1)
  strength=ease((i-279)/3.)*(1.-ease((i-end-2)/5.))
  f[:78]=np.uint8(np.clip(f[:78].astype('f')+mask*(225*strength)+.5,0.,255.))
 if end+2<=i<=self.n-18:
  f=f.copy()
  u=ease((i-end-2)/9.)*(1.-ease((i-self.n+35)/15.))
  q=f[:108]; m=cv.resize(q,(66,12),interpolation=cv.INTER_AREA)
  m=cv.morphologyEx(m,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(7,7)))
  smooth=cv.resize(cv.GaussianBlur(m,(9,9),2.),(780,108),interpolation=cv.INTER_CUBIC)
  smooth[:78]=np.uint8(.5+smooth[:78]*self.still(261)[:78].astype('f')/255)
  weight=u*np.clip((108.-np.arange(108))/16.,0,1).astype('f')[:,None,None]
  q[:]=np.uint8(.5+q+(smooth.astype('f')-q)*weight)
 return f

_previous=fix
def preview_text(self,i,f):
 # Night mode in the preview keeps the outgoing light-green fill. Keep
 # its original ink too. During dismissal compensate only the glyphs
 # that remain visible through the moving preview over the chat.
 r=np.s_[705:743,387:636]
 light=self.still(261)[r]
 if i<=516:
  f[r]=light
 else:
  dx,weight=((6,.935),(23,.71),(38,.49),(54,.31),(67,.18),(76,.082),(81,.029))[i-517]
  delta=light.astype('f')-self.still(426)[r]
  region=f[705:743,387+dx:636+dx]
  region[:]=np.uint8(np.clip(region+.5+delta*weight,0,255))
 return f

def progress_card(self,i,f):
 # At 100% the native activity renders both labels in the same place.
 # Finish the progress label against its own surface, then release the
 # dark backing as the original glass, photo and confirmation appear.
 if i<564:
  text=self.still(558)[855:948,237:542].astype('f')
  text=np.clip((text-17.)*(255./230.),0.,255.)
  f[855:948,237:542]=np.uint8(.5+text*(1.-ease((i-559)/5.)))
  return f
 rect=np.s_[657:997,181:599]
 bg=self.still(557)[rect].copy()
 bg[198:291,56:361]=0
 h,w=bg.shape[:2]
 yy,xx=np.ogrid[:h,:w]
 x=xx.astype('f')+.5
 y=yy.astype('f')+.5
 radius=39.
 edge=np.hypot(np.maximum(radius-np.minimum(x,w-x),0),np.maximum(radius-np.minimum(y,h-y),0))
 round_mask=np.clip((radius-edge-1.5)/1.75,0,1)
 thumb=np.clip((np.hypot(x-w/2.,y-107.)-74.)/4.,0,1)
 # The two labels still overlap for three native ticks after the
 # light backing appears. Complete the spinner before revealing it.
 k=ease((i-566)/10.)
 alpha=(round_mask*thumb*(1.-k))[...,None]
 area=f[rect]
 area[:]=np.uint8(np.clip(.5+area+(bg.astype('f')-area)*alpha,0,255))
 return f

def fix(self,i,f):
 f=_previous(self,i,f)
 if 271<=i<=523:
  return preview_text(self,i,f.copy())
 if 558<=i<=575:
  return progress_card(self,i,f.copy())
 return f
