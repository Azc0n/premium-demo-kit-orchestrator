"""Keep the orange CTA label at its native type size inside the closing iris."""
from paths import *
from cuts import curve
from link import link_edges
def fix(self,i,fr):
 return link_edges(self,i,inner(self,i,fr))

def inner(self,i,fr):
 t=i-360
 if not 1<=t<=30:return fr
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
 cb=(54,494,394,595)
 btn=(25.5,451.,376.5,505.)
 browser=self.still(360)
 chat=self.still(389).copy()
 field=sample(chat,cb).copy()
 cta=sample(browser,btn).copy()
 # Back the input using the unobscured native material beneath the sticker,
 # stopping before its dark plate. Never repeat the sticker behind the CTA.
 a,b,c,d=rect(0,491,402,603)
 clean=chat[round(435*s):b,a:c]
 hidden=cv.copyMakeBorder(clean,0,d-b,0,0,cv.BORDER_REFLECT_101)[len(clean):]
 # The clip and smile button emerge with the settled text; avoid
 # exposing half a paperclip under the moving field.
 edge=round(51*s)
 fade=curve((t-15.)/7.)
 chat[b:d,:edge]=cv.addWeighted(hidden[:,:edge],1.-fade,chat[b:d,:edge],fade,0.)
 fade=curve((t-23.)/6.)
 chat[b:d,edge:]=cv.addWeighted(hidden[:,edge:],1.-fade,chat[b:d,edge:],fade,0.)
 # Real flying sticker, chat crown and lower toolbar remain from their native
 # frames. Correct the slide's discrete rendering jitter at the vertical edge.
 raw=np.flatnonzero(fr[round(439*s),:,0]>105)
 boundary=int(raw[0]) if len(raw) else w
 off=round([402,398,381,355,321,279,235,193,155,122,94,71,53,39,29,21,15,11,8,6,4,3,2,1.5,1,.6,.4,.15,0,0,0][t]*s)
 out=fr.copy()
 shift=off-boundary
 if shift:
  # Keep the side edges and system overlay pinned as the reveal is eased.
  xx=np.arange(w,dtype='f')[None,:]
  yy=np.arange(h,dtype='f')[:,None]
  taper=np.clip((yy/s-42.)/16.,0.,1.)
  reach=np.minimum(np.clip((xx+.5)/max(1,min(90*s,off)),0.,1.),np.clip((w-xx-.5)/max(1,min(94*s,w-off)),0.,1.))
  out=cv.remap(fr,xx-shift*taper*reach,np.broadcast_to(yy,(h,w)),cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 # Remove the outgoing orange pill, following the parallax of the webpage.
 y=round(450*s)
 if off:
  area=out[y:round(507*s),:off]
  q=np.linspace(0.,1.,len(area),dtype='f')[:,None,None]
  upper=out[y-3:y-2,:off].astype('f')
  lower=out[round(509*s):round(509*s)+1,:off]
  area[:]=cv.GaussianBlur(upper*(1.-q)+lower*q,(0,0),2*s)
 if off<w:
  y=round(491*s)
  out[y:,off:]=chat[y:,:w-off]
 # Start the reveal at the outermost corners. The circular window closes
 # around unchanged-size ink, with the native text visible behind it.
 u=curve((t-1)/15.)
 box=[mix(a,b,u) for a,b in zip(btn,cb)]
 drift=3.3*math.sin(np.pi*curve((t-14)/10.))
 box[1]+=drift;box[3]+=drift
 a,b,c,d=rect(*box);ww=c-a;hh=d-b
 towhite=1.-curve((t-7.)/9.)
 ink=cv.addWeighted(field,1.-towhite,np.full_like(field,252),towhite,0.)
 dx=(ww-ink.shape[1])//2
 dy=round((hh-ink.shape[0])*.22)
 paper=cv.warpAffine(ink,np.float32([[1.,0.,dx],[0.,1.,dy]]),(ww,hh),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
 if t<17:
  phase=np.interp(t,[0,3,4,6,8,10,12,14,16,17],[1.,1.,.97,.905,.76,.556,.339,.176,.057,0.])
  yy,xx=np.ogrid[:hh,:ww]
  cover=np.clip(.5+phase*math.hypot(.5*ww,.5*hh)-np.hypot(xx+.5-ww*.5,yy+.5-hh*.5),0,1)
  # Only extend the undecorated interior edges of the orange button.
  z=round(9*s)
  slide=cta[z:-z,z:-z]
  insetx=(ww-slide.shape[1])//2; insety=(hh-slide.shape[0])//2
  col=cv.copyMakeBorder(slide,insety,hh-slide.shape[0]-insety,insetx,ww-slide.shape[1]-insetx,cv.BORDER_REPLICATE)
  paper[:]=np.uint8(paper+(col.astype('f')-paper)*cover[...,None]+.5)
 paste(paper,box,mix(16,20,u))
 return out
