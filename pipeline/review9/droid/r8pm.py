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
 if i<44 or 300<=i<=629 or i>=755:
  u=(1.-ease((i-32)/9.)) if i<44 else ease((i-300)/10.) if i<630 else ease((i-755)/8.)
  # A pale photo moves behind the clock before the screenshot
  # leaves the display. Bring in its scrim with the same moving edge.
  if 756<=i<763:
   ramp=ease((i-755.)/4.)*ease((763.-i)/4.)
   falloff=np.clip((110.-np.arange(110,dtype="f"))/45.,0.,1.)[:,None,None]
   f[:110]=np.uint8(.5+f[:110]*(1.-.19*ramp*falloff))
  status(self,f,57,u,.79)
 if 40<=i<=297:profile(self,i,f)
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


def backdrop(f,i):
 # The profile expands from the avatar. These are the centers of its
 # decorative tiles on the native 780px capture, before the card settles.
 tracks={
  40:((333,213,70),[(381,126),(254,219),(453,220),(309,306),(384,320)]),
  41:((358,233,79),[(287,89),(456,87),(240,150),(364,151),(493,150),
      (120,240),(223,240),(545,240),(652,240),(240,327),(506,331),(279,404),(466,403)]),
  42:((371,245,85),[(286,87),(473,87),(178,134),(380,111),(581,134),
      (273,193),(491,191),(100,250),(193,250),(565,250),(659,250),
      (266,308),(484,308),(178,366),(581,366),(286,414),(473,414),(379,379)]),
  297:((350,244,85),[(278,98),(440,94),(239,162),(354,162),(472,162),
      (117,246),(222,246),(524,246),(639,246),(239,330),(483,334),(264,404),(449,404)])
 }
 if i in tracks:
  (cx,cy,r),points=tracks[i]
 else:
  dx,dy={43:(-6,-6),44:(-2,-2)}.get(i,(0,0))
  cx,cy,r={43:(380,252,89),44:(386,259,92)}.get(i,(390,262,94))
  points=[(x+dx,y+dy) for x,y in [(296,99),(483,99),(390,122),
      (188,145),(591,145),(266,200),(514,200),(110,262),(203,262),
      (576,262),(669,262),(266,324),(506,324),(188,378),(591,378),
      (390,403),(296,426),(483,426)]]
 mask=np.zeros((460,780),'u1')
 for x,y in points:cv.circle(mask,(x,y),20 if i in (40,41,297) else 29,1,-1)
 cv.circle(mask,(cx,cy),r,0,-1)
 scene=f[:460].astype('f')
 valid=1.-mask.astype('f')
 cv.circle(valid,(cx,cy),r+1,0.,-1)
 valid[111:201,:105]=0.
 valid[111:201,-105:]=0.
 valid[round(cy+r+8):,224:537]=0.
 valid[:70]=0.
 if i==297:valid[410:]=0.
 # Interpolate only with nearby gradient pixels on the same material.
 samples=np.dstack((scene*valid[:,:,None],valid))
 wide=cv.blur(cv.blur(samples,(181,181)),(111,111))
 samples=cv.blur(cv.blur(samples,(57,57)),(33,33))+.015*wide
 target=samples[:,:,:3]/np.maximum(samples[:,:,3:],.0001)
 weight=np.minimum(1.,cv.distanceTransform(mask,cv.DIST_L2,5)/4.)
 caption={40:315,41:362,42:392,43:413,44:430,297:393}.get(i,440)
 weight[caption:caption+23,222:535]=0.
 if i==297:weight[410:]=0.
 # Keep the moving avatar, the username, online caption and the actual
 # status glyph. The decoration under their antialiased edges dissolves
 # according to each pixel's full-colour text coverage.
 red,green,blue=cv.split(scene)
 keep=(red>blue+8.)|(green>blue-22.)
 keep|=(red>185.)&(blue<169.)
 weight[keep]=0.
 at={40:266,41:316,42:331,43:365,44:381,297:345}.get(i,390)
 text=weight[at:,228:529]
 text*=np.clip((158.-green[at:,228:529])/23.,0.,1.)
 return (target-scene)*weight[:,:,None]


def profile(self,i,f):
 if i<=54 or i==297:
  correction=backdrop(f,i)
 else:
  ref=self.still(57)[:460]
  if not hasattr(self,'pm_gradient'):
   delta=backdrop(ref,57)
   self.pm_gradient=np.nonzero(np.any(delta!=0.,axis=2))
   self.pm_repair=delta[self.pm_gradient]
  indices=self.pm_gradient
  shade=f[70:87,222:255].mean()/ref[70:87,222:255].mean()
  original=ref[indices].astype('f')*np.float32(shade)
  current=f[indices].astype('f')
  # Clip against the actual menu, its curved corners and the white
  # bottom sheet, even during entry when the surfaces are translucent.
  dist=np.max(np.abs(current-original),axis=1)
  gain=np.clip((21.-dist)/12.,0.,1.)*np.float32(shade)
  f[indices]=np.clip(.5+current+self.pm_repair*gain[:,None],0.,255.).astype('u1')
  return
 f[:460]=np.clip(.5+f[:460]+correction,0.,255.).astype('u1')
