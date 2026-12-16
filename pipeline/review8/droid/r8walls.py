"""Phone glass, caption and picker continuity on the compact 402dp viewport."""
import cv2 as cv,numpy as np
from walls6 import lift,ease,caption
from functools import lru_cache

def composite(back,front,alpha):
 if isinstance(alpha,np.ndarray):alpha=alpha[...,None]
 back[:]=np.uint8(np.clip(back+(front.astype('f')-back)*alpha+.5,0.,255.))

def tint_header(self,f,amount=1.):
 q=f[:107]
 m=cv.resize(q,(67,12),interpolation=cv.INTER_AREA)
 m=cv.morphologyEx(m,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(7,7)))
 blur=cv.resize(cv.GaussianBlur(m,(11,11),2.6),(780,107),interpolation=cv.INTER_CUBIC)
 blur[:76]=np.uint8(blur[:76]*self.still(319)[:76].astype('f')/255+.5)
 alpha=amount*np.clip((107.-np.arange(107,dtype='f'))/15.,0.,1.)[:,None]
 composite(q,blur,alpha)

@lru_cache(1)
def overlay_colors(self):
 # On this Android build, the wallpaper preview switches only the font
 # to white while retaining a bright green balloon. Recover the actual
 # day lettering and clock from the same static rows. Each palette
 # comes from the corresponding manual preview, sampled in sRGB.
 x0,y0=359,685
 box=np.s_[y0:764,x0:777]
 dark=self.still(432)[box]
 light=self.still(319)[box]
 green=dark[:,:,1].astype('f')
 border=(green>220).astype('u1')
 outline=max(cv.findContours(border,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_NONE)[0],key=cv.contourArea)
 support=cv.drawContours(np.zeros_like(border),[outline],-1,1,-1)
 outside=cv.erode(green,np.ones((5,5),'u1'))
 coverage=np.clip((green-outside)/np.maximum(255.-outside,1.),0.,1.)
 core=cv.erode(support,np.ones((3,3),'u1'))
 coverage=np.maximum(core,coverage*cv.dilate(support,np.ones((3,3),'u1')))
 coverage[support.astype(bool)&(green>252.)]=1.
 y,x=np.ogrid[y0:764,x0:777]
 text=np.clip((254.-light[:,:,1].astype('f'))/254.,0.,1.)*((x>=388)&(x<645)&(y>=697)&(y<741))
 time=np.clip((253.-green)/120.,0.,1.)*((x>=645)&(x<710)&(y>=720)&(y<748))
 checks=np.clip((253.-green)/45.,0.,1.)*((x>=710)&(x<750)&(y>=720)&(y<748))
 body=np.array([89.,120.,233.],'f')
 night=body+(255.-body)*(text+.90*time+checks)[...,None]
 body=np.array([238.,255.,221.],'f')
 stamp=np.array([98.,173.,89.],'f')
 day=body*(1.-text[...,None])+(stamp-body)*(time+checks)[...,None]
 source=np.array([224.,255.,200.],'f')
 return box,coverage[...,None],day,night,source

def preview_bubble(self,i,f):
 box,coverage,day,night,source=overlay_colors(self)
 tint=night if i>=347 else day
 a=f[box]
 # Keep the actual photograph under the subpixel edge as the slider moves.
 changed=a.astype('f')+(tint-source)*coverage
 a[:]=np.clip(.5+np.where(coverage>=.995,tint,changed),0,255).astype('u1')

def preview(self,i,f):
 light=self.still(319)
 # The slider snaps its integer label to the nearest percent. Ease the
 # change of wallpaper brightness into each drag without retiming the label.
 if 376<=i<=380 or 435<=i<=439:
  base=376 if i<400 else 435
  a,b=self.still(base),self.still(base+4)
  t=ease((i-base)/4.)
  v=cv.addWeighted(a,1-t,b,t,0)
  v[222:330,192:586]=f[222:330,192:586]
  f=v
 # The system clock is pinned to the glass even while the preview slides.
 # The brightness transition replaced the glyphs as well as the photo.
 # Restore their native day colour after the two slider interpolations.
 if 289<=i<=603:preview_bubble(self,i,f)
 if 347<=i<=603:
  mask=np.clip((250.-light[:77].astype('f'))/166.,0.,1.)
  strength=ease((i-347)/4.)*(1.-ease((i-603)/6.))
  f[:77]=np.uint8(np.clip(f[:77]+225.*mask*strength+.5,0.,255.))
 if 289<=i<604:
  r=np.s_[551:595,132:648]
  tile=f[r]
  field=cv.resize(tile,(52,5),interpolation=cv.INTER_AREA)
  field=cv.erode(field,np.ones((3,3),'u1'))
  field=cv.resize(cv.GaussianBlur(field,(13,5),3.),(516,44),interpolation=cv.INTER_CUBIC)
  text=title_ink(self)
  ink=field.astype('f')*.71
  plate=ink+(255.-ink)*text[...,None]
  y,x=np.ogrid[:44,:516]
  m=np.clip(21.-np.hypot(y+.5-22,np.maximum(abs(x+.5-258.)-236.,0.)),0,1)
  composite(tile,plate,m*ease((i-290)/5.)*(1-ease((i-602)/3.)))
 return f

def letters(im):
 # Extract the antialiased white ink from a native service message.
 s=im.min(2).astype('f')
 low=cv.morphologyEx(s,cv.MORPH_OPEN,cv.getStructuringElement(cv.MORPH_ELLIPSE,(9,9)))
 alpha=np.clip((s-low)/(255.01-low),0.,1.)
 return alpha*np.clip((s-137.)/36.,0.,1.)

@lru_cache(1)
def title_ink(self):
 return letters(self.still(432)[551:595,132:648])

@lru_cache(1)
def geometry(self):
 y,x=np.ogrid[:339,:418];x=x.astype('f')+.5;y=y.astype('f')+.5
 dx=np.maximum(np.abs(x-209.)-170.,0.)
 dy=np.maximum(np.abs(y-169.5)-130.5,0.)
 edge=39.-np.hypot(dx,dy)
 distance=np.hypot(x-209.,y-106.7)
 shade=np.clip(edge-1.,0,1)*np.clip((distance-74.5)/2.,0,1)
 region=(x>=59)&(x<358)&(y>=209)&(y<281)
 text=letters(self.still(681)[704:1043,181:599])*region
 mask=((distance>78.)&(edge>3)&~region).astype('f')
 return shade,mask,text

def surface(self,tile):
 shade,mask,text=geometry(self)
 # Filter only the material under the label. The photo, type and live
 # ring never take part in the blur kernel.
 def small(x):return cv.resize(x,(43,35),interpolation=cv.INTER_AREA)
 sample=small(np.dstack((tile.astype('f')*mask[...,None],mask)))
 sample=cv.GaussianBlur(sample,(39,39),6.4)
 b=sample[:,:,:3]/np.maximum(.001,sample[:,:,3:])
 back=cv.resize(b,(418,339),interpolation=cv.INTER_CUBIC)*.83
 return back+(255.-back)*text[...,None]

@lru_cache(1)
def rest(self):
 r=self.still(716)[395:734,181:599]
 return r,surface(self,r)

def finish_wall(self,i,f):
 if 644<=i<651:
  r=np.s_[900:998,230:549]
  text=self.still(644)[r].astype('f')
  f[r]=np.uint8(text*(1.-ease((i-645)/5.))+.5)
  return
 if not 651<=i<=849:return
 y=704
 if 691<=i<715 or i>836:
  match=cv.matchTemplate(f[:,349:434,1],self.still(681)[764:833,349:434,1],cv.TM_CCOEFF_NORMED)
  if match.max()<.69:return
  y=int(match.argmax())-60
 elif i>=715:y=395
 if y<0 or y>1062:return
 top=max(0,min(339,1065-y))
 area=f[y:y+top,181:599]
 shade=geometry(self)[0][:top].copy()
 if y==395 and i>=715:
  orig,surf=rest(self)
  # Keep the actual heart effect above the material throughout the send.
  diff=np.max(cv.absdiff(area,orig[:top]),axis=2)
  shade*=np.clip((23.-diff.astype('f'))/16.,0.,1.)
 else:
  q=area if top==339 else cv.copyMakeBorder(area,0,339-top,0,0,cv.BORDER_REPLICATE)
  surf=surface(self,q)
 if top<339:shade*=np.clip((top-np.arange(top,dtype='f'))/24.,0.,1.)[:,None]
 if i<=664:
  opaque=self.still(644)[704:1043,181:599].copy()
  opaque[196:294,49:368]=0
  composite(opaque,surf,ease((i-651)/13.))
  surf=opaque
 composite(area,surf[:top],shade)

def fix(self,i,f):
 self.prefetch([138,141,144,681,694,697,701,841,842,843,844,845,846,847,848,850,859,150,154,162,241,276,173,185,192,0,149,212,213,228,236,298,319,376,380,435,439,432,511,600,612,644,681,716])
 if 142<=i<=192:theme_picker(self,i,f)
 if 136<=i<=147:
  v=ease((i-136.)/11.)
  f[:716]=cv.addWeighted(self.still(138)[:716],1.-v,self.still(144)[:716],v,0.)
 if i<242:tint_header(self,f)
 if 99<=i<=138:
  # The real, populated theme list replaces empty warmup cells, from
  # the first revealed row. Keep the frame's moving wallpaper behind it.
  y=max(716,round(712.+454.*np.exp(-(i-98)*.267)))
  f=lift(f,self.still(236),y*402/780,716.*402/780)
 if 139<=i<=149:caption(f,self.still(236),self.still(149),(i-139)/10.)
 if 212<i<228:
  # The native picker snaps back by 462 pixels before playing the final
  # scroll. Reopen the cropped strip to turn the snap into one gesture.
  tile=np.s_[805:1032]
  observed=[613,151,151,148,122,99,85,65,50,41,30,18,13,7,3,1,0][i-212]
  target=[613,607,588,555,510,456,395,330,265,205,151,104,65,35,15,4,0][i-212]
  extra=target-observed
  old=self.still(212)[tile]
  pad=np.hstack([f[tile],old[:,167+observed:]])
  f[tile]=pad[:,extra:extra+780]
 if 212<=i<=223:caption(f,self.still(213),self.still(228),(i-212)/11.)
 if 242<=i<=295:return present(self,i)
 if 330<=i<=341:
  composite(f[175:320],self.still(298)[175:320],ease((i-330)/8.))
 if 342<=i<=369:
  day,night=daynight(self)
  # Start a circular theme reveal at the tapped moon. This keeps the
  # status bar readable and clears the tooltip before Dimming arrives.
  u=(i-342)/27.
  radius=1310.*(u*u*(3.-2.*u))
  # Keep the circular edge tight. A broad dissolve would briefly
  # match both message captions to their changing backgrounds.
  phase=np.clip((radius-distance()+3.)/6.,0.,1.)
  f=day.copy()
  composite(f,night,phase*phase*(3.-2.*phase))
 elif 289<=i<=603:f=preview(self,i,f)
 if 604<=i<618:
  # Pop the preview over the already running native progress animation.
  # Keep texts on different pages separated by a single moving edge.
  f=self.still(612).copy() if i<=612 else f
  tint_header(self,f)
  return leave(self,i,f)
 if i>=618:tint_header(self,f)
 finish_wall(self,i,f)
 if 838<=i<852:f=close_chat(self,i,f)
 if 852<=i<869:f=edge_out(self,i,f)
 if i>846:
  q=f[1081:]
  composite(q,self.still(0)[1081:],ease((i-846)/13.))
  if i>=861:
   ref=self.still(0).copy()
   tint_header(self,ref)
   composite(f,ref,ease((i-861)/8.))
 return f

@lru_cache(1)
def daynight(self):
 return preview(self,298,self.still(298).copy()),preview(self,376,self.still(376).copy())

@lru_cache(1)
def distance():
 y,x=np.ogrid[:1170,:780]
 return np.hypot(x-733,y-155).astype('f')

@lru_cache(1)
def preview_layer(self):
 return preview(self,600,self.still(600).copy())

def leave(self,i,f):
 t=(i-603.)/15.
 left=round(780.*ease(t))
 src=preview_layer(self)
 status=f[:80].copy()
 y,x=np.ogrid[:1170,:780]
 shadow=np.exp(-abs(left-x).astype('f')/24.)
 scale=(1.-.17*(1.-t)-.18*shadow)
 f[:]=np.uint8(.5+f*scale[...,None])
 hold=np.minimum(y+.5,1170-y-.5)
 edge=np.hypot(np.maximum(0.,left+28.-x-.5),np.maximum(0.,28.-hold))
 mask=np.clip(28.5-edge,0.,1.).astype('f')
 moving=src[:,:780-left]
 composite(f[:,left:],moving,mask[:,left:])
 # Clock remains in device coordinates while its palette follows the sheet.
 z=f[:80]
 floor=src[:80,388:389].astype('f')
 glyph=src[:80].astype('f')-floor
 composite(z,status*(1.-mask[:80,...,None])+mask[:80,...,None]*(floor+glyph),1.)
 return f

def theme_picker(self,i,f):
 # The wallpaper and the scroll are asynchronous in Android. The bubble
 # geometry does not change between the four previews. Soften just that
 # colour transition, using the native backgrounds on either side.
 for start,end,left,right in ((148,155,150,154),(156,163,154,162),(166,174,162,173),(183,192,173,192)):
  if start<=i<=end:
   v=ease((i-start)/(end-start))
   f[:749]=cv.addWeighted(self.still(left)[:749],1.-v,self.still(right)[:749],v,0.)
   break
 if i>=185:return
 # X offsets of the real tiles, registered at 60 Hz. The native touch
 # stalled one frame in the middle. Re-time the strip in image space so
 # no emojis, selections or underlying labels need to be recreated.
 measured=[0,18,40,61,71,82,105,110,124,140,140,158,173,198,216,237,251,261,271,296,316,330,342,361,387,397,411,419,424,445,466,489,506,518,537,551,563,573,584,591,599,604,609,611,613]
 n=i-141;obs=measured[n]
 speed=613./36.5
 if n<4:s=speed*n*n/8.
 elif n<=33:s=speed*(n-2.)
 else:s=613.-speed*(44.-n)**2/22.
 r=np.s_[805:1032]
 pad=np.hstack([self.still(141)[r][:,:obs],f[r],self.still(185)[r][:,167+obs:]])
 # Subpixel position for the complete row including both clipped end tiles.
 f[r]=cv.warpAffine(pad,np.float32([[1,0,-s],[0,1,0]]),(780,227),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)

@lru_cache(1)
def gallery(self):
 # Use the actual gallery chrome. The original bottom bar masks the last
 # 24 pixels of the third row. Restore them from the same three photos.
 import os
 from pathlib import Path
 path=Path(os.environ["PW"])/'pipeline/review5-android/clips/wallpapers/assets/gallery'
 p=self.still(276)
 a=self.still(319).copy()
 a[:93]=self.still(319)[:93]
 a[93:1038]=p[133:1078]
 a[1038:1065]=251
 for j,name in enumerate(('07-tunnel.jpg','08-cake.jpg','09-lifeguard.jpg')):
  asset=cv.cvtColor(cv.imread(str(path/name)),cv.COLOR_BGR2RGB)
  photo=cv.resize(asset,(258,258),interpolation=cv.INTER_CUBIC)
  x=j*261
  buf=a[804:1062,x:x+258]
  alpha=np.clip((np.arange(258)-211.)/21.,0.,1.)
  composite(buf,photo,np.broadcast_to(alpha[:,None],buf.shape[:2]))
 a[1062:1080]=p[1080:1098]
 a[1080:]=p[1080:]
 return a

def present(self,i):
 box=gallery(self)
 if i<=267:
  # The Gallery title is attached to the sheet from its first visible
  # frame. No temporary placeholder can shine through the new title.
  base=self.still(241).copy()
  tint_header(self,base)
  t=min(1.,max(0.,(i-242.)/20.))
  progress=t*t*(3.-2.*t)
  y=round(1170.-1182.*progress+12.*ease((i-262.)/5.))
  if y>=1170:return base
  y0=max(0,y);ib=0 if y>=0 else -y
  paint=box.copy()
  paint[:84]=paint[84:85]
  out=cv.convertScaleAbs(base,alpha=1.-.105*progress)
  h=min(1170-y0,1170-ib)
  out[y0:y0+h]=paint[ib:ib+h]
  if y<0:out[y0+h:]=paint[-1:]
  # Anchor the status in device space, including through the overshoot.
  s=ease((i-257)/3.)
  out[:84]=cv.addWeighted(base[:84],1.-s,box[:84],s,0.)
  return out
 if i<=281:return box.copy()
 # The full preview enters from the side. Only one control title is
 # visible on either page, even in the middle of the push.
 t=ease((i-281.)/14.)
 left=round(780.*(1.-t))
 page=preview(self,298,self.still(298).copy())
 if not left:return page
 out=box.copy()
 y,x=np.ogrid[:1170,:780]
 out[:]=np.uint8(.5+out*(1.-.12*t-.15*np.exp(-abs(left-x).astype('f')/27.))[...,None])
 v=np.minimum(y+.5,1170-y-.5)
 edge=np.hypot(np.maximum(0.,left+26.-x-.5),np.maximum(0.,26.-v))
 mask=np.clip(26.5-edge,0.,1.).astype('f')
 composite(out[:,left:],page[:,:780-left],mask[:,left:])
 out[:84]=cv.addWeighted(box[:84],1-t,page[:84],t,0.)
 return out

@lru_cache(1)
def eiffel(self):
 # Uncovered strips on successive exposures recover the stationary
 # background under the message, the sticker and the reaction.
 bg=self.still(841).copy()
 bg[205:333,470:]=self.still(681)[205:333,470:]
 bg[205:225,305:470]=self.still(843)[225:226,305:470]
 bg[225:333,305:470]=self.still(843)[225:333,305:470]
 for i,a,b in [(845,385,452),(846,463,534),(847,534,554),(843,579,648),(844,648,717),(845,717,745)]:
  bg[a:b,142:625]=self.still(i)[a:b,142:625]
 bg[452:463,142:482]=self.still(845)[452:463,142:482]
 bg[440:463,482:625]=self.still(846)[440:463,482:625]
 bg[554:579,142:625]=self.still(848)[554:579,142:625]
 bg[743:949,:268]=self.still(848)[743:949,:268]
 bg[949:1001,:268]=self.still(850)[949:1001,:268]
 bg[200:205]=bg[205:206]
 return bg

def lift_pose(out,src,bg,x1,x2,a,b,shift):
 upper=max(200,a,200-shift);lower=min(1067,b,1067-shift)
 if lower<=upper:return
 roi=np.s_[upper:lower,x1:x2]
 obj=src[roi]
 mask=np.clip((np.max(cv.absdiff(obj,bg[roi]),axis=2).astype('f')-7.)/20.,0.,1.)
 mask=cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((7,7),'u1'))
 for h in cv.findContours((mask>.55).astype('u1'),cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]:
  if cv.contourArea(h)>90.:cv.drawContours(mask,[h],0,1.,-1)
 composite(out[upper+shift:lower+shift,x1:x2],obj,mask)

def close_chat(self,i,f):
 # Restore the first few slow frames of the scroll before accelerating.
 # Track the live sticker and the service message on a common vertical
 # axis. Their wallpaper and the contact header remain in phone space.
 raw=[0,0,0,0,130,261,329,408,502,522,566,588,618,629,647]
 goal=[7,28,64,116,181,253,328,401,465,517,558,591,616,634,647]
 cur=raw[i-838];target=goal[i-838];dy=target-cur
 if not dy:return f
 bg=eiffel(self)
 out=f.copy()
 out[200:1068]=bg[200:1068]
 # The first fully exposed top of the animated sticker supplies just
 # the part which had been behind the contact bar on an earlier frame.
 if i<=840:lift_pose(out,self.still(842),bg,335,772,205,506,target-130)
 elif i<=843:lift_pose(out,self.still(843),bg,330,772,307,638,target-261)
 else:lift_pose(out,f,bg,331,772,cur+4,cur+383,dy)
 # Bring in the real chat from above. The card follows the two messages.
 if target>214:
  src=self.still(859)
  a=200+667-target
  if a<624:
   count=624-a
   y,x=np.ogrid[a:624,:780]
   radius=32.5
   alpha=np.zeros((count,780),'f')
   for l,r,u,v,right in [(21,685,-60,470,False),(276,759,482,547,True),(21,465,558,623,False)]:
    dx=np.maximum(0.,np.maximum(l+radius-x-.5,x+.5-r+radius))
    dy0=np.maximum(0.,np.maximum(u+radius-y-.5,y+.5-v+radius))
    m=np.clip(radius+.6-np.hypot(dx,dy0),0.,1.)
    q=(r-x-.5) if right else (x+.5-l)
    tail=(q>=-13)&(q<38)&(y>=v-32)&(y<v)
    m[tail]=np.maximum(m[tail],np.clip((src[a:624,:,1][tail].astype('f')-233.)/19.,0.,1.))
    alpha=np.maximum(alpha,m)
   composite(out[200:200+count],src[a:624],alpha)
 # Preserve the actual blurred native service message, moving the
 # material and its label together. The heart below remains animated.
 k=395+target
 h=min(339,1068-k)
 if h>0:
  tile=bg[k:k+h,181:599]
  full=cv.copyMakeBorder(tile,0,339-h,0,0,cv.BORDER_REPLICATE)
  fresh=surface(self,full)
  panel=self.still(716)[395:734,181:599].copy()
  composite(panel,fresh,geometry(self)[0])
  y,x=np.ogrid[:h,:418]
  r=39.-np.hypot(np.maximum(0.,abs(x+.5-209.)-170),np.maximum(0.,abs(y+.5-169.5)-130.5))
  decay=1.-ease((target-591.)/63.)
  composite(out[k:k+h,181:599],panel[:h],np.clip(r+.5,0.,1.)*decay)
 if cur<315:lift_pose(out,f,bg,0,235,cur+755,cur+1055,dy)
 return out


def edge_out(self,i,f):
 # The card has scrolled beneath the composer. The clean exposed margin
 # blends back to the initial chat, never through a black placeholder.
 bg=eiffel(self)[1036:1068]
 t=ease((i-848.)/14.)
 f[1036:1068]=cv.addWeighted(bg,1.-t,self.still(0)[1036:1068],t,0.)
 return f
