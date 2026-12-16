"""Recover the sponsored bubble's lift from the two live device recordings.

The card, action labels, moving video and poll come from this platform's own
recording.  Only pixels hidden by the old flight need the backing wallpaper
and the exact sticker file used by both clients. Coordinates are 402 pts.
"""
from paths import *
from functools import lru_cache
sys.path.insert(0,str(W/'focus/rl'))
from rlottie_python import LottieAnimation

# Lower edge of the moving Duck Souls message, measured in the source shots.
_I=[164,164,171,186,201,216,238,258,281,295,306,313,318,323,326,328,330,332,333,334,335,335,336]
_D=[64,64,64,65,77,96,124,132,149,163,177,186,197,202,206,210,213,214,215]
# Same baseline in the manual take. The catch starts after the card crests.
_REF=[147,147,147,147,147,147,148,148,148,149,150,151,152,153,154,156,158,160,163,166,169,173,178,184,191,200,212,226,242,252,258,262,263,264]
_F=(122,123,125,127,129,131,133,135,137,139,141,145,150,154,158,164,170,175,178,180,182,184,186,188,190,192)
# Independent lift, width and tilt from the ad's white corners, with the
# last four samples seated on the bill of the actual new-design duck.
_SHAPE=np.array([
 [0,0,-5,-18,-34,-50,-64,-82,-95,-102,-104,-90,-22,17,16,10,9,-8,-23,-31,-39,-47,-57,-64,-68,-68],
 [1,1,.977,.932,.886,.838,.795,.757,.722,.693,.665,.65,.681,.684,.674,.66,.63,.56,.51,.475,.423,.333,.225,.108,.037,0],
 [0,0,.75,2.1,3.7,5.3,6.2,6.9,7.6,7.9,8.1,7.7,7.1,9.7,9.5,8.7,8.1,6.1,4.3,2.4,2,1.1,-1.9,-2,0,0],
 [0,0,.008,.053,.12,.215,.335,.475,.61,.724,.82,.965,1,1,1,1,1,1,1,1,1,1,1,1,1,1]
],dtype='f')
# birth, lifespan, initial centre, displacement, outer diameter, spin
_SPARKS=((131,22,102,403,5,16,26,68),(133,19,17,405,28,22,10,-92),
         (135,20,48,429,13,12,25,-74),(136,18,75,396,-8,33,16,82),
         (139,20,145,413,-9,19,21,-53),(142,17,11,430,16,2,12,65),
         (142,20,73,426,-31,-11,17,72),(144,17,167,404,11,20,12,67),
         (148,22,29,408,-13,21,14,-123),(151,21,97,415,-36,8,21,104),
         (151,21,210,343,12,16,16,-81),(153,20,223,353,16,10,10,-75),(149,17,25,325,-5,5,14,75),(163,24,136,363,-30,26,18,74))
def smooth(x):
 x=min(1.,max(0.,x));return x*x*(3-2*x)

def assets():
 a=P/'pipeline/review4-android/clips/no_ads/assets'
 return a if a.exists() else W/'android5/clips/no_ads/assets'

@lru_cache(maxsize=2)
def backing(w):
 pic=cv.cvtColor(cv.imread(str(assets()/'review-bg/Gaming.png')),cv.COLOR_BGR2RGB)
 zoom=874.*w/(402.*pic.shape[0])
 m=np.float32([[zoom,0,(w-pic.shape[1]*zoom)*.5],[0,zoom,-271.*w/402.]])
 return cv.warpAffine(pic,m,(w,w*3//2),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
@lru_cache(maxsize=1)
def duck():
 return LottieAnimation.from_tgs(str(assets()/'ducks/duck-catch.tgs'))

def paste(dst,src,a):
 a=a[...,None]
 dst[:]=np.clip(dst+(src.astype('f')-dst)*a+.5,0,255).astype('uint8')
def rect(h,w,r):
 yy,xx=np.ogrid[:h,:w]
 dy=np.maximum(r-np.minimum(yy+.5,h-yy-.5),0).astype('f')
 dx=np.maximum(r-np.minimum(xx+.5,w-xx-.5),0).astype('f')
 return np.clip(r+.5-np.sqrt(dy*dy+dx*dx),0.,1.)
@lru_cache(maxsize=2)
def card(edit,w):
 s=w/402.
 bx=(6.5,374.5,279.,512.) if edit.ios else (6.5,287.,299.,432.)
 a,b,c,d=[round(z*s) for z in bx]
 panel=edit.still(121)[b:d,a:c].copy()
 alpha=rect(d-b,c-a,14*s)
 return np.dstack((panel,np.uint8(255*alpha+.5))),((a+c)*.5,(b+d)*.5)
def stars(fr,i,top,s,ios):
 # The original paths follow the moving chat rather than the display.
 for start,dur,x,y,dx,dy,sz,spin in _SPARKS:
  t=(i-start)/dur
  if not 0<t<1:continue
  r=.5*sz*s*(math.sin(math.pi*t)**.68)
  x=(x+t*dx)*s
  y=(y+t*dy+top-156+(1 if ios else 23))*s
  if start>=148:
   y-=s*(42 if ios else 18)
   if start==163:y-=s*12
  # Keep the new-design poll and bottom bar in front.
  if r<.6 or y-r>fr.shape[0]:continue
  a=math.radians(-95+spin*t)
  pts=[]
  for j in range(10):
   direction=a+j*math.pi/5
   rad=r*(1 if j%2==0 else .438)
   pts.append([x+rad*math.cos(direction),y+rad*math.sin(direction)])
  cv.fillPoly(fr,[np.int32(np.array(pts)*16+.5)],(255,255,255),cv.LINE_AA,shift=4)

def fix(self,i,fr):
 if i<123 or i>=196:return fr
 ios=self.ios
 h,w=fr.shape[:2];s=w/402.;px=lambda v:round(v*s)
 arr=_I if ios else _D
 old=arr[min(i-122,len(arr)-1)]
 progress=(_REF[min(i-122,len(_REF)-1)]-147)/117.
 base=arr[0]+(arr[-1]-arr[0])*progress
 # Allow the taller current-design card room between the glasses and poll.
 # The last few points of the scroll settle while the card folds.
 base-=(19.5 if ios else 7.5)*smooth((i-137)/13.)*smooth((184-i)/13.)
 # The moving top post stays live at its recorded frame and playback speed.
 # In iOS the following poll sinks by 18 points as the ad leaves.
 stop=px(([518,518,520,522,524,526,529,531,533,534,535,536][min(11,i-123)]) if ios else 437.8)
 out=fr.copy()
 ramp=out[:stop]
 background=backing(w)[:stop]
 if i<185:
  ramp[:]=background
  y=px(base+2.5);d=px(old+2.5)-y
  clip=fr[d:d+y]
  dist=np.max(cv.absdiff(clip,background[d:d+y]),axis=2)
  show=cv.GaussianBlur((dist>26).astype('f'),(3,3),.6)
  # Preserve photographic content, including colours close to the gradient.
  show[:max(0,y-px(14)),px(11):px(338 if ios else 330)]=1.
  # Keep the complete circle behind the arrow rather than thresholding it.
  cv.circle(show,(px(365 if ios else 369),y-px(17.5 if ios else 27)),px(16.5),1.,-1,cv.LINE_AA)
  paste(ramp[:y],clip,show)
 else:
  y=px(base+3.)
  ramp[y:,:px(316)]=background[y:,:px(316)]
 # At release the mouth and both wings were hidden by the large placard.
 # Re-expose them with the source sticker on its recorded phase.
 x=px(21 if ios else 13.5);y=px(base+(13. if ios else 5.5));side=px(177 if ios else 200)
 bird=np.asarray(duck().render_pillow_frame(frame_num=(102+i)%180,width=side,height=side))
 b=ramp[y:y+side,x:x+side];rgba=bird[:b.shape[0]]
 aa=rgba[:,:,3].astype('f')/255.
 b[:]=np.minimum(255.,rgba[:,:,:3]+b*(1.-aa[:,:,None])+.5).astype('uint8')
 # Preserve the live view counter, time and share control. Their local
 # coordinates remain fixed relative to the duck throughout the spring.
 a,b,c,d=(106,164,251,208) if ios else (99,185,212,207)
 t=px(base+b);e=min(stop,px(base+d));l=px(a);r=px(c);y0=px(arr[0]+b)
 stamp=self.still(121)[y0:y0+e-t,l:r]
 if e>t:
  diff=cv.absdiff(stamp,backing(w)[y0:y0+e-t,l:r])
  mask=np.max(diff,axis=2)>31
  mask&=(stamp[:,:,2].astype('int16')>stamp[:,:,0].astype('int16')-20)
  if ios:
   # The arrow has a circular, transparent glass surround.
   cv.circle(mask.view('uint8'),(px(126),px(18)),px(15.8),1,-1)
  mask=cv.GaussianBlur(mask.astype('f'),(3,3),.7)
  paste(ramp[t:e,l:r],stamp,mask)
 stars(ramp,i,base,s,ios)
 if i<192:
  src,(x0,y0)=card(self,w)
  lift,scale,angle,side=[float(np.interp(i,_F,z)) for z in _SHAPE]
  x=x0*(1-side)+(109 if ios else 112)*s*side
  y=y0+lift*s
  y+=s*(19.5 if ios else 5.)*smooth((i-128)/12.)*smooth((176-i)/10.)
  # More room above the Android poll as the card lands.
  if not ios:y-=7.*s*smooth((i-144)/10.)*smooth((169-i)/9.)
  # Seat the final fold on the actual target, not on the old phone's size.
  y+=smooth((i-167)/21.)*(75 if ios else 42)*s
  y+=s*(14. if ios else 6.5)*smooth((i-167)/9.)*smooth((186-i)/9.)
  a=math.radians(angle);cs=math.cos(a)*scale;sn=math.sin(a)*scale
  u,v=src.shape[1]*.5,src.shape[0]*.5
  # Small vertical foreshortening reveals the beak without changing any type.
  k=1.-.16*smooth((i-124)/15.)
  tr=np.float32([[cs,-sn*k,x-cs*u+sn*k*v],[sn,cs*k,y-sn*u-cs*k*v]])
  box=cv.warpAffine(src,tr,(w,stop),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_CONSTANT)
  paste(ramp,box[:,:,:3],box[:,:,3].astype('f')/255.)
 if i<127:
  a,b,c,d=[px(i) for i in ((281,371,321,453) if ios else (302,283,348,367))]
  cv.addWeighted(self.still(121)[b:d,a:c],1-smooth((i-122)/5.),out[b:d,a:c],smooth((i-122)/5.),0,out[b:d,a:c])
 mix=smooth((196-i)/4.)
 if mix<.999:return cv.addWeighted(fr,1-mix,out,mix,0)
 return out
