"""Restore the last 25 dp of the two physical, bottom-framed Android takes."""
from functools import lru_cache
from pathlib import Path
import json
import os
import subprocess

import cv2 as cv
import numpy as np


@lru_cache(2)
def lower(self):
 # The 874dp Android Emulator capture includes the navigation gesture.
 # Read those last 75 physical rows from the same WebM exposures as the
 # lossless edit. The archive is read-only. A scratch cache is optional.
 path=next(self.out.glob('*.raw.webm'))
 picks=json.loads(next(self.out.glob('*.picks.json')).read_text())['picks'][:self.n]
 values=sorted(set(picks))
 temp=os.environ.get('TELEGRAM_BOTTOM_CACHE')
 cache=None
 if temp:
  import hashlib
  key=hashlib.sha256(str((str(path),path.stat().st_mtime_ns,values)).encode()).hexdigest()
  cache=Path(temp)/('nav-'+key[:16]+'.npy')
  if cache.exists():return np.load(cache)
 def group(ns):
  if len(ns)<48:return '+'.join('eq(n,%d)'%idx for idx in ns)
  m=len(ns)//2
  return 'if(lt(n,%d),%s,%s)'%(ns[m],group(ns[:m]),group(ns[m:]))
 vf="select='%s',crop=1206:75:0:2547:exact=1,scale=780:49:in_color_matrix=bt601:in_range=tv:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=rgb24,settb=1/60,setpts=N"%group(values)
 data=subprocess.run(['ffmpeg','-nostdin','-v','error','-threads','3','-filter_threads','1','-i',path,
     '-an','-vf',vf,'-fps_mode','passthrough','-frames:v',str(len(values)),'-f','rawvideo','-pix_fmt','rgb24','-'],
     check=True,capture_output=True).stdout
 strips=np.frombuffer(data,dtype=np.uint8).reshape(len(values),49,780,3)
 out=strips[np.searchsorted(values,picks)]
 if cache:np.save(cache,out)
 return out

def smooth(x):
 t=np.clip(x,0.,1.)
 return (3.-2.*t)*t*t

@lru_cache(2)
def indicator(self):
 # The gesture handle itself comes from a clear, stationary exposure of
 # this take. Retain the real device width and edge coverage, including
 # the subpixel rounded tips and the system's semi-transparent dark ink.
 strip=lower(self)[100 if self.key=='no_ads' else 212]
 stamp=strip[14:36,277:503].astype('f')
 z=np.mean(stamp,axis=2)
 blank=cv.morphologyEx(z,cv.MORPH_CLOSE,np.ones((14,1),'u1'))
 level=np.maximum(1.,cv.GaussianBlur(blank,(7,5),1.8))
 ink=np.clip((blank-z-3.)/(level-3.),0.,.63)
 ink[:6]=0;ink[16:]=0
 ink[:,0:7]=0;ink[:,219:]=0
 return ink[...,None]

def show_handle(self,bottom):
 a=bottom[-35:-13,277:503]
 a[:]=np.uint8(.5+a*(1.-indicator(self)))

def without_handle(strip):
 a=strip.copy()
 tile=a[17:34,276:504]
 weight=np.arange(17,dtype='f')[:,None,None]/16.
 tile[:]=np.uint8(.5+tile[:1]*(1.-weight)+tile[-1:]*weight)
 return a

def channel(self,i,f):
 # The extra device strip includes moving channel text below the toolbar.
 # Diffuse it together with the glass already made by the native bar.
 out=np.vstack((f[49:],without_handle(lower(self)[i])))
 tiles=out[1106:]
 tiny=cv.resize(tiles,(31,4),interpolation=cv.INTER_AREA)
 frosted=cv.resize(cv.GaussianBlur(tiny,(7,5),1.8),(780,len(tiles)),interpolation=cv.INTER_CUBIC)
 t=smooth((np.arange(len(tiles),dtype='f')-1.)/14.)[:,None,None]
 tiles[:]=np.uint8(.5+tiles+(frosted.astype('f')-tiles)*t)
 show_handle(self,out)
 return out


def _upper_sticker(i,f,out):
 # Restoring the gesture area removes 49 pixels at the top of the
 # viewport. Take 20 of these from the empty gap above the video,
 # preserving the moving duck and the header of the rising picker.
 if i<=278:offset=0
 elif i==279:offset=-138
 elif i==280:offset=-253
 elif i<368:return
 else:offset=(-292,-254,-215,-181,-151,-125,-104,-87,-72,-59,-47,-36,-26,-18,-12,-7,-3,-1,0,0,0,0)[i-368]
 height=403+offset
 if 129<=i<=278:
  cap=263
  if i<=149:
   cap=(551,446,378,334,291,268,252,247,240,238,240,242,245,248,251,254,256,258,260,261,263)[i-129]
  if i>=275:cap=(263,296,382,506)[i-275]
  height=min(height,cap-51)
 if height<=0:return
 dst=out[:height,71:568]
 src=f[29:29+height,71:568]
 y,x=np.ogrid[:height,:497]
 amount=smooth(np.minimum(x,496-x)/26.)
 if height==403+offset:amount=amount*smooth((height-y)/6.)
 dst[:]=np.uint8(.5+dst+(src.astype('f')-dst)*amount[:,:,None])


def _quote(self,i,f,out):
 # Preserve the whole quoted question in the top margin, retaining the
 # timing of the original scroll. A slight uniform fit of the moving
 # sticker makes room for the question and the native gesture area.
 if not 284<=i<=365:return
 u=min(float(smooth((i-283.)/7.)),float(smooth((366.-i)/11.)))
 center=200
 if i<292:center=[490,418,368,309,270,240,220,208][i-284]
 if i>354:center=[207,221,243,273,317,359,416,478,545,611,688][i-355]
 extra=round(49.*u+8.*smooth((i-290.)/2.)*(1.-smooth((i-353.)/4.)))
 rise=extra-49
 # The caption must follow the same native pixels when scrolling back.
 end=min(1006,center+425)
 if rise>0:out[:rise]=f[:1]
 out[max(0,rise):center+5+rise]=f[max(0,-rise):center+5]
 # Re-register just the sticker and the open space around it. Keep the
 # glass, input and outgoing file at their normal native sizes.
 y0=center+5+rise
 y1=end-49
 if y1<=y0:return
 yy,xx=np.mgrid[y0:y1,:780].astype('f')
 k=1.-.08*u
 base=center+400.
 sy=(yy+49.-base-14.*u)/k+base
 sx=(xx-302.)/k+302.
 # Where the sticker has no visible ink, preserve real wallpaper from
 # the contiguous gap rather than sampling a neighbouring message.
 sy=np.clip(sy,center+6,end-3.)
 mid=cv.remap(f,sx,sy,cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT)
 # Register the native Winter asset at the fixed screen origin. Only
 # the sticker and the quote move. The wallpaper behind the whale keeps
 # its scale at the edges and on both sides of the caption.
 from upload import winter
 gain=(.957,.97,.98,.99,.995)[i-284] if i<289 else 1.
 wall=winter(self)
 ref=cv.remap(wall,sx,sy,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
 target=wall[49:49+y1]
 diffuse=min(float(u)*6.,1.)
 def place(dst,src,origin,base):
  ink=np.max(cv.absdiff(src,np.uint8(.5+gain*origin)),axis=2)
  opaque=cv.morphologyEx((ink>19).astype('u1'),cv.MORPH_CLOSE,np.ones((7,7),'u1'))
  # White reflections and translucent fills still belong to the body.
  for path in cv.findContours(opaque,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]:
   if cv.contourArea(path)>125.:cv.drawContours(opaque,[path],0,1,-1)
  edge=cv.dilate(opaque,np.ones((3,3),'u1'))
  k=(1.-cv.GaussianBlur(edge.astype('f'),(7,7),1.15))[...,None]*diffuse
  dst[:]=np.uint8(.5+src+(gain*base-src)*k)
 place(out[y0:y1],mid,ref,target[y0:])
 if rise>0:
  out[:rise]=target[:rise]
 start=max(0,rise)
 place(out[start:y0],out[start:y0],wall[start-rise:y0-rise],target[start:y0])


def upload(self,i,f):
 raw=lower(self)
 tail=without_handle(raw[i])
 if i<=120 or i>=283:
  # The 25dp navigation area in this demonstration covers a repeated
  # message below the composer. Use a fully exposed section of the same
  # Winter background, from this take, behind the genuine gesture handle.
  tail=without_handle(raw[300])
  if i<=120 or i>=358:
   f[1154:]=self.still(300)[1154:]
 elif 121<=i<=125:
  # Preserve the coverage of the actual picker as it enters over the
  # composer. Only the underneath duplicate is suppressed.
  for cur,plain in ((f[1154:],self.still(300)[1154:]),(tail,without_handle(raw[300]))):
   cover=smooth((cur.min(2).astype('f')-198.)/31.)[...,None]
   cur[:]=np.uint8(.5+plain+(cur.astype('f')-plain)*cover)
 elif 146<=i<=148:
  tail=without_handle(raw[155])
 elif 275<=i<=282:
  dy=(0,33,119,243,390,546,698,835)[i-275]
  panel=np.vstack([self.still(274)[1170-dy:],without_handle(raw[274])])
  tail=panel[:49]
 out=np.vstack((f[49:],tail))
 _upper_sticker(i,f,out)
 _quote(self,i,f,out)
 if 125<=i<=276:
  # At bottom framing the gallery glass lands 3 pixels below the input.
  # Lift its native shadow with the controls, leaving the gesture strip
  # and the attachment sheet's bounds fixed. Both now end at y=1106.
  yy,xx=np.mgrid[950:1142,:780].astype('f')
  alpha=float(smooth((i-124.)/7.)*smooth((278.-i)/3.))
  y=yy+3.*alpha*smooth((yy-950.)/42.)*smooth((1142.-yy)/23.)
  out[950:1142]=cv.remap(out,xx,y,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 if 121<=i<=128 or 276<=i<=282:
  # Frost labels that run behind the OS handle only while in motion.
  zone=out[1095 if i>=276 else 1112:]
  small=cv.resize(zone,(45,6),interpolation=cv.INTER_AREA)
  clean=cv.resize(cv.GaussianBlur(small,(7,7),1.35),(780,len(zone)),interpolation=cv.INTER_CUBIC)
  weight=smooth((np.arange(len(zone),dtype='f')-4.)/(25. if i>=276 else 22.))[:,None,None]
  zone[:]=np.uint8(.5+zone+(clean.astype('f')-zone)*weight)
 show_handle(self,out)
 return out
