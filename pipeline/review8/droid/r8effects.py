"""Send preview and restored native keyboard. Preserve every sticker / particle."""
import numpy as np, cv2 as cv

def ease(x): x=max(0.,min(1.,x));return x*x*(3.-2*x)

def _menu(self,i,f):
 first=self.still(59)
 src=self.still(144)
 t=i-60;h,w=f.shape[:2];s=w/402.
 if t<1:return first.copy()
 if t>=22:return src.copy()
 u=ease(t/6.2)
 # Soft focus is continuous from the focused composer, also below the options.
 flat=cv.resize(cv.resize(first,(18,27),interpolation=cv.INTER_AREA),(w,h),interpolation=cv.INTER_CUBIC)
 under=cv.addWeighted(first,1-u,flat,u,0.)
 if t<7:under=cv.GaussianBlur(under,(0,0),max(.01,s*t*.83))
 depth=src.copy()
 r0,r1=round(86*s),round(417*s)
 depth[r0:r1]=cv.resize(np.vstack([src[r0-1:r0],src[r1:r1+1]]),(w,r1-r0),interpolation=cv.INTER_LINEAR)
 depth=cv.GaussianBlur(depth,(0,0),2.8*s)
 out=cv.addWeighted(under,1-u,depth,u,0.)
 # Move the same draft upwards, then reveal the complete reactions and actions.
 for name,L,T,R,B,delay in [('draft',4,187,400,246,0.),('choices',40,94,383,187,2.),('options',129,246,356,407,3.)]:
  t1=(t-delay);p=min(1.,max(0.,t1/15.))
  k=1.+(p-1)**2*(2.28*(p-1)+1.28)
  tx=round(L*s);ty=round(T*s)
  tile=src[ty:round(B*s),tx:round(R*s)];hh,ww=tile.shape[:2]
  if name=='draft':z=1.-.065*(1.-k);dx=0.;dy=183*(1-k)
  else:z=1.-.28*(1.-k);dx=(330-L)*(1-z);dy=(215-T)*(1-z)+118*(1-k)
  x=tx+round(dx*s);y=ty+round(dy*s);tw=round(ww*z);th=round(hh*z)
  x=max(0,min(w-tw,x));y=max(0,min(h-th,y))
  q=out[y:y+th,x:x+tw]
  area=cv.resize(tile,(tw,th),interpolation=cv.INTER_CUBIC)
  alpha=ease(t1/6.)
  yy,xx=np.ogrid[:th,:tw]
  edge=np.minimum(np.minimum(xx+.5,tw-xx-.5),np.minimum(yy+.5,th-yy-.5)).astype('f')
  weight=(np.clip(edge/(4*s),0,1)*alpha)[...,None]
  q[:]=np.uint8(.5+q+(area.astype('f')-q)*weight)
 v=ease((t-14)/7.)
 return cv.addWeighted(out,1.-v,src,v,0.)

def _heart_phase(self,f):
 # The capture sent 142 twice, then 143, 144 and 146. Tick 145 comes
 # from the exact Super Heart file loaded by the app. Its animation
 # extends over a stationary, dimmed grid, including the clipped bottom
 # row. Recover only the area covered by tick 144, from the same shot.
 from pathlib import Path
 import os
 from rlottie_python import LottieAnimation
 path=Path(os.environ['PW'])/'pipeline/review5-android/clips/effects/assets/emoji/03/effect.tgs'
 effect=LottieAnimation.from_tgs(str(path))
 def sample(t,w):
  return np.asarray(effect.render_pillow_frame(t,width=w,height=w))
 def mask(t,d):
  return cv.dilate(sample(t,600)[:,:,3],np.ones((d,d),np.uint8))>0
 roi=np.s_[131:731,180:780]
 area=f[roi]
 erase=mask(144,9)
 for j,t in [(301,150),(288,137),(287,136),(286,135),(285,134)]:
  open_area=erase&~mask(t,19)
  area[open_area]=self.still(j)[roi][open_area]
  erase[open_area]=False
 if erase.any():raise ValueError('Incomplete view below Super Heart')
 # Measured sampling scale and half-pixel vertical alignment from the
 # unaffected adjacent phases. rlottie returns premultiplied channels.
 v=cv.resize(sample(145,599),(600,600),interpolation=cv.INTER_LINEAR)
 v=cv.warpAffine(v,np.float32([[1,0,0],[0,1,.5]]),(600,600),flags=cv.INTER_LINEAR).astype('f')
 area[:]=np.clip(.5+area*(1.-v[:,:,3:]/255.)+v[:,:,:3],0,255).astype(np.uint8)
 return f

def _scene(self,i,f):
 self.prefetch([0,59,144,285,286,287,288,295,296,301,617,937,834])
 if i in (294,295):return self.still(i+1).copy()
 if i==296:return _heart_phase(self,f)
 if 60<=i<=137:return _menu(self,i,f)
 if i<622:return f
 h,w=f.shape[:2];s=w/402
 a=round(466*s)
 # Android IME is dismissed just after send. Keep the original keys, and key
 # particles against a capture of the same empty input panel at rest.
 if i>=1050:
  d=min(1.,max(0.,(i-1050)/17.))
  m=np.array([[1.,0.,0.],[0.,1.,-d*s]],'f')
  f[round(123*s):]=cv.warpAffine(f,m,(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)[round(123*s):]
 if i<631:
  # The one-frame IME switch is monochrome. Keep all the colored particles
  # where they cross the top edge of the keyboard in the original frame.
  keys=self.still(617)[a:]
  pane=f[a:]
  diff=np.ptp(pane.astype('f'),axis=2)
  mask=cv.GaussianBlur(np.clip((diff-20.)/19.,0.,1.),(5,5),.76)
  pane[:]=np.uint8(.5+keys+(pane.astype('f')-keys)*mask[...,None])
 else:
  base=self.still(937)[a:]
  keys=self.still(617)[a:]
  # Gboard starts typing with a lower-case letter as the draft is restored.
  u=ease((i-1058)/4.)
  if u>0:keys=cv.addWeighted(keys,1.-u,self.still(0)[a:],u,0.)
  area=f[a:]
  diff=np.max(cv.absdiff(area,base),axis=2).astype('f')
  alpha=np.clip((diff-8)/27.,0.,1.)
  alpha=cv.GaussianBlur(cv.dilate(alpha,np.ones((3,3),np.uint8)),(0,0),.5*s)
  if i>=1050:
   # Once the app moves by 1dp every particle has cleared this edge.
   alpha[:round(6*s)]=0.
   if i>=1069:alpha[:]=0.
  area[:]=np.uint8(.5+keys+(area.astype('f')-keys)*alpha[...,None])
 if i>=1072:
  u=ease((i-1072)/7.)
  f=cv.addWeighted(f,1.-u,self.still(0),u,0.)
 return f


def fix(self,i,f):
 f=_scene(self,i,f)
 # Keep the white clock and radio glyphs from the device, with enough
 # contrast even as the cake and message text pass under the status area.
 t=1.-ease((i-60)/6.) if i<300 else ease((i-605)/8.)
 from r8glass import status,effect_header
 return effect_header(self,i,status(self,f,834,t,.745))
