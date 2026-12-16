"""Measured native document rows in the one-section Dubai take."""
import scroll6, cv2 as cv,numpy as np
from pathlib import Path
def blur_head(self,frame):
 # Preserve the native clock and Wi-Fi/battery glyphs from the same
 # capture on the blurred chat, avoiding any glow around the glyphs.
 q=frame[:109]
 m=cv.resize(q,(96,15),interpolation=cv.INTER_AREA)
 m=cv.morphologyEx(m,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(7,7)))
 smooth=cv.resize(cv.GaussianBlur(m,(11,11),3.),(780,109),interpolation=cv.INTER_CUBIC)
 mask=self.still(299)[:81].astype('f')/255
 smooth[:81]=np.uint8(.5+smooth[:81]*mask)
 weight=np.clip((109.-np.arange(109))/14.,0,1).astype('f')[:,None,None]
 q[:]=np.uint8(.5+q+(smooth.astype('f')-q)*weight)
 return frame
s=Path(scroll6.__file__).read_text()
s=s[:s.index(' rows=')]+''' rows=[(340,263,874),(358,648,957),(401,594,924),(520,443,1170)]
'''+s[s.index(' paper=np.vstack'):]
s=s.replace('(5438,780,3)','(2610,780,3)')
s=s[:s.index(' knots=')]+''' knots=[(300,-633,0),(315,-609,3.5),(330,-516,8.3),(350,-310,12.2),
        (370,-68,11.7),(400,259,9.8),(430,518,7.1),(455,676,5.05),
        (482,780,2.25),(508,807,0.)]
 if i>=508:return 807.
'''+s[s.index(' (a,x0,r0)'):]
s=s[:s.index(' if 719<=i<740:')]+''' if 539<=i<561:
  a=self.still(538)
  b=blur_head(self,self.still(573).copy())
  k=(i-539)/21.
  t=curve((k-.025)/.72)
  # Let the focused editor return to the same sent article.
  f=defocus(blend(a,b,t),7.*np.sin(np.pi*k)**2.1)
  f[:85]=blend(a[:85],b[:85],t)
  return f
 if i<119 or i>=561:return blur_head(self,f.copy())
'''+s[s.index(' if 119<=i<138:'):]
s=s.replace('self.still(119);b=', 'blur_head(self,self.still(119).copy());b=')
s=s.replace('i<=710','i<=516').replace('self.still(690)','self.still(520)').replace('if i>=709:return f','if i>=515:return f').replace('if i>704:out=blend(out,f,curve((i-704.)/5.))','if i>508:out=blend(out,f,curve((i-508.)/7.))')
exec(s,globals())
# Each line of the growing field restarts the composer's spring. Convolve
# the measured composer top edge without retiming text, clock or buttons.
_original=fix
track=np.asarray([870,864,849,821,801,793,793,793,789,779,767,757,752,752,752,748,739,726,716,712,712,705,693,682,673,671,671,670,662,651,639,631,630,628,620,608,597,590,589],dtype=float)
track=np.pad(track,(5,5),mode='edge')
smooth_track=np.convolve(np.pad(track,(5,5),mode='edge'),cv.getGaussianKernel(11,1.55)[:,0],mode='valid')
def fix(self,i,frame):
 f=_original(self,i,frame)
 if not 35<=i<=83:return f
 lift=round(float(smooth_track[i-35]-track[i-35]))
 if not lift:return f
 y,x=np.ogrid[:1170,:780]
 y=y.astype('f');x=x.astype('f')
 s=np.clip((y-205.)/24.,0,1)*np.clip((1150.-y)/45.,0,1)
 side=np.clip(np.minimum((x-85.)/18.,(690.-x)/20.),0,1)
 s=s*(1.-np.clip((y-1023.)/32.,0,1)*(1-side))
 ym=(y-s*lift).astype('f')
 xm=np.broadcast_to(x,ym.shape)
 return cv.remap(f,xm,ym,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
