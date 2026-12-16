"""Loaded popup layers. Move the true card and anchored reactions together."""
import numpy as np,cv2 as cv

def ease(x):
 t=min(1.,max(0.,x));return t*t*(3.-2*t)

def _pop(out,src,rect,anchor,z,opacity):
 if opacity<=0:return
 h,w=out.shape[:2];s=w/402.
 L,T,R,B,rr=rect
 tx=round(L*s);ty=round(T*s)
 tile=src[ty:round(B*s),tx:round(R*s)]
 th,tw=tile.shape[:2];x=round(tx*z+anchor[0]*(1.-z)*s);y=round(ty*z+anchor[1]*(1.-z)*s)
 sw=round(tw*z);sh=round(th*z)
 x=max(0,min(x,w-sw));y=max(0,min(y,h-sh))
 glyph=cv.resize(tile,(sw,sh),interpolation=cv.INTER_CUBIC)
 # Keep card radii circular throughout the scale animation.
 yy,xx=np.ogrid[:sh,:sw];r=rr*z*s
 dx=np.maximum(r-np.minimum(xx+.5,sw-xx-.5),0.).astype('f')
 dy=np.maximum(r-np.minimum(yy+.5,sh-yy-.5),0.).astype('f')
 a=opacity*np.clip(r+.5-np.hypot(dx,dy),0,1)[:,:,None]
 dst=out[y:y+sh,x:x+sw]
 dst[:]=np.uint8(.5+dst+(glyph.astype('f')-dst)*a)

def _status(self,i,f):
 s=f.shape[1]/402.
 if 600<=i<=622:
  right=self.still(599);left=self.still(623)
  q=np.interp(i,[599,600,601,602,603,604,605,606,607,608,609,610,611,612,613,614,616,618],[0,6,26,62,112,163,210,251,288,319,344,362,375,385,392,396,400,402])/402.
  x=round(q*left.shape[1]);d=round((1.-q)*left.shape[1]*.15)
  if x>=f.shape[1]:return left.copy()
  out=right.copy()
  out[:,:x]=cv.convertScaleAbs(left[:,d:d+x],alpha=1.-.21*(1.-q))
  out[:,x:]=right[:,:left.shape[1]-x]
  n=min(x,round(14*s))
  if n:out[:,x-n:x]=np.uint8(.5+out[:,x-n:x]*(1.-.16*np.linspace(0.,1.,n,dtype='f')**2)[None,:,None])
  y=round(46*s)
  out[:y]=cv.addWeighted(right[:y],1-q,left[:y],q,0.)
  return out
 if not(54<=i<=100 or 220<=i<=252):return f
 second=i>180
 start=218 if second else 53
 a=self.still(start);src=self.still(251)
 t=i-start
 under=cv.convertScaleAbs(a,alpha=1.-.513*ease(t/8.))
 band=round(42*s);u=ease(t/8.)
 under[:band]=cv.addWeighted(a[:band],1.-u,src[:band],u,0.)
 p=min(1.,max(0.,(t-2.)/17.))
 k=1+(p-1)**2*(2.04*(p-1)+1.04)
 _pop(under,src,(90,220,389,511,18),(239,211),.43+.57*k,ease((t-2)/6.))
 # Return to the native activity before the flying status starts.
 mix=ease((i-(248 if second else 99))/4.)
 return cv.addWeighted(under,1.-mix,f,mix,0.)

def _reactions(self,i,f):
 if 73<=i<104 or 615<=i<641:
  first=i<150
  base=72 if first else 614;end=104 if first else 641
  dt=i-(72 if first else 614)
  src=self.still(end);start=self.still(base)
  if dt<0:return start.copy()
  u=ease(dt/10.);p=min(1.,dt/18.)
  p=1.+(p-1)**2*(2.10*(p-1)+1.10)
  out=cv.convertScaleAbs(start,alpha=1.-.174*u)
  y=106 if first else 130
  _pop(out,src,(54,y+58,259,y+346,17),(176,y+86),.55+.45*p,ease(dt/7.))
  _pop(out,src,(18,y,322,y+56,28),(175,y+40),.37+.63*p,ease(dt/6.))
  k=ease((dt-11)/7.)
  if k>0:
   # Return to live icons without losing moving stickers in the margins.
   out=cv.addWeighted(out,1-k,f,k,0.)
  return out
 if 179<=i<203:
  b=self.still(211)
  t=i-178
  p=min(1.,t/17.)
  p=1.+(p-1)**2*(1.87*(p-1)+.87)
  out=f.copy()
  # Keep the live sticker below the sheet on every source frame.
  if t<8:
   left=round(18*f.shape[1]/402);right=round(323*f.shape[1]/402)
   top=round(68*f.shape[1]/402);bottom=round(398*f.shape[1]/402)
   dst=out[top:bottom,left:right]
   dst[:]=cv.GaussianBlur(dst,(0,0),max(.25,3.*f.shape[1]/402.*np.sin(np.pi*t/8.)))
  _pop(out,b,(20,32,320,332,15),(248,123),.80+.20*p,ease(t/5.)*(1.-ease((t-19)/5.)))
  return out
 return f

def fix(self,i,f):
 return _status(self,i,f) if self.key=='emoji_status' else _reactions(self,i,f)
