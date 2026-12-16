"""Translations. Resolve the native trailing radius before the loop boundary."""
import numpy as np, cv2 as cv
def fix(self,i,f):
 if not 523<=i<=538:return f
 s=f.shape[1]/1206.
 first=self.still(0)
 # The pinned glass under the outgoing panel keeps a white backing outside
 # its superellipse until the native navigation completion. Bring only the
 # exposed wallpaper up to the two corners before the cut.
 t=min(1.,max(0.,(i-523.)/13.))
 r=223*s*(1.-t)**2*(1.+2.*t)
 n=round(237*s)
 yy,xx=np.ogrid[:n,:n]
 r0=221*s
 area=np.clip((np.hypot(np.maximum(0,r0-xx),np.maximum(0,r0-yy))-r0+8*s)/(6*s),0.,1.)
 inside=1.-np.clip(np.hypot(np.maximum(0,r-xx),np.maximum(0,r-yy))-r+.5,0.,1.)
 if r<=.5:inside=1.
 m=(area*inside)[...,None].astype('f')
 for step in [1,-1]:
  dst=f[:n,::step][:,:n]
  src=first[:n,::step][:,:n]
  # Leave the still-moving pink panel in front of this radius.
  background=np.clip((dst.min(2).astype('f')-132.)/85.,0.,1.)[...,None]
  dst[:]=np.uint8(dst+(src.astype('f')-dst)*m*background+.5)
 if i<531:return f
 # Transfer the last subpixel of title and status-bar motion to the same
 # pinned positions as the first frame, after the controls align.
 if i>=535:
  n=round(467*s)
  w=min(1.,(i-534)/5.)
  f[:n]=cv.addWeighted(f[:n],1.-w,first[:n],w,0.)
 # Settle the last 4.5 device pixels of text motion continuously to zero.
 dx=[-4.5,-3.25,-2.38,-1.63,-1.04,-.56,-.26,-.065][i-531]*s
 y=round(467*s)
 dest=f[y:]
 plate=cv.warpAffine(first[y:],np.float32([[1,0,dx],[0,1,0]]),(f.shape[1],len(dest)),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 m=np.clip((np.arange(len(dest),dtype='f')[:,None,None]+.5)/(19*s),0.,1.)*min(1.,(i-530)/3.)
 dest[:]=np.uint8(dest+(plate.astype('f')-dest)*m+.5)
 return f
