"""Register the editor's live pixels on a common vertical axis. Use the 60 Hz reference as a clock."""
from paths import *
from functools import lru_cache
from cuts import curve
from article6 import defocus

def blend(a,b,alpha):
 if np.isscalar(alpha):return cv.addWeighted(a,1.-alpha,b,alpha,0)
 return np.uint8(a+(b.astype('f')-a)*alpha[...,None]+.5)
def smooth(q):
 t=np.clip(q,0.,1.);return t*t*(3.-2*t)
@lru_cache(maxsize=1)
def doc(self):
 # Row offsets registered by template matching on pairs of native frames.
 rows=[(340,274,890),(358,653,957),(401,595,933),(470,520,822),
       (490,527,917),(513,500,871),(534,442,832),(546,578,801),
       (564,434,801),(590,335,861),(606,625,879),(690,446,1170)]
 paper=np.vstack([self.still(299)[:633]]+[self.still(i)[a:b] for i,a,b in rows])
 assert paper.shape==(5438,780,3)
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
 if i>=709:return 3635.
 (a,x0,r0),(b,x1,r1)=next((a,b) for a,b in zip(knots,knots[1:]) if a[0]<=i<b[0])
 t=(i-a)/(b-a)
 return x0+(x1-x0)*curve(t)+(b-a)*t*(1.-t)*((1.-t)*r0-t*r1)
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
 a=self.still(119);b=self.still(151)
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
def fix(self,i,f):
 if 719<=i<740:
  import article6
  return article6.fix(self,i,f)
 if 119<=i<138:return enter(self,i)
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
 if i<401:out[min(1170,round(976-pos)):]=255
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
  target=(1-z)*np.interp(t,[0,9,16,25],[1110,930,872,830])+(1124.-pos)*z
  unfold(out,t,[0,3,7,12,18,24,29,34],
   [40,113,245,396,565,658,693,712],[40,118,203,253,276,282,282,282],
   [428,427,424,417,405,397,391,390],[target]*8,[20,54,94,110,72,34,24,19],paper[1616:1898,34:746],(14,135,-7),34)
 if 401<=i<415:
  y=round(1265-pos)
  out[y:]=blend(np.full_like(out[y:],255),out[y:],curve((i-401.)/12.))
 top,bot=chrome()
 panel(out[:240],self.still(299)[:240],top)
 last=self.still(690)[1028:]
 if i<314:last=blend(self.still(299)[1028:],last,curve((i-302.)/10.))
 panel(out[1028:],last,bot)
 if i<306:out=blend(f,out,curve((i-300.)/6.))
 if i>=709:return f
 if i>704:out=blend(out,f,curve((i-704.)/5.))
 return out
