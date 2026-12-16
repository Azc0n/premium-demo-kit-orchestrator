"""Travel of Sarah's real profile and palette, measured every frame at 402dp."""
import cv2 as cv,numpy as np

PUSH=(402,396,383,366,342,306,264,222,188,158,132,112,94,80,66,56,46,38,30,24,20,14,12,8,6,4,2,1,0)
POP=(0,1,6,16,32,56,88,128,166,202,234,260,282,300,318,330,344,354,362,370,376,384,388,392,395,398,400,401,402)

def _top(edit,i):
 if not hasattr(edit,'_peer6'):edit._peer6={}
 if i not in edit._peer6:
  f=edit.still(i);h,w=f.shape[:2];s=w/402.
  head=f[:round(43*s)].copy()
  coverage=np.zeros(head.shape[:2],np.uint8)
  for x,X in [(22,69),(342,384)]:
   coverage[round(17*s):round(36*s),round(x*s):round(X*s)]=1
  dark=i in (207,415)
  ink=np.min(255-head if dark else head,2)
  mask=(coverage>0).astype('uint8')
  clean=cv.inpaint(head,mask,round(5*s),cv.INPAINT_TELEA)
  lum=np.min(255-clean if dark else clean,2).astype('f')
  alpha=(coverage*np.clip((ink-lum-4.)/(255.-lum+1e-4),0.,1.))[:,:,None]
  edit._peer6[i]=clean,alpha
 return edit._peer6[i]

def fix(self,i,f):
 if not (209<=i<=239 or 379<=i<=418):return f
 close=i>=379
 a,b=(415,378) if close else (207,235)
 left=self.still(a);right=self.still(b)
 h,w=left.shape[:2];s=w/402.
 v=(POP[max(0,min(len(POP)-1,i-390))] if close else PUSH[max(0,min(len(PUSH)-1,i-211))])
 if v==402:return left.copy()
 if v==0:return right.copy()
 topL,inkL=_top(self,a);topR,inkR=_top(self,b)
 rows=len(topL);x=round(v*s);pr=1-v/402.;o=round(w*pr*.245)
 out=np.empty_like(left)
 out[:,:x]=cv.convertScaleAbs(left[:,o:o+x],alpha=1.-.29*pr)
 out[:rows,:x]=cv.convertScaleAbs(topL[:,o:o+x],alpha=1.-.29*pr)
 out[:,x:]=right[:,:w-x];out[:rows,x:]=topR[:,:w-x]
 if not close and i<235:
  # During the push the palette follows the card 16 frames later.
  dy=round(np.interp(i,[211,223,225,227,229,231,233,235],[123,123,95,50,16,-3,-1,0])*s)
  y=round(484*s);y1=min(h,y+dy)
  if dy>0:out[y:y1,x:]=right[y:y+1,:w-x]
  if y1<h:out[y1:,x:]=right[y:y+h-y1 if dy>=0 else h,:w-x] if dy>=0 else cv.resize(right[y:,:w-x],(w-x,h-y1))
 n=min(x,round(11*s))
 if n:out[:,x-n:x]=np.uint8(out[:,x-n:x]*(1.-.14*np.linspace(0.,1.,n,dtype='f')**2)[None,:,None]+.5)
 ink=(1.-pr)*inkL+pr*inkR;top=out[:rows];top[:]=np.uint8(.5+top+(36.+219.*pr-top)*ink)
 return out
