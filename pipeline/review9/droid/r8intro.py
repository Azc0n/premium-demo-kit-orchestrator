"""Restaurant cards. Preserve outgoing names until themes and lines start changing."""
import numpy as np,cv2 as cv

def ease(v):t=np.clip(v,0.,1.);return t*t*(3.-2*t)
def _open(tile,s):return cv.morphologyEx(tile,cv.MORPH_OPEN,cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*round(3*s)+1,2*round(3*s)+1)))
def _pair(edit,c,first,last):
 if not hasattr(edit,'_greeting8'):edit._greeting8={}
 if c not in edit._greeting8:
  imgs=[]
  for j in (first,last):
   src=edit.still(j);s=src.shape[1]/402
   y,Y,x,X=bounds(s);tile=src[y:Y,x:X]
   a=np.min(tile,2).astype('f');b=np.min(_open(tile,s),2).astype('f')
   alpha=np.clip((a-b-3.)/np.maximum(1.,252.-b),0,1)
   imgs.append((src,alpha))
  edit._greeting8[c]=imgs
 return edit._greeting8[c]

def fix(self,i,f):
 self.prefetch([107,177,279,354,450,530,186,188,189,191])
 if i in (187,190):
  roi=np.s_[588:956,203:602]
  f[roi]=cv.addWeighted(self.still(i-1)[roi],.5,self.still(i+1)[roi],.5,0.)
 for c,first,last in [(126,107,177),(306,279,354),(482,450,530)]:
  if -19<=i-c<=27:break
 else:return f
 t=i-c;h,w=f.shape[:2];s=w/402
 (a,aa),(b,ab)=_pair(self,c,first,last)
 exposure=ease((t+19.)/8.)*(1.-ease((t-16.)/10.))
 typeset(f,a,b,aa,ab,t,c,s,exposure)
 # When the background changes, the real name and avatar remain legible
 # until the replacement is ready, including all three transitions.
 top=round(55*s);bot=round(105*s);left=round(58*s);right=round(273*s)
 phase=ease((t-5.)/9.)
 nh,nw=bot-top,right-left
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
 # Suppress the one-pixel top and bottom rules before rolling the names.
 trim=np.clip((np.minimum(yy,nh-1-yy)-2.)/5.,0.,1.)
 pushed=np.concatenate((la,lb),axis=0)
 pushed*=np.vstack((trim,trim))[:,:,None]
 px=round(phase*nh)
 front=pushed[px:px+nh].copy()
 # Clip the rolling type inside the live capsule, even on the
 # first few pixels of movement, before the avatar settles.
 border=np.minimum(yy,nh-1-yy)
 sharp=ease((border-4.)/5.)
 soft=ease((border-7.)/16.)
 depth=min(1.,np.sin(np.pi*phase)*1.87)
 front*=(sharp*(1.-depth)+soft*depth)[:,:,None]
 j=round(47*s)
 # Defocus the avatar inside its own circle while the name rolls.
 # Keep the silhouette registered and avoid a double exposure of faces.
 v=float(ease((phase-.16)/.68))
 avatar=cv.addWeighted(la[:,:j],1.-v,lb[:,:j],v,0.)
 if .001<phase<.999:
  width=3.1*np.sin(np.pi*phase)**1.8
  blurred=cv.GaussianBlur(avatar,(0,0),float(width))
  radial=ease((41.-np.hypot(xx[:,:j]-47.,yy-47.))/8.)[:,:,None]
  avatar+=np.float32((blurred-avatar)*radial)
 front[:,:j]=avatar
 tex=np.clip(field+front,0,255)
 mask=mask*ease((border-2.)/3.)*exposure*np.minimum(1.,(nw-xx)/(17*s))
 base[:]=np.uint8(.5+base+(tex.astype('f')-base)*mask[:,:,None])
 return f

def bounds(s):
 return round(181*s),round(287*s),round(90*s),round(312*s)

def align_card(f,a,b,t,c):
 # A four-line card is 32 px taller, 16 px extra on each side.
 # Align both native glass surfaces before the wallpaper cross-fades.
 if c==482:return 343.
 old,new=(343.,327.) if c==126 else (327.,343.)
 target=float(old+(new-old)*ease((t+1.)/(11 if c==126 else 12)))
 if not 0<=t<=11:return target
 # Register the tint against the unoccluded left margin in this shot.
 take=np.s_[269:985,94:149]
 v=b[take].astype('f')-a[take]
 mix=float(np.clip(np.sum(v*(f[take].astype('f')-a[take]))/np.sum(v*v),0.,1.))
 for start,end,edge in ((296,360,1.),(915,977,-1.)):
  yy,xx=np.mgrid[start:end,137:645].astype('f')
  p=f[start:end,137:645]
  def place(frame,anchor):
   offset=(target-anchor)*edge
   return cv.remap(frame,xx,yy-offset,cv.INTER_CUBIC)
  aligned=cv.addWeighted(place(a,old),1.-mix,place(b,new),mix,0.)
  strength=ease((yy-start)/8.)*ease((end-yy)/9.)*ease((xx-137)/11.)*ease((645-xx)/11.)
  p[:]=np.uint8(.5+p+(aligned.astype('f')-p)*strength[:,:,None])
 return target

def typeset(f,a,b,aa,ab,t,c,s,exposure):
 edge=align_card(f,a,b,t,c)
 y,Y,x,X=bounds(s)
 q=f[y:Y,x:X];field=_open(q,s).astype('f')
 yy=np.arange(y,Y,dtype='f')[:,None]
 alpha=np.zeros_like(aa)
 for tile,first,top in ((aa,True,327 if c==306 else 343),(ab,False,327 if c==126 else 343)):
  row=np.maximum(0.,1.+np.floor((yy-top-92.)/32.))
  phase=t-row*1.35
  weight=1.-ease((phase+6.)/6.) if first else ease((phase+.3)/6.)
  crisp=ease((np.abs(phase)-1.)/5.)
  ink=weight*(tile*crisp+cv.GaussianBlur(tile,(0,0),2.1*s)*(1.-crisp))
  alpha+=cv.warpAffine(ink,np.float32([[1.,0.,0.],[0.,1.,edge-top]]),(X-x,Y-y),flags=cv.INTER_LINEAR)
 q[:]=np.uint8(.5+q+((field+(255.-field)*alpha[:,:,None])-q)*exposure)
