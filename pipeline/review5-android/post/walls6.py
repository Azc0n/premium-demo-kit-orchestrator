"""Bottom trays in Wallpapers. Preserve the genuine previews and carousel artwork."""
import numpy as np,cv2 as cv

def ease(t):t=min(1,max(0,t));return t*t*(3.-2*t)
def lift(f,src,top,sy):
 h,w=f.shape[:2];s=w/402.
 y=round(top*s);a=round(sy*s)
 if y>=h:return f
 r=round(22*s)
 n=min(h-y,h-a)
 tile=src[a:a+n]
 q=f[y:y+n]
 j=min(n,r)
 yy,xx=np.ogrid[:j,:w]
 alpha=np.clip(r+.5-np.hypot(np.maximum(r-np.minimum(xx+.5,w-xx-.5),0.).astype('f'),(r-yy-.5).astype('f')),0.,1.)[:,:,None]
 q[:j]=np.uint8(.5+q[:j]+(tile[:j].astype('f')-q[:j])*alpha)
 q[j:]=tile[j:]
 if y+n<h:f[y+n:]=tile[-1:]
 return f

def caption(f,before,after,phase):
 # Two independent, non-overlapping material alpha curves. Retain the tint
 # from each live frame and only replace the transition of the two labels.
 h,w=f.shape[:2];s=w/402
 y=round(547*s);Y=round(579*s);l=round(63*s);r=round(339*s)
 def surface(src):
  return src[y:Y,round(38*s):round(50*s)].mean(1,keepdims=True,dtype='f')
 def glyph(src):return src[y:Y,l:r].astype('f')-surface(src)
 bg=surface(f)
 p=ease(phase*1.98)
 q=ease((phase-.49)*1.98)
 letter=glyph(before)*(1.-p)+glyph(after)*q
 f[y:Y,l:r]=np.uint8(.5+np.clip(bg+letter,0,255))
 return f

def fix(self,i,f):
 if 96<=i<=123:
  y=np.interp(i-96,[0,1,2,3,4,5,6,7,8,10,12,14,17,21,25],[603,586,545,501,462,430,407,391,380,369,366,367,369,370,370])
  return lift(f,self.still(125),y,370)
 if 141<=i<=147:return caption(f,self.still(138),self.still(148),(i-141.)/6.)
 if 214<=i<=221:return caption(f,self.still(213),self.still(224),(i-214.)/7.)
 if 242<=i<=270:
  y=np.interp(i-242,[0,1,2,3,4,5,6,7,8,9,10,12,14,16,19,22,26],[603,586,549,489,429,378,336,303,280,265,253,243,241,243,246,247,247])
  s=f.shape[1]/402.
  # Darken with the rising panel, without an exposure jump at the hand-off.
  if i<=253:
   base=self.still(241)
   band=round(155*s)
   out=cv.convertScaleAbs(base,alpha=float(np.mean(f[:band]))/max(1.,float(np.mean(base[:band]))))
  else:out=f
  return lift(out,self.still(274),y,247)
 return f
