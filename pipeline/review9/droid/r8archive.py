"""Keep archive captions in arrival order and settle the horizontal page turn."""
import cv2 as cv
import numpy as np

def captions(self,i,f):
 # Only these rows of the current caption are visible between flying
 # cards. Keep the archive shadow and crop the native glyphs at its edge.
 bands={48:(493,500),49:(480,500),50:(470,500),51:(470,487),57:(486,500),58:(472,489)}
 if i not in bands:return
 t,b=bands[i]
 final=self.still(77)[t:b]
 old=self.still(37)[t:b]
 left=230 if i<55 else 358
 right=713
 # Truncate at a complete glyph and retain the original ellipsis.
 # In the receding corner, suppress the last stem of the old suffix.
 if i in (48,49,57,58):f[470:t,697:713]=255
 dest=f[t:b,left:right].astype('f')
 now=final[:,left:right].astype('f')
 arrived=old[:,148:148+right-left].astype('f')
 f[470:476,713:716]=255
 if i<55:arrived[:,707-left:]=255
 # Estimate the shadow over this row separately from its ink.
 light=np.clip(dest/np.maximum(now,1.),.90,1.)
 f[t:b,left:right]=np.uint8(.5+arrived*light)

def settle(self,i,f):
 # The Android source exposes two sets of title glyphs at the same
 # position for three ticks. Resolve the departing card out of focus.
 t=i-69
 plate=self.still(77)[379:471,129:673].copy()
 region=f[379:471,129:673]
 tile=self.still(68)[382:461,167:615]
 size=(416,387,362)[t]
 h=(71,65,61)[t]
 x=round((780-size)*.5)
 y=(392,401,408)[t]
 a=(.91,.56,.16)[t]
 radius=(2.15,4.45,6.35)[t]
 roi=plate[38:77,12:241]
 if t<2:
  soft=cv.GaussianBlur(roi,(0,0),3.7 if t==0 else 1.3)
  roi[:]=cv.addWeighted(roi,.17+.24*t,soft,.83-.24*t,0.)
 layer=cv.resize(tile,(size,h),interpolation=cv.INTER_AREA)
 layer=cv.GaussianBlur(layer,(0,0),radius)
 yy,xx=np.ogrid[:h,:size]
 falloff=np.minimum(np.minimum(yy,h-1-yy),np.minimum(xx,size-1-xx)).astype('f')
 mask=a*np.clip((falloff+2.)/(3.+radius),0.,1.)[...,None]
 out=plate[y-379:y-379+h,x-129:x-129+size]
 out[:]=np.uint8(.5+out+(layer.astype('f')-out)*mask)
 region[:]=plate

def fix(self,i,f):
 self.prefetch([37,68,77,112,148])
 if 47<=i<=60:f[385:,772:]=self.still(37)[385:,772:]
 if 48<=i<=58:captions(self,i,f)
 if 69<=i<=71:settle(self,i,f)
 if 112<i<147:
  # There is no movement in either chat list relative to its own pane.
  # Preserve live tab and shadow pixels above the first avatar.
  u=(i-112.)/35.
  x=round(780.*u*u*(3.-2.*u))
  f[401:,:780-x]=self.still(112)[401:,x:]
  f[401:,780-x:]=self.still(148)[401:,:x]
 return f
