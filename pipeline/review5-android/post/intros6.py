"""Restaurant cards. Preserve outgoing names until themes and lines start changing."""
import numpy as np,cv2 as cv

def ease(v):t=np.clip(v,0.,1.);return t*t*(3.-2*t)
def _open(tile,s):return cv.morphologyEx(tile,cv.MORPH_OPEN,cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*round(3*s)+1,2*round(3*s)+1)))
def _pair(edit,c,x,y):
 if not hasattr(edit,'_intro6'):edit._intro6={}
 if c not in edit._intro6:
  imgs=[]
  for j in (x,y):
   src=edit.still(j);s=src.shape[1]/402
   tile=src[round(182*s):round(281*s),round(90*s):round(312*s)]
   a=np.min(tile,2).astype('f');b=np.min(_open(tile,s),2).astype('f')
   alpha=np.clip((a-b-3.)/np.maximum(1.,252.-b),0,1)
   imgs.append((src,alpha))
  edit._intro6[c]=imgs
 return edit._intro6[c]

def fix(self,i,f):
 for c,first,last in [(126,107,177),(306,279,354),(482,450,530)]:
  if -19<=i-c<=27:break
 else:return f
 t=i-c;h,w=f.shape[:2];s=w/402
 (a,aa),(b,ab)=_pair(self,c,first,last)
 # A mild staggered focus change follows the title and each successive baseline.
 x=round(90*s);X=round(312*s);y=round(182*s);Y=round(281*s)
 q=f[y:Y,x:X];field=_open(q,s).astype('f')
 yy=np.arange(q.shape[0],dtype='f')[:,None]/s
 phase=t+4.-np.maximum(0.,yy-13.)*.119
 alpha=np.zeros_like(aa)
 for tile,which in ((aa,True),(ab,False)):
  weight=1.-ease((phase+5.)/6.) if which else ease((phase+1.)/7.)
  crisp=ease((np.abs(phase)-1.)/6.)
  alpha+=weight*(tile*crisp+cv.GaussianBlur(tile,(0,0),2.1*s)*(1.-crisp))
 exposure=ease((t+19.)/8.)*(1.-ease((t-16.)/10.))
 q[:]=np.uint8(.5+q+((field+(255.-field)*alpha[:,:,None])-q)*exposure)
 # When the background changes, the real name and avatar remain legible
 # until the replacement is ready, including all three transitions.
 top=round(55*s);bot=round(105*s);left=round(58*s);right=round(273*s)
 phase=ease((t-5.)/9.)
 pa=a[top:bot,left:right];pb=b[top:bot,left:right]
 nh,nw=pa.shape[:2]
 yy,xx=np.ogrid[:nh,:nw]
 dist=np.hypot(np.minimum(xx-24*s,0).astype('f'),(yy-24.5*s).astype('f'))
 mask=np.clip(24.5*s+.5-dist,0.,1.)
 base=f[top:bot,left:right]
 # Transfer only the foreground onto the current frosted capsule, so a
 # change of wallpaper never produces a rectangular patch in the title.
 def ink(pane):
  color=pane[top:bot,round(277*s):round(311*s)].mean(1,keepdims=True,dtype='f')
  im=pane[top:bot,left:right].astype('f')
  return im-color
 la=ink(a);lb=ink(b)
 field=f[top:bot,round(277*s):round(311*s)].mean(1,keepdims=True,dtype='f')
 pushed=np.concatenate((la,lb),axis=0)
 px=round(phase*nh)
 front=pushed[px:px+nh].copy()
 shade=np.minimum(np.clip((yy-3*s)/(9*s),0.,1.),np.clip((nh-yy-3*s)/(9*s),0.,1.))
 front*=1.-np.sin(np.pi*phase)**.55*(1.-shade[:,None,:])
 j=round(47*s)
 front[:,:j]=la[:,:j]*(1.-phase)+lb[:,:j]*phase
 tex=np.clip(field+front,0,255)
 mask=mask*exposure*np.minimum(1.,(nw-xx)/(17*s))
 base[:]=np.uint8(.5+base+(tex.astype('f')-base)*mask[:,:,None])
 return f
