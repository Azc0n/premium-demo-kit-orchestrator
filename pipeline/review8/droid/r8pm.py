"""Phone screenshot and focus handoff to the chat. Keep native visual timing."""
import cv2 as cv
import numpy as np
from r8glass import status

def ease(x):
 t=float(np.clip(x,0.,1.));return t*t*(3.-2.*t)

from r8cadence import middle

def fix(self,i,f):
 self.prefetch([31,33,57,412,422,556,558,594,604,657,668])
 # Hold the native title glyphs until the avatar starts its flight.
 if i==32:f[102:209]=self.still(31)[102:209]
 if i<44 or 309<=i<=629 or i>=760:
  u=(1.-ease((i-32)/9.)) if i<44 else ease((i-309)/11.) if i<630 else ease((i-760)/7.)
  status(self,f,57,u,.79)
 if 412<i<422 or 594<i<604:menu(self,i,f)
 if i in (32,557):
  roi=np.s_[510:883,348:762]
  f[roi]=middle(self.still(i-1)[roi],self.still(i+1)[roi])
 # Expose the original shutter over the preceding three samples. Its peak
 # is still on the reference frame, before the blocked phone appears.
 if 627<=i<630:
  mix=(.077,.30,.68)[i-627]
  f=cv.convertScaleAbs(f,alpha=1.-mix,beta=255.*mix)
 if 627<=i<=634 or 757<=i<=764:
  from r8glass import restore_symbols
  dark=628<=i<=633
  k=.55 if i in (627,634) else 1.
  restore_symbols(self,f,57,1,not dark,k)
 if 657<i<668:
  u=(i-657)/11.
  u=1.-(1.-u)**2
  f[176:]=cv.addWeighted(self.still(657)[176:],1.-u,self.still(668)[176:],u,0.)
 return f


def menu(self,i,f):
 # Two native panels over a photo. The camera rows remain fully bright
 # while Telegram dims the caption and wallpaper. Sample that transition
 # outside the panels so that the moving sticker keeps its own timing.
 entering=i<500
 if entering:
  t=(i-412.)/10.
  plain,covered=412,422
  boxes=[(26,126,415,501,20),(26,516,415,629,20)]
  scale=1.-.057*(1.-t)**3
  ax,ay=415.,628.
 else:
  t=(604.-i)/10.
  plain,covered=604,594
  boxes=[(27,129,413,313,20),(27,330,413,442,20)]
  scale=1.-.037*(1.-t)**2
  ax,ay=218.,280.
 end=650 if entering else 468
 sy,sx=np.ogrid[100:end,:436]
 yy=np.float32(sy+0.)[:,:,None]
 raw=f[100:end,:436]
 source=self.still(plain)
 photo=source[100:end,:436].astype('f')
 scene=self.still(covered)
 shade=float(np.clip(f[131:169,438:535].mean()/source[131:169,438:535].mean(),.77,1.))
 keep=np.clip(np.minimum(yy-186.,439.-yy)/6.,0.,1.)
 photo*=shade+(1.-shade)*keep
 # Leave the lower right edge of the native animation in flight.
 if entering:
  live=np.clip((sx-362.)/21.,0.,1.)*np.clip((sy-526.)/58.,0.,1.)
  photo+=(raw-photo)*np.float32(live[:,:,None]*(1.-ease(t/.42)))
 # Take the actual focused plate and its warning from the recording.
 # A shallow zoom moves both on the same curve. The area behind the
 # glass loses focus before the text sharpens and regains it last.
 inverse=np.float32([[scale,0.,(1.-scale)*ax],[0.,scale,(1.-scale)*(ay-100.)]])
 card=cv.warpAffine(scene[100:end,:436],inverse,(436,end-100),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 depth=ease(t/.34)
 opacity=ease((t-.05)/.79)
 if t<.62:card=cv.GaussianBlur(card,(0,0),.25+3.3*(1.-ease(t/.62)))
 blur=cv.GaussianBlur(photo,(0,0),16.)
 dist=np.full(raw.shape[:2],100.,'f')
 for l,a,r,b,radius in boxes:
  x=np.maximum(0.,np.abs((sx-ax)/scale+ax-(r+l-1.)*.5)-(r-l)*.5+radius)
  y=np.maximum(0.,np.abs((sy-ay)/scale+ay-(b+a-1.)*.5)-(b-a)*.5+radius)
  dist=np.minimum(dist,np.float32((np.hypot(x,y)-radius)*scale))
 relax=np.clip((11.-dist)/14.,0.,1.)[:,:,None]*depth
 panel=np.clip((.58-dist)/1.1,0.,1.)[:,:,None]*opacity
 plate=photo+(blur-photo)*relax
 plate+= (card.astype('f')-plate)*panel
 # The native card shadow and background remain beyond the bevel.
 repair=np.clip((19.-dist)/11.,0.,1.)[:,:,None]
 raw[:]=np.uint8(np.clip(.5+raw+(plate-raw)*repair,0.,255.))
