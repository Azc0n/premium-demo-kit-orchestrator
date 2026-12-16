"""iOS Todo: transfer the live editor into its delivered checklist bubble."""
import numpy as np, cv2 as cv

def ease(t):
 t=max(0.,min(1.,t));return t*t*(3.-2.*t)
# Viewport 390. The left and upper edges travel independently of the trailing
# sides, which overshoot the bottom of the crop while the chat slides up.
X=(5,6,9,13,18,23,28,34,39,45,50,55,61,67,73,79,86,93,100,106,111,115,118,119.5,120,120,120,120)
Y=(78,79,81,84,88,92,96,101,106,112,118,124,130,136,142,148,155,162,170,178,186,192,197,201,203,204.3,204.8,205)
R=(385,385,386,387,389,391,393,395,397,399,401,403,404,405,405,404,402,399,395,392,388,385,383,381.5,380.6,380.2,380,380)
D=(581,582,584,587,591,595,599,603,607,611,614,616,615,610,602,590,579,567,557,549,542,536,532,528,526,524.7,524.2,524)
S=(0,.95,2.2,3.25,4.5,5.5,6.4,7.1,7.6,7.8,7.7,7.3,6.8,6.3,5.8,5.3,4.8,4.35,3.7,3.1,2.4,1.8,1.4,1.1,.8,.56,.33,0)
def layer(src,l,t,r,b,s,w,h,sigma,opening):
 piece=src[round(t*s):round(b*s),round(l*s):round(r*s)].copy()
 # Pad the inside of each real cut-out corner with the nearest clean pixel
 # before blurring. This keeps dark wallpaper from smearing into the glass.
 for j,rad in enumerate((37,37,48,48) if opening else (16,7,16,8)):
  n=round(rad*s)
  part=piece[::1 if j<2 else -1,::1 if j%2==0 else -1]
  for y in range(n):
   dx=int(n-(n*n-(n-y)**2)**.5)+round(s)
   part[y,:dx]=part[y,dx]
 if sigma>.05:
  # Filtering at one sample per point is sufficient through the defocus.
  q=max(1.,sigma/3.3)
  if q>1.:piece=cv.resize(piece,None,fx=1/q,fy=1/q,interpolation=cv.INTER_AREA)
  piece=cv.GaussianBlur(piece,(0,0),sigma/q)
 return cv.resize(piece,(w,h),interpolation=cv.INTER_CUBIC)
def fix(self,i,f):
 if not 239<=i<=266:return f
 old=self.still(239)
 if i<=240:return old.copy()
 end=self.still(269)
 h,w=f.shape[:2];s=w/390.
 idx=i-240
 x,y,r,d=[round(x[idx]*s) for x in (X,Y,R,D)]
 ww,hh=r-x,d-y
 a=ease((i-243)/12.)
 sigma=S[idx]*s
 if a<1.:one=layer(old,5,78,385,581,s,ww,hh,sigma,True)
 if a>0.:two=layer(end,120,205,380,524,s,ww,hh,sigma,False)
 pic=two if a>=1. else one if a<=0. else cv.addWeighted(one,1.-a,two,a,0)
 # As the contents defocus, the original material stays visible between
 # the outgoing controls and the incoming group title.
 if 241<i<262:
  plate=cv.resize(old[round(197*s):round(206*s),round(86*s):round(282*s)],(ww,hh))
  wash=.61*ease((i-241)/6.)*(1.-ease((i-251)/10.))
  pic=cv.addWeighted(pic,1.-wash,plate,wash,0.)
 # The native attachment glass collapses towards the clip. Retain the live
 # chat scrolling above it and the same take's empty composer under it.
 bg=f.copy()
 if i<251:
  g=min(1.,float(np.median(f[round(209*s):round(270*s),:round(4*s),0]))/max(1.,float(np.median(end[round(209*s):round(270*s),:round(4*s),0]))))
  cover=cv.convertScaleAbs(end,alpha=g)
  by=round((289 if i<245 else 375)*s)
  n=round(27*s)
  a=np.linspace(0,1,n,dtype="f")[:,None,None]
  bg[by:by+n]=np.uint8(bg[by:by+n]*(1.-a)+cover[by:by+n]*a+.5)
  bg[by+n:]=cover[by+n:]
  if i<=242:
   bg[round(135*s):by,:round(28*s)]=cover[round(135*s):by,:round(28*s)]
   bg[round(135*s):by,-round(10*s):]=cover[round(135*s):by,-round(10*s):]
 # Each corner has its own radius as the title/checkmark become the bubble.
 u=ease((i-240)/23.)
 for j,rad in enumerate((33.-18*u,33.-27*u,49.-34*u,49.-43*u)):
  rr=rad*s;n=round(rr+2)
  if n<2 or (j>=2 and d-n>=h) or (j%2 and r-n>=w):continue
  l=x if j%2==0 else r-n
  t=y if j<2 else d-n
  x0=min(w-l,n);y0=min(h-t,n)
  a1,b1=np.ogrid[:y0,:x0]
  if j>=2:a1=n-1-a1
  if j%2==1:b1=n-1-b1
  m=np.clip(rr+.12*s+.5-np.hypot(np.maximum(0,rr-a1-.5),np.maximum(0,rr-b1-.5)),0,1).astype('f')[...,None]
  tile=pic[t-y:t-y+y0,l-x:l-x+x0]
  tile[:]=np.uint8(tile*m+bg[t:t+y0,l:l+x0]*(1.-m)+.5)
 bg[y:min(h,d),x:min(w,r)]=pic[:min(d,h)-y,:min(r,w)-x]
 return bg
