"""Android Business Links: native CTA and input move with the hand-set iris."""
from paths import *
from cuts import curve
def fix(self,i,fr):
 if not 360<=i<=390:return fr
 t=i-359
 h,w=fr.shape[:2];s=w/402.
 def mix(a,b,z):return a+(b-a)*z
 def rect(a,b,c,d):return [int(round(i*s)) for i in (a,b,c,d)]
 def sample(im,box):
  a,b,c,d=rect(*box)
  return im[b:d,a:c]
 def paste(im,box,rad,edge=None):
  left,y,right,end=rect(*box)
  patch=out[y:end,left:right]
  shape=(right-left,end-y)
  im=cv.resize(im,shape,interpolation=cv.INTER_CUBIC)
  rad*=s
  yy,xx=np.ogrid[:shape[1],:shape[0]]
  dx=np.maximum(rad-np.minimum(xx+.5,shape[0]-xx-.5),0.).astype('f')
  dy=np.maximum(rad-np.minimum(yy+.5,shape[1]-yy-.5),0.).astype('f')
  alpha=np.clip(rad+.5-np.hypot(dx,dy),0.,1.)
  if edge is not None:alpha*=edge
  patch[:]=np.uint8(patch+(im.astype('f')-patch)*alpha[...,None]+.5)
 cb=[8,510,394,594]
 btn=[22.4,494.5,379.6,546.]
 browser=self.still(359).copy()
 chat=self.still(max(i,372)).copy()
 field=sample(self.still(max(i,376)),cb).copy()
 cta=sample(browser,btn).copy()
 # Under the draft, use only uncontaminated wallpaper.
 a,b,c,d=rect(0,502,402,603)
 clean=chat[round(437*s):b]
 hidden=cv.copyMakeBorder(clean,0,d-b,0,0,cv.BORDER_REFLECT_101)[len(clean):]
 settle=curve((i-381.)/8.)
 chat[b:d]=cv.addWeighted(hidden,1.-settle,chat[b:d],settle,0.)
 # Preserve the diffuse orange bounce light on the actual browser background.
 a,b,c,d=rect(btn[0]-1,btn[1]-1,btn[2]+1,btn[3]+1)
 fy=np.linspace(0.,1.,d-b,dtype='f')[:,None,None]
 fill=browser[b-2:b-1,a:c].astype('f')*(1.-fy)+browser[d+2:d+3,a:c]*fy
 browser[b:d,a:c]=cv.GaussianBlur(fill,(0,0),2.5*s)
 # Align the edge and the control independently. Stay over the native
 # browser until the first reveal, retain the captured astronaut in motion.
 distance=[390,390,390,390,390,388,383,368,334,284,234,195,164,140,120,103,88,76,65,55,46,38,30,24,19,14,11,8,5,3,2,1][t]
 u=1.-distance/390.
 out=np.empty_like(fr)
 off=round(w*(1.-u))
 lhs,rhs=browser,chat
 if off>0:out[:,:off]=lhs[:,w-off:]
 if off<w:out[:,off:]=rhs[:,:w-off]
 # Keep one status clock. Only the backing moves.
 if 0<u<1:
  n=round(37*s)
  # Flat browser toolbar and the chat glass have different foregrounds.
  # Follow the true edge underneath a fixed set of system symbols.
  for img,idx in [(lhs,0),(rhs,1)]:
   part=img[:n].copy()
   for x1,x2 in [(0,round(72*s)),(round(325*s),w)]:
    part[:round(36*s),x1:x2]=part[round(36*s):round(36*s)+1,x1:x2]
   if idx==0:out[:n,:off]=part[:,w-off:]
   else:out[:n,off:]=part[:,:w-off]
  for x1,x2 in [(0,round(70*s)),(round(326*s),w)]:
   roi=out[:n,x1:x2]
   base=browser[:n,x1:x2].astype('f')
   dark=np.clip((245.-base.mean(axis=2))/145.,0,1)
   value=101+154.*np.clip((235.-roi.astype('f').mean(axis=2))/33.,0.,1.)
   roi[:]=np.uint8(roi*(1.-dark[...,None])+value[...,None]*dark[...,None]+.5)
 if .002<u<.998:
  x=max(0,off-round(s*10))
  out[:,x:off]=out[:,x:off]*(1.-.21*np.exp((np.arange(x,off)[:,None]-off)/(s*5)))
 # The orange area retracts at the same speed as the original, retaining
 # the label baseline until the aperture is smaller than the text itself.
 p=np.interp(t,[0,3,5,7,9,11,13,15,17,20],[0.,.01,.04,.15,.39,.64,.83,.936,.985,1.])
 box=[mix(a,b,p) for a,b in zip(btn,cb)]
 drift=1.6*math.sin(np.pi*curve((t-14)/10.))
 box[1]+=drift;box[3]+=drift
 a,b,c,d=rect(*box);ww=c-a;hh=d-b
 towhite=1.-curve((t-9.)/7.)
 ink=cv.addWeighted(field,1.-towhite,np.full_like(field,252),towhite,0.)
 dx=(ww-ink.shape[1])//2
 dy=round((hh-ink.shape[0])*.5)
 paper=cv.warpAffine(ink,np.float32([[1.,0.,dx],[0.,1.,dy]]),(ww,hh),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
 if t<18:
  phase=[1.04,1.04,1.04,1.04,1.035,1.03,1.,.945,.861,.769,.664,.556,.453,.351,.255,.176,.101,.045][t]
  yy,xx=np.ogrid[:hh,:ww]
  cover=np.clip(.5+phase*cta.shape[1]*.5-np.hypot(xx+.5-ww*.5,yy+.5-hh*.5),0,1)
  z=round(9*s)
  slide=cta[z:-z,z:-z]
  insetx=(ww-slide.shape[1])//2; insety=(hh-slide.shape[0])//2
  col=cv.copyMakeBorder(slide,insety,hh-slide.shape[0]-insety,insetx,ww-slide.shape[1]-insetx,cv.BORDER_REPLICATE)
  paper[:]=np.uint8(paper+(col.astype('f')-paper)*cover[...,None]+.5)
 paste(paper,box,mix(16,22,p))
 return out
