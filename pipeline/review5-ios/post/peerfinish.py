"""Retract the lingering white iOS navigation corner mask into the real chat."""
import numpy as np

def smooth(t):
 t=np.clip(t,0.,1.)
 return t*t*(3.-2.*t)
def fix(self,i,f):
 if not 404<=i<=418:return f
 first=self.still(0)
 s=f.shape[1]/402.
 margin=round(s*75)
 yy,xx=np.ogrid[:margin,:margin]
 xx=(xx.astype('f')+.5)/s; yy=(yy.astype('f')+.5)/s
 for side in [0,1]:
  start=404+2*side
  if i<=start: continue
  r0=67.
  r=r0*(1.-smooth((i-start)/(418.-start)))
  # Keep the live account controls. Replace only the outside of the
  # original edge, moving a single curved boundary back to the corner.
  d0=np.hypot(np.maximum(0,r0-xx),np.maximum(0,r0-yy))-r0
  d=np.hypot(np.maximum(0,r-xx),np.maximum(0,r-yy))-r
  w=smooth((d0+4.)/5.)*smooth((.5-d)/1.0)
  out=f[:,::-1] if side else f
  src=first[:,::-1] if side else first
  roi=out[:margin,:margin]
  roi[:]=np.uint8(roi+(src[:margin,:margin].astype('f')-roi)*w[:,:,None]+.5)
 if i>411:
  # The controller's spring stops a fraction of a point short of the loop.
  # Complete that last part while the glyphs still have a measurable drift.
  u=float(smooth((i-411)/8.))
  f[:]=np.uint8(f+(first.astype('f')-f)*u+.5)
 return f
