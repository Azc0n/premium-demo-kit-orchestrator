"""Reposition the photographed payment sheet and settle both outgoing bubbles."""
import numpy as np
import cv2 as cv
from functools import lru_cache

def ease(t):
 t=min(1.,max(0.,t));return t*t*(3.-2.*t)

def draw(base,overlay,opacity):
 if isinstance(opacity,np.ndarray):opacity=opacity[...,None]
 base[:]=np.uint8(.5+base+(overlay.astype('f')-base)*opacity)

@lru_cache(1)
def back(self):
 # Start above the first receipt. The earlier draft and empty input
 # supply the lower wallpaper where the two service labels originally sat.
 split=receipt(self,True)[0]
 p=np.vstack((self.still(686)[:split],self.still(584)[split:938],self.still(530)[938:]))
 # Only uncover the measured date. The dog in the left part of frame
 # 825 crosses this band, so never copy its rectangular surroundings.
 y0=split-65
 band=p[y0:split,260:520]
 donor=self.still(825)[y0:split,260:520]
 r,g,b=donor.astype('i2').transpose(2,0,1)
 paper=(g>155)&(g<216)&(g-r>5)&(g-b>13)
 mask=(band[:,:,1]<151).astype('u1')
 for contour in cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]:
  cv.drawContours(mask,[contour],-1,1,-1)
 mask=cv.dilate(mask,np.ones((5,5),'u1'))
 band[paper & (mask>0)]=donor[paper & (mask>0)]
 # Only a few pixels of the wallpaper may remain behind the sticker.
 hidden=(~paper & (mask>0)).astype('u1')
 if hidden.any():band[:]=cv.inpaint(band,hidden,3,cv.INPAINT_NS)
 return p

@lru_cache(2)
def receipt(self, first):
 # Measure the entire native charge label. Line wrapping changes both
 # its height and the gap to the bubble independently of the date.
 ref=self.still(686 if first else 838)
 r,g,b=ref[788:989].astype('i2').transpose(2,0,1)
 def bounds(mask):
  return cv.connectedComponentsWithStats(mask.astype('u1'))[2][1:]
 dark=(g>42)&(g<160)&(g>r-8)&(g>b+4)&(r>20)&(b>15)
 boxes=[(int(y)+788,int(h)) for x,y,w,h,n in bounds(dark)
        if n>900 and w>210 and abs(x+.5*w-390)<48 and 34<=h<=92]
 if len(boxes)!=1:
  raise ValueError(('Payment receipt geometry',first,boxes))
 y,h=boxes[0]
 return y-4,y+h

def send(self,i,f,first):
 # The price button is part of the old draft. The native message, its
 # timestamp and charge notice lift above it as a unit, not three views.
 ref=self.still(686 if first else 838)
 top,split=receipt(self,first)
 if first:
  t=i-675
  dy=(85,82,76,66,55,42,32,23,14,8,3,0)[t]
  dest=back(self).copy()

  a,b=792,1059
 else:
  t=i-825
  dy=(80,78,72,62,51,40,30,22,15,10,6,3,1,0)[t]
  dest=f
  a,b=top,1059
  plate=back(self)
  cut=(985,977,961,945,928,914,900,888)[min(t,7)]
  cut=min(cut,top+dy-2)
  dest[cut:]=plate[cut:]

 if 0<t<6:
  # As soon as the sent message emerges, clear the previous draft.
  # Keep the contracting native field and charge button behind its path.
  old=self.still(584 if first else 825)[1009:].copy()
  old[1043-1009:1128-1009,96:612]=old[1130-1009:1131-1009,96:612]
  draw(dest[1009:],old,1.-ease(t/6.))
 # Move only the native bubble and notice. Leave the wallpaper and
 # keyboard in screen space, even as the text changes its line breaks.
 seq=ref[a:b]
 clean=back(self)[a:b]
 d=np.max(cv.absdiff(seq,clean),axis=2).astype('f')
 on=np.clip((d-7.)/20.,0.,1.)
 on=cv.morphologyEx(on,cv.MORPH_CLOSE,np.ones((9,9),'u1'))
 for h in cv.findContours((on>.55).astype('u1'),cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]:
  if cv.contourArea(h)>110.:cv.drawContours(on,[h],0,1.,-1)
 fade=ease(t/.95)
 # Keep the entire receipt at its original width. The native draft
 # appears as a separate layer only below that measured boundary.
 on[:,772:]=0.
 on[:split-a]*=ease((t-.55)/6.2)
 dx=round((94. if first else 10.)*(1.-ease(t/8.)))
 draw(dest[a+dy:split+dy],seq[:split-a],on[:split-a]*fade)
 draw(dest[split+dy:b+dy,:780-dx],seq[split-a:,dx:],on[split-a:,dx:]*fade)
 if t<4:
  area=dest[1016:]
  blurred=cv.GaussianBlur(area,(0,0),.01+2.05*(1.-ease((t-1.)/3.)))
  area[:]=blurred
 return dest

def panel(dst,src,cx,cy,scale,radius,alpha):
 h,w=src.shape[:2]
 rw,rh=round(w*scale),round(h*scale)
 l=round(cx-rw*.5);y=round(cy-rh*.5)
 a=dst[y:y+rh,l:l+rw]
 yy,xx=np.ogrid[:rh,:rw]
 r=scale*radius
 corner=np.hypot(np.maximum(0.,r-np.minimum(yy+.5,rh-yy-.5)),np.maximum(0.,r-np.minimum(xx+.5,rw-xx-.5)))
 mask=np.clip(r+.28-corner,0.,1.).astype('f')
 content=cv.resize(src,(rw,rh),interpolation=cv.INTER_CUBIC)
 draw(a,content,mask*alpha)

@lru_cache(1)
def status_matte(self):
 # The device draws its clock and radio indicators in the same solid
 # graphite ink. Recover their true antialiasing before the sheet dims.
 source=self.still(584)
 masks=[]
 for a,b in ((45,137),(658,747)):
  region=np.s_[25:74,a:b]
  ink=source[region].astype('f')
  field=cv.morphologyEx(ink,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(29,25)))
  amount=np.clip((np.mean(field-ink,2)-2.)/np.maximum(np.mean(field,2)-65.,1.),0.,1.)[...,None]
  masks.append((region,amount))
 return masks

def confirm(self,i,f):
 if i<586 or i>685:return f
 enter=ease((i-585.)/9.)
 leave=ease((i-675.)/10.)
 u=enter*(1.-leave)
 base=self.still(584).copy() if i<=675 else send(self,i,f,True)
 # Restore a reading distance between the balance pill, the contact's
 # title and the payment card. Use the app's own text, coin and arrow.
 # Defocus the underlying lock and Buy Stars label before the payment
 # surface becomes visible. Suppress simultaneous lettering during exit.
 t=ease((i-585.)/2.5)*(1-ease((i-679.)/4.))
 if t>0:
  roi=base[351:892,102:680]
  soft=cv.resize(cv.resize(roi,(13,12),interpolation=cv.INTER_AREA),(roi.shape[1],roi.shape[0]),interpolation=cv.INTER_CUBIC)
  yy,xx=np.ogrid[:541,:578]
  feather=np.clip(np.minimum(np.minimum(yy,540-yy),np.minimum(xx,577-xx))/46.,0.,1.).astype('f')
  draw(roi,cv.GaussianBlur(soft,(9,9),3.),t*feather)
 shade=1.-.595*u
 rear=cv.convertScaleAbs(base,alpha=shade)
 # Switch the signed contrast exactly as the wallpaper crosses mid-grey.
 # Blending white and dark ink through mid-grey makes the clock disappear.
 if shade<.71:
  for region,amount in status_matte(self):
   area=rear[region]
   area[:]=np.clip(.5+area+(246.-63.*shade)*amount,0,255).astype('u1')
 backdrop=rear[220:323,216:564]
 old=self.still(600)[132:235,216:564].astype('f')
 cover=np.clip((old.max(2)-66.)/24.,0.,1.)[...,None]
 surface=cv.GaussianBlur(backdrop,(0,0),15.)
 tone=surface*.12+np.float32([31.,37.,47.])
 chip=np.uint8(.5+tone+(old-tone)*cover)
 panel(rear,chip,390.,271.+9.*(1.-u),.945+.055*u,48.,u)
 # Preserve the full sequence of native checkbox and button exposures.
 source=self.still(600) if i<597 else self.still(674) if i>674 else f
 plate=source[500:962,46:734]
 z=1.-(1.-enter)*.085-leave*.045
 panel(rear,plate,390.,585.+23.*(1.-enter)+12.*leave,z,38.,ease((i-586.)/7.)*(1.-leave))
 return rear

def fix(self,i,f):
 if i==585:return self.still(584).copy()
 if 586<=i<=685:return confirm(self,i,f)
 if 826<=i<=837:f=send(self,i,f,False)
 if 826<=i<=891:
  # Android re-shows its three-dp scrollbar on every short list move.
  # The photographed wallpaper reaches all the way to the screen edge.
  f[250:,772:]=self.still(891)[250:,772:]
 return f
