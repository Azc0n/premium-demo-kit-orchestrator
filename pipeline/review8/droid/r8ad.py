"""Conform only the inline 24 Hz video to the app's 60 Hz time base."""
from functools import lru_cache
import cv2 as cv
import numpy as np

# Times of actual new source exposures identified in the Android playback.
# At 212 the film cuts to its second shot. Never interpolate across that cut.
exposures=(139,141,144,146,149,151,154,156,159,161,164,166,169,171,174,176,
           179,181,184,186,189,191,194,196,199,201,204,206,209,211,212,213,
           215,218,220,223,225,228,230,233,235,238)
roi=np.s_[:294,25:662]

@lru_cache(maxsize=2)
def pair(self,x,y):
 a,b=self.still(x)[roi],self.still(y)[roi]
 ga,gb=[cv.cvtColor(img,cv.COLOR_RGB2GRAY)for img in (a,b)]
 flow=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
 forward=flow.calc(ga,gb,None)
 backward=flow.calc(gb,ga,None)
 return a,b,forward,backward

@lru_cache(maxsize=1)
def grid():
 y,x=np.mgrid[:294,:637]
 return np.dstack([x,y]).astype('f')

def warp(sample,field,amount):
 # Invert a measured motion field in the neighbourhood of the destination.
 q=grid()-field*amount
 k=cv.remap(field,q,None,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
 q=grid()-(field*.37+k*.63)*amount
 return cv.remap(sample,q,None,cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)

def fix(self,i,f):
 import r8glide
 self.prefetch(list(exposures)+[240]+r8glide.requested(self.key))
 f=r8glide.scroll(self,i,f)
 if i==239:
  # The next exposure appears 24px higher as the channel scroll starts.
  # Register those pixels in film coordinates before temporal interpolation.
  from r8cadence import middle
  top=self.still(238)[24:294,25:662]
  later=self.still(240)[:270,25:662]
  film=middle(top,later)
  band=f[24:294,25:662]
  opacity=np.clip(np.arange(270,dtype='f')/10.,0.,1.)[:,None,None]
  band[:]=np.uint8(.5+band+(film.astype('f')-band)*opacity)
  return f
 if not 139<i<238 or i in (211,212,213):return f
 slot=(i-139)/2.5 if i<211 else 31+(i-213)/2.5
 n=int(slot);t=float(slot-n)
 a,b,ab,ba=pair(self,exposures[n],exposures[n+1])
 if t<1e-5:
  f[roi]=a
  return f
 left,right=warp(a,ab,t),warp(b,ba,1.-t)
 f[roi]=cv.addWeighted(left,1.-t,right,t,0.)
 return f
