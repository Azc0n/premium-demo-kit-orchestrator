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
 depth=cv.resize(cv.resize(src,(12,18),interpolation=cv.INTER_AREA),(w,h),interpolation=cv.INTER_CUBIC)
 out=cv.addWeighted(under,1-u,depth,u,0.)
 # Move the same draft upwards, then reveal the complete reactions and actions.
 for name,L,T,R,B,delay in [('draft',4,239,400,301,0.),('choices',40,143,383,239,2.),('options',129,302,356,407,3.)]:
  t1=(t-delay);p=min(1.,max(0.,t1/15.))
  k=1.+(p-1)**2*(2.28*(p-1)+1.28)
  tx=round(L*s);ty=round(T*s)
  tile=src[ty:round(B*s),tx:round(R*s)];hh,ww=tile.shape[:2]
  if name=='draft':z=1.-.065*(1.-k);dx=0.;dy=140*(1-k)
  else:z=1.-.28*(1.-k);dx=(330-L)*(1-z);dy=(284-T)*(1-z)+90*(1-k)
  x=tx+round(dx*s);y=ty+round(dy*s);tw=round(ww*z);th=round(hh*z)
  x=max(0,min(w-tw,x));y=max(0,min(h-th,y))
  q=out[y:y+th,x:x+tw]
  area=cv.resize(tile,(tw,th),interpolation=cv.INTER_CUBIC)
  alpha=ease(t1/6.)
  q[:]=cv.addWeighted(q,1-alpha,area,alpha,0.)
 v=ease((t-9)/11.)
 return cv.addWeighted(out,1.-v,src,v,0.)

def fix(self,i,f):
 if 60<=i<=137:return _menu(self,i,f)
 if i<625:return f
 h,w=f.shape[:2];s=w/402
 a=round(466*s)
 # Android IME is dismissed just after send. Keep the original keys, and key
 # particles against a capture of the same empty input panel at rest.
 if i>=1050:
  d=min(1.,max(0.,(i-1050)/17.))
  m=np.array([[1.,0.,0.],[0.,1.,-d*s]],'f')
  f[round(123*s):]=cv.warpAffine(f,m,(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)[round(123*s):]
 if i<631:
  f[a:]=self.still(617)[a:]
 else:
  base=self.still(644)[a:]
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
