"""Show the preloaded gallery and checklist on one physical 402dp viewport."""
import cv2 as cv,numpy as np
from functools import lru_cache
from walls6 import lift,ease

@lru_cache(1)
def gallery(self):
 a=self.still(76).copy()
 # Extend the actual glass behind the icons to the three screen edges.
 # The original Telegram labels and selected state stay in place.
 tile=a[1051:]
 field=cv.resize(tile[6:-12],(28,4),interpolation=cv.INTER_AREA)
 field=cv.morphologyEx(field,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_RECT,(7,5)))
 field=cv.resize(cv.GaussianBlur(field,(11,5),3.),(780,len(tile)),interpolation=cv.INTER_CUBIC)
 field=np.maximum(field,[241,239,239]).astype('f')
 yy,xx=np.ogrid[:len(tile),:780];x=xx.astype('f')+.5;y=yy.astype('f')+.5
 inner=54.-np.hypot(np.maximum(0.,abs(x-390.)-323.),y-54.)
 weight=np.clip((inner-2.)/8.,0,1)[...,None]
 tile[:]=np.uint8(.5+field+(tile.astype('f')-field)*weight)
 return a

@lru_cache(1)
def glyphs(self):
 a=self.still(76)[:87].astype('f')
 mask=np.zeros((87,780),'f')
 for l,r in [(43,139),(648,749)]:
  part=a[22:77,l:r]
  fill=cv.morphologyEx(part,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(23,23)))
  focus=(1.-part/np.maximum(1.,fill)).mean(2)
  mask[22:77,l:r]=np.clip((focus-.06)/.56,0.,1.)
 return mask

def status(self,f,form=False):
 band=f[:109]
 if form:
  backdrop=np.broadcast_to(band[83:84,381:382],band.shape).copy()
 else:
  short=cv.resize(f[:117],(74,13),interpolation=cv.INTER_AREA)
  short=cv.morphologyEx(short,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_RECT,(5,5)))
  backdrop=cv.resize(cv.GaussianBlur(short,(11,9),2.9),(780,109),interpolation=cv.INTER_CUBIC)
  backdrop=np.uint8(.5+backdrop*.87+255*.13)
 backdrop[:87]=np.uint8(.5+backdrop[:87]*(1.-.72*glyphs(self)[...,None]))
 # The first pixel of the floating header is y=110. Keep the glass
 # opaque through the narrow strip above it when the checklist rises.
 weight=np.clip((109.-np.arange(109,dtype='f'))/(21. if form else 3.),0,1)[:,None,None]
 band[:]=np.uint8(.5+band+(backdrop.astype('f')-band)*weight)
 return f

def push(self,i):
 old=status(self,gallery(self).copy())
 new=status(self,self.still(130).copy(),True)
 t=(i-81.)/24.
 if t<=0:return old
 if t>=1:return new
 u=t*t*(2.-t)
 p=1+(u-1)**2*(2.43*(u-1)+1.43)
 shift=780.*(1.-p if p<1. else (1.-p)*.28)
 left=max(0.,shift)
 out=cv.warpAffine(new,np.float32([[1,0,shift],[0,1,0]]),(780,1170),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 if left>0:
  back=cv.warpAffine(old,np.float32([[1,0,-.16*780*p],[0,1,0]]),(780,1170),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
  yy,xx=np.ogrid[:1170,:780]
  shadow=1.-.15*p-.14*np.exp(-np.maximum(0,left-xx)/24).astype('f')
  alpha=np.clip(left-xx,0.,1.)
  out=np.uint8(.5+out+(back*shadow[...,None]-out)*alpha[...,None])
 q=ease(t*1.38)
 out[:87]=cv.addWeighted(old[:87],1-q,new[:87],q,0)
 return out

def send(self,i,f):
 form=status(self,self.still(239).copy(),True)
 card=status(self,self.still(268).copy())
 card[440:1000,177:298]=self.still(295)[440:1000,177:298]
 u=(i-240.)/26
 if u<=0:return form
 if u>=1:return card
 t=ease(u)
 # Hold the native title steady until the text is out of focus, then
 # resolve only the posted task list. Handoff at its measured edges.
 x=round(99*t);y=round(87+312*t);X=780-round(12*t);Y=1170-round(125*t)
 out=cv.convertScaleAbs(card,alpha=.87+.13*ease(u*1.7))
 v=ease(u*2.4)
 out[:87]=cv.addWeighted(form[:87],1.-v,out[:87],v,0.)
 a=cv.resize(form[87:],(X-x,Y-y),interpolation=cv.INTER_AREA)
 b=cv.resize(card[399:1045,99:768],(X-x,Y-y),interpolation=cv.INTER_CUBIC)
 mix=ease((u-.4)/.24)
 tile=cv.addWeighted(a,1.-mix,b,mix,0.)
 blur=9.*np.sin(np.pi*u)**3.5
 if blur>.24:
  n=max(1,round(blur/2.3))
  sample=cv.resize(tile,(max(2,(X-x)//n),max(2,(Y-y)//n)),interpolation=cv.INTER_AREA)
  tile=cv.resize(cv.GaussianBlur(sample,(0,0),blur/n),(X-x,Y-y))
 rr=max(.55,27*t+17*np.sin(t*np.pi))
 yy,xx=np.ogrid[:Y-y,:X-x]
 dx=np.maximum(rr-np.minimum(xx+.5,X-x-xx-.5),0).astype('f')
 dy=np.maximum(rr-np.minimum(yy+.5,Y-y-yy-.5),0).astype('f')
 alpha=np.clip(rr+.5-np.hypot(dx,dy),0,1)
 area=out[y:Y,x:X]
 area[:]=np.uint8(.5+area+(tile.astype('f')-area)*alpha[...,None])
 return out

def fix(self,i,f):
 self.prefetch([76,130,239,268,295])
 if 81<=i<=105:return push(self,i)
 if 106<=i<131:return status(self,self.still(130).copy(),True)
 if 131<=i<240:return status(self,f,True)
 if 240<=i<=265:return send(self,i,f)
 if 266<=i<295:f[440:1000,177:298]=self.still(295)[440:1000,177:298]
 if 31<=i<81:
  y=[1141,1051,916,754,626,524,444,382,337,301,276,258,247,241,238,237,238,240,242,245,248,251,253,255,256,257][min(25,i-31)]
  f=lift(f,gallery(self),y*402/780,257.*402/780)
 return status(self,f)
