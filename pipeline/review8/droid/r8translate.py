"""Keep a single legible heading and quoted reply across all three translations."""
import cv2 as cv,numpy as np
from r8glass import status

def smooth(v):
 v=np.clip(v,0,1)
 return v*v*(3.-2.*v)
def blend(a,b,v):return cv.addWeighted(a,float(1-v),b,float(v),0)
def soft(img,r):
 if r<.2:return img
 return cv.GaussianBlur(img,(0,0),r)
def focus(a,b,x):
 v=smooth((x-.27)/.46)
 return blend(soft(a,4.5*smooth((x-.02)/.49)),soft(b,4.5*smooth((1.-x-.02)/.49)),v)
def title(self,i,out):
 # Original and translated names share a baseline in the client. Roll the
 # two captured runs through the same optically clipped toolbar instead.
 if 90<=i<=104:start=90;first=88;last=106
 elif 297<=i<=311:start=297;first=296;last=315
 else:return
 roi=np.s_[218:277,154:627]
 t=float(smooth((i-start-.5)/12.))
 a,b=self.still(first)[roi],self.still(last)[roi]
 strip=np.vstack([a,b])
 off=round(59*t)
 body=strip[off:off+59].astype('f')
 edge=(np.minimum(np.arange(59),58-np.arange(59))/13.).clip(0,1).astype('f')[:,None,None]
 mask=1.-np.sin(np.pi*t)**.67*(1.-edge)
 field=blend(a,b,t).astype('f')
 bg=field[:,:6].mean(1,keepdims=True)
 out[roi]=np.uint8(np.clip((body-bg)*mask+bg+.5,0,255))
def fix(self,i,f):
 import r8glide
 self.prefetch([0,88,106,191,236,267,296,315,346,359,369,448,461,496,533]+r8glide.requested(self.key))
 if 509<i<529:
  f=r8glide.slide(self,i,f)
 f=r8glide.scroll(self,i,f)
 turn(i,f)
 handoff(self,i,f)
 status(self,f,0,1.,.79)
 title(self,i,f)
 if 359<i<369 or 448<i<461:return language(self,i,f)
 if 301<=i<=344:at=301;ap=296;bp=346;ay,by=748,784
 elif 459<=i<=493:at=459;ap=346;bp=496;ay,by=784,775
 else:return f
 x=i-at
 native=f.copy()
 rows=f[674:811,452:599].mean((1,2))
 ids=np.where(np.diff(rows)<-14.)[0]
 edge=int(ids[-1]+676)if len(ids) else ay
 a,b=self.still(ap),self.still(bp)
 u=float(smooth((x-4)/26.))
 y=round(ay+(by-ay)*u)
 # Keep the speaker and quoted reply anchored during a language switch.
 # Measure the two heights from the actual bottom edge of the bubble.
 def second(img,z):
  core=img[585:z-39]
  return np.vstack((img[470:585],cv.resize(core,(780,y-624),interpolation=cv.INTER_CUBIC),img[z-39:z]))
 f[288:470]=focus(a[288:470],b[288:470],float(smooth(x/22.)))
 f[470:y]=focus(second(a,ay),second(b,by),float(smooth((x-5)/23.)))
 f[288:748,:94]=a[288:748,:94]
 # The dragon is live, anchored to the second message. Track the covered
 # wallpaper separately to preserve every native frame of the animation.
 raw=max(745,min(786,edge))
 d=raw-y
 if d:
  bottom=1064
  ymap=np.arange(y,bottom,dtype='f')
  ymap+=d*(1.-smooth((ymap-980.)/84.))
  tile=cv.remap(native,np.broadcast_to(np.arange(780,dtype='f'),(bottom-y,780)),np.broadcast_to(ymap[:,None],(bottom-y,780)),cv.INTER_CUBIC)
  f[y:bottom]=tile
 return f


def handoff(self,i,f):
 if not 238<=i<=247:return
 # Measure the left edge of the arriving chat at a run of uncovered
 # wallpaper below the navigation row. Keep one visible title per pane.
 tint=f[310:530].mean(axis=0)
 ids=np.where(tint[:,0]-tint[:,1]>49.)[0]
 blocks=[a for a in np.split(ids,np.where(np.diff(ids)>1)[0]+1)if len(a)>9]
 x=int(blocks[0][0]) if blocks else 780
 # Only the row behind the notification needs replacing.
 f[100:284,:x]=self.still(191)[100:284,:x]
 f[100:284,x:]=self.still(267)[100:284,:780-x]
 if i>=246:return
 u=smooth((i-237.)/9.)
 yy,xx=np.ogrid[107:289,:780]
 dx=np.maximum(np.abs(xx-389.5)-340.,0.)
 dy=np.maximum(np.abs(yy-197.)-50.,0.)
 alpha=np.clip(38.7-np.hypot(dx,dy),0,1)
 # The notification rises out of the way before the group title settles.
 y=107-round(183*u)
 card=self.still(236)[107:289]
 if u>.06:card=soft(card,min(9.,u*18.))
 n=max(0,-y);top=max(0,y);low=y+182
 blend_amt=(1.-smooth((u-.18)/.66))*alpha[n:,:,None]
 under=f[top:low]
 under[:]=np.uint8(.5+under+(card[n:].astype('f')-under)*blend_amt)


def turn(i,f):
 # The original plane turns in place. Track the baseline of its first line
 # and the lower part of the paragraph independently through the language
 # change. Only typeset ink follows this map. Emoji and counters stay live.
 if not 95<i<125:return
 source=[390,394,400,405,419,429,445,455,467,479,491,501,509,516,510,516,519,525,526,524,517,510,499,490,469,462,448,443,431,427,426]
 target=[390,393,399,407,417,429,442,455,467,479,490,500,508,514,518,520,522,523,523,521,516,508,498,487,475,463,452,442,434,428,426]
 y0=target[i-95]
 dy=y0-source[i-95]
 if not dy:return
 top=370 if i<111 else 390
 pivot=623 if i<111 else 616
 tail=dy*(pivot-680.)/(pivot-y0)
 if 107<=i<=115:tail=[0,1,11,10,7,3,1,-1,-1][i-107]
 def warp(a,b,focus,displacement,slope):
  y,x=np.mgrid[a:b,30:667].astype('f')
  d=displacement+(y-focus)*slope
  d*=smooth((y-a)/12.)*smooth((b-y)/(13. if a<900 else 37.))
  d*=smooth((x-30.)/10.)*smooth((667.-x)/10.)
  d*=np.maximum(smooth((x-87.)/12.),smooth((y-a-55.)/18.))
  f[a:b,30:667]=cv.remap(f,x,y-d,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 warp(top,824,y0,dy,(tail-dy)/(680.-y0))
 # The following post is taller. Its first two lines turn about a
 # different pivot and disappear naturally under the translucent footer.
 if i<106 or i>114:
  factor,offset=(1.22,463) if i<106 else (1.42,360)
  y1=y0*factor+offset
  warp(922,1085,y1,dy*factor,-dy*factor/(1205-y1))


def language(self,i,f):
 # Reuse the native, fully formed menu, including its own clips and
 # icons. The unreadable exposure in the emulator blended two sets of
 # text together. Bring each side into focus on its own side of the fade.
 opening=i<400
 if opening:
  phase=(i-359.)/10.
  bx,by,bottom=409,217,543
  x,y=[(429,261),(423,248),(418,236),(414,227),(411,222),
       (409,218),(408,215),(407,215),(408,216)][i-360]
  scale=(764.-x)/(764.-bx)
  plate=self.still(369)
  clean=self.still(359)
  end,side=602,383
 else:
  phase=(461.-i)/13.
  bx,by,bottom=365,220,1127
  x=bx
  y=by-[0,1,1,2,3,4,6,7,8,9,10,10][i-449]
  scale=1.
  plate=self.still(448)
  clean=self.still(346)
  end,side=1144,343
 top=187
 tile=np.s_[top:end,side:]
 orig=f[tile]
 bg=clean[tile].astype('f')
 yy,xx=np.ogrid[top:end,side:780]
 transform=np.float32([[scale,0.,x-side-(bx-side)*scale],[0.,scale,y-top-(by-top)*scale]])
 panel=cv.warpAffine(plate[tile],transform,(780-side,end-top),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 # Keep the original 1:1 horizontal and vertical edges of the rounded
 # card. Move the first menu around its right edge and lift the language
 # grid by the measured ten pixels on dismissal.
 h=(bottom-by)*scale
 w=764.-x
 radius=20.*scale
 dx=np.maximum(np.abs(xx-x-(w-1.)*.5)-w*.5+radius,0.)
 dy=np.maximum(np.abs(yy-y-(h-1.)*.5)-h*.5+radius,0.)
 distance=np.float32(np.hypot(dx,dy)-radius)[:,:,None]
 inside=np.clip(.5-distance,0.,1.)
 if not opening:
  # Separate the animated dragon at the bottom by recovering the native
  # alpha from adjacent wallpaper. Do not freeze it at a later pose.
  control=np.s_[690:800,277:374]
  under=self.still(461)[tile][control].mean()
  a=float(np.clip((orig[control].mean()-under)/(panel[control].mean()-under),0.,.995))
  alpha=inside*a
  recovered=(orig-panel*alpha)/np.maximum(1.-alpha,.02)
  recovered=np.clip(recovered,0.,255.)
  if a>.79:
   recovered=soft(recovered,3.5)
  bg[602:]=recovered[602:]
 # The glass begins to diffuse the chat before the first label can be
 # read. Retain the real shadow outside the edge throughout.
 depth=float(smooth(phase/.34))
 strength=float(smooth((phase-.18)/.71))
 softened=soft(bg,14.)
 bg+=(softened-bg)*np.clip((8.-distance)/11.,0.,1.)*depth
 if phase<.62:panel=soft(panel,.25+3.9*(1.-smooth(phase/.62)))
 body=bg+(panel.astype('f')-bg)*inside*strength
 over=np.clip((14.-distance)/9.,0.,1.)
 if opening:
  # At first contact the native panel briefly extends below its settled
  # shadow. Substitute the clear chat until the zoom catches the edge.
  shade=smooth((yy-200.)/16.)*smooth((xx-385.)/17.)
  over=np.maximum(over,np.float32(shade[:,:,None])*(1.-smooth((phase-.66)/.34)))
 orig[:]=np.uint8(np.clip(.5+orig+(body-orig)*over,0.,255.))
 return f
