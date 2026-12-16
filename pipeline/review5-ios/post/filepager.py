"""iOS More Upload. Preserve the live tab bar and hinge of the sheet."""
import numpy as np, cv2 as cv
# The manual gallery's last tile at f180..209 and the native trajectory of
# the sheet top, measured separately. Both pages come from the same take.
X=(0,1.4,6.8,18.,39.,75.,126.,176.,216.,246.,271.,291.,307.,321.,333.,343.,351.,359.,365.,371.,376.,380.,383.,386.,389.,391.,392.,393.6,394.5,395.)
Y=(0,0,0,1,2,4,7,12,15,19,24,26,28,30,30,30,25,11,2,-3,-4,-3,-1,0,1,1,1,0,0,0,0,0)
def ease(x):
 t=min(1.,max(0.,x));return t*t*(3.-2.*t)
def fix(self,i,f):
 if not 182<=i<=210:return f
 # Keep the nav text out of the underlying page. The old title turns and
 # fades first, revealing the second. The X button and grip remain native.
 old,end=self.still(180),self.still(212)
 s=f.shape[1]/1206.
 def p(x):return round(x*s)
 y=p(Y[i-180])
 u=i-182
 dx=X[u]/395.
 x0,x1=p(15),p(1191)
 y0=p(258)+y
 b=p(1583)
 h=b-y0
 cut=round((x1-x0)*(1.-dx)); lead=x0+cut
 def page(src):
  a=src[p(258):p(1550),x0:x1]
  return cv.copyMakeBorder(a,0,max(0,h-len(a)),0,0,cv.BORDER_REPLICATE)[:h]
 sheet=np.concatenate((page(old)[:,x1-lead:],page(end)[:,:x1-lead]),axis=1)
 yy=np.arange(h,dtype='f')[:,None]
 # Edges outside the tabs retain the actual glass underlay. Its subtle
 # defocus starts before the floating controls. The controls never move.
 mask=np.clip(((p(1559)-y0)-yy)/p(21),0,1)
 mask=mask*mask*(3.-2.*mask)
 a=f[y0:b,x0:x1]
 a[:]=np.uint8(a+(sheet.astype('f')-a)*mask[...,None]+.5)
 # Precisely one title is visible at a time.
 early=u<=6
 src=old if early else end
 fade=ease(u/6.) if early else 1.-ease((u-6)/6.)
 span=p(100);l=p(318);r=p(890)
 ya=p(110)
 caption=src[ya:ya+span,l:r]
 dx0=p(88*fade)*(-1 if early else 1)
 if fade>0:
  blank=cv.resize(caption[:,0:p(22)],(r-l,span))
  caption=cv.warpAffine(caption,np.float32([[1,0,dx0],[0,1,0]]),(r-l,span),borderMode=cv.BORDER_REPLICATE)
  caption=cv.addWeighted(caption,1.-fade,blank,fade,0.)
 f[ya+y:ya+y+span,l:r]=caption
 return f
