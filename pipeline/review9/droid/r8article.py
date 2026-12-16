"""Register the editor's live pixels on a common vertical axis. Use the 60 Hz reference as a clock."""
import numpy as np,cv2 as cv
from functools import lru_cache
from cuts import curve
from article6 import defocus

def blend(a,b,alpha):
 if np.isscalar(alpha):return cv.addWeighted(a,1.-alpha,b,alpha,0)
 return np.uint8(a+(b.astype('f')-a)*alpha[...,None]+.5)
def smooth(q):
 t=np.clip(q,0.,1.);return t*t*(3.-2*t)
@lru_cache(maxsize=1)
def final_flag(self):
 # The first post-layout exposure carries the full heading-size glyph
 # from Android. Its predecessor still uses the body-text replacement.
 return self.still(303)[316:383,279:346].copy()

@lru_cache(maxsize=1)
def doc(self):
 # Row offsets registered by template matching on pairs of native frames.
 rows=[(340, 269, 890), (358, 659, 957), (401, 594, 933), (470, 512, 822), (490, 526, 917), (513, 492, 871), (534, 434, 832), (546, 575, 801), (564, 427, 801), (590, 326, 861), (606, 622, 879), (690, 435, 1170)]
 paper=np.vstack([self.still(299)[:633]]+[self.still(i)[a:b] for i,a,b in rows])
 assert paper.shape==(5496,780,3)
 paper[316:383,279:346]=final_flag(self)
 paper[:240]=255
 paper[562:618,542:548]=255
 paper[-174:]=255
 return paper
def position(i):
 # Monotone Hermite interpolation of the photographed skyline, section
 # headings, museum roof, last table and the final composer position.
 knots=[(300,-633,0),(315,-609,3.5),(330,-516,8.3),(350,-309,12.4),
        (370,-67,12.6),(400,363,15.2),(430,791,14.4),(460,1190,13.9),
        (490,1642,15.2),(510,1925,13.0),(535,2204,11.2),(560,2484,10.9),
        (589,2783,9.5),(614,3017,8.8),(645,3279,7.9),(675,3488,6.5),
        (697,3614,3.5),(709,3635,0.)]
 if i>=709:return 3693.
 (a,x0,r0),(b,x1,r1)=next((a,b) for a,b in zip(knots,knots[1:]) if a[0]<=i<b[0])
 t=(i-a)/(b-a)
 v=x0+(x1-x0)*curve(t)+(b-a)*t*(1.-t)*((1.-t)*r0-t*r1)
 return -633+(v+633)*(3693+633)/(3635+633)
@lru_cache(maxsize=1)
def chrome():
 y,x=np.ogrid[:1170,:780];x=x.astype('f')+.5;y=y.astype('f')+.5
 dx=np.minimum(abs(x-58.),np.maximum(np.abs(x-684.5)-37.,0.))
 top=np.hypot(y[:240]-159.,dx)-42.65
 mask=np.maximum(smooth((207.-y[:240])/108.),np.clip(.5-top,0.,1.))
 dx=np.minimum(np.minimum(abs(x-58.),abs(x-722.)),np.maximum(np.abs(x-390.)-192.,0.))
 bot=np.hypot(y[1028:]-1111.95,dx)-42.65
 return mask,np.clip(.5-bot,0.,1.)
def panel(area,source,alpha):
 # Preserve shadow falloff from the device and fully opaque white keys.
 dark=np.clip(source.astype('f').mean(2)/254.,.86,1.)
 back=np.uint8(area*dark[...,None]+.5)
 area[:]=blend(back,source,alpha)
def enter(self,i):
 a=blur_head(self,self.still(119).copy());b=self.still(151)
 if i==119:return a.copy()
 k=i-119
 # The bottom row is the same control surface while the page is lifting.
 # Preserve its exact button centres during the cross-dissolve.
 y=[788,785,761,708,630,550,465,387,316,253,197,151,112,79,55,37,22,11,4,0][k]
 yy,xx=np.ogrid[:1170,:780];yy=yy.astype('f')+.5;xx=xx.astype('f')+.5
 left=14.*(1.-curve(k/11.))
 r=50.*(1.-curve((k-11.)/8.))
 top=np.hypot(np.maximum(0.,left+r-np.minimum(xx,780.-xx)),np.maximum(0.,y+r-yy))
 mask=np.clip(r+.5-top,0.,1.) if r>=.5 else np.clip(yy-y+.5,0.,1.)
 old=defocus(a,15.*curve(k/5.))
 # The tinted composer darkens the white message behind the drifting rim.
 layer=cv.convertScaleAbs(a,alpha=1.-.22*np.sin(np.pi*k/19.))
 page=np.full_like(a,255)
 offset=round(480.*(1.-curve((k-1.)/16.)))
 page[offset:1028]=b[:1028-offset]
 page[:offset+88]=255
 page[1028:]=b[1028:]
 page=defocus(page,10.*(1.-curve((k-7.)/12.)))
 q=curve((k-.5)/6.5)
 field=blend(old,page,q)
 out=blend(layer,field,mask*curve(k/2.5))
 # Never carry system indicators with document text.
 out[:84]=blend(a[:84],b[:84],curve((k-11.)/7.))
 return out
def unfold(out,t,times,ww,hh,cx,cy,radii,src,optical,release):
 # Magnification and curvature fall off as the native pixels rejoin the page.
 def at(track):return float(np.interp(t,times,track))
 w,h,x,y,r=map(at,[ww,hh,cx,cy,radii])
 r=min(w/2.,h/2.,r)
 x0=max(0,int(x-w/2)-60);x1=min(780,round(x+w/2)+60)
 y0=max(0,int(y-h/2)-60);y1=min(1170,round(y+h/2)+60)
 yy,xx=np.ogrid[y0:y1,x0:x1]
 dx=xx.astype('f')-x+.5;dy=yy.astype('f')-y+.5
 u=dx*2./w;v=dy*2./h
 d=np.hypot(np.maximum(abs(dx)+r-w*.5,0.),np.maximum(abs(dy)+r-h*.5,0.))-r
 power=1.-curve((t-optical[0])/(release-optical[0]))
 # Bend straight lines only near the rim, leaving body text sharp.
 sx=src.shape[1]*.5+optical[1]*power+dx*(1-power*(.22+.14*u**4-.165*v*v))
 sy=src.shape[0]*.5+optical[2]*power+dy*(1-power*(.11+.135*v**4-.138*u*u))
 if release==34:
  # Refract the top rule before the header. Keep the first row of type
  # separated from the ink under the curved edge while lifting the table.
  upper=141.-7.*power-h*.5*(1.-.245*power)
  sy-=max(0.,upper-9.)*curve((t-6.)/8.)*np.maximum(0.,-v)**1.4
 obj=cv.remap(src,(sx-.5).astype('f'),(sy-.5).astype('f'),cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
 field=out[y0:y1,x0:x1]
 if release==34 and t<27:
  soft=curve(t/9.)*(1.-curve((t-19.)/8.))
  fade=np.clip(1.-np.abs(d)/18.,0.,1.)
  field[:]=blend(field,np.maximum(225,defocus(field,5.)),soft*fade)
  obj=blend(obj,defocus(obj,2.6),fade*soft*.75)
 shade=.15*curve(t/6.)*(1.-curve((t-release+10.)/10.))
 bg=field.astype('f')*(1.-shade*np.exp(-(np.maximum(d,0.)/24.)**2))[...,None]
 alpha=(curve(t/3.)*np.clip(.5-d,0.,1.))[...,None]
 field[:]=np.uint8(bg+(obj-bg)*alpha+.5)
@lru_cache(maxsize=1)
def selection(self):
 # A second take exposes Android's own selection handles and highlight.
 # Isolate those pixels so the system Copy menu never obscures Heading.
 import subprocess
 mov=self.out/'selection.android.en.cut.mov'
 data=subprocess.run(['ffmpeg','-v','error','-threads','2','-filter_threads','1',
     '-i',mov,'-vf','select=eq(n\\,184),format=rgb24','-frames:v','1','-f','rawvideo','-'],
     capture_output=True,check=True).stdout
 selected=np.frombuffer(data,np.uint8).reshape(1170,780,3)
 return selected[227:321,:614]

def heading(self,i,f):
 mark=selection(self)
 dim=float(f[425,620,1])/255.
 if i<=239:
  # Reveal the same title at its original position, using the actual
  # darkening of the page under the menu throughout the press.
  f[227:321,:614]=blend(f[227:321,:614],cv.convertScaleAbs(mark,alpha=dim),curve((i-160.)/7.))
  return f
 src=self.still(251)
 t=i-239
 # Ease the 111 pixel change in line flow over a quarter-second.
 unit=t/15.
 step=1.-(1.-unit)**3*(1.+3.*unit-1.2*unit**2)
 shift=(1.-step)*111.
 body=cv.warpAffine(src[436:622],np.float32([[1,0,0],[0,1,436.-shift-320.]]),
  (780,305),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_CONSTANT,borderValue=(255,255,255))
 # Rebuild the moving portion of the native menu against the paragraph
 # in its new position. The text behind the glass diffuses as the menu
 # retreats, leaving one readable line wherever the two would intersect.
 f[320:625]=cv.convertScaleAbs(body,alpha=dim)
 if t<10:
  opacity=(1.,.99,.93,.83,.68,.50,.34,.165,.076,.024)[t]
  dy=(0,0,0,-1,-3,-5,-7,-8,-10,-12)[t]
  yy,xx=np.ogrid[500:1060,15:365]
  corner=np.hypot(np.maximum(0.,np.abs(xx-189.9)-152.2),np.maximum(0.,np.abs(yy-779.8)-257.0))
  coverage=np.clip(22.7-corner,0.,1.)
  menu=self.still(239)[500:1060,15:365]
  menu=defocus(menu,6.*curve((t-1.)/4.))
  area=f[500+dy:1060+dy,15:365]
  area[625-500-dy:]=np.uint8(round(255.*dim))
  blurred=defocus(area,6.*curve((t-1.)/3.))
  through=blend(area,blurred,coverage*curve(opacity*1.35))
  area[:]=blend(through,menu,coverage*opacity)
 # The four words that stay on the first line keep their optical centres
 # as they change face. The final word and flag re-enter on the next
 # baseline after the old selection handles have retracted.
 old=self.still(151)
 start=np.full_like(src[227:381],255)
 start[:94,:614]=mark
 start=blend(start,old[227:381],curve(t/3.))
 start[:,388:]=blend(defocus(start[:,388:],3.*curve(t/3.)),np.full_like(start[:,388:],255),curve(t/3.))
 if t<=2:
  f[227:321]=cv.convertScaleAbs(start[:94],alpha=dim)
  return f
 def spring(x):
  x=float(np.clip(x,0.,1.))
  return 1.-(1.-x)**3*(1.+3.*x-1.2*x*x)
 u=spring((t-2.)/13.)
 v=spring((t-4.)/11.)
 title=np.full_like(start,255)
 face=curve((t-2.)/6.)
 for x0,x1,xa,xb in [(37,162,37,296),(171,214,309,391),(224,310,406,580),(320,382,593,716)]:
  def word(im,h,k,l,r,p,q):
   first=im[h:k,l-3:r+3]
   sx=((x1-x0)*(1.-u)+(xb-xa)*u)/(r-l)
   sy=(29.*(1.-u)+57.*u)/(q-p)
   mat=np.float32([[sx,0,x0+(xa-x0)*u-3.*sx],[0,sy,10.+14.*u-(p-h)*sy]])
   return cv.warpAffine(first,mat,(780,154),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_CONSTANT,borderValue=(255,255,255))
  a=word(old,230,270,x0,x1,237,266)
  b=word(src,244,315,xa,xb,251,308)
  w=blend(a,b,face)
  title=np.minimum(title,defocus(w,1.8*np.sin(np.pi*face)))
 if t>4:
  last=src[316:381,23:346].copy()
  last[:,279-23:]=final_flag(self)[:65]
  zoom=.81+.19*v
  mat=np.float32([[zoom,0,23.+20.*(1.-v)],[0,zoom,89.-20.*(1.-v)]])
  word=cv.warpAffine(last,mat,(780,154),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_CONSTANT,borderValue=(255,255,255))
  word=defocus(word,3.5*(1.-v))
  title=blend(title,np.minimum(title,word),curve((t-4.)/5.))
 f[227:320]=cv.convertScaleAbs(title[:93],alpha=dim)
 f[320:381]=np.minimum(f[320:381],cv.convertScaleAbs(title[93:],alpha=dim))
 return f

def fix(self,i,f):
 if 719<=i<741:
  a=self.still(718)
  b=blur_head(self,self.still(753).copy())
  k=(i-719)/21.
  t=curve((k-.025)/.72)
  # Let the focused editor return to the same sent article.
  f=defocus(blend(a,b,t),7.*np.sin(np.pi*k)**2.1)
  f[:85]=blend(a[:85],b[:85],t)
  return f
 if i<119 or i>=741:return blur_head(self,f.copy())
 if 119<=i<138:return enter(self,i)
 if 160<=i<254:return heading(self,i,f)
 if 254<=i<300:
  f[316:383,279:346]=final_flag(self)
  # Keep the real caret and place it after the wide replacement span.
  # Ease the two endpoint exposures of its blink.
  if 254<i<299:
   pulse=curve((i-254.)/5.)*(1.-curve((i-294.)/5.))
   f[316:368,340:346]=blend(f[316:368,340:346],self.still(271)[316:368,314:320],pulse)
  return f
 if not 300<=i<=710:return f
 paper=doc(self)
 pos=position(i)
 start=round(633+pos)
 frac=(633+pos)-start
 out=paper[start:start+1170].copy()
 if i<330:out[max(0,-round(pos)):]=255
 if 330<=i<378:
  lead=np.clip((i-354.)*37.-np.arange(536,dtype='f')+38.,0.,85.)[:,None]/85.
  y=round(546-pos);z=min(1170-y,len(lead))
  if z>0:out[y:y+z]=blend(np.full_like(out[y:y+z],255),out[y:y+z],smooth(lead[:z]))
 if i<401:out[min(1170,round(979-pos)):]=255
 if abs(frac)>.001:out=cv.warpAffine(out,np.float32([[1,0,0],[0,1,-frac]]),(780,1170),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 if 302<=i<330:
  # Hand reference. Centre exits the paperclip, expands over the sky,
  # then moves up with the paragraph. The crop contains both live controls.
  t=i-302
  z=curve((t-9.)/19.)
  end=273.-pos
  target=(1-z)*np.interp(t,[0,6,12,19,28],[1112,1007,936,875,790])+end*z
  unfold(out,t,[0,3,7,12,18,23,26,28],
   [45,111,213,383,587,714,765,780],[44,110,203,337,473,529,544,546],
   [585,566,498,439,402,393,390,390], [target]*8,[22,56,105,153,114,61,23,0],paper[633:1179],(10,28,-24),28)
 if 366<=i<401:
  t=i-366
  z=curve((t-10.)/24.)
  target=(1-z)*np.interp(t,[0,9,16,25],[1110,930,872,830])+(1122.-pos)*z
  unfold(out,t,[0,3,7,12,18,24,29,34],
   [40,113,245,396,565,658,693,712],[40,118,203,253,276,282,282,282],
   [428,427,424,417,405,397,391,390],[target]*8,[20,54,94,110,72,34,24,19],paper[1614:1896,34:746],(14,135,-7),34)
 if 401<=i<415:
  y=round(1268-pos)
  out[y:]=blend(np.full_like(out[y:],255),out[y:],curve((i-401.)/12.))
 top,bot=chrome()
 # Bring the moving document out of focus as it passes beneath the glass.
 for strip,weight in [(out[:240],smooth((226.-np.arange(240))/105.)),(out[1002:],smooth((np.arange(168)-5)/97.))]:
  soft=defocus(strip,10.)
  strip[:]=blend(strip,soft,np.float32(weight[:,None]))
 panel(out[:240],self.still(299)[:240],top)
 last=self.still(690)[1028:]
 if i<314:last=blend(self.still(299)[1028:],last,curve((i-302.)/10.))
 panel(out[1028:],last,bot)
 if i<306:
  # Only the lower part transitions to the photo. Do not dissolve
  # between different native emoji sizes as the title starts scrolling.
  out[406:]=blend(f[406:],out[406:],curve((i-300.)/6.))
 if i>=709:return f
 if i>704:out=blend(out,f,curve((i-704.)/5.))
 return out
def blur_head(self,frame):
 # Preserve the native clock and Wi-Fi/battery glyphs from the same
 # capture on the blurred chat, avoiding any glow around the glyphs.
 q=frame[:109]
 m=cv.resize(q,(96,15),interpolation=cv.INTER_AREA)
 m=cv.morphologyEx(m,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(7,7)))
 smooth=cv.resize(cv.GaussianBlur(m,(11,11),3.),(780,109),interpolation=cv.INTER_CUBIC)
 mask=self.still(299)[:81].astype('f')/255
 smooth[:81]=np.uint8(.5+smooth[:81]*mask)
 weight=np.clip((109.-np.arange(109))/14.,0,1).astype('f')[:,None,None]
 q[:]=np.uint8(.5+q+(smooth.astype('f')-q)*weight)
 return frame
# Each line of the growing field restarts the composer's spring. Convolve
# the measured composer top edge without retiming text, clock or buttons.
_original=fix
track=np.asarray([940, 936, 919, 895, 875, 863, 863, 863, 860, 851, 840, 829, 823, 822, 822, 820, 811, 800, 788, 782, 782, 777, 767, 754, 745, 741, 741, 741, 735, 724, 713, 703, 700, 699, 692, 681, 670, 661, 659],dtype=float)
track=np.pad(track,(5,5),mode='edge')
smooth_track=np.convolve(np.pad(track,(5,5),mode='edge'),cv.getGaussianKernel(11,1.55)[:,0],mode='valid')
def fix(self,i,frame):
 self.prefetch([119,151,239,251,271,299,303,340,358,401,470,490,513,534,546,564,590,606,690,718,753])
 f=_original(self,i,frame)
 if not 35<=i<=83:return f
 lift=float(smooth_track[i-35]-track[i-35])
 if not lift:return f
 y,x=np.ogrid[:1170,:780]
 y=y.astype('f');x=x.astype('f')
 s=np.clip((y-205.)/24.,0,1)*np.clip((1150.-y)/45.,0,1)
 side=np.clip(np.minimum((x-85.)/18.,(690.-x)/20.),0,1)
 s=s*(1.-np.clip((y-1023.)/32.,0,1)*(1-side))
 ym=(y-s*lift).astype('f')
 xm=np.broadcast_to(x,ym.shape)
 return cv.remap(f,xm,ym,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
