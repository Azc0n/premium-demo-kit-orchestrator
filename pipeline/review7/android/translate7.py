"""Keep the title and quoted reply legible across translation. Use both native
states, preserve every live frame of the sticker, wallpaper and controls."""
import cv2 as cv,numpy as np
def smooth(v):
 v=np.clip(v,0,1)
 return v*v*(3-2*v)
def blend(a,b,v):return cv.addWeighted(a,float(1-v),b,float(v),0)
def soft(img,r):
 if r<.2:return img
 return cv.GaussianBlur(img,(0,0),r)
def focus(a,b,x):
 v=smooth((x-.27)/.46)
 return blend(soft(a,4.5*smooth((x-.02)/.49)),soft(b,4.5*smooth((1-x-.02)/.49)),v)
def fix(self,i,f):
 if 65<=i<=133:at=68;ap=0;bp=156;ay,by=748,784
 elif 281<=i<=343:at=284;ap=181;bp=350;ay,by=784,748
 else:return f
 x=i-at
 a,b=self.still(ap),self.still(bp)
 out=f.copy()
 if x<=16:
  # The native title crossfades two long glyph runs on the same baseline.
  # Draw one at a time at a fixed focus depth while the new title rolls in.
  roi=np.s_[218:277,154:627]
  tilt=float(smooth((x-.25)/12.))
  strip=np.vstack([a[roi],b[roi]])
  offset=round(59*tilt)
  block=strip[offset:offset+59].astype('f')
  edge=(np.minimum(np.arange(59),58-np.arange(59))/13).clip(0,1).astype('f')[:,None,None]
  mask=1-np.sin(np.pi*tilt)**.67*(1-edge)
  back=blend(a[roi],b[roi],tilt).astype('f')
  bg=back[:,:6].mean(1,keepdims=True)
  out[roi]=np.uint8((block-bg)*mask+bg+.5)
 # The switch in each direction starts exactly at the captured tap.
 t=x-(11 if ap==0 else 1)
 scale=1 if ap==0 else .92
 u=float(smooth(t/(28*scale)))
 y=round(ay+(by-ay)*u)
 # Use a common vertical origin for the same two real messages.
 # The second message has an extra English line, so preserve both
 # chat-cell cap radii when adjusting only its text band.
 def second(img,z):
  core=img[585:z-39]
  return np.vstack((img[470:585],cv.resize(core,(780,y-624),interpolation=cv.INTER_CUBIC),img[z-39:z]))
 out[288:470]=focus(a[288:470],b[288:470],float(smooth(t/(21*scale))))
 out[470:y]=focus(second(a,ay),second(b,by),float(smooth((t-5)/(22*scale))))
 # Avatars stay clear through the focus transition.
 out[288:748,:94]=a[288:748,:94]
 # The lantern is untouched. Track the lower white edge of the actual
 # reply in this frame so its sticker follows the eased bubble position.
 rows=f[680:807,465:633].mean((1,2))
 ids=np.where(np.diff(rows)<-16.)[0]
 raw=int(ids[-1]+682) if len(ids)>0 else y
 raw=max(736,min(792,raw))
 d=raw-y
 if d:
  bottom=1064
  ymap=np.arange(y,bottom,dtype='f')
  ymap+=d*(1.-smooth((ymap-980.)/84.))
  tile=cv.remap(f,np.broadcast_to(np.arange(780,dtype='f'),(bottom-y,780)),np.broadcast_to(ymap[:,None],(bottom-y,780)),cv.INTER_CUBIC)
  out[y:bottom]=tile
 return out
