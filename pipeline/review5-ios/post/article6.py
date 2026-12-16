"""Editor and table lenses. All pixels originate from the phone's navigable editor."""
import numpy as np,cv2 as cv

def ease(t):
 t=max(0.,min(1.,t));return t*t*(3.-2*t)

def defocus(a,sigma):
 if sigma<.22:return a
 h,w=a.shape[:2];k=max(1,int(sigma/2.2))
 if k==1:return cv.GaussianBlur(a,(0,0),sigma)
 b=cv.resize(a,(w//k,h//k),interpolation=cv.INTER_AREA)
 return cv.resize(cv.GaussianBlur(b,(0,0),sigma/k),(w,h))

def enter(self,i):
 a=self.still(119);b=self.still(151);h,w=a.shape[:2];s=w/402
 t=i-119
 if t<=0:return a.copy()
 if t>=19:return b.copy()
 # Upper edge of the lifted composer, measured on the hand example.
 y=round(np.interp(t,[0,1,2,3,4,5,6,7,9,11,13,16,19],[404,389,346,270,195,134,94,69,37,20,9,2,0])*s)
 blur=s*4.75*(np.sin(t*np.pi/19.)**1.35)
 out=a.copy()
 r=round(24*s);n=h-y
 pulled=defocus(b[:n],blur)
 if t<=6:
  m=ease(t/6.)
  # Defocus the old card before bringing the new type into focus.
  first=defocus(a[y:],max(.3,t*3*s))
  blend=ease((t-2.)/4.)
  pulled=cv.addWeighted(first,1.-blend,pulled,blend,0.)
 out[y:]=pulled
 if y>0:
  yy,xx=np.ogrid[:r,:w]
  alpha=(1.-np.clip(r+.5-np.hypot(np.maximum(r-np.minimum(xx+.5,w-xx-.5),0).astype('f'),(r-yy-.5).astype('f')),0,1))*ease(y/r)
  q=out[y:y+r];q[:]=np.uint8(.5+q+(a[y:y+r].astype('f')-q)*alpha[...,None])
 # Keep the hardware status region in one place as the editor passes under it.
 top=round(42*s);v=ease((t-6)/7.)
 out[:top]=cv.addWeighted(a[:top],1-v,b[:top],v,0.)
 if y<top:
  # The first 42dp of a new page contain only status glyphs. Keep the apron clean.
  out[top:top+y]=b[top:top+y]
 elif t>=3:
  q=out[y:y+top];v=ease((t-2.)/2.)
  q[:]=cv.addWeighted(q,1.-v,np.full_like(q,255),v,0.)
 return out

def tabletop(a):
 h,w=a.shape[:2];s=w/402
 strip=a[round(146*s):round(545*s),round(24*s):round(378*s):max(1,round(3*s)),1]
 p=np.mean((strip>=241)&(strip<251),axis=1)
 n=round(11*s)
 ids=np.flatnonzero(np.convolve((p>.64).astype('f'),np.ones(n),'valid')>=n-1)
 if not len(ids):return 540.
 return (round(146*s)+int(ids[0]))/s

def lens(self,i,f):
 # Refraction spreads the existing table from the toolbar. No font rendering.
 t=i-366
 if t<=0 or t>=38:return f
 h,w=f.shape[:2];s=w/402
 sample=self.still(401);sy=tabletop(sample)
 target=tabletop(f)
 if sy>400:return f
 p=ease((t-1)/31.)
 tw=np.interp(t,[0,1,5,9,13,20,24,29,32,37],[14,42,97,168,228,312,347,366,370,366])
 th=np.interp(t,[0,2,5,9,13,20,24,29,32,37],[14,61,111,139,165,178,183,182,181,181])
 cx=np.interp(t,[0,8,15,24,32],[221,219,211,206,201])
 front=(target if target<450 else sy)+90.5
 cy=(1-p)*np.interp(t,[0,4,9,16,25],[573,516,481,455,431])+p*front
 r=np.interp(t,[0,6,12,20,32],[27,60,48,32,9])
 if target<545:
  y0=round((target-2)*s);y1=round(530*s)
  if y1>y0:
   q=f[y0:y1];k=ease(t/7.)*(1.-ease((t-26)/8.))
   q[:]=cv.addWeighted(q,1.-k,np.full_like(q,255),k,0.)
 l=max(0,round((cx-tw/2-15)*s));x=min(w,round((cx+tw/2+15)*s))
 u=max(0,round((cy-th/2-15)*s));y=min(h,round((cy+th/2+15)*s))
 ay,ax=np.mgrid[u:y,l:x].astype('f');dx=(ax+.5)/s-cx;dy=(ay+.5)/s-cy
 # The glass rim carries a small pincushion displacement, released at rest.
 xr=dx/(tw*.5);yr=dy/(th*.5)
 edge=np.sqrt(np.maximum(np.abs(dx)-(tw/2-r),0)**2+np.maximum(np.abs(dy)-(th/2-r),0)**2)-r
 power=(1.-ease((t-17)/17.))
 xm=201+dx*(1.-.29*power+xr**4*power*.43)+52*power
 ym=sy+90.5+dy*(1.-.16*power+power*.22*yr**4)+1.8*power*xr**2*yr
 src=cv.remap(sample,(xm*s).astype('f'),(ym*s).astype('f'),cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 q=f[u:y,l:x]
 mix=ease(t/5.)*(1.-ease((t-30)/8.));shadow=np.exp(-np.maximum(edge,0)**2/44)*(.13*power*mix)
 a=(mix*np.clip(.5-edge*s,0.,1.))[...,None]
 base=q.astype('f')*(1.-shadow[:,:,None]);q[:]=np.uint8(.5+base+(src-base)*a)
 return f

def fix(self,i,f):
 if 119<=i<=137:return enter(self,i)
 if 366<=i<404:return lens(self,i,f)
 if 719<=i<740:
  t=(i-719)/21.;p=ease((t-.07)/.68)
  z=4.1*f.shape[1]/402.*np.sin(t*np.pi)**1.8
  a=self.still(717);b=self.still(750)
  # Align the three table rules, headline, and body throughout dismissal.
  h,w=f.shape[:2];s=w/402.
  ya=np.array([0.,50,118,160,192,229,259,306,356,526,548,603])*s
  yb=np.array([0.,45,125,164,195,225,252,297,344,488,533,603])*s
  dst=ya+(yb-ya)*p
  y=np.arange(h);x=np.arange(w,dtype='f')
  def warp(src,ref,dx):
   q=np.interp(y,dst,ref).astype('f');sy=np.repeat(q[:,None],w,axis=1)
   weight=np.clip(np.minimum((y/s-118)/72,(548-y/s)/40),0,1).astype('f')
   sx=x[None,:]+dx*weight[:,None]*s
   return cv.remap(src,sx,sy,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
  a=warp(a,ya,p*6.);b=warp(b,yb,-(1.-p)*6.)
  f=defocus(cv.addWeighted(a,1.-p,b,p,0.),z)
  n=round(41*f.shape[1]/402)
  f[:n]=cv.addWeighted(a[:n],1.-p,b[:n],p,0.)
 return f
