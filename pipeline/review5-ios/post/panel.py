from paths import *
from cuts import curve
def fix(self,i,fr):
 if self.key=='quick_replies':
  # As the native quick reply list scrolls up, its action stays in reach.
  # Use the actual glass and divider from the last expanded sheet frame.
  if 124<=i<=185:
   s=fr.shape[1]/402.
   offset=0 if i<=180 else [12.4,43.3,84.5,126.8,167.0][i-181]
   a=round(120*s);b=round(159*s);y=round((120+offset)*s)
   head=self.still(123)[a:b]
   dest=fr[y:y+b-a]
   xx=np.arange(fr.shape[1],dtype='f')[None,:]
   yy=np.arange(b-a,dtype='f')[:,None]
   edge=np.minimum(xx,fr.shape[1]-1-xx)
   r=19*s
   mask=np.clip(r+.5-np.hypot(np.maximum(0,r-yy),np.maximum(0,27*s-edge)),0.,1.)
   mask*=np.clip((b-a-yy)/2.,0.,1.)
   dest[:]=np.uint8(dest+(head.astype('f')-dest)*mask[...,None]+.5)
   if 182<=i<=185:
    # As the list filters there should be one readable row at a time.
    # Glass blurs the outgoing rows until /reservation takes the top spot.
    y0=y+b-a
    bx=round(10*s);by=round(550*s)
    field=fr[y0:by,bx:-bx]
    if len(field)>0:
     k=[1.,2.6,5.,3.5][i-182]*s
     soft=cv.GaussianBlur(field,(0,0),k)
     u=[.31,.68,1.,.96][i-182]
     field[:]=cv.addWeighted(field,1.-u,soft,u,0)
     if i>=184:
      end=self.still(187)
      # Native 187 has the panel's upper edge at 362 points.
      yy=round(402*s)
      h=round(61*s)
      tip=end[yy:yy+h,bx:-bx]
      alpha=[.21,.76][i-184]
      field[:h]=cv.addWeighted(field[:h],1.-alpha,tip,alpha,0)
 elif self.key=='todo' and 82<i<95:
  # Match the real navigation bar movement, then roll sequentially between
  # its two native titles so neither is superimposed on the other.
  s=fr.shape[1]/402.
  x,y=round(124*s),round(278*s)
  rows=[117.5,117.5,118,119.5,120.5,121.8,123,124.,125.,125.5,125.8,125.5]
  mid=round(s*rows[i-83]);hh=round(13*s)
  base=fr[mid-hh:mid+hh,x:y]
  plate=cv.morphologyEx(base,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(round(9*s)|1,round(9*s)|1)))
  plate=cv.GaussianBlur(plate,(0,0),s*1.5)
  old=i<89
  t=curve((i-82)/7.) if old else 1.-curve((i-89)/7.)
  still=self.still(82 if old else 95)
  cy=round((117.5 if old else 125.5)*s)
  glyph=still[cy-hh:cy+hh,x:y]
  cropped=cv.warpAffine(glyph,np.float32([[1,0,0],[0,1,t*s*(-4. if old else 4.)]]),(y-x,hh*2),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
  if t>.1: cropped=cv.GaussianBlur(cropped,(0,0),t*s*1.4)
  base[:]=cv.addWeighted(cropped,1.-t,plate,t,0)
 return fr
