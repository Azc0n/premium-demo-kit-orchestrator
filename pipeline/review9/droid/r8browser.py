"""Synchronise Android's real site, sheet header and contrast at the inset."""
from functools import lru_cache
import cv2 as cv
import numpy as np

def ease(t):
 t=min(1.,max(0.,t))
 return t*t*(3.-2.*t)

@lru_cache(1)
def web_chrome(self):
 page=self.still(340)
 # The page's first CSS gradient is rooted at #050710. Continue the
 # captured starlight beneath the existing toolbar and the status row.
 sky=page[210:344].copy()
 sample=cv.resize(sky,(56,12),interpolation=cv.INTER_AREA)
 soft=cv.GaussianBlur(sample,(13,13),3.)
 field=cv.resize(soft,(780,209),interpolation=cv.INTER_CUBIC)[::-1].astype('f')
 tint=np.float32([5.,7.,16.])
 y=np.arange(209,dtype='f')[:,None,None]
 glow=.36*np.sin((y+.5)*np.pi/209.)**.7
 dark=tint+glow*(field-tint)
 # Keep the native title, address, close and dropdown shapes. Extract
 # their coverage from the solid toolbar at rest before compositing.
 ink=1.-page[92:204].astype('f')/255.
 dark[92:204]+=ink*(250.-dark[92:204])
 alpha=np.clip((255.-page[:85].astype('f'))/151.,0.,1.)
 return np.uint8(.5+dark),alpha

def fix(self,i,f):
 import r8glide
 self.prefetch([61,68,90,220,245,340,358]+r8glide.requested(self.key))
 f=r8glide.scroll(self,i,f)
 if 61<i<90:
  return r8glide.slide(self,i,f)
 if not 220<=i<=377:return f
 bar,alpha=web_chrome(self)
 if i<245:
  v=ease((i-220.)/25.)
  under=cv.convertScaleAbs(self.still(220),alpha=1.-.26*v)
  page=self.still(245)
 elif i<=358:
  v=1.;under=f.copy();page=f
 else:
  v=1.-ease((i-361.)/16.)
  under=f
  page=self.still(358)
 top=round(1170.*(1.-v))
 if top>=1170:return under
 # Anchor status icons to the phone, independently of the sheet.
 cut=min(85,top)
 pane=page.copy()
 pane[:209]=bar
 gleam=bar[:85].astype('f')
 pane[:85]=np.uint8(.5+gleam+alpha*(247.-gleam))
 r=max(0.,min(43.,top*.3))
 if top==0:return pane
 out=under.copy()
 frame=pane[:1170-top].copy()
 h=len(frame)
 rows=min(h,85)
 # Keep the clock on the correct side of the media boundary. Mask only
 # the glyphs themselves while the colour behind them changes.
 if rows:
  frame[:rows]=bar[:rows]
  if cut<85:
   n=85-cut
   a=alpha[cut:]
   frame[:n]=np.uint8(.5+bar[:n]+a*(247.-bar[:n]))
 if r>0:
  n=min(len(frame),round(r+1.))
  y,x=np.ogrid[:n,:780]
  dist=np.hypot(np.maximum(0.,r-np.minimum(x+.5,780.-x-.5)),np.maximum(0.,r-y-.5))
  w=np.clip(dist-r+.5,0.,1.)[...,None]
  frame[:n]=np.uint8(.5+frame[:n]+(out[top:top+n].astype('f')-frame[:n])*w)
 out[top:]=frame
 return out
