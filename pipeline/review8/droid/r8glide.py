"""Register native list and pane movement, independent of video and sticker clocks."""
from functools import lru_cache
from pathlib import Path
import cv2 as cv
import os
import numpy as np

# Measured seam positions from the two views in each take. The second
# track bounds their changing velocity, retaining the actual exposed width.
slides={
 'business_links':(61,
  [780,779,774,755,711,652,614,478,404,350,291,251,238,172,143,127,109,85,67,50,42,35,31,20,13,9,7,1,0,0],
  [780,779,775,765,745,711,655,573,485,402,332,280,238,201,168,139,114,95,78,63,51,41,33,25,18,12,7,4,2,0]),
 'business_bots':(103,
  [780,780,758,755,643,515,387,248,200,172,120,102,77,55,40,33,17,8,5,0,0],
  [780,780,775,757,706,616,495,365,262,190,140,105,80,60,45,34,23,14,7,3,0]),
 'translations':(509,
  [0,0,0,0,0,96,223,338,424,515,582,631,670,695,718,737,749,758,765,770,780],
  [0,4,17,45,90,154,239,338,439,527,598,651,691,719,739,755,766,774,778,780,780])
}
def slide(self,i,f):
 key=self.key
 start,raw,targets=slides[key]
 t=i-start
 if not 0<t<len(targets)-1:return f
 a=raw[t];b=targets[t]
 assert a<=b
 # Outgoing scales and buttons remain the live app. Supplement the narrow
 # reveal strip with real pixels from the adjacent page at its resting x.
 left=self.still(533 if key=='translations' else start)
 right=f[:,a:a+780-b].copy()
 if key=='business_links' and 80<i<89:
  # The native blur texture changes abruptly when the slide completes.
  # Resolve it under the text while the panel is still moving.
  v=(i-80.)/9.;weight=v*v*(3.-2.*v)
  right[430:994]=cv.addWeighted(right[430:994],1.-weight,self.still(90)[430:994,:780-b],weight,0.)
 if key=='translations':
  f[:,:b]=left[:,:b]
 else:
  # Keep a whole native logo at the occlusion edge. The view behind
  # the open chat has a rotating title sticker, unlike its list rows.
  x=max(0,a-5)
  f[:,x:b]=left[:,x:b]
  if key=='business_links' and 69<=i<=71:
   f[205:420,296:min(b,470)]=self.still(68)[205:420,296:min(b,470)]
  if key=='business_bots' and 109<=i<=110:
   f[205:445,289:b]=self.still(108)[205:445,289:b]
 f[:,b:]=right
 if key=='translations':return f
 # Keep the native status icons still as the background moves under them.
 top=left[:87]
 end=self.still(90 if key=='business_links' else 123)
 f[:87,:b]=top[:,:b]
 f[:87,b:]=end[:87,:780-b]
 ranges=[(44,136),(660,749)]
 def remove(field,l,r):
  a=field[15:80,l-10:r+10]
  k=cv.getStructuringElement(cv.MORPH_ELLIPSE,(27,23))
  return cv.morphologyEx(a,cv.MORPH_CLOSE,k)[13:51,10:-10]
 for l,r in ranges:
  if b>0 and l<780-b:
   # Strip the copy of the status glyphs carried by the translated page.
   count=min(780-b,r)-l
   patch=end[15:80,l-10:r+10]
   mask=cv.dilate((patch.mean(2)<141).astype('u1'),np.ones((5,5),'u1'))
   clean=cv.inpaint(patch,mask,3.,cv.INPAINT_NS)
   f[28:66,b+l:b+l+count]=clean[13:51,10:10+count]
 for l,r in ranges:
  if b>0 and b<r:
   ref=top[28:66,l:r].astype('f')
   paper=remove(top,l,r).astype('f')
   opacity=np.clip(1.-ref/np.maximum(paper,1.),0.,1.)
   field=f[28:66,l:r].astype('f')
   ix=max(b-l,0)
   field[:,ix:]*=1.-opacity[:,ix:]
   f[28:66,l:r]=np.uint8(.5+field)
 return f

# Each track records content displacement from matched pixels in the
# emulator. Filter only the displacement, never the pictures or clocks.
travel={
 'quick_replies':(580,[0,56,119,222,246,309,367,401,439,490,520,551,582,598,617,632,645,651,654],207,1.7),
 'translations':(9, [0, 5, 11, 19, 27, 35, 45, 52, 64, 75, 87, 99, 113, 127, 142, 153, 174, 177, 191, 219, 248, 262, 282, 306, 324, 349, 372, 395, 422, 443, 468, 493, 518, 544, 570, 588, 607, 641, 671, 694, 721, 748, 778, 808, 830, 855, 881, 902, 923, 951, 965, 999, 1026, 1048, 1073, 1094, 1115, 1132, 1149, 1173, 1189, 1204, 1221, 1237, 1254, 1270, 1282, 1299, 1308, 1319, 1332, 1340, 1346, 1360, 1369, 1374, 1381, 1384, 1392, 1395, 1399, 1400, 1403, 1404, 1407, 1408, 1409, 1409, 1409, 1409], 284, 2.25),
 'no_ads':(37, [0, 0, 0, 0, 0, 24, 56, 97, 143, 201, 248, 322, 339, 438, 485, 552, 627, 672, 733, 791, 854, 914, 957, 1011, 1062, 1092, 1150, 1178, 1199, 1254, 1277, 1317, 1337, 1369, 1391, 1422, 1438, 1465, 1482, 1503, 1515, 1535, 1552, 1562, 1576, 1586, 1598, 1606, 1614, 1623, 1629, 1637, 1643, 1649, 1652, 1656, 1660, 1663, 1666, 1669], 0, 2.25),
 'business_links':(453,[0,0,0,0,0,12,35,56,81,98,117,134,146,156,162,174,177,178,182,184,184,184,184,184,184,184],213,1.4),
 'business_bots':(254,[0,0,0,0,0,0,0,0,1,6,20,30,47,59,63,76,86,90,94,97,99,102,103,103,103,103,103,103,103,103,103,103,103],307,1.3)
}
@lru_cache(maxsize=4)
def plan(key):
 origin,pos,top,spread=travel[key]
 kernel=cv.getGaussianKernel(13,spread)[:,0]
 target=np.convolve(np.pad(pos,(6,6),mode='edge'),kernel,mode='valid')
 if key=='quick_replies':
  # Follow the hand, the only unobstructed anchor entering the loop.
  target=967.-np.asarray([967,911,848,784,720,659,603,551,504,462,426,395,370,350,334,323,316,313,313])
 if key=='translations':
  target[:8]=np.interp(np.arange(8),[0,7],[pos[0],target[7]])+np.array([0,-3,-4,-5,-5,-4,-3,0])
 if key=='no_ads':
  target[0:6]=[0,1,5,14,28,47]
  target[-6:]=np.linspace(target[-6],pos[-1],6)
 out={}
 for t,raw in enumerate(pos):
  shift=round(float(target[t]-raw))
  if not shift:continue
  direction=1 if shift>0 else -1
  u=t+direction
  while abs(pos[u]-raw)<abs(shift):u+=direction
  out[t+origin]=(shift,origin+u,pos[u]-raw,top)
 return out

@lru_cache(maxsize=4)
def paper(key):
 # Match the supplied background against both unobstructed margins.
 src,art,offset={
  'translations':('translations','Math',-.83),
  'no_ads':('no_ads','Gaming',-477.69),
  'quick_replies':('message_privacy','Default',-.83),
  'business_bots':('message_privacy','Default',-.83),
  'business_links':('business_links','Gaming',-.83)
 }[key]
 path=Path(os.environ['PW'])/f'pipeline/review5-android/clips/{src}/assets/review-bg/{art}.png'
 bg=cv.cvtColor(cv.imread(str(path)),cv.COLOR_BGR2RGB)
 matrix=np.float32([[.664,0,-1.63],[0,.6637,offset]])
 return cv.warpAffine(bg,matrix,(780,1170),flags=cv.INTER_LINEAR)

def requested(key):
 return [v[1] for v in plan(key).values()]

def scroll(self,i,f):
 key=self.key
 act=plan(key).get(i)
 if act:
  dy,other,delta,top=act
  bottom=1068
  bg=paper(key)
  res=bg[top:bottom].copy()
  # Register the foreground on its actual stationary wallpaper. Extra
  # rows exposed at the glass edge come from the nearest adjoining take.
  def patch(layer,start,end,k):
   moving=layer[start+k:end+k,:772]
   backing=bg[start+k:end+k,:772]
   coverage=np.max(cv.absdiff(moving,backing),axis=2)
   coverage=cv.dilate(coverage,np.ones((3,3),'u1'))
   alpha=np.clip((coverage.astype('f')-11.)/20.,0.,1.)[...,None]
   dst=res[start-top:end-top,:772]
   dst[:]=np.uint8(.5+dst+(moving.astype('f')-dst)*alpha)
  if dy>0:
   patch(f,top,bottom-dy,dy)
   patch(self.still(other),bottom-dy,bottom,dy-delta)
  else:
   patch(self.still(other),top,top-dy,dy-delta)
   patch(f,top-dy,bottom,dy)
  f[top:bottom]=res
 # The emulator recreates a very bright/dark scroll thumb at every
 # programmatic list step. The original chat background runs underneath.
 if key=='translations' and i<238:
  f[201:1151,772:]=paper(key)[201:1151,772:]
 if key=='no_ads':
  f[:1068,772:]=paper(key)[:1068,772:]
 if key=='no_ads':
  # The inline 24 fps movie advances between 49 and 50. Use the same
  # exposure for newly revealed rows and for the rest of that image.
  if i==49:
   f[932:1068,17:668]=self.still(50)[864:1000,17:668]
  weight=1.
 elif key=='translations':weight=np.clip(max((198-i)/10.,(i-510)/12.),0.,1.)
 elif key=='quick_replies':weight=np.clip(min((i-573)/7.,(598-i)/8.),0.,1.)
 elif key=='business_bots':weight=np.clip(min((i-251)/11.,(289-i)/9.),0.,1.)
 else:weight=np.clip(min((i-448)/7.,(481-i)/9.),0.,1.)
 if weight:
  # The glass layer remains screen-fixed. Blur the moving print just
  # under its curved lower lip and the gaps around the native controls.
  yy,xx=np.ogrid[1030:1170,:780]
  yy=yy.astype('f')+.5;xx=xx.astype('f')+.5
  if key in ('no_ads','translations'):
   dx=np.minimum(abs(xx-57.),np.maximum(abs(xx-442.)-281.,0.))
  else:dx=np.maximum(abs(xx-390.)-333.,0.)
  below=np.clip(np.hypot(yy-(1111.5 if key=='no_ads' else 1109.5),dx)-42.2,0.,1.)
  fade=np.clip((yy-1041.)/30.,0.,1.)
  fade=fade*fade*(3.-2.*fade)
  source=f[1030:]
  tiny=cv.resize(source,(34,6),interpolation=cv.INTER_AREA)
  blur=cv.resize(cv.GaussianBlur(tiny,(5,5),1.1),(780,140),interpolation=cv.INTER_CUBIC)
  amount=np.float32(below*fade*weight)[...,None]
  source[:]=np.uint8(.5+source+(blur.astype('f')-source)*amount)
 return f
