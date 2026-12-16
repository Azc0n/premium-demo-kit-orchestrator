"""The moving video, progress readout, file picker and return animation."""
import cv2 as cv,numpy as np
from filepager import X

def ease(t):
 u=min(1.,max(0.,t))
 return u*u*(3.-2.*u)

def clean_top(self,i,f):
 # Four neighbouring poses uncover the continuous wallpaper under the
 # sliver of the preceding message now visible in the higher crop.
 if not hasattr(self,'winter'):
  self.winter=np.vstack([self.still(381)[:5],self.still(382)[5:18],self.still(383)[18:29],self.still(384)[29:41]])
 h=41
 if i in (277,278):h=(29,16)[i-277]
 if i in (382,383,384,385):h=(7,18,26,32)[i-382]
 field=f[:h].astype('f')
 background=self.winter[:h].astype('f')
 gain=np.mean(field[:,580:762],(0,1))/np.mean(background[:,580:762],(0,1))
 yy,xx=np.ogrid[:h,:780]
 alpha=(np.clip((h-yy)/5.,0.,1.)*np.clip(np.minimum(xx-94,524-xx)/12.,0.,1.))[...,None]
 f[:h]=np.uint8(np.clip(field+(background*gain-field)*alpha+.5,0.,255.))
 return f

def slide(self,i,f):
 # Hand-measured horizontal movement on the manual gallery and file pages.
 # A single continuous header and the real frosted tab bar stay in place.
 start=self.still(181)
 end=self.still(212)
 y=300
 delta=round(780*X[min(29,i-181)]/395.,2)
 pages=np.concatenate([start[y:],end[y:]],axis=1)
 content=cv.warpAffine(pages,np.float32([[1,0,-delta],[0,1,0]]),(780,1170-y),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 f[249:y]=start[249:y]
 t=np.clip((np.arange(y,1170,dtype='f')-1026)/20.,0.,1.)
 t=(t*t*(3.-2.*t))[:,None,None]
 f[y:]=np.uint8(.5+content+(f[y:].astype('f')-content)*t)
 return f

def travel(self,i,f):
 # The Android player is already running in the preroll. Restore those
 # frames to the same media bounds during the return, avoiding the play
 # glyph and a discontinuity of the size and time readouts at the loop.
 native=(-772,-710,-644,-562,-500,-429,-360,-292,-254,-215,-179,-146,-117,-108,-111,-122,-118,-99,-78,-56,-42,-25,-14,-6,-4,-4,-4,-4,-4)[i-361]
 dest=native if i<371 else (-181,-151,-125,-104,-87,-72,-59,-47,-36,-26,-18,-12,-7,-3,-1,0,0,0,0)[i-371]
 lead=clean_top(self,0,self.rewind[i-358].copy())
 if i>=385:return lead
 if i<363:return f
 # Keep the real video and sticker synchronized on their way back in.
 if i<371:
  f[:878+dest,:679]=lead[-dest:878,:679]
  return f
 # Move only the messages underneath the real input and attachment.
 bottom=982+dest
 boundary=[1034,1033,1032,1027,1013,1000,993,992,992,992,992,993,993,992][i-371]-3
 under=f[:boundary].copy()
 under[:bottom,:679]=lead[-dest:982,:679]
 # The next bubble moves out of view behind the glass. The unoccluded
 # colour strip under the message supplies the few newly visible rows.
 h=boundary-bottom
 y=np.arange(h,dtype='f')[:,None,None]
 background=cv.GaussianBlur(lead[979:989],(0,0),2.1)
 background=cv.resize(background,(780,h),interpolation=cv.INTER_LINEAR)
 base=self.still(368)
 art=base[690:690+h]
 fade=np.clip((h-y)/19.,0,1.)*(1.-ease((i-374)/5.))
 under[bottom:]=np.uint8(.5+background+(art.astype('f')-background)*fade)
 # The avatar and photo are narrower than the quoted reply. Preserve
 # uncovered wallpaper at the right side as that reply leaves.
 if i>=373:
  under[bottom-126:bottom,679:]=self.still(366)[bottom-126:bottom,679:]
 row,col=np.ogrid[:boundary,:780]
 rr=np.hypot((row-(boundary-52.)).astype('f'),(col-718.).astype('f'))
 mask=np.clip((rr-38.)/3.,0,1.)[...,None]
 f[:boundary]=np.uint8(.5+f[:boundary]+(under.astype('f')-f[:boundary])*mask)
 if i>=380:
  t=ease((i-380)/5.)
  f[989:]=cv.addWeighted(f[989:],1.-t,lead[989:],t,0.)
 return f

def fix(self,i,f):
 self.prefetch([155,181,212,274,*range(281,293),300,366,368,381,382,383,384])
 if 361<=i<390:f=travel(self,i,f)
 if i<=278:f=clean_top(self,i,f)
 if 133<=i<=151:
  # All album rows and the glass tab bar land as one native sheet. The
  # captured navigation inset previously snapped to its rest value later.
  dy=[28.,5.5,-8.,-14.7,-17.85,-17.08,-15.3,-12.9,-10.,-7.2,-5.,-3.2,-2.,-1.1,-.55,-.25,-.10,0.,0.][i-133]
  # Keep the real tab-bar animation independent from the upper grid.
  # The Gallery icon is still revealing itself at 133–138. The panel
  # itself is already home and must not jump down to meet the photos.
  exposed=(34,10,-5,-10,-17,-18,-17,-15,-12,-9,-6,-3,-1,-5,-4,-2,0,0,0)[i-133]
  delta=(5,4,2)[i-146] if 146<=i<=148 else 0
  lower=f[819:]
  yy,xx=np.mgrid[819:1170,:780].astype('f')
  w=np.clip((yy-848.)/181.,0.,1.)
  sy=yy-((dy-exposed)*(1.-w)+delta*w)
  lower=cv.remap(f,xx,sy,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
  body=self.still(155)[263:]
  y=263+int(np.floor(dy))
  real=dy-np.floor(dy)
  piece=cv.warpAffine(body,np.float32([[1,0,0],[0,1,real]]),(780,1170-y),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
  # Keep the waving sticker visible outside the rounded top margin.
  yy,xx=np.ogrid[:1170-y,:780]
  rim=45.-np.hypot(np.maximum(0.,45.-np.minimum(xx+.5,780.-xx-.5)),np.maximum(0.,45.+real-yy-.5))
  w=np.clip(rim+.8,0,1).astype('f')[...,None]
  f[y:]=np.uint8(.5+f[y:]+(piece.astype('f')-f[y:])*w)
  f[819:]=lower
 if 181<=i<=212:f=slide(self,i,f)
 if 281<=i<=291:f=file_reply(self,i,f)
 if 292<=i<=365:
  # Suppress the transient eight-pixel scrollbar in the clear margin.
  light=winter(self)[:,771:]
  a=np.clip(np.mean(light.astype('f')-f[:,771:],axis=2)/29.,0.,1.)
  f[:,771:]=np.uint8(.5+f[:,771:]+(light.astype('f')-f[:,771:])*a[...,None])
 if 275<=i<=282:
  # The system picker dropped an inset twice on consecutive decoder
  # exposures. Move the real page over the same live background with
  # uniform acceleration. The blue touch stays fixed in screen space.
  dy=[0,33,119,243,390,546,698,835][i-275]
  y=263+dy
  yy,xx=np.ogrid[:1170-y,:780]
  rim=45.-np.hypot(np.maximum(0.,45.-np.minimum(xx+.5,780.-xx-.5)),np.maximum(0.,45.-yy-.5))
  w=np.clip(rim+.8,0,1).astype('f')[...,None]
  piece=self.still(274)[263:1170-dy]
  f[y:]=np.uint8(.5+f[y:]+(piece.astype('f')-f[y:])*w)
 return f

def winter(self):
 # This is the original Winter asset in the captured chat. Register the
 # pattern to the unobstructed edges on either side of the sticker.
 if not hasattr(self,'winter_chat'):
  import os
  from pathlib import Path
  p=Path(os.environ['PW'])/'pipeline/review5-android/clips/more_upload/assets/review-bg/Winter.png'
  wallpaper=cv.cvtColor(cv.imread(str(p)),cv.COLOR_BGR2RGB)
  mat=np.float32([[.664,0,-1.63],[0,.6637,-477.69]])
  self.winter_chat=cv.warpAffine(wallpaper,mat,(780,1170),flags=cv.INTER_LINEAR)
 return self.winter_chat

def file_reply(self,i,f):
 # Android inserts the reply before it measures the sticker. Restore the
 # measured spacing of the settled chat while the picker slides down.
 # All sticker poses, replies, avatars and the upload control are from
 # the same device recording. The original play beat starts at 4.725 s.
 old=(796,677,563,503,414,362,318,278,265,229,214)
 move=(796,674,570,485,412,351,302,263,234,214,202)
 y=move[i-281]
 dy=y-old[i-281]
 bg=winter(self)
 start=self.still(292)
 if dy:
  mat=np.float32([[1,0,0],[0,1,dy]])
  f=cv.warpAffine(f,mat,(780,1170),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
 # Retain the alpha of the live sheet as it recedes.
 v=(.90,.920,.940,.957,.97,.98,.99,.995,1.,1.,1.)[i-281]
 body=bg.copy()
 # Recover the entire silhouette before it crosses a caption. At the
 # first exposure the app has not yet laid out the text beneath the tail.
 n=max(i,285);origin=old[n-281]
 pose=self.still(n)
 def layer(base,src,dst,ref):
  delta=np.max(cv.absdiff(src,ref),axis=2).astype('f')
  mask=np.clip((delta-27.)/24.,0.,1.)
  mask=cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((9,9),'u1'))
  # Fill the specular highlights within each silhouette even when
  # a highlight happens to equal the neighbouring wallpaper colour.
  hulls=cv.findContours((mask>.6).astype('u1'),cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
  for h in hulls:
   if cv.contourArea(h)>220.:cv.drawContours(mask,[h],0,1.,-1)
  out=base[dst];src=src[:len(out)];q=mask[:len(out),:,None]
  out[:]=np.uint8(.5+out+(src.astype('f')-out)*q)
 # The upper body and fountain keep their native phases. The complete
 # lower outline and its shadow are visible four frames into playback.
 r=np.s_[origin+5:origin+407,100:518]
 label=pose[r].copy();ref=bg[r].copy()
 if n<289:
  z=265-(1 if n in (285,286,288) else 0)
  end=self.still(289)[z+5:z+407,100:518]
  endbg=bg[z+5:z+407,100:518]
  yy,xx=np.ogrid[5:407,100:518]
  cut=(288,319,344,370)[n-285]
  a=np.clip((yy-cut+16)/16.,0,1.)*np.clip((np.hypot(xx-296.,yy-339.)-20.)/16.,0,1.)
  label[:]=np.uint8(.5+label+(end.astype('f')-label)*a[...,None])
  ref[:]=np.uint8(.5+ref+(endbg.astype('f')-ref)*a[...,None])
 if n<290:
  label[382:]=bg[origin+387:origin+407,100:518]
  ref[382:]=label[382:]
 layer(body,label,np.s_[y+5:y+407,100:518],ref)
 # Translate the caption and the file as a group, keeping the wallpaper
 # stationary. Both pass behind the actual bottom input glass.
 top=y+417
 if top<1170:
  r=np.s_[615:615+1170-top,:772]
  lower=start[r].copy()
  # Introduce the inline emoji at its native reveal, after scrolling.
  if i<291 and len(lower)>163:
   a=(lower[120:163,405:455].astype('f'))
   t=ease((i-287.)/5.)
   lower[120:163,405:455]=np.uint8(255.-(255.-a)*t+.5)
  layer(body,lower,np.s_[top:,:772],bg[r])
 # The edge of the composer and glass opacity come from the native pose.
 row=(1025,1033,1042,1046,1053,1056,1059,1063,1064,1067,1069)[i-281]
 yy,xx=np.ogrid[:1170,:780]
 under=body.astype('f')*v
 bg_mask=np.clip((yy-y-3.)/5.,0.,1.)
 if i<=286:under+=np.clip((1.-v)*4.,0.,.75)
 base=pose if i>=285 else self.still(i)
 edge=np.hypot(np.maximum(0.,55.-np.minimum(xx+.5,780.-xx-.5)),np.maximum(0.,row+41.-yy-.5))
 inset=42.-edge
 overlay=np.clip(inset+.25,0.,1.)*(yy<=1155)
 # The text passes through the glass rather than showing below its rim.
 a=np.clip((yy-row+17.)/24.,0.,1.)[...,None]
 under=under+(bg.astype('f')*v-under)*a
 overlay=overlay*np.clip((yy-row)/1.5,0.,1.)
 f[:]=np.uint8(.5+f+(under-f)*bg_mask[...,None])
 f[:]=np.uint8(.5+f+(base.astype('f')-f)*overlay[...,None])
 return f
