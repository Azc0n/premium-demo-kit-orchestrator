"""Revised 604dp viewport, native gallery, checklist and 3-item bubble."""
import numpy as np,cv2 as cv
from pathlib import Path
import todo6
text=Path(todo6.__file__).read_text()
text=text[text.index('def send('):text.index('def fix(')]
for a,b in [('form=self.still(239)','form=panel(self,self.still(239).copy())'),('115+104*u','283*u'),('64*s*u','87*s*u'),('z=round(115*s)','z=0'),('out[:z]=cv.addWeighted(form[:z],1-ease(t/12.),out[:z],ease(t/12.),0.)',''),('219*s','283*s'),('539*s','516*s'),('r=5.5*s','r=4.3*s')]:
 assert a in text
 text=text.replace(a,b)
def ease(t): t=min(1.,max(0.,t));return t*t*(3-2*t)
text=text.replace('283*u','43+240*u').replace('z=0','z=round(43*s)').replace('87*s*u','(24+63*u)*s').replace('form[z:]','form[z:h-round(24*s)]')
text=text.replace('a=cv.resize(form[z:',"""q=ease(t/9.)
 out[:z]=cv.addWeighted(form[:z],1.-q,out[:z],q,0.)
 out[-round(24*s):]=cv.addWeighted(form[-round(24*s):],1.-q,out[-round(24*s):],q,0.)
 a=cv.resize(form[z:""")
exec(text,globals())
def panel(self,f):
 # Eliminate the 1px letterbox left by the emulated status bar and respect
 # the native gesture inset of this compact viewport.
 f[:8]=f[8:9]
 t=np.arange(96,dtype='f')[:,None,None]/95
 w=np.minimum(1.,np.maximum(0.,(t-.12)*2.0))
 w=w*w*(3-2*w)
 f[-96:]=np.uint8(.5+f[-96:]*(1-w)+self.still(118)[-96:]*w)
 return f
def inside(self,i):
 gallery=self.still(80)
 card=panel(self,self.still(118).copy())
 h,w=card.shape[:2]
 t=(i-81.)/24
 if t<=0:return gallery.copy()
 if t>=1:return card
 # Layered native push with the gallery receding behind the new page.
 u=t*t*(2.-t)
 p=1+(u-1)**2*(2.43*(u-1)+1.43)
 shift=w*(1-p if p<1 else (1-p)*.28)
 left=max(0.,shift)
 mat=np.array([[1,0,shift],[0,1,0]],'f')
 out=cv.warpAffine(card,mat,(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 if left>0:
  back=cv.warpAffine(gallery,np.float32([[1,0,-.16*w*p],[0,1,0]]),(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
  yy,xx=np.ogrid[:h,:w];sh=1-.15*p-.14*np.exp(-np.maximum(0,left-xx)/24).astype('f')
  corner=min(43.,left*.56)
  x=np.maximum(0.,left+corner-xx).astype('f');y=np.maximum(0,corner-np.minimum(yy,h-1-yy)).astype('f')
  a=np.clip(np.hypot(x,y)+.5-corner,0,1.)
  out=np.uint8(.5+out+(back*sh[...,None]-out)*a[...,None])
 # Keep the simulated device's status icons local while pages move.
 top=76
 out[:top]=cv.addWeighted(gallery[:top],1.-ease(t*1.66),card[:top],ease(t*1.66),0.)
 out[-51:]=cv.addWeighted(gallery[-51:],1.-ease(t*1.35),card[-51:],ease(t*1.35),0.)
 return out
def fix(self,i,f):
 if 81<=i<106:return inside(self,i)
 if 106<=i<124:return panel(self,self.still(124).copy())
 if 124<=i<240:return panel(self,f.copy())
 if 240<=i<=265:return send(self,i,f)
 return f
