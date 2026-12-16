"""Native paid-message artwork. Travel is measured in the 402-point viewport."""
from paid_assets import *
from cuts import curve
from functools import lru_cache

@lru_cache(maxsize=6)
def starasset(which):
 return LottieAnimation.from_tgs(str(fn[which]))
@lru_cache(maxsize=148)
def tex(which,frame):
 d=432 if which==3 else 285
 a=np.asarray(starasset(which).render_pillow_frame(frame_num=int(frame),width=d,height=d)).astype('f')
 a[:,:,:3]*=a[:,:,3:]/255.
 return a

def sprite(dst,x,y,diam,frame=45,turn=0,gain=1.,which=1):
 if gain<=.002 or diam<.9:return
 h,w=dst.shape[:2];s=w/402.
 src=tex(which,max(0,min(89 if which==3 else 45,int(frame))))
 half=src.shape[0]/2
 px,py=x*s,y*s
 r=diam*s*.722
 x0=int(max(0,px-r));y0=int(max(0,py-r))
 x1=min(w,int(px+r+2));y1=min(h,int(py+r+2))
 if x1-x0<2 or y1-y0<2:return
 mat=cv.getRotationMatrix2D((half-.5,half-.5),turn,diam*s/(half*2))
 mat[:,2]+=(px-x0-half,py-y0-half)
 z=cv.warpAffine(src,mat,(x1-x0,y1-y0),flags=cv.INTER_LINEAR)
 target=dst[y0:y1,x0:x1]
 target[:]=np.uint8(np.clip(target*(1.-gain*z[:,:,3:]/255.)+gain*z[:,:,:3]+.5,0,255))

@lru_cache(maxsize=1)
def field(self):
 src=self.still(425)
 s=src.shape[1]/402
 x,y,star=(66.,575.,174.) if self.ios else (57.,572.,169.5)
 left=int((x-3.5)*s);top=round((y-13)*s);bot=round((y+13)*s);right=round(215*s)
 letters=src[top:bot,left:right].astype('f')
 lum=letters.mean(2)
 # Keep the input's real frosted material under the moving letters.
 envelope=cv.morphologyEx(letters,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(round(9*s)|1,round(9*s)|1)))
 mask=(envelope.mean(2)-lum>4).astype('u1')
 matte=cv.dilate(mask,np.ones((5,5),'u1'))
 ground=cv.inpaint(np.uint8(letters),matte,3,cv.INPAINT_NS).astype('f')
 dark=np.percentile(lum,.8)
 alpha=np.clip((ground.mean(2)-lum)/np.maximum(1,ground.mean(2)-dark),0,1)
 alpha[alpha<.036]=0
 ink=np.zeros((len(letters),letters.shape[1],4),'f')
 region=np.abs((np.arange(ink.shape[1])+left+.5)/s-star)<8.75
 ink[:,:,:3]=letters-ground
 ink[:,:,3]=alpha
 return left,top,x,y,star,region,ground,ink

def price(self,i,f):
 l,t,x,y,star,region,ground,ink=field(self)
 s=f.shape[1]/402.
 # A single scale pulse touches down on the left type inset.
 def strength(a,b):return curve((i-a)/(b-a))
 u=strength(427,468)*(1.-strength(484,511))
 z=1.+.213*u+.027*math.sin(math.pi*strength(459,485))-.037*math.sin(math.pi*strength(502,521))
 gold=strength(450,474)*(1.-strength(489,513))
 morph=strength(428,445)*(1.-strength(493,514))
 holder=f[t:t+len(ink),l:l+ink.shape[1]]
 if not (427<i<523):return f
 restore=strength(427,434)*(1.-strength(517,523))
 im=f.copy()
 ctrl=im[t:t+len(ink),l:l+ink.shape[1]]
 ctrl[:]=np.uint8(ctrl*(1-restore)+ground*restore+.5)
 x0,y0,x1,y1=round((x-5)*s),round((y-17)*s),round(286*s),round((y+17)*s)
 b=im[y0:y1,x0:x1]
 m=np.float32([[z,0,l-x0+(z-1)*(l+.5-x*s)],[0,z,t-y0+(z-1)*(t+.5-y*s)]])
 src=ink.copy();src[:,region]*=(1.-morph)
 grown=cv.warpAffine(src,m,(b.shape[1],b.shape[0]),flags=cv.INTER_CUBIC)
 core=np.clip(grown[:,:,3],0,1)
 yy,xx=np.ogrid[:b.shape[0],:b.shape[1]]
 tint=gold*np.clip((i-450.-(xx/s)/28.)/9.,0,1)[...,None]
 a=np.clip(cv.dilate(core,np.ones((3,3),'u1'))*.76+.24*core,0.,1.)[...,None]
 base=b.astype('f')
 repro=base+grown[:,:,:3]
 painted=base*(1.-a)+np.float32([211,125,4])*a
 b[:]=np.clip(.5+base*(1-restore)+restore*(repro*(1.-tint)+painted*tint),0,255).astype('u1')
 px=x+(star-x)*z
 # Reverse the supplied plane-to-star path as the price comes into focus.
 if i<450:fr=45-32*strength(428,448)
 else:fr=13+32*strength(481,511)
 sprite(im,px-1.1*morph,y,16.5*z,frame=round(fr),gain=morph)
 if 429<=i<516:
  sprite(im,px,y-2,161,which=3,frame=i-429,gain=curve((516-i)/15)*.82)
 return im

# Each track contains the six 10-frame positions followed by the avatar.
# The artwork rotates from the native paper plane to the five-point shape.
paths_i=[
 [(369,567),(368,487),(367,413),(366,324),(370,220),(372,108),(364,86)],
 [(370,567),(366,510),(344,441),(328,361),(324,257),(346,147),(364,86)],
 [(370,567),(349,532),(316,515),(280,458),(263,352),(283,233),(364,86)],
 [(370,567),(319,545),(257,502),(200,414),(201,289),(280,162),(364,86)],
 [(370,567),(370,550),(365,495),(371,417),(354,310),(355,206),(364,86)]]
paths_a=[
 [(369,567),(363,470),(339,384),(306,279),(239,170),(138,90),(80,80)],
 [(369,567),(343,508),(296,438),(244,361),(182,248),(117,144),(80,80)],
 [(369,567),(357,539),(318,516),(247,459),(189,370),(130,256),(80,80)],
 [(369,567),(310,554),(253,515),(182,442),(112,339),(73,192),(80,80)],
 [(369,567),(370,530),(342,454),(308,380),(261,283),(194,176),(80,80)]]
def catmull(seq,step):
 t=max(0,min(5.9999,step));i=int(t);x=t-i
 a,b,c,d=np.float32([seq[z] for z in (max(0,i-1),i,i+1,min(6,i+2))])
 return .5*(2*b+x*(c-a+x*(2*a-5*b+4*c-d+x*(3*(b-c)+d-a))))
def fix(self,i,f):
 if 427<i<523:return price(self,i,f)
 if not 686<=i<959:return f
 ios=self.ios
 avatar=(364,86) if ios else (80,80)
 for start in (700,851):
  t=i-start
  if -14<=t<68:
   for j in (4,2,3,1,0):
    first=[-14,-10,-7,-5,-6][j];last=[56,59,65,61,67][j]
    if t<first or t>last:continue
    x,y=catmull((paths_i if ios else paths_a)[j],min(5,t*.1))
    if t>50:
     a=(t-50)/(last-50)
     x=x+(avatar[0]-x)*a;y=y+(avatar[1]-y)*a
    else:
     x=x+min(0,t)*.25;y=y-min(0,t)*.36
    enter=curve((t-first)/14.)
    exit=curve((last-t)/10.)
    side=[72,69,86,90,73][j]*enter*(.78+.22*exit)
    if j==0:side*=1.+.22*math.sin(curve((t+13)/16.)*math.pi)
    waves=[math.cos(t*.085),-math.sin(t*.096),-math.sin(t*.052),math.sin(t*.116),math.cos(t*.07)]
    spin=[-5,9,-24,24,-14][j]+waves[j]*[13,16,12,19,22][j]
    fr=[45,36,27,12,22][j]
    if not ios:
     fr=[35,43,28,14,23][j]
    # Time the native plane-to-star drawing independently along each path.
    if j==3:fr=round(9+10*curve((t-1)/17)+6*curve((t-40)/12)-9*curve((t-20)/10))
    if j==2:fr=round(19+7*curve((t+4)/16)+9*curve((t-22)/28))
    if j==4:fr=round(17+12*curve(t/25)+7*curve((t-20)/31))
    if j==0:gain=curve((t+14)/6.)
    if j==1:fr=round(28+14*curve((t-2)/31))
    side*=1.06
    sprite(f,x,y,side,fr,spin,exit*curve((t-first)/6.))
  if 54<=t<145:
   # Measured target stays fixed in the title bar while messages move behind it.
   age=t-54
   g=curve((90-age)/14)*curve((959-i)/10)
   x,y=avatar
   scale=1.+.10*math.sin(curve(age/27.)*math.pi)
   # Give the incoming stars a warm impact behind the avatar. Keep the
   # original photograph and its rim, even during the brief scale rebound.
   s=f.shape[1]/402.
   d=round(51*s);cx,cy=round(x*s),round(y*s)
   a,b=max(0,cx-d),max(0,cy-d)
   box=f[b:cy+d,a:cx+d]
   prev=box.copy()
   yy,xx=np.ogrid[b:b+len(box),a:a+box.shape[1]]
   dist=np.hypot(xx+.5-x*s,yy+.5-y*s)/s
   impact=curve((age+1)/4.)*curve((24-age)/16.)
   if impact>0:
    halo=np.exp(-((dist-23.)/9.)**2)*.84*impact
    box[:]=np.uint8(box+(np.float32([255,209,59])-box)*halo[...,None]+.5)
    sprite(f,x,y,(70.+10*math.sin(age*.23))*scale,45,14-age*1.8,impact)
    mask=np.clip((20.4-dist)*s+.45,0.,1.)[...,None]
    box[:]=np.uint8(box+(prev.astype('f')-box)*mask+.5)
   sprite(f,x,y,158*scale,which=3,frame=age,gain=g)
   # Five smaller satellites orbit and shrink as the real burst dissipates.
   for j in range(5):
    strength=curve((age-8-j*.71)/10.)*curve((85.-age)/17.)*g
    angle=-math.pi*.5+2.*math.pi*j/5.+.10*math.sin(age*.096)
    r=27.5+6.8*curve((age-12)/25.)
    side=(13.+10.*curve((age-27)/22.))*strength
    sprite(f,x+r*math.cos(angle),y+r*math.sin(angle),side,36+round(9*math.cos(.06*age+j)),angle*7+j*20,math.sqrt(strength))
 return f
