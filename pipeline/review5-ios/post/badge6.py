"""Stabilise horizontal chat travel without resampling the moving sticker in time."""
from paths import *
from functools import lru_cache
@lru_cache(maxsize=1)
def offsets():
 a=frames(video('profile_badge','iOS','base'),780,False)
 # Estimate the edge across the quiet band of wallpaper below the flying star.
 # Median of scanlines, in scaled display points.
 def trace(im):
  b=im[:,528:854].astype(np.int16)
  v=(b[:,:,:,0]-b[:,:,:,1]>15).mean(1)
  x=780-np.argmin(v[:,::-1]>.5,axis=1)
  x[v.min(1)>.5]=0
  return x/2.
 xs=trace(a)
 ref=trace(frames(video('profile_badge','iOS','ref'),780,False))
 # Fit to the reference ease, but constrain phase offset at the seated ends.
 adj=np.zeros(len(a))
 for lower,upper in [(30,65),(152,188)]:
  v=xs[lower:upper].copy()
  r=ref[lower:upper]
  filt=lambda x:np.convolve(np.pad(x,3,mode='edge'),[.017,.085,.234,.328,.234,.085,.017],'valid')
  t=np.arange(len(v))
  y=.22*filt(r)+.78*filt(v)
  delta=y-v
  edge=np.clip(np.minimum(v,390.-v)/28,0.,1.)
  adj[lower:upper]=delta*edge*edge*(3.-2.*edge)
 return adj
def fix(self,i,f):
 if not (30<=i<=65 or 152<=i<=188):return f
 shift=float(offsets()[i])
 if abs(shift)<.025:return f
 h,w=f.shape[:2];s=w/390.
 # Lock the camera island, clock, and 10 outer points. Translate the live
 # status artwork and the edge of the moving chat without temporal averaging.
 q=np.arange(w,dtype='f')
 y=np.arange(h,dtype='f')[:,None]
 vx=np.clip(np.minimum(q,w-1-q)/(26*s),0,1)
 vy=np.clip((y-48*s)/(14*s),0,1)
 x=q-s*shift*(vx*vx*(3-2*vx))*(vy*vy*(3-2*vy))
 return cv.remap(f,x,np.broadcast_to(y,(h,w)),cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT_101)
