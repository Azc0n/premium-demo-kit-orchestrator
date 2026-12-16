"""Move the gallery pages and the selected file on separate layers from the recorded iOS sheet."""
import cv2 as cv,numpy as np
from functools import lru_cache
import filepager
filepager.Y=(0,0,0,1,3,4,6,10,13,15,20,24,27,29,30,30,24,18,11,6,1,-2,-4,-3,-1,0,1,1,0,0,0,0,0)
def smooth(x):
 t=min(1.,max(0.,x));return t*t*(3-2*t)

@lru_cache(maxsize=1)
def panel(e):
 a=e.still(281)[1123:1563,374:1148].copy()
 g=a[:,:,1].astype('i')
 green=((g-a[:,:,2]>21)&(g-a[:,:,0]>10)&(g>175)).astype('uint8')
 contour=max(cv.findContours(green,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_NONE)[0],key=cv.contourArea)
 mask=np.zeros_like(green)
 cv.drawContours(mask,[contour],0,255,cv.FILLED)
 mask=cv.GaussianBlur(mask,(5,5),.95)
 return a,mask

def flight(edit,i,f):
 if i==270:
  f[989:1140,70:652]=edit.still(269)[979:1130,70:652]
  return f
 x,y,w,h=[(80,990,525,152),(103,1016,577,192),(145,1047,633,290),
          (192,1073,681,367),(235,1097,719,404),(271,1107,752,427),
          (302,1116,768,426),(326,1120,774,440),(346,1123,774,440),(364,1124,774,440)][i-271]
 card,mask=panel(edit)
 if i==271:
  # Use the selected row until the title crosses to the native message.
  f[1016:1156,77:595]=edit.still(269)[978:1118,77:595]
  return f
 if i<=277:
  card=card.copy()
  # Anchor the file title. Let the caption fade in only as the bubble grows.
  for j in range(194,len(card)):
   t=smooth((i-272.35-(j-194)/109.)/3.25)
   region=card[j,20:745]
   plate=card[j,13:19].mean(0)
   region[:]=np.uint8(plate+(region.astype('f')-plate)*t+.5)
 srcH=round(h*774/w)
 sprite=cv.resize(card[:srcH],(w,h),interpolation=cv.INTER_AREA)
 alpha=cv.resize(mask,(w,h),interpolation=cv.INTER_AREA).astype('f')[:,:,None]/255.
 if i<=276:
  # Restrict the reveal to rounded corners at the current height.
  yy,xx=np.ogrid[:h,:w]
  r=40.
  dx=np.maximum(0,r+6-np.minimum(xx,w-1-xx))
  dy=np.maximum(0,r+6-np.minimum(yy,h-1-yy))
  alpha=np.minimum(alpha,np.clip(r+.5-np.hypot(dx,dy),0,1)[:,:,None])
 out=f[y:y+h,x:x+w]
 out[:]=np.uint8(out+(sprite.astype('f')-out)*alpha+.5)
 return f

def sticker(edit,i,f,rect):
 y,v,x,u=rect
 a=edit.still(i-1)[y:v,x:u]
 b=edit.still(i+1)[y:v,x:u]
 # Only for repeats inside the moving sticker. Keep the HUD, inline film and keyboard native.
 ar,br=[cv.cvtColor(cv.resize(t,None,fx=.5,fy=.5,interpolation=cv.INTER_AREA),cv.COLOR_RGB2GRAY)for t in (a,b)]
 h,w=a.shape[:2]
 ygrid,xgrid=np.indices((h,w),dtype='f')
 dis=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
 def warp(src,d):
  d=cv.resize(d,(w,h))
  return cv.remap(src,xgrid-d[:,:,0],ygrid-d[:,:,1],cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT_101)
 r=warp(a,dis.calc(ar,br,None))
 s=warp(b,dis.calc(br,ar,None))
 f[y:v,x:u]=cv.addWeighted(r,.5,s,.5,0)
 return f

def fix(edit,i,f):
 if i in (14,20,24,26,29,37):return sticker(edit,i,f,(0,587,110,960))
 if i in (310,320,332):return sticker(edit,i,f,(252,850,112,782))
 if 182<=i<=210:return filepager.fix(edit,i,f)
 if 224<=i<=249:
  # End the short emphasis once, with the same type raster throughout the hold.
  plate=edit.still(235)[1035:1117,235:460].copy()
  if i<231:
   k=1.-.053*(1.-smooth((i-223)/8.))
   plate=cv.warpAffine(plate,cv.getRotationMatrix2D((15,39),0,k),(225,82),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
  f[1035:1117,235:460]=plate
 if 270<=i<=280:return flight(edit,i,f)
 if 370<=i<=380:
  # Native composer height changes partway through the rewind. Follow the actual
  # video edge and absorb the compensating list movement without moving the input.
  dy=(0,-5,-8,-13,-18,18,12,7,4,2,0)[i-370]
  if dy:
   r=f[:1530].copy()
   y=np.arange(1530,dtype='f')
   mask=np.clip((1530-y)/158.,0,1)
   y=y-dy*mask*mask*(3.-2*mask)
   f[:1530]=cv.remap(r,np.broadcast_to(np.arange(1206,dtype='f'),r.shape[:2]),np.broadcast_to(y[:,None],r.shape[:2]),cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101)
 return f
