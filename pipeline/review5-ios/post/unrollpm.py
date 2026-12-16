"""Unfold the profile menu into the real Disable Sharing sheet, then lift focus to the chat."""
from paths import *
from cuts import curve

def blend(a,b,m):
 if np.isscalar(m):return cv.addWeighted(a,1.-m,b,m,0)
 return np.uint8(a+(b.astype('f')-a)*m[...,None]+.5)
def blur(src,sigma):
 if sigma<.38:return src
 w,h=src.shape[1],src.shape[0]
 k=max(1,int(sigma/2.3))
 if k==1:return cv.GaussianBlur(src,(0,0),sigma)
 a=cv.resize(src,(round(w/k),round(h/k)),interpolation=cv.INTER_AREA)
 return cv.resize(cv.GaussianBlur(a,(0,0),sigma/k),(w,h),interpolation=cv.INTER_LINEAR)
def matte(x,y,x1,y1,x2,y2,r):
 a=np.maximum(0.,np.maximum(x1+r-x,x-x2+r))
 b=np.maximum(0.,np.maximum(y1+r-y,y-y2+r))
 return np.clip(r+.5-np.hypot(a,b),0,1)
def fix(self,i,f):
 if not self.ios or f.shape[1]!=1206:return f
 if 177<=i<207:
  if i>=202:
   f[:157]=self.still(207)[:157]
   return f
  n=i-177
  # Reach the side rail first. Keep the lower radius below the viewport
  # before the hand and the caption are fully in focus.
  left=[479,473,449,404,350,282,211,149,92,49,15,-4,-17,-23,-26,-26,-25,-24,-23,-23]
  top=[649,641,619,588,546,493,435,379,329,286,252,225,206,192,183,178,176,176,177,179,181,183,185,187,188]
  L=left[n] if n<len(left) else -23
  y=top[n]
  t=(480.-L)/503.
  R=1158.+71.*t
  b=1778.+(1970.-1778.)*curve(t*1.74)
  # In the last frames the crop amounts return to the native bounds.
  a=curve((i-178.)/6.)
  ground=self.still(176)
  bg=cv.convertScaleAbs(ground,alpha=1.-.395*curve((i-177.)/16.))
  status=self.still(202)
  bg[:157]=blend(bg[:157],self.still(207)[:157],curve((i-185.)/7.))
  if n<=8:
   g=blur(ground,7.8*curve((i-176.)/4.))
   opacity=curve((i-176.)/3.)
   yy,xx=np.ogrid[:1809,:1206]
   focus=matte(xx.astype('f')+.5,yy.astype('f')+.5,467,641,1171,1791,103)
   bg=blend(bg,g,cv.GaussianBlur(focus,(41,41),9.)*opacity)
  sheet=status[188:].copy()
  sheet[:41,:87]=254
  sheet[:41,-87:]=254
  # Use the gesture as recorded. No slowing of the wave.
  if i>=184:
   yy=[800,682,584,502,432,381,338,304,278,256,238,226,214,208,200,196,192,190][i-184]
   sheet[105:429,378:828]=f[yy+105:yy+429,378:828]
  else:
   sheet[105:429,378:828]=self.still(184)[905:1229,378:828]
  sx=(R-L)/(1206.+46.)
  sy=sx+.134*(1.-t)**2
  mat=np.float32([[sx,0,L+23*sx],[0,sy,y]])
  page=cv.warpAffine(sheet,mat,(1206,1809),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
  page=blur(page,13.*(1-curve((i-181.)/11.)))
  yy,xx=np.ogrid[:1809,:1206]
  mask=matte(xx.astype('f')+.5,yy.astype('f')+.5,L,y,R,b,97.+3.*t)
  res=blend(bg,page,mask*a)
  if i>196:res[157:]=blend(res[157:],f[157:],curve((i-196.)/6.))
  return res
 if 295<=i<325:
  # The outgoing page hides the profile. Bring the live chat into focus
  # behind it, keeping the status bar out of the optical defocus.
  ground=self.still(325).copy()
  ground[830:]=(self.still(314) if i<314 else f)[830:]
  zoom=1.+.030*(1-curve((i-296.)/19.))
  slide=-55.*(1.-curve((i-296.)/21.))
  y=(1-zoom)*690.-slide
  m=np.float32([[zoom,0,(1-zoom)*603.],[0,zoom,y]])
  chat=cv.warpAffine(ground,m,(1206,1809),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
  chat=blur(chat,31.*(1.-curve((i-298.)/15.)))
  mix=np.clip((np.arange(215,dtype='f')-127.)/84.,0.,1.)[:,None]
  chat[:215]=blend(ground[:215],chat[:215],mix)
  chat=cv.convertScaleAbs(chat,alpha=.64+.36*curve((i-295.)/17.))
  if i<301:
   fade=np.clip((np.arange(180,dtype='f')-122.)/56.,0.,1.)[:,None]
   chat[:180]=blend(self.still(294)[:180],chat[:180],1.-(1.-fade)*(1.-curve((i-294.)/5.)))
  if i>318:chat=blend(chat,f,curve((i-318.)/7.))
  if i>=307:return chat
  step=[181,194,240,316,424,564,730,914,1104,1285,1450,1589]
  y=[189,230,331,481,685,903,1125,1314,1472,1601,1706,1786][i-295]
  j=min(306,i+(1 if i<298 else 2))
  src=self.still(j)
  tile=src[step[j-295]:]
  if len(tile)<1809-y:tile=cv.copyMakeBorder(tile,0,1809-y-len(tile),0,0,cv.BORDER_REPLICATE)
  yy,xx=np.ogrid[y:1809,:1206]
  mask=matte(xx.astype('f')+.5,yy.astype('f')+.5,-23,y,1229,3000.,100.)
  chat[y:]=blend(chat[y:],tile[:1809-y],mask)
  return chat
 return f
