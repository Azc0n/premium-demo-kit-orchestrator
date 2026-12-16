from paths import *
from cuts import curve,emit
def link_edges(self,i,fr):
 if not self.ios or not 230<=i<=393:
  return fr
 # A light backing view is visible outside the browser's two rounded
 # corners for one navigation interval. Use its actual dark surface before
 # the web view zooms, then finish the chat's crown on the push.
 s=fr.shape[1]/402.
 n=round(124*s)
 y,x=np.ogrid[:n,:n]
 y=(y+.5)/s
 x=(x+.5)/s
 def outside(r,feather):
  d=np.hypot(np.maximum(0.,r-x),np.maximum(0.,r-y))-r
  return np.clip(d/feather+.5,0.,1.)
 support=outside(83.,3.)
 dark=self.still(228) if i<=369 else None
 chat=self.still(394) if i>=371 else None
 for sign in (1,-1):
  dst=fr[:n,::sign][:,:n]
  if (sign==1 and i<=369) or (sign==-1 and i<=364):
   plate=dark[:n,::sign][:,:n]
   alpha=support
   if sign==-1 and i>=361:
    # The sliding pink edge is in front of this plate.
    alpha=alpha*np.clip((36.-np.ptp(dst,axis=2))/23.,0.,1.)
    alpha*=np.clip((dst.mean(2)-20.)/32.,0.,1.)
  elif sign==-1 and i>=371:
   plate=chat[:n,::sign][:,:n]
   alpha=support
  elif sign==1 and i>=377:
   plate=chat[:n,:n]
   # Continue the existing rounding to the screen edges as the chat
   # settles. Its status bar and navigation controls stay live.
   r=119.*(1.-curve((i-377)/16.))
   alpha=outside(121.,5.)*(1.-outside(r,1.2)) if r>.1 else outside(121.,5.)
  else:
   continue
  dst[:]=np.uint8(dst+(plate.astype('f')-dst)*alpha[...,None]+.5)
 return fr

def morph(self,i,fr):
 return link_edges(self,i,_morph_contents(self,i,fr))

def _morph_contents(self,i,fr):
 opening=i<320
 apple=self.ios
 if opening and apple:return self.composer_to_link(i,fr)
 start=(211 if opening else 360 if apple else 359)
 t=i-start
 if not 0<=t<=30:return fr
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
 cb=([8,510,394,594] if not apple else [54,494,394,595])
 btn=([22.4,494.5,379.6,546.] if not apple else [25.5,451.,376.5,505.])
 if opening:
  chat=self.still(211).copy()
  browser=self.still(max(243,i)).copy()
 else:
  browser=self.still(start).copy()
  chat=self.still(max(i,376 if not apple else 389)).copy()
 if t==0:return fr
 field=sample(chat,cb).copy()
 cta=sample(browser,btn).copy()
 y0=round((cb[1]-2)*s)
 # Remove only the input on the backing surface, using adjacent wallpaper.
 a,b,c,d=rect(cb[0]-2,cb[1]-2,cb[2]+2,cb[3]+1)
 if apple:a-=int(2*s)
 chat[b:d,a:c]=chat[2*b-d:b,a:c][::-1]
 # Preserve the diffuse orange bounce light on the actual browser background.
 a,b,c,d=rect(btn[0]-1,btn[1]-1,btn[2]+1,btn[3]+1)
 fy=np.linspace(0.,1.,d-b,dtype='f')[:,None,None]
 fill=browser[b-2:b-1,a:c].astype('f')*(1.-fy)+browser[d+2:d+3,a:c]*fy
 browser[b:d,a:c]=cv.GaussianBlur(fill,(0,0),2.5*s)
 travel=([0,.002,.012,.037,.085,.161,.267,.40,.535,.66,.766,.843,.898,.936,.961,.978,.989,.996,.999,1.] if opening else [0,.006,.024,.060,.120,.207,.32,.45,.577,.689,.778,.843,.892,.928,.954,.972,.984,.992,.997,.999,1.])
 u=travel[min(t,len(travel)-1)]
 if apple:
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
 else:
  out=np.empty_like(fr)
  off=round(w*(1.-u))
  lhs,rhs=(chat,browser) if opening else (browser,chat)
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
 # The ink and icons keep their point size as the field becomes the button.
 p=(curve((t-2)/18.) if opening else curve((t-1)/15.))
 if not opening:p=1.-p
 towhite=(curve(t/8.) if opening else 1.-curve((t-10)/10.))
 phase=(curve((t-18)/12.) if opening else 1.-curve((t-3)/10.))
 box=[mix(a,b,p) for a,b in zip(cb,btn)]
 if opening:
  box[1]-=22*math.sin(p*math.pi);box[3]-=22*math.sin(p*math.pi)
 else:
  drift=3.3*math.sin(np.pi*curve((t-14)/10.))
  box[1]+=drift;box[3]+=drift
 a,b,c,d=rect(*box);ww=c-a;hh=d-b
 # Fade the controls into the glass, then move the real letters independently.
 white=field.copy()
 white[:]=252
 bare=cv.morphologyEx(field,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(int(9*s)|1,)*2))
 # Preserve the original bubble until it starts moving. All letters then
 # travel together in the original layout; no double-rendered glyphs.
 ink=cv.addWeighted(field,1.-towhite,white,towhite,0)
 if opening:
  lx=round(46*s);rx=round(344*s)
  letter=field[:,lx:rx]
  strength=np.clip(1.-letter.max(2).astype('f')/235,0.,1.)[:,:,None]
  row=np.arange(len(letter))[:,None,None]/s
  xcol=np.linspace(0.,1.,len(letter[0]),dtype='f')[None,:,None]
  fade=np.clip((t-4-row*.094-3*xcol)/7.,0.,1.)
  fade*=fade*(3.-2.*fade)
  normal=cv.addWeighted(bare[:,lx:rx],1.-towhite,white[:,lx:rx],towhite,0)
  ink[:,lx:rx]=normal*(1.-strength*(1.-fade))
 paper=np.full((hh,ww,3),252,'uint8')
 dx=(ww-ink.shape[1])//2
 dy=round((hh-ink.shape[0])*(.5 if opening else .26))
 if opening:dy-=round(s*3*curve((t-3)/11.))
 paper[:]=cv.warpAffine(ink,np.float32([[1.,0.,dx],[0.,1.,dy]]),(ww,hh),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
 if phase>0:
  yy,xx=np.ogrid[:hh,:ww]
  # Orange contracts at the optical centre before the native controls arrive.
  cover=np.clip(.5+(phase*(ww*.5+6*s)-np.abs(xx+.5-ww/2.)-5*s*((yy+.5)/hh-.5)**2)/s,0,1)
  col=cv.resize(cta,(ww,hh),interpolation=cv.INTER_CUBIC)
  paper[:]=np.uint8(paper+(col.astype('f')-paper)*cover[...,None]+.5)
 paste(paper,box,mix(20 if apple else 22,16,p))
 return out
