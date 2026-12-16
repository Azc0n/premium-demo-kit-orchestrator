from paths import *
from functools import lru_cache
@lru_cache(maxsize=14)
def mask(w,h,r):
 if r<=0:return np.ones((h,w),"f")
 y,x=np.ogrid[:h,:w]
 dy=np.maximum(r-y,0).astype('f')**2
 dx=np.maximum(r-np.minimum(x,w-1-x),0).astype('f')**2
 return np.clip(r+.5-np.sqrt(dx+dy),0,1)
def curve(t):return min(max(t,0.),1.)**2*(3-2*min(max(t,0.),1.))
def emit(canvas,src,x0,x1,y0,y1,z0,z1,r,d):
 h,w=canvas.shape[:2]; l=max(0,int(x0));b=min(w,int(math.ceil(x1)))
 if b-l<1:return
 hh=src.shape[0]
 dst=np.float32([[x0-l,y0],[x1-l,y1],[x1-l,y1+z1*hh],[x0-l,y0+z0*hh]])
 m=cv.getPerspectiveTransform(np.float32([[0,0],[w,0],[w,hh],[0,hh]]),dst)
 size=b-l,h
 # Integrate detail along the compressed direction as the face turns edge on.
 # This stops thin lines alternating bright/dark inside the rotating display.
 shrink=(x1-x0)/w
 if 0<shrink<.94:
  sx=min(14.,.44*(1/(shrink*shrink)-1)**.5)
  sy=max(.01,.42*max(0.,1/(min(z0,z1)**2)-1)**.5)
  if sx>.22:
   src=cv.sepFilter2D(src,-1,cv.getGaussianKernel(2*math.ceil(2.75*sx)+1,sx),cv.getGaussianKernel(2*math.ceil(2.75*sy)+1,sy))
 out=cv.warpPerspective(src,m,size,flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 alpha=cv.warpPerspective(mask(w,hh,r),m,size,borderMode=cv.BORDER_CONSTANT)
 if d<.999:out=cv.convertScaleAbs(out,alpha=d)
 roi=canvas[:,l:b]
 cv.copyTo(out,(alpha>=.999).astype('uint8'),roi)
 q=(alpha>.001)&(alpha<.999)
 roi[q]=np.uint8(roi[q]+(out[q].astype('f')-roi[q])*alpha[q,None]+.5)
# Projection measured in a 400-wide viewport. Track the shared edge, angle of
# the far side, and exposure separately. Both original screens stay legible.
travel=[0,.18,.72,2.06,4.24,7.33,11.21,16.36,22.74,30.95,41.5,55.25,73.5,99.6,139.55,200]
rise=[0,.15,.64,1.56,3,5,7.25,10.1,13.9,18.1,23.9,30.6,39.35,50.1,64.5,81.8]
class Edit:
 def __init__(self,src,geo,k,pl):
  self.src=src;self.crop=geo.crop;self.key=k;self.pl=pl
  self.ios=pl=='iOS';self.r=46 if self.ios else 26
 @lru_cache(maxsize=12)
 def still(self,f):return self.src.frame(self.crop,f)
 @lru_cache(maxsize=10)
 def tall(self,i):
  from extend import flong
  tag='C' if 90<i<180 or 420<=i<960 else 'S'
  return flong(self,tag,i,self.still(i))
 def cube(self,i,fr):
  a=next((j for j in [60,180,390,960] if 0<=i-j<30),None)
  if a is None:return fr
  forward=a in (60,390)
  t=i-a if forward else 30-(i-a)
  left=self.tall(a-1 if forward else (0 if a==960 else a+31))
  right=self.tall(a+31 if forward else a-1)
  h,w=fr.shape[:2];s=w/400
  dest=np.zeros_like(fr)
  t0=min(15, t, 30-t)
  dx=travel[t0];far=rise[t0]
  left_primary=t<=15
  xp=(400.-dx if left_primary else dx)*s
  level=far/81.8
  # Perspective camera centred below the crop, so the phone continues past
  # the lower viewport boundary during the turn.
  slope=far*1.51/max(1.,400-dx)
  theta=math.atan(slope/.60)
  other=max(.02,math.pi/2-theta)
  radius=round(self.r*s*curve(t0/6)*(1-.92*curve((t0-5)/8)))
  for j,(side,img) in enumerate([(-1,left),(1,right)]):
   primary=(side<0)==left_primary
   angle=theta if primary else other
   width=w*math.cos(angle)/(1+.56*math.sin(angle))
   width=max(width,(w-xp if side>0 else xp)+.15)
   if width<.9:continue
   depth=1/(1+.56*math.sin(angle))
   y=far*s*width/max(1,(400-dx)*s) if primary else (1-depth)*w*1.06
   if primary:depth=1-y/(w*1.065)
   bright=1-.36*(1-math.cos(angle))-.15*math.sin(angle)**2
   if side<0:emit(dest,img,xp-width,xp,y,0,depth,1.,radius,bright)
   else:emit(dest,img,xp,xp+width,0,y,1.,depth,radius,bright)
  return dest
 def swap(self,i,fr):
  if 449<=i<=481:
   j=i-449
   under=self.still(448)
   above=self.still(482)
   if self.ios:
    y=[600,600,596,574,534,481,425,369,315,268,227,195,168,144,124,106,90,76,63,52,43,35,28,21,16,12,8,5,3,1.5,.6,.1,0][j]
    gap=[0,0,3,9,17,25,31,36,40,43,46,48,50,52,53,54,55,56,57,58,59,56,48,41,32,24,17,11,6,3,1,.3,0][j]
   else:
    y=[600,600,600,594,552,476,376,287,220,173,139,113,93,76,63,52,43,35,29,23,19,15,12,9,7,5,3,2,1,.5,.1,0,0][j]
    gap=[0,0,.4,2,5,12,24,38,45,48,51,52,54,55,56,54,46,39,32,25,19,13,9,6,4,3,2,1,.4,0,0,0,0][j]
   opacity=curve((22-j)/4) if self.ios else curve((17-j)/4)
   entering=True
   shade=curve(min(j/8,(32-j)/11))
   if j==0:return under.copy()
  elif 951<=i<=988:
   j=i-960
   under=self.still(0);above=self.still(950 if self.ios else 958)
   if j<=0:return above.copy() if self.ios or i>958 else fr
   if self.ios:
    y=[0,.8,3,9,16,27,42,60,83,111,146,188,238,298,365,437,509,580,634][min(j,18)]
    gap=[61,61,61,61,61,61,61,56,54,52,50,47,44,40,36,30,25,20,16,13,10,7,5,4,3,2,1,.4,0][j]
   else:
    y=[0,13,47,107,199,319,453,600][min(j,7)]
    gap=[61,61,60,54,49,36,22,16,12,10,8,7,6,5,4,3.5,3,2.5,2,1.5,1,.9,.7,.5,.4,.3,.2,.1,0][j]
   opacity=curve((j-3)/4)
   entering=False
   shade=gap/61
  else:return fr
  h,w=fr.shape[:2]; s=w/400.; c=np.zeros_like(fr)
  orig=above
  above,under=self.clean(entering)
  fade=curve((y-1)/58.)
  if not self.ios and not entering:
   above=above.copy()
   above[:round(.060*w)]=np.median(orig[:round(.060*w)],axis=1,keepdims=True)
  if fade<1:above=cv.addWeighted(above,fade,orig,1-fade,0)
  if not entering and gap<16:
   envelope=curve(gap/16.)
   under=cv.addWeighted(under,envelope,self.still(0),1-envelope,0)
  if entering and gap<18 and j<6:
   envelope=curve(gap/18.)
   under=cv.addWeighted(under,envelope,self.still(448),1-envelope,0)
  if y<=.01:return orig.copy()
  if gap<=.02 and y>600:return under.copy()
  scale=1.-gap*.00126
  l=w*(1.-scale)/2
  r=round(self.r*s)
  # Backing card keeps its header inset. Extend only the last few rows
  # when scaling a screen that was already cropped to the viewport.
  y2=gap*s
  emit(c,under,l,w-l,y2,y2,scale,scale,max(1,int(r*.39)),1-.44*shade)
  if y>=600:return c
  ty=y*s
  r=round(self.r*s*curve(y/10.))
  emit(c,above,0,w,ty,ty,1.,1.,r,1)
  return c
 @lru_cache(maxsize=2)
 def clean(self,entering):
  under=self.still(448 if entering else 0).copy()
  above=self.still(482 if entering else (950 if self.ios else 958)).copy()
  h,w=above.shape[:2]
  cut=int(w*(.139 if self.ios else .060))
  # Clear the clock from the back card before it leaves the top edge.
  a=np.median(under[:cut],axis=1,keepdims=True)
  under[:cut]=a
  if self.ios:
   # On iOS derive the exact clock, signal and sensor matte from the flat
   # settings header. Fill only glyphs with adjacent captured texture.
   raw=self.still(448 if entering else 0)[:cut]
   holes=cv.dilate((np.min(raw.astype('f')-a.astype('f'),axis=2)<-10).astype('uint8'),np.ones((5,5),'uint8'))
  else:
   holes=np.zeros((cut,w),'uint8')
   holes[:,int(w*.012):int(w*.18)]=1;holes[:,int(w*.81):int(w*.994)]=1
  box=above[:cut]
  clean=box.copy()
  mask=1.-holes.astype('f')
  for sigma in [4,11,25,44]:
   coverage=cv.GaussianBlur(mask,(0,0),sigma)
   for u in range(3):
    a=cv.GaussianBlur(box[:,:,u].astype('f')*mask,(0,0),sigma)/np.maximum(coverage,.0001)
    clean[:,:,u]=np.where((coverage>=.025)&(mask==0),np.uint8(np.clip(a+.5,0,255)),clean[:,:,u])
   mask=np.maximum(mask,(coverage>=.025).astype('f'));box=clean
  above[:cut]=clean
  return above,under
 @lru_cache(maxsize=4)
 def legacy_source(self,idx):
  from extend import flong
  if self.ios:
   src,match=[(386,386),(106,438),(235,567),(0,0)][idx]
  else:
   src,match=[(379,379),(60,436),(60,436),(0,0)][idx]
  return flong(self,'ABBA'[idx],src,self.still(match))
 def legacy(self,i,fr):
  if 380<=i<=437:
   f=i-387;phase=0
  elif 565<=i<=618:
   f=i-567;phase=1
  else:return fr
  idx=phase*2+int(f>=17)
  src=self.legacy_source(idx)
  h,w=fr.shape[:2]
  if f<=0 or f>=50:return src[:h].copy()
  a=np.array(json.loads((V/'flip.json').read_text()))
  # Smooth digitisation noise in the edge trace separately for each face.
  L,R=(2,16) if f<17 else (17,49)
  p=np.clip(np.arange(f-2,f+3),L,R)
  x0,x1,y0,y1=np.average(a[p],axis=0,weights=[.06,.24,.4,.24,.06]) if f not in [16,17] else a[f]
  if phase:x0,x1,y0,y1=400-x1,400-x0,y1,y0
  s=w/400.
  c=np.zeros_like(fr)
  radius=round(self.r*s*curve(min(f,50-f)/2.9))
  brightness=1.-.09*(1-(x1-x0)/400.)
  emit(c,src,x0*s,x1*s,y0*s,y1*s,1-y0/427.,1-y1/427.,radius,brightness)
  return c
 def call_return(self,i,fr):
  if i<1153:return fr
  settings=self.still(0)
  if i>1177:return settings.copy()
  # The back card rises out of the black surround as the live call
  # recedes. Delay the first few pixels until the participant list rests.
  j=i-1153
  y=[0,2,13,89,175,258,338,410,470,518,554,581,603,620][min(j,13)]
  c=np.zeros_like(fr);h,w=fr.shape[:2];s=w/400.
  above=self.still(1152).copy()
  # Keep clock and sensors in the device's coordinate system.
  above[:int(59*s)]=0
  lift=(1.-curve((j-1)/22.))**2.5
  gap=60.*lift; scale=1.-gap*.00132
  x=w*(1.-scale)/2.
  under=settings.copy()
  fade=curve((gap-.2)/29.)
  a=under[:int(56*s)]
  if gap>.1:
   a[:]=np.uint8(a*(1.-fade)+np.median(a,axis=1,keepdims=True)*fade+.5)
  emit(c,under,x,w-x,gap*s,gap*s,scale,scale,round(23*s*curve(gap/8.)),1.-.52*lift)
  if y<=600:
   emit(c,above,0,w,y*s,y*s,1.,1.,round(47*s),1.)
  u=curve((j-1)/4.)
  if u<1:
   # White status glyphs stay visible on the dark plate until the sheet has moved.
   box=self.still(1152)[:int(54*s)]
   c[:len(box)]=cv.addWeighted(box,1.-u,c[:len(box)],u,0)
  return c
 def gallery(self,i,fr):
  if not 31<=i<=58:return fr
  # Recorded positions of the top of the photo grid. Align the final
  # position to the new header and keep its true point size as it moves.
  y0=[600,557,478,406,345,294,252,217,187,162,141,124,109,98,88,81,76,72,70,69,69,69,69,69,69,69,69,69][i-31]
  j=i-31;h,w=fr.shape[:2];s=w/400.
  y=600.-(600.-y0)*521./531.
  if i<37:base=fr.copy()
  else:base=self.still(36).copy()
  ref=self.still(67)
  fade=curve((i-32)/13.)
  if fade>0:
   # Same chat, same header. Transfer only the change of exposure.
   base=cv.convertScaleAbs(base,alpha=1.-.285*fade)
   head=int(132*s)
   base[:head]=cv.addWeighted(ref[:head],fade,base[:head],1.-fade,0) if y<=75 else base[:head]
   for a,b in [(0,55),(55,78)]:
    if a>=78:break
    rc=np.s_[int(a*s):int(b*s)]
    base[rc]=cv.addWeighted(self.still(36)[rc],1.-fade,ref[rc],fade,0)
  if y>599:return base
  top=round(79*s)
  # Contact shadow under the moving sheet.
  b=min(h,round(y*s))
  z=np.arange(b,dtype='f')[:,None,None]
  off=max(0,b-round(14*s))
  base[off:b]=base[off:b]*(1.-.092*np.exp((z[off:]-b)/(4.5*s)))
  emit(base,ref[top:],0,w,s*y,s*y,1.,1.,round(42*s),1.)
  if j>=20:
   # Return the exact, settled sheet, down to its antialiased edge.
   u=curve((j-20)/6.)
   return cv.addWeighted(base,1-u,ref,u,0)
  return base
 def rich(self,i,fr):
  if not 120<=i<=146:return fr
  top=[389,377,352,320,280,239,203,172,147,127,111,98,87,80,74,70,67,65.6,64.7,64.4,64.6,64.8,65.,65.,65.,65.,65.][i-120]
  h,w=fr.shape[:2];s=w/400.
  end=65.;pro=curve((i-120)/7.)
  x=53*(1-pro)*s
  r=int((24+17*pro)*s)
  grow=curve((i-119)/5.)
  panel=self.still(150)[round(end*s):]
  c=fr.copy()
  def soften(src,amount):
   if amount<.32:return src
   n=round(amount*.6)+1
   if n>1:
    out=cv.resize(src,(src.shape[1]//n,src.shape[0]//n),interpolation=cv.INTER_AREA)
    out=cv.GaussianBlur(out,(0,0),amount/n)
    return cv.resize(out,(src.shape[1],src.shape[0]),interpolation=cv.INTER_LINEAR)
   return cv.GaussianBlur(src,(0,0),amount)
  sheet=panel.copy()
  # The bottom toolbar stays anchored to the edge of the keyboard.
  tail=round(70*s)
  sheet[-tail:]=np.median(sheet[-tail:,:,0])
  sheet=soften(sheet,6.*s*(1.-curve((i-124)/13.)))
  dim=1.-.55*(1.-curve((i-124)/11.))
  if dim<1:sheet=cv.addWeighted(sheet,dim,np.full_like(sheet,251),1-dim,0)
  emit(c,sheet,x,w,top*s,top*s,1.,1.,r,1.)
  u=curve((i-125)/11.)
  if u>.0001:
   bar=soften(panel[-tail:],(1-u)*4*s)
   c[-tail:]=cv.addWeighted(c[-tail:],1-u,bar,u,0)
  if grow<1:
   y0=int((min(383.,top)-6)*s)
   # Soft focus follows the rising edge without a horizontal cut in the glass.
   lower=soften(fr[y0:],3.2*s*grow)
   sub=c[y0:]
   ramp=np.clip((np.arange(len(sub),dtype='f')[:,None,None]+y0-374*s)/(20*s),0.,1.)
   ramp*=1.-grow
   sub[:]=np.uint8(sub+(lower.astype('f')-sub)*ramp+.5)
  if 120<=i<=138:
   # The original TGS is attached to the expanding button, above the editor.
   # Draw only those particles the incoming white sheet actually occludes.
   from tgscheck import layer
   fx=layer([72,73,74,75,76,77,78,79,80,81,82,83,84,85,86,87,88,89,90][i-120])[:,:354]
   region=c[978:1500,852:1206]
   coverage=fx[...,3:4].astype('f')*(grow/255.)
   region[:]=region+(fx[...,:3].astype('f')-region)*coverage+.5
  if i>=139:
   u=curve((i-139)/7.)
   return cv.addWeighted(c,1-u,fr,u,0)
  return c
 def return_chat(self,i,fr):
  # Receding chat floats off the right edge. Hold the final message before
  # the transition, ease the backing page out from underneath it.
  start=412 if self.ios else 422
  if i<start:return fr
  if i>=449:return self.still(0).copy()
  anchor=self.still(start-1)
  if i<423:return anchor.copy()
  h,w=fr.shape[:2]
  # Native navigation exit, with a shorter pickup and a longer spring tail.
  x=[0,.7,3,7,14,25,42,67,99,137,178,219,257,290,317,339,356,369,379,386.5,392,395.5,398,399.25,399.8,400][i-423]
  if x<=0:return anchor.copy()
  if x>=400:return self.still(0).copy()
  s=w/400.;u=x/400.
  base=self.still(0).copy();anchor=anchor.copy()
  strip=round(w*(.1325 if self.ios else .087))
  key=base[:strip].copy()
  matte=np.median(key,axis=1,keepdims=True)
  threshold=(np.min(key.astype('f')-matte,axis=2)<-8)
  holes=cv.dilate(threshold.astype('u1'),np.ones((5,5),'u1'))>0
  if not self.ios:
   holes[:,:round(.17*w)]=True
   holes[:,round(.8*w):]=True
  base[:strip]=np.uint8(matte)
  anchor[:strip][holes]=np.broadcast_to(np.median(anchor[:strip],axis=1,keepdims=True),key.shape)[holes].astype('uint8')
  a=np.float32([[1.,0.,-w*.14*(1.-u)],[0.,1.,0.]])
  bg=cv.warpAffine(base,a,(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
  bg=cv.convertScaleAbs(bg,alpha=.86+.14*u)
  edge=s*x
  off=max(0,round(edge-21*s));right=round(edge)
  if right>off:
   q=np.arange(off,right)[:,None]
   bg[:,off:right]=bg[:,off:right]*(1.-.17*np.exp((q-edge)/(6*s))*(1.-curve((u-.75)/.25)))
  emit(bg,anchor,edge,edge+w,0.,0.,1.,1.,round((30 if self.ios else 21)*s*curve(x/60.)),1.)
  # The operating system indicators remain attached to the screen glass.
  # Paint status glyphs once in screen coordinates using a matte
  # from the flat settings toolbar, retaining the moving glass behind.
  alpha=np.clip(1.-key.astype('f')/np.maximum(matte.astype('f'),1.),0.,1.)
  bg[:strip]=np.uint8(bg[:strip]*(1.-alpha)+.5)
  fade=curve(x/26.)
  if fade<1:
   bg[:strip]=cv.addWeighted(self.still(start-1)[:strip],1.-fade,bg[:strip],fade,0)
  return bg
 def language(self,i,fr):
  # Measure text inside each bubble, excluding the author's name, quote
  # and reaction bar. A single travelling band follows the reveal.
  entry=next(((a,b,peak) for a,b,peak in [(92,127,110),(300,330,315),(454,487,474)] if a<=i<=b),None)
  if entry is None:return fr
  a,b,peak=entry
  power=curve(min((i-a)/7.,(b-i)/8.))
  if power<.01:return fr
  t=(i-a)/(b-a)
  s=fr.shape[1]/402
  if a<150:
   # The gap between the first pair of posts is carried by the scrolling list.
   plate=cv.resize(fr,(402,603),interpolation=cv.INTER_AREA)
   row=(np.min(plate[:,27:323],2)>216).mean(1)
   idx=np.where(row[344:502]<.21)[0]
   gap=(344+idx[0]) if len(idx) else 464
   if gap<380 and i<116:gap=464
   areas=[(18,163,329,gap-40),(18,gap+8,329,603)]
  else:
   from textfx import boxes
   panels=boxes(cv.resize(fr,(402,603),interpolation=cv.INTER_AREA),True,False)
   if not panels:return fr
   areas=[(x+7,y+off,r-6,d-7) for (x,y,r,d),off in zip(panels,(23,64))]
  for x0,y0,x1,y1 in areas:
   if y1-y0<17:continue
   view=fr[round(y0*s):round(y1*s),round(x0*s):round(x1*s)]
   h,w=view.shape[:2]
   if h<=0:continue
   xx,yy=np.meshgrid(np.arange(w,dtype='f'),np.arange(h,dtype='f'))
   amp=min(18*s,h*.17)*power
   shift=(xx/w-.5)*2
   phase=math.tau*t
   wave=(.82*np.sin(phase+.68*shift+1.8*yy/h)+.28*shift)*amp
   soft=cv.GaussianBlur(view,(0,0),max(.3,s*(.5+power*2.5)),sigmaY=max(.3,s*(.2+power*1.45)))
   ink=cv.remap(soft,xx-7.*s*power*np.sin(phase+yy/h*5.),yy+wave,cv.INTER_LINEAR,borderMode=cv.BORDER_CONSTANT,borderValue=(255,255,255))
   rim=np.minimum(np.minimum(xx,w-1-xx),np.minimum(yy,h-1-yy))
   fade=(np.clip((rim+.4)/(s*2.25),0,1)*power)[...,None]
   view[:]=view+(ink.astype('f')-view)*fade+.5
  return fr
 def composer_to_link(self,i,fr):
  # Keep the actual three typed lines travelling above the descending sheet.
  # Measure each corner in points, independent from the live browser scroll.
  if not 211<=i<239:return fr
  h,w=fr.shape[:2];s=w/402.
  j=i-210
  x=8.5+17*curve(j/10.)
  top=[516,515,512,507,498,487,475,465,458,454,451,449.5,448.8,449.1,449.7,450.3,450.8,451][min(j,17)]
  height=[78,78,78,77,76,74,72,70,67,65,63,61,59,57,55.8,55,54.4,54][min(j,17)]
  a=round(x*s);b=w-a;e=round(top*s);f=round((top+height)*s)
  size=(b-a,f-e)
  # The outgoing native field moves below the camera during its first
  # three frames. Cover only that trailing piece with nearby chat wallpaper.
  if i<=214:
   y0=[523,544,581,605][j-1]
   if y0<603:
    y=round(y0*s)
    # Use the pattern immediately above the field, shifted with the page.
    z=round((y0-3)*s)
    fr[y:]=fr[2*z-h:2*z-y][::-1]
  original=self.still(209)
  src=original[round(516*s):round(594*s),round(8.5*s):w-round(8.5*s)]
  u=curve(j/6.)
  ground=src.copy()
  if u<1:
   # The letters keep their native advance during the field's expansion.
   # Reconstruct glass in the word area, including subpixel antialiasing.
   cleaned=cv.morphologyEx(src,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(23,23)))
   q=slice(round(8*s),round(72*s)),slice(round(8*s),round(306*s))
   ground[q]=cleaned[q]
  card=cv.resize(ground,size,interpolation=cv.INTER_AREA)
  paper=cv.addWeighted(card,1.-u,np.full_like(card,254),u,0)
  # Lift ink off the glass: the brightest RGB channel separates dark letters
  # from the translucent background without substituting any fonts.
  for n,(line0,line1) in enumerate([(526,546),(546,567),(567,586)]):
   glyph=original[round(line0*s):round(line1*s),round(17*s):round(312*s)]
   intensity=glyph.max(2).astype('f')
   strength=np.clip(1.-intensity/239.,0.,1.)
   power=curve((i-214-4*n)/8.)
   drift=curve((i-214)/10.)
   slide=curve((i-217-3*n)/10.)
   # Remove glyphs in reading order instead of dissolving whole lines.
   ink=1.-np.clip(power*1.18-.18*np.arange(strength.shape[1],dtype='f')[None,:]/strength.shape[1],0.,1.)
   strength*=ink
   y=round((10+n*20.-(11.+n*7.)*drift-7.*power)*s)
   ox=round((9+10*slide+9*drift)*s)
   left=max(0,ox);right=min(ox+glyph.shape[1],size[0]);up=max(0,y);down=min(size[1],y+glyph.shape[0])
   if right<=left or down<=up:continue
   clip=strength[up-y:down-y,left-ox:right-ox]
   roi=paper[up:down,left:right]
   roi[:]=np.uint8(roi*(1.-clip[:,:,None])+.5)
  card=paper
  Y,X=np.ogrid[:size[1],:size[0]]
  r=(20.-5.*curve(j/12.))*s
  dy=np.maximum(r-np.minimum(Y,size[1]-1-Y),0).astype('f')
  dx=np.maximum(r-np.minimum(X,size[0]-1-X),0).astype('f')
  alpha=np.clip(r+.5-np.hypot(dx,dy),0,1)
  if i>=225:
   # Reveal the live orange button and its already animating text.
   q=[0,.034,.10,.22,.36,.50,.62,.73,.815,.886,.936,.97,.987,1.][i-225]
   xdist=np.abs(X-(size[0]-1)/2)
   bias=((Y/size[1]-.5)**2)*15*s
   cover=np.clip((xdist+bias-q*(size[0]*.5+5*s))/(s*1.25)+.5,0,1)
   alpha*=cover
  roi=fr[e:f,a:b]
  roi[:]=np.uint8(roi+(card.astype('f')-roi)*alpha[...,None]+.5)
  return fr
 def editor_to_post(self,i,fr):
  # Table, title and body follow their own measured lines. The controller
  # disappears into the posted article without exposing a duplicate draft.
  if not 720<=i<=746:return fr
  prev=self.still(719)
  dest=self.still(765)
  h,w=dest.shape[:2]
  t=i-719
  pace=1-(1-min(1.,t/25.))**3.6
  xi=np.arange(w,dtype='f')[None,:]
  yi=np.arange(h,dtype='f')[:,None]
  s=w/402.
  def warp(img,key,old):
   y0=np.array([0,65,151,218,285,348,383,498,531,563,603],dtype='f')
   y1=np.array([0,36,105,158,223,312,347,462,510,563,603],dtype='f')
   locations=(y0*(1-pace)+y1*pace)*s
   mapped=np.interp(yi,locations,(y0 if old else y1)*s).astype('f')
   # A few points of drift at the leading edge keep the title on its baseline.
   dx=pace*6 if old else -(1.-pace)*6.
   weight=np.minimum(np.clip((yi/s-170)/105.,0.,1.),np.clip((548.-yi/s)/32.,0.,1.))
   xx=xi-dx*s*weight
   return cv.remap(img,xx,np.broadcast_to(mapped,xx.shape),cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
  first=warp(prev,t,True)
  last=warp(dest,t,False)
  depth=curve(t/4.)*curve((14.-t)/10.)
  # The incoming chat glass and buttons settle later than the article ink.
  header=np.clip((152*s-yi)/(80*s),0.,1.)
  footer=np.clip((yi-478*s)/(46*s),0.,1.)
  delay=np.maximum(header,footer)*4.
  ramp=np.clip((t-delay-.35)/8.,0.,1.)
  ramp=ramp*ramp*(3-2*ramp)
  if depth>.003:
   k=s*(1.95*depth+.08)
   def focus(image):
    return cv.GaussianBlur(image,(0,0),k)
   first=focus(first);last=focus(last)
  result=first.astype('f')+(last.astype('f')-first)*ramp[...,None]
  # Sensor island and clock stay sharp and don't drift vertically.
  t0=round(55*s)
  alpha=curve((t-2.)/9.)
  stable=cv.addWeighted(prev[:t0],1-alpha,dest[:t0],alpha,0)
  seam=np.clip((t0-yi[:t0])/(6*s),0.,1.)[...,None]
  result[:t0]=result[:t0]*(1-seam)+stable*seam
  return np.uint8(result+.5)
 def __call__(self,i,f):
  if self.ios and self.key=="more_upload":
   if 182<=i<=210:
    from filepager import fix
    return fix(self,i,f)
   from ziprow import fix
   return fix(self,i,f)
  if self.ios and self.key=="peer_colors":
   from peerfinish import fix
   return fix(self,i,f)
  if self.ios and self.key=="animated_userpics":
   from flight import fix
   return fix(self,i,f)
  if self.ios and self.key=="animated_emoji":
   if 144<=i<=168:
    from emojipage import fix
    return fix(self,i,f)
   from composer_strip import fix
   return fix(self,i,f)
  if self.key=="no_ads":
   from noads import fix
   return fix(self,i,f)
  if self.ios and self.key=="wallpapers":
   from glass import match
   return match(self,i,f)
  if self.ios and self.key=="gifts":
   from giftrows import fix
   return fix(self,i,f)
  if self.ios and self.key=="quick_replies" and 552<=i<=559:
   from replyreset import fix
   return fix(self,i,f)
  if self.ios and self.key=='todo' and 239<=i<=266:
   from checklist import fix
   return fix(self,i,f)
  if self.ios and self.key in ["quick_replies","todo"]:
   from panel import fix
   return fix(self,i,f)
  if self.key=="business_links":
   if self.ios and 361<=i<=390:
    from cta6 import fix
    return fix(self,i,f)
   if not self.ios and 360<=i<=390:
    from acta6 import fix
    return fix(self,i,f)
   from link import morph
   return morph(self,i,f)
  if self.ios:
   if self.key=='emoji_status':return self.call_return(i,f)
   if self.key=='translations':return self.language(i,f)
   if self.key=='rich_formatting':return self.editor_to_post(i,f) if i>710 else self.rich(i,f)
  if self.key=='business_bots':return self.return_chat(i,f)
  if self.key=='message_privacy_legacy':return self.legacy(i,f)
  if self.key=='message_privacy':return self.cube(i,f)
  if self.key=='last_seen':return self.swap(i,f)
  return f
