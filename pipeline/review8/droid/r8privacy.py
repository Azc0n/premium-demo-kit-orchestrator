"""Animate the native read-time text, preserving the menu glass and corner radii."""
import cv2 as cv,numpy as np

def ease(v):
 t=np.clip(v,0.,1.)
 return t*t*(3-2*t)
def last_seen(self,i,f):
 status(self,i,f)
 if 559<=i<=585:
  self.prefetch([555,591,764,878,892])
  y0,y1,x0,x1=705,775,17,363
  roi=np.s_[y0:y1,x0:x1]
  a,b=self.still(555)[roi],self.still(591)[roi]
  t=(i-559.)/26
  focus=ease((t-.30)/.4)
  middle=cv.addWeighted(a,1.-focus,b,focus,0)
  depth=8.*np.sin(t*np.pi)**2
  if depth>.15:middle=cv.GaussianBlur(middle,(0,0),depth)
  y,x=np.ogrid[y0:y1,x0:x1]
  w=np.minimum(np.clip((y-y0)/10,0.,1.),np.clip((y1-y)/10,0.,1.))*np.minimum(np.clip((x-x0)/11,0.,1.),np.clip((x1-x)/11,0.,1.))
  f[roi]=np.uint8(.5+f[roi]+(middle.astype('f')-f[roi])*w[...,None])
 if 765<=i<=771 or 879<=i<=889:read_glass(self,i,f)
 if 817<=i<=887:
  y,x=np.ogrid[543:612,117:504];y=y.astype('f')+.5;x=x.astype('f')+.5
  # A 47dp band crosses the first row at the speed of the hand reference.
  radius=23.
  edge=radius-np.hypot(np.maximum(0,radius-np.minimum(x-117.,504.-x)),np.maximum(0,radius-(y-543.)))
  mask=np.clip(edge-.8,0.,1.)
  phase=113.+(i-823)*11.7+.57*(578.-y)-x
  stripe=ease((46.-np.abs(phase))/5.8)*mask
  tile=f[543:612,117:504]
  src=tile.astype('f')
  light=np.float32([74.,189.,113.])
  opacity=.36*stripe*ease((src.mean(2)-35.)/132.)
  result=src+(light-src)*opacity[...,None]
  # A modest increase in stroke weight immediately behind the sweep,
  # following the actual captured text. Leave the checkmark untouched.
  thick=cv.erode(tile,cv.getStructuringElement(cv.MORPH_CROSS,(3,3))).astype('f')
  zone=(x>182)&(x<388)&(y>562)&(y<591)
  emphasis=.83*zone*ease((phase+56.)/78.)*ease((888.-i)/6.)
  result+=(thick-src)*emphasis[...,None]*(1-opacity[...,None])
  tile[:]=np.uint8(np.clip(result+.5,0.,255.))
 return f


def status(self,i,f):
 if not (455<=i<=458 or 470<=i<=481 or 951<=i<=958 or 967<=i<=972):return
 self.prefetch([467,555,591,764,878,892,950])
 for l,r in ((47,133),(665,745)):
  area=np.s_[32:65,l:r]
  dest=f[area]
  # Keep the white status of the unchanged chat until the phone
  # actually starts closing. The client inverts it four ticks early.
  if 951<=i<=954:
   dest[:]=self.still(950)[area]
   continue
  ref=self.still(467)[area].astype('f')
  alpha=np.clip((ref.mean(2,keepdims=True)-4.)/148.,0.,1.)
  if 472<=i<=481:
   # The profile lands under a white clock. Remove the briefly inverted
   # coverage before reapplying the same antialiased system glyphs.
   bg=cv.morphologyEx(f[26:71,l-7:r+7],cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(21,21)))[6:39,7:-7]
   dest[:]=np.uint8(.5+np.where(alpha>0,bg+(254.-bg)*alpha,dest))
   continue
  if 955<=i<=958:
   target=246.
   u=[.94,.77,.43,.14][i-955]
  elif i in (470,471):
   target=248.
   u=.41 if i==470 else .82
  else:
   # Keep contrast on both sides of the moving screen edge.
   target=np.where((dest[:,:4].mean((1,2))<75)[:,None,None],156.,43.)
   u={455:.43,456:.78,457:.81,458:.28,967:.34,968:.75,969:.81,970:.70,971:.42,972:.21}[i]
  dest[:]=np.uint8(.5+dest+(target-dest)*alpha*u)


def read_glass(self,i,f):
 if i<800:
  # Some of the first reactions arrive before their glass has expanded
  # across the chat. Clip only the detached pixels at that leading edge.
  x0,x1=[(410,445),(307,352),(207,328),(164,270),(127,199),
         (102,144),(86,95)][i-765]
  roi=np.s_[426:515,x0:x1]
  reference=self.still(764)
  samples=np.s_[329:410,32:151]
  brightness=f[samples].mean()/reference[samples].mean()
  clear=reference[roi].astype('f')*brightness
  x=np.arange(x0,x1,dtype='f')
  mask=ease((x1-x)/5.)[None,:,None]
  raw=f[roi]
  raw[:]=np.uint8(np.clip(.5+raw+(clear-raw)*mask,0.,255.))
  return

 # These eleven frames are a real hold in the hand and dog animations.
 # Their edges remain visible outside the menu. Register both to the
 # first unobscured plate, retaining the live emoji animation above.
 clear=self.still(892)
 menu=self.still(878)
 samples=np.s_[716:811,637:744]
 dim=float(f[samples].mean()/clear[samples].mean())
 t=(890.-i)/12.
 depth=float(ease(t/.33))
 strength=float(ease((t-.17)/.70))
 dy=round(-10.*ease((i-879.)/12.))
 roi=np.s_[515:1022,89:530]
 orig=f[roi]
 under=clear[roi].astype('f')
 yy,xx=np.ogrid[515:1022,89:530]
 # Telegram leaves only the selected message at full brightness.
 dx=np.maximum(0.,289.-xx)
 dh=np.maximum(0.,np.abs(yy-643.)-.5)
 selected=np.clip(32.5-np.hypot(dx,dh),0.,1.)
 under*=np.float32(dim+(1.-dim)*selected[:,:,None])
 card=menu[515-dy:1022-dy,89:530]
 if t<.63:card=cv.GaussianBlur(card,(0,0),.2+3.4*(1.-ease(t/.63)))
 dx=np.maximum(np.abs(xx-310.)-169.5,0.)
 dh=np.maximum(np.abs(yy-771.-dy)-204.5,0.)
 dist=np.float32(np.hypot(dx,dh)-24.)[:,:,None]
 focus=depth*ease((9.-dist)/14.)
 glass=under+(cv.GaussianBlur(under,(0,0),14.)-under)*focus
 layer=glass+(card.astype('f')-glass)*np.clip(.5-dist,0.,1.)*strength
 mask=ease((12.-dist)/10.)
 orig[:]=np.uint8(np.clip(.5+orig+(layer-orig)*mask,0.,255.))

 # Remove only the sharp contribution of the hand from the reaction
 # pill. Measure its real opacity in a clear patch of chat wallpaper.
 roi=np.s_[390:535,20:650]
 orig=f[roi]
 under=clear[roi].astype('f')*dim
 control=np.s_[442:452,40:436]
 floor=clear[control].astype('f')*dim
 difference=menu[control]-floor
 weight=float(np.clip(np.sum((f[control]-floor)*difference)/np.sum(difference*difference),0.,1.))
 sy,sx=np.ogrid[390:535,20:650]
 dx=np.maximum(0.,np.abs(sx-330.)-248.)
 dist=np.float32(np.hypot(dx,sy-476.-dy)-46.)[:,:,None]
 mask=ease((8.-dist)/12.)
 relief=depth*(1.-weight)*mask
 diff=cv.GaussianBlur(under,(0,0),13.)-under
 orig[:]=np.uint8(np.clip(.5+orig+diff*relief,0.,255.))
