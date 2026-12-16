"""Focus the slash command and keep the restaurant preview under the glass."""
import cv2 as cv
import numpy as np

def ease(t):
 t=max(0.,min(1.,t));return t*t*(3.-2.*t)

def fix(self,i,f):
 ranges=[(26,32),(298,304),(376,382),(448,454)]
 import r8glide
 self.prefetch([0,183,192,322,400,479]+[n for pair in ranges for n in pair]+r8glide.requested(self.key))
 _filter(self,i,f)
 _send(self,i,f)
 _glasslip(i,f)
 if i>573:f=r8glide.scroll(self,i,f)
 # The cell kept its 7dp insets. Fade only the live text and caret, while
 # retaining the client's own animation on the attachment and send buttons.
 for a,b in ranges:
  if a<i<b:
   t=ease((i-a)/(b-a))
   # Extract glyph contrast from the real glass. A flat patch under
   # the placeholder can be seen when a red food photo slides below.
   region=np.s_[1082:1145,98:322]
   def field(x):
    return cv.morphologyEx(x,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(23,23))).astype('f')
   def ink(n,v):
    p=self.still(n)[region]
    return cv.GaussianBlur(p.astype('f')-field(p),(0,0),max(.01,3.65*v))
   alpha=1.-ease((i-a)/3.8)
   beta=ease((i-a-2.2)/3.8)
   live=f[region]
   layer=field(live)+ink(a,t)*(alpha*(1.-beta))+ink(b,1.-t)*beta
   y,x=np.ogrid[:63,:224]
   w=np.clip(np.minimum(np.minimum(y,62-y),np.minimum(x,223-x))/6.,0.,1.)[:,:,None]
   live[:]=np.clip(.5+live+(layer-live)*w,0,255).astype('u1')
 if i>=300:
  # Diffuse the moving photo under the native dark status glyphs.
  mix=ease((i-300.)/4.)*(1.-ease((i-588.)/11.))
  clean=cv.resize(f[:127],(35,10),interpolation=cv.INTER_AREA)
  clean=cv.resize(cv.GaussianBlur(clean,(11,11),2.3),(780,127),interpolation=cv.INTER_CUBIC).astype('f')
  for a,b in [(38,137),(645,748)]:
   icon=self.still(0)[20:77,a:b].astype('f')
   bg=cv.morphologyEx(icon,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(21,21)))
   amount=np.clip((np.max(bg-icon,axis=2)-3.)/18.,0.,1.)[...,None]
   base=clean[20:77,a:b]
   base+=(icon-base)*amount
  mask=mix*np.clip((110.-np.arange(127,dtype='f'))/34.,0.,1.)[:,None,None]
  region=f[:127]
  region[:]=np.uint8(.5+region+(clean-region)*mask)
 return f


def _glass(panel):
 # The broad variation in the frosted background is registered to the chat.
 # Recover that light field without moving the text beneath the glass.
 field=cv.morphologyEx(panel,cv.MORPH_CLOSE,np.ones((17,23),np.uint8)).astype('f')
 x=np.linspace(0.,1.,97,dtype='f')[None,:,None]
 field[:,31:128]=field[:,29:32].mean(1,keepdims=True)*(1.-x)+field[:,123:128].mean(1,keepdims=True)*x
 return cv.GaussianBlur(field,(13,13),2.7)

def _filter(self,i,f):
 if not (178<=i<=194 or 384<=i<=387):return
 if i>=384:
  # A stale reservation reappears under /menu for three exposures.
  y=[1006,924,844,788][i-384];length=min(78,1055-y)
  a=f[y+9:y+length,126:726]
  b=self.still(400)[625+9:625+length,126:726]
  field=lambda x:cv.morphologyEx(x,cv.MORPH_CLOSE,np.ones((17,23),np.uint8)).astype('f')
  clean=field(a)
  clean=cv.resize(cv.resize(clean,(21,2),interpolation=cv.INTER_AREA),(a.shape[1],a.shape[0]),interpolation=cv.INTER_CUBIC)
  fresh=clean+(b.astype('f')-field(b))*[.74,.81,.90,.972][i-384]
  a[:]=np.clip(fresh+.5,0,255).astype('u1')
  return
 y=299 if i<=183 else [301,341,429,518,620,680,748,812,878,905,934][i-184]
 h=1056-y;pane=f[y:y+h];field=_glass(pane)
 fine=cv.resize(field[8:-8,29:750],(59,max(3,h//10)),interpolation=cv.INTER_AREA)
 fine=cv.GaussianBlur(fine,(9,9),2.2)
 field=cv.resize(fine,(780,h),interpolation=cv.INTER_CUBIC)
 yy,xx=np.ogrid[:h,:780]
 blend=np.clip(yy/6.,0.,1.)*np.clip(np.minimum(xx-27.,754.-xx)/7.,0.,1.)
 left=np.maximum(0.,np.maximum(52.-xx,xx-728.))
 low=np.maximum(0.,yy-h+42.)
 blend*=np.clip(42.35-np.hypot(left,low),0.,1.)
 blend[-1]*=.64
 if i<=184:
  blend[287:386]=0.
  blend*=ease((i-177.)/8.)
 elif i>=192:
  blend[:93]=0.
 if i==194:blend*=.5
 pane[:]=np.uint8(.5+pane+(field-pane)*blend[:,:,None])
 if i<=184 or i>=192:return
 # Start on the original fourth line. Slide only the surviving command
 # toward the new baseline, lighting its letters as the filter activates.
 def ink(j,a):
  original=self.still(j)[a:a+95]
  return original.astype('f')-_glass(original)
 d=[596,612,638,675,719,769,823][i-185]
 area=f[d:d+95]
 v=ease((i-184.)/8.)
 glyph=ink(183,590)*(1.-v)+ink(192,878)*v
 glyph[:,:35]=0;glyph[:,739:]=0
 glyph[:5]=0;glyph[88:]=0
 area[:]=np.clip(.5+area+glyph,0,255).astype('u1')


def _send(self,i,f):
 # The reply picker collapses against the input from its top. Retire
 # its glyphs before the new answer passes through the same scanlines.
 if 301<=i<=308:
  sample=322
  dy=[113,110,100,90,70,56,45,36][i-301]
  y=943
  weight=ease((i-300.)/4.)
  radius=[1.8,21.,29.][i-301] if i<304 else 0.
 elif 451<=i<=461:
  sample=479
  dy=[0,0,537,469,372,308,244,190,145,108,77][i-451]
  y=[626,674,745,819,893,934,965,994,1011,1022,1030][i-451]
  weight=ease((i-452.)/3.)
  radius=1.1+2.9*(i-451)**2
 else:return
 import r8glide
 end=1067
 pane=f[y:end]
 if weight<1.:
  if radius<6.:
   blurred=cv.GaussianBlur(pane,(0,0),radius)
  else:
   small=cv.resize(pane,(119,max(7,len(pane)//6)),interpolation=cv.INTER_AREA)
   blurred=cv.resize(cv.GaussianBlur(small,(0,0),radius/6.),(780,len(pane)),interpolation=cv.INTER_CUBIC)
  feather=np.clip(np.arange(len(pane),dtype='f')/8.,0,1)[:,None,None]
  pane[:]=np.uint8(.5+pane+(blurred.astype('f')-pane)*feather)
 if weight<=0:return
 # Restore the exposed part of the settled chat from its own trajectory.
 # Its backing stays locked to the supplied wallpaper as the chat moves.
 bg=r8glide.paper(self.key)
 src=self.still(sample)[y-dy:end-dy]
 coverage=np.max(cv.absdiff(src,bg[y-dy:end-dy]),axis=2)
 alpha=np.clip((cv.dilate(coverage,np.ones((3,3),'u1')).astype('f')-11.)/20.,0.,1.)[...,None]
 target=bg[y:end].astype('f')
 target+=(src-target)*alpha
 if weight<1.:
  target=cv.GaussianBlur(target,(0,0),5.*(1.-weight))
 m=weight*np.clip(np.arange(len(pane),dtype='f')/7.,0.,1.)[:,None,None]
 pane[:]=np.uint8(.5+pane+(target-pane)*m)


def _glasslip(i,f):
 # Keep pixels scrolling into the native composer in soft focus so no
 # partial glyphs are exposed in the 11px pocket between the glass layers.
 if 301<=i<=313:t=min(ease((i-300.)/2.),ease((314.-i)/6.))
 elif 452<=i<=466:t=min(ease((i-451.)/3.),ease((467.-i)/5.))
 else:return
 a=f[1024:1067]
 m=np.clip((np.arange(len(a),dtype='f')-13.)/20.,0,1)
 blurred=cv.GaussianBlur(a,(0,0),6.2)
 a[:]=np.uint8(.5+a+(blurred.astype('f')-a)*(t*m)[:,None,None])

 if i>=452:
  strip=f[1154:,32:752]
  glass=cv.GaussianBlur(strip,(0,0),8.)
  v=np.clip(np.minimum(np.arange(720),np.arange(719,-1,-1))/26.,0.,1.)[None,:,None]
  strip[:]=np.uint8(.5+strip+(glass.astype('f')-strip)*(t*v))
