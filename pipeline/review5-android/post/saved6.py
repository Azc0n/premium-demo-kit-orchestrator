"""Saved Messages. Slide original panes at the manual motion samples.
The tag switches reuse the fully loaded cells, bypassing the blank query frame.
"""
import numpy as np,cv2 as cv
from functools import lru_cache

def _curve(v):
 u=min(1.,max(0.,v));return u*u*(3.-2*u)

def _position(t):
 # Visible width of the newly pushed page in the original Android viewport.
 return np.interp(t,[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24],
     [0,11,41,90,145,192,233,264,290,312,330,346,359,369,377,384,389,393,396,398,399,400,401,401.6,402])/402.

def _slide(edit,at,close):
 left=edit.still(0)
 right=edit.still(554 if close else 114)
 p=1.-_position(at) if close else _position(at)
 h,w=left.shape[:2];v=w/402.
 if p<.00001:return left.copy()
 if p>.99999:return right.copy()
 x=round(w*(1.-p));x0=round(w*p*.19)
 out=left.copy()
 out[:,:x]=cv.convertScaleAbs(left[:,x0:x0+x],alpha=1.-.235*p)
 out[:,x:]=right[:,:w-x]
 # Thin contact shadow along the active edge of the page.
 n=min(x,round(13*v))
 if n:
  factor=1.-.12*np.linspace(0.,1.,n,dtype='f')**2
  out[:,x-n:x]=np.uint8(out[:,x-n:x]*factor[None,:,None]+.5)
 # Status text is part of the system, fixed above the moving activity.
 band=round(54*v);mix=_curve((p-.20)/.57)
 out[:band]=cv.addWeighted(left[:band],1-mix,right[:band],mix,0.)
 return out

def _menu(edit,i,fr):
 if i>=178:return fr
 t=i-119
 if t<2:return edit.still(119).copy()
 # The full menu is already laid out, so the star row and the actions can
 # appear on the same spring without a frame of empty glass.
 first=edit.still(119)
 expanded=edit.still(180)
 u=min(1.,(t-1)/19.)
 v=1+(u-1)**2*(2.45*(u-1)+1.45)
 w=fr.shape[1];s=w/402.
 dim=_curve((t-1)/9.)
 base=cv.convertScaleAbs(first,alpha=1.-.18*dim)
 # Preserve the selected message beneath the menu.
 y=round(541*s)
 base[y:]=first[y:]
 for left,top,right,bottom,r,anchor,delay in [(59,298,261,540,19,(226,529),1),(18,219,323,291,27,(256,295),2)]:
  zoom=1.+(v-1.)*(.24 if delay==1 else .34)
  x0,y0=[round(k*s) for k in (left,top)]
  tile=expanded[y0:round(bottom*s),x0:round(right*s)]
  hh,ww=tile.shape[:2];cx,cy=anchor
  x=x0+round((cx*s-x0)*(1.-zoom));y=y0+round((cy*s-y0)*(1.-zoom))
  sw=round(ww*zoom);sh=round(hh*zoom)
  src=cv.resize(tile,(sw,sh),interpolation=cv.INTER_CUBIC)
  rr=r*s*zoom;yy,xx=np.ogrid[:sh,:sw]
  dx=np.maximum(rr-np.minimum(xx+.5,sw-xx-.5),0.).astype('f')
  dy=np.maximum(rr-np.minimum(yy+.5,sh-yy-.5),0.).astype('f')
  a=np.clip(rr+.5-np.hypot(dx,dy),0.,1.)*_curve((t-delay)/6.)
  d=base[y:y+sh,x:x+sw]
  d[:]=np.uint8(d+(src.astype('f')-d)*a[...,None]+.5)
 if i>=173:
  k=_curve((i-173)/5.)
  return cv.addWeighted(base,1.-k,fr,k,0.)
 return base

def _filter(edit,i,fr,t0,a,b):
 time=i-t0
 if time<=0:return fr
 first=edit.still(a);last=edit.still(b)
 h,w=fr.shape[:2];s=w/402.
 y=round(143*s)
 # Start at a slightly smaller result and settle to the measured bottom.
 t=min(1.,time/15.)
 z=1.+(t-1)**2*(2.*(t-1)+1.)
 scale=.867+.133*z
 m=cv.getRotationMatrix2D((w*.52,(h-y)*.45),0.,scale)
 tile=cv.warpAffine(last[y:],m,(w,h-y),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT_101)
 if scale<1.:
  # The screen edges reflect only wallpaper, never repeated text.
  inset=int(np.ceil((1.-scale)*w*.55))
  vpad=int(np.ceil((1.-scale)*(h-y)*.58))
  if inset>0 or vpad>0:
   # Reveal the new cells on a soft layer of the same screen periphery.
   field=cv.resize(cv.resize(first[y:],(18,26),interpolation=cv.INTER_AREA),(w,h-y),interpolation=cv.INTER_LINEAR)
   field[:]=cv.addWeighted(field,.60,tile,.40,0.)
   yy,xx=np.ogrid[:h-y,:w]
   ax=np.minimum(xx+.5,w-xx-.5)-inset
   ay=np.minimum(yy+.5,h-y-yy-.5)-vpad
   a=np.clip(np.minimum(ax,ay)/(6*s)+.5,0,1).astype('f')[:,:,None]
   tile=np.uint8(field+(tile.astype('f')-field)*a+.5)
 out=fr.copy();p=_curve((time+.20)/3.8)
 if p<1:
  r=6.*s*np.sin(np.pi*p)
  before=cv.GaussianBlur(first[y:],(0,0),r)
  after=cv.GaussianBlur(tile,(0,0),r)
  out[y:]=cv.addWeighted(before,1.-p,after,p,0.)
 else:out[y:]=tile
 if time>=14:out[y:]=last[y:]
 return out

def fix(self,i,f):
 if 62<=i<=101:return _slide(self,i-62,False)
 if 120<=i<178:return _menu(self,i,f)
 if 391<=i<=425:return _filter(self,i,f,391,389,438)
 if 481<=i<=515:return _filter(self,i,f,481,478,524)
 if 565<=i<600:return _slide(self,i-572,True)
 return f
