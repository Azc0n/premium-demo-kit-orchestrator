"""Frost the status row without replacing system symbols from the recording."""
import cv2 as cv
import numpy as np

def status(self,f,stamp,weight=1.,shade=.78):
 if not weight:return f
 if not hasattr(self,'_icons'):
  icons=np.zeros((112,780),'f')
  ref=self.still(stamp)
  for a,b in ((39,140),(644,751)):
   piece=ref[23:75,a:b].astype('f').min(2)
   bg=cv.morphologyEx(piece,cv.MORPH_OPEN,cv.getStructuringElement(cv.MORPH_ELLIPSE,(21,21)))
   icons[23:75,a:b]=np.clip((piece-bg-6)/np.maximum(1.,246.-bg),0.,1.)
  self._icons=icons[...,None]
 small=cv.resize(f[:134],(60,13),interpolation=cv.INTER_AREA)
 clean=cv.resize(cv.GaussianBlur(small,(13,13),2.2),(780,134),interpolation=cv.INTER_CUBIC)[:112]
 layer=clean.astype('f')*shade
 layer+=(255.-layer)*self._icons
 band=f[:112]
 if self.key=='effects':
  # Keep the colour gradient, removing the outgoing message's last
  # line from the narrow zone above the header.
  y=np.arange(112,dtype='f')[:,None,None]
  layer+=(clean.astype('f')-layer)*np.clip((y-74.)/38.,0.,1.)
  mix=weight*np.clip((111.-y)/3.,0.,1.)
 else:mix=weight*np.clip((111.-np.arange(112,dtype='f'))/27.,0,1)[:,None,None]
 band[:]=np.uint8(.5+band+(layer-band)*mix)
 return f

def restore_symbols(self,f,source,white,light,opacity=1.):
 # Both clock and radio indicators are exact coverage masks extracted
 # from the same take. During a camera flash or a sheet crossing, tint
 # just those inked pixels independently of the surrounding animation.
 for a,b in ((47,133),(665,745)):
  region=np.s_[32:65,a:b]
  glyph=self.still(source)[region].astype('f')
  if white==0:
   alpha=np.clip(glyph.min(2)/153.,0.,1.)
  else:
   field=cv.morphologyEx(glyph.min(2),cv.MORPH_OPEN,cv.getStructuringElement(cv.MORPH_ELLIPSE,(21,21)))
   alpha=np.clip((glyph.min(2)-field-5.)/np.maximum(1.,245.-field),0.,1.)
  dest=f[region]
  level=236. if light else 11.
  dest[:]=np.uint8(.5+dest+(level-dest)*opacity*alpha[...,None])
 return f


from functools import lru_cache
def _ease(v):
 a=max(0.,min(1.,v));return a*a*(3.-2.*a)
@lru_cache(2)
def header_gap(bots):
 # Physical coverage of the three real 402dp controls. The live image
 # over their frosted surfaces, including animated effects, stays untouched.
 y,x=np.ogrid[107:237,:780]
 y=y.astype('f')+.5;x=x.astype('f')+.5
 dx=np.minimum(np.minimum(abs(x-56.4),abs(x-723.6)),np.maximum(abs(x-390.)-232.5,0.))
 d=np.hypot(y-155.35,dx)-44.8
 if bots:
  bot=np.hypot(np.maximum(0,abs(x-390.)-343.),np.maximum(0,abs(y-260.)-12.))-34.
  d=np.minimum(d,bot)
 return np.clip((d-1.)/1.75,0.,1.) if bots else np.clip((d+.3)/.8,0.,1.)
def _focus(a,ratio):
 h,w=a.shape[:2]
 small=cv.resize(a,(w//3,h//3),interpolation=cv.INTER_AREA)
 return cv.resize(cv.GaussianBlur(small,(0,0),ratio/3.),(w,h),interpolation=cv.INTER_CUBIC)
def _mix(dst,target,opacity):
 dst[:]=np.uint8(.5+dst+(target.astype('f')-dst)*opacity[...,None])
def bot_header(self,i,f):
 if not 130<=i<=419:return f
 strength=_ease((i-130)/5.)*(1.-_ease((i-407)/9.))
 if strength<=0:return f
 # The narrow margin between Daniel and the bot is empty at frame 128,
 # before the first exchange. Restore that exact wallpaper in the gap.
 _mix(f[107:237],self.still(128)[107:237],header_gap(True)*strength)
 if 138<=i<=182:
  # The first line originally stops six pixels behind the bot bar.
  # Retain the exposed line in full and leave room for the moving flower.
  line=[332,315,306,302][i-138] if i<142 else 300 if i<=180 else 293 if i==181 else 273
  shift=[2,7,11,14][i-138] if i<142 else 16 if i<=180 else 14 if i==181 else 9
  flower=f[line+23:line+73,39:102].copy()
  if i<=181:
   a=max(306,line-3)
   b=line+shift+25
   if a<b:
    q=f[a:b,39:653];q[:]=self.still(128)[953:954,247:248]
    dst=line+shift-3;n=max(306,dst)
    q=f[n:b,39:653]
    q[:]=self.still(128)[964+n-dst:964+b-dst,39:653]
  if i<=181:
   # Keep the complete flower on the second line while the first
   # baseline settles. The timestamp remains aligned with its own row.
   low=line+25+shift
   bottom=line+74
   mid=f[low:bottom,39:102]
   if len(mid):
    start=low-line-23-round(shift*.91)
    mid[:]=flower[start:start+len(mid)]
 # Let the last few pixels beneath the lower glass edge come into focus.
 lip=f[307:340]
 y=np.arange(33,dtype='f')[:,None]
 w=np.clip((18.-y)/16.,0,1)
 _mix(lip,_focus(f[305:357],5.6)[2:35],w*w*strength*.91)
 return f
def effect_header(self,i,f):
 if not 894<=i<=1051:return f
 strength=_ease((i-894)/5.)*(1.-_ease((i-1038)/13.))
 target=f[107:237];a=_focus(f[89:256],11.)[18:148]
 y=np.arange(107,237,dtype='f')[:,None]
 d=np.clip((226.-y)/16.,0.,1.)
 d=d*d*(3.-2.*d)
 # Particles cross the status band on top of the chat. Keep their colour.
 sat=np.ptp(target,axis=2).astype('f')
 preserve=np.clip((sat-70.)/80.,0,1)
 w=np.where(y>=199.5,1.,header_gap(False))*d*strength*(1.-preserve)
 _mix(target,a,w)
 return f
