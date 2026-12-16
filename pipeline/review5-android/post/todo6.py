"""Real gallery + native form. Keep the gallery preloaded from the first pixel.
Push the Checklist pane inside a stationary sheet and keep the bottom bar alive.
"""
import numpy as np, cv2 as cv

def ease(t):t=max(0.,min(t,1.));return t*t*(3.-2*t)

def fill(self,i,f):
 full=self.still(73);h,w=f.shape[:2];s=w/402
 y0=[555,472,412,336,287,232,199,165,145,126,115,108,102,99,98,98,99,100,101,102,103,104,105,106,106,107][min(25,i-30)]
 # Measure the real edge where the popup changes lightness.
 y=round(y0*s);l=max(0,y-round(12*s));r=min(h,y+round(13*s))
 p=f[l:r,round(177*s):round(223*s)].mean(axis=(1,2))
 if len(p)>1 and np.diff(p).max()>13:y=l+int(np.argmax(np.diff(p)))+1
 dest=y+round(20*s);a=round(127*s);n=min(h-dest,round(383*s))
 if n>0:f[dest:dest+n]=full[a:a+n]
 return f

def inside(self,i,f):
 gallery=self.still(76);form=self.still(118)
 h,w=f.shape[:2];s=w/402
 t=max(0,min(1,(i-81.)/17.))
 # Small measured overshoot at 0.72 and 20% masking parallax.
 t=t*t*(2.-t)
 p=1.+(t-1)**2*(2.20*(t-1)+1.20)
 x=max(0,round(w*(1-p)));x0=round((w-x)*.20)
 track=round((107+8*p)*s);a=round(107*s);b=round(115*s);base=round(509*s)
 out=form.copy();n=base-track
 # Keep rounded corners and top drag handle on their original front surface.
 out[track:base]=form[b:b+n]
 if x:out[track:base,:x]=cv.convertScaleAbs(gallery[a:a+n,x0:x0+x],alpha=1.-.18*p)
 dx=max(0,round((p-1)*w*.30))
 if x<w:out[track:base,x:w-dx]=form[b:b+n,dx:w-x]
 if dx:out[track:base,w-dx:]=form[b:b+n,w-1:]
 if x>0:
  shadow=min(x,round(8*s))
  out[track:base,x-shadow:x]=np.uint8(.5+out[track:base,x-shadow:x]*(1-.17*np.linspace(0,1,shadow,dtype='f'))[None,:,None])
 z=round(571*s)
 out[base:z]=f[base:z]
 v=ease((i-82)/12.)
 out[base:round(517*s)] = form[base:round(517*s)] if i>=88 else gallery[base:round(517*s)]
 out[z:]=cv.addWeighted(gallery[z:],1.-v,form[z:],v,0.)
 return out

def send(self,i,f):
 form=self.still(239);card=self.still(268);h,w=f.shape[:2];s=w/402.
 # Follow the hand-set contraction, including the brief focus pull as
 # the native sheet becomes a single checklist bubble.
 t=i-240
 u=np.interp(t,[0,2,6,9,11,14,18,21,24,26],[0,.014,.154,.30,.395,.60,.805,.939,.999,1.])
 if u<=0:return form.copy()
 if u>=1:return card.copy()
 x=round(51*s*u);y=round((115+104*u)*s);X=w-round(6*s*u);Y=h-round(64*s*u)
 z=round(115*s)
 out=cv.convertScaleAbs(card,alpha=.83+.17*ease(t/14.))
 out[:z]=cv.addWeighted(form[:z],1-ease(t/12.),out[:z],ease(t/12.),0.)
 a=cv.resize(form[z:],(X-x,Y-y),interpolation=cv.INTER_AREA)
 b=cv.resize(card[round(219*s):round(539*s),round(51*s):round(396*s)],(X-x,Y-y),interpolation=cv.INTER_CUBIC)
 mix=ease((t-5.)/13.);tile=cv.addWeighted(a,1.-mix,b,mix,0.)
 r=5.5*s*np.sin(np.pi*t/26.)**1.3
 if r>.3:
  side=max(1,round(r/2.))
  tile=cv.resize(cv.GaussianBlur(cv.resize(tile,(max(1,(X-x)//side),max(1,(Y-y)//side)),interpolation=cv.INTER_AREA),(0,0),r/side),(X-x,Y-y))
 rr=s*(21.-8.*u);yy,xx=np.ogrid[:Y-y,:X-x]
 dx=np.maximum(rr-np.minimum(xx+.5,X-x-xx-.5),0).astype('f')
 dy=np.maximum(rr-np.minimum(yy+.5,(Y-y-yy-.5)+(1-u)*24*s),0).astype('f')
 alpha=np.clip(rr+.5-np.hypot(dx,dy),0,1)
 area=out[y:Y,x:X]
 area[:]=np.uint8(area+(tile.astype('f')-area)*alpha[...,None]+.5)
 return out

def fix(self,i,f):
 if 30<=i<69:return fill(self,i,f)
 if 81<=i<118:return inside(self,i,f)
 if 240<=i<=265:return send(self,i,f)
 return f
