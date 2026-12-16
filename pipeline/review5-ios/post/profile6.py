from paths import *
from functools import lru_cache
from cuts import curve
# Keep the map pin in system blue throughout the gallery zoom, using
# the red channel of the captured thumbnail as a subpixel coverage mask.
def tint(image):
 roi=image[3*323:3*370,3*322:3*362]
 x=roi.astype('f')
 a=np.clip((x[:,:,0]-np.maximum(x[:,:,1],x[:,:,2]))/135,0.,1.)
 a*=np.clip((x[:,:,0]-145)/60,0.,1.)
 roi[:]=np.uint8(np.clip(x+a[...,None]*np.float32([-244,24,159])+.5,0,255))
 return image
@lru_cache(maxsize=1)
def plates(self):
 start=tint(self.still(0).copy())
 end=self.still(99).copy()
 end[3*522:]=start[3*313:3*394]
 tail=start[917:].copy()
 # Carry the complete divider, caption and thumbnail as a single rigid layer.
 return start,end,tail
# Pin positions obtained from the blue ink centroid in the reference at 60 Hz.
rise=np.float32([0,1,4,10,21,42,70,98,120,137,151,162,171,179,186,191,196,200,204,207,210,212,214,216,217.5,218.7,219.7,220.3,220.46,220.4,220.26,220.12,220.03,220.0])/220.
fall=np.float32([0,3,10,21,41,70,98,120,137,151,162,171,179,185,191,196,200,204,207,210,212,214,215.5,217,218.3,219.4,220.1,220.33,220.3,220.2,220.1,220.0])/220.
def fix(self,i,f):
 if self.key=='business_location':
  if i<40 or i>148:return tint(f)
  return f
 start,end,tail=plates(self)
 if i<=30 or i>=181:return start.copy()
 if 63<=i<=150:return end.copy()
 t=float(rise[i-30] if i<100 else 1.-fall[i-150])
 d=627.*t
 out=end.copy()
 yy=917+int(np.floor(d))
 place=cv.warpAffine(tail,np.float32([[1,0,0],[0,1,d-math.floor(d)]]),(out.shape[1],len(out)-yy),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 out[yy:]=place
 # Reveal each line softly at the divider; the type keeps its own baseline.
 l=913
 ink=out[l:yy,80:1090]
 if len(ink):
  a=np.clip((len(ink)+4-np.arange(len(ink),dtype='f'))/52,0.,1.)[:,None,None]
  for y0,y1 in [(309,328),(341,361),(372,393),(393,411),(421,442),(454,475),(486,508)]:
   aa=max(0,3*y0-l);bb=min(len(ink),3*y1-l)
   if bb>aa:a[aa:bb]=curve((yy-3*y1+2)/27)
  ink[:]=np.uint8(255+(ink.astype('f')-255)*(a*a*(3.-2.*a))+.5)
 # The disclosure chevron turns on its centre rather than dissolving.
 slot=start[822:893,1061:1131]
 angle=180.*curve((i-30)/15.) if i<100 else 180.*(1.-curve((i-150)/15.))
 out[822:893,1061:1131]=cv.warpAffine(slot,cv.getRotationMatrix2D((34.5,35),angle,1),(70,71),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 return out
