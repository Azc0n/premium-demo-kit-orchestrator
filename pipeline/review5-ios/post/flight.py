from paths import *
from cuts import curve
def fix(self,i,f):
 if not (115<=i<=123):
  return f
 h,w=f.shape[:2];s=w/402.
 def photo(src,source,target,radius,shadow):
  sx,sy,sw=source;tx,ty,tw=target
  # Alpha-matte the real avatar, maintaining its native centre, crop and shadow.
  side=tw*s
  x=tx*s;y=ty*s
  margin=round(30*s)
  l=max(0,round(x-margin));r=min(w,round(x+side+margin))
  top=max(0,round(y-margin));bot=min(h,round(y+side+margin))
  Y,X=np.ogrid[top:bot,l:r]
  cx=x+side/2;cy=y+side/2;rad=radius*s
  def matte(xc,yc):
   ax=np.maximum(0,np.abs(X+.5-xc)-side*.5+rad).astype('f')
   ay=np.maximum(0,np.abs(Y+.5-yc)-side*.5+rad).astype('f')
   return np.clip(rad+.5-np.hypot(ax,ay),0.,1.)
  alpha=matte(cx,cy)
  dim=cv.GaussianBlur(matte(cx,cy+9*s),(0,0),s*11)*shadow
  m=sw/tw
  tr=np.float32([[m,0,(l-x+.5)*m+sx*s-.5],[0,m,(top-y+.5)*m+sy*s-.5]])
  img=cv.warpAffine(src,tr,(r-l,bot-top),flags=cv.WARP_INVERSE_MAP|cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
  dst=f[top:bot,l:r]
  dst[:]=np.uint8(dst*(1.-dim[...,None])*(1.-alpha[...,None])+img*alpha[...,None]+.5)
 # The native image commits at f115, 118, 123 and 124. Its list
 # keeps moving. Retain the incoming page and advance the avatar only.
 start=self.still(114)
 empty=self.still(118)
 row=self.still(0)
 if i <= 121:
  f[:]=row
  f[round(313*s):round(388*s),:round(79*s)]=empty[round(313*s):round(388*s),:round(79*s)]
 else:
  # The original row is exposed in two successive positions. Register it
  # at that subpixel displacement using the undisturbed portion of the row.
  shift=1 if i==122 else 13
  x0,x1=(77,246) if i==122 else (151,318)
  y0,y1=(249,439) if i==122 else (202,394)
  l,r,t,b=[int(round(j*s))for j in (x0,x1,y0,y1)]
  part=f[t:b,l:r]
  other=row[t:b,l+round(shift*s):r+round(shift*s)]
  yy,xx=np.ogrid[:b-t,:r-l]
  alpha=np.minimum(1,np.minimum(np.minimum(xx,r-l-1-xx),np.minimum(yy,b-t-1-yy))/(7*s)).astype('f')[...,None]
  level=1.0 if i==122 else .990
  part[:]=np.uint8(np.clip(part+(other.astype('f')*level-part)*alpha+.5,0,255))
 x=[77.3,82.6,91.6,104.2,120.3,139.8,161.9,185.4,209.6][i-115]
 p=1.-((364.-x)/(364.-75.1))**(1/1.65)
 y=351.-265.*p*(.24+.76*p)
 side=(118.2-80.2*p)*(1.+math.sin(math.pi*p)*.14)
 photo(start,[16.6,292.5,117.1],[x-side/2,y-side/2,side],side/2,.22*(1.-p))
 return f
