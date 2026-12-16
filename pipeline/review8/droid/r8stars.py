"""The two payments, with the shared user-supplied gold star from the iOS scene."""
import numpy as np,cv2 as cv
from functools import lru_cache
from pathlib import Path

def ease(t):
 u=min(1.,max(0.,t))
 return u*u*(3-2*u)

@lru_cache(1)
def source():
 from rlottie_python import LottieAnimation
 motion=LottieAnimation.from_tgs(str(Path(__file__).parent/'assets/star.tgs'))
 # Frame 28 is the fully turned, opaque gold pose of the supplied sticker.
 im=np.asarray(motion.render_pillow_frame(28,width=240,height=240)).astype('f')
 im[:,:,3]/=255.
 im[:,:,:3]*=im[:,:,3:4]
 return im

def star(frame,x,y,diameter,alpha,angle=0.,yaw=0.,tilt=0.,bloom=.0):
 if diameter<2. or alpha<=.001:return
 pad=round(diameter*.76)+3
 l=max(0,round(x)-pad);r=min(780,round(x)+pad)
 t=max(0,round(y)-pad);b=min(1170,round(y)+pad)
 if r<=l or b<=t:return
 c=np.cos(angle);s=np.sin(angle)
 # Spin around the vertical axis while the front rolls towards the avatar.
 sx=diameter/240.*np.sqrt(.042+.958*np.cos(yaw)**2)
 sy=diameter/240.*(1-.09*np.sin(tilt)**2)
 mat=np.float32([[sx*c,-sy*s,0],[sx*s,sy*c,0]])
 mat[:,2]=np.float32([x-l,y-t])-mat[:,:2]@np.float32([119.5,119.5])
 icon=cv.warpAffine(source(),mat,(r-l,b-t),flags=cv.INTER_LINEAR)
 body=icon[:,:,:3].copy()
 edge=icon[:,:,3]
 if abs(yaw)>.01:
  shine=.33*np.sin(yaw*1.71)**8
  body+=shine*(255.*edge[:,:,None]-body)
 w=alpha*edge[:,:,None]
 field=frame[t:b,l:r]
 out=field*(1.-w)+body*alpha
 if bloom>.01:
  glow=cv.GaussianBlur(edge,(0,0),max(.7,diameter*.14))*bloom
  out+=(1.-w)*glow[...,None]*np.float32([255.,187.,62.])*alpha
 field[:]=np.uint8(np.clip(out+.5,0,255))

def fly(f,t,orbit):
 # Staggered launches keep five sprites visually separate as they approach.
 tracks=[(0,67,116.,126.,.06,1.85),(4,65,-114.,109.,-.14,1.51),
         (8,66,41.,119.,.21,1.25),(11,66,-36.,112.,-.13,1.67),
         (13,64,183.,99.,-.24,1.06)]
 for j,(offset,length,arc,width,tilt,spin) in enumerate(tracks):
  u=(t-offset)/length
  if not 0.<u<1.:continue
  q=u*u*(2.58-1.58*u)
  height=np.sin(np.pi*q)
  x=688.-531.*q+arc*height
  y=1108.-953.*q+height*(70.-.3*arc)
  size=(49.+(width-49.)*np.sin(np.pi*u)**.82)*(1.-.42*ease((u-.87)/.13))
  x=min(778.-size*.42,x)
  opacity=ease(u/.115)*(1.-ease((u-.94)/.06))
  roll=tilt*np.cos(1.4*np.pi*u)+.235*np.sin((3.1*u+j)*np.pi)
  yaw=np.pi*(spin*q+.15*j)
  star(f,x,y,size,opacity,roll,yaw,1.3*q,.12)
 # Use the same asset at smaller sizes for the short radial burst. The
 # animated highlights remain outside the face and don't obscure the name.
 v=t-66
 if 0<=v<34:
  for j in range(10):
   u=(v-j%4*.85)/29
   if 0.<u<1.:
    a=j*2.39996+.49
    radius=34.+(28.+(j%4)*7)*(1-(1-u)**2)
    x=157.+radius*np.cos(a+.38*u)
    y=155.+radius*np.sin(a+.38*u)+7*u*u
    r=(11.+j%3*5)*np.sin(np.pi*u)**.7
    star(f,x,y,r,.9*ease(u/.12)*(1.-ease((u-.47)/.53)),a+u*1.6,.38,bloom=.52)
 if 0<=v<orbit:
  amp=ease(v/7.)*(1-ease((v-orbit+11.)/11.))
  for n in range(3):
   theta=-1.68+n*(np.pi*2/3)+.006*v
   x=157.+np.cos(theta)*44.;y=155.+np.sin(theta)*44.
   scale=1.+.06*np.sin(.18*v+n)
   star(f,x,y,37.*scale*(.73+.27*amp),amp,theta+.53*np.pi,.18,bloom=.6)

def price(f,t):
 v=t/24.
 if not 0<v<1:return
 y,x=np.ogrid[1060:1150,620:770]
 tile=f[1060:1150,620:770]
 target=605.+v*189.-.50*(y-1106.)
 shine=np.exp(-((x-target)/18.)**2)
 blue=np.clip((tile[:,:,2].astype('f')-tile[:,:,0]-55.)/80.,0,1)
 gain=(.35*blue*shine*ease(v/.2)*(1-ease((v-.8)/.2)))[...,None]
 tile[:]=np.uint8(.5+tile+(255.-tile)*gain)

def fix(self,i,f):
 self.prefetch([530,584,600,674,686,700,789,825,829,838,891])
 sticker(self,i,f)
 import r8pay
 f=r8pay.fix(self,i,f)
 if 824<=i<971:
  # The native date would remain visible between the clock and the chat.
  # Keep the same glass diffusion as the header behind that narrow slit.
  gain=ease((i-824)/7.)*(1.-ease((i-960)/11.))
  tile=f[4:109,183:603]
  tiny=cv.resize(tile,(23,5),interpolation=cv.INTER_AREA)
  clean=cv.resize(cv.GaussianBlur(tiny,(9,5),2.3),(420,105),interpolation=cv.INTER_CUBIC)
  yy,xx=np.ogrid[:105,:420]
  mask=(gain*np.clip((105.-yy)/16.,0.,1.)*np.clip(np.minimum(xx,419-xx)/66.,0.,1.)).astype('f')
  tile[:]=np.uint8(.5+tile+(clean.astype('f')-tile)*mask[...,None])
  # Frost the gap between the glass controls and the payment notice,
  # preserving the actual rounded top edge and the text on the notice.
  tile=f[202:225,31:749]
  small=cv.resize(tile,(19,1),interpolation=cv.INTER_AREA)
  clean=cv.resize(cv.GaussianBlur(small,(7,1),1.65),(718,23),interpolation=cv.INTER_CUBIC)
  tile[:]=cv.addWeighted(tile,1.-gain,clean,gain,0.)
 if 550<=i<=574:price(f,i-550)
 if 791<=i<=815:price(f,i-791)
 if 684<=i<=832:fly(f,i-684,81)
 if 831<=i<=953:fly(f,i-831,54)
 return f

@lru_cache(1)
def wolf_movie():
 from rlottie_python import LottieAnimation
 return LottieAnimation.from_tgs(str(Path(__file__).parent/'clips/message_privacy/assets/wolf-original.tgs'))

@lru_cache(24)
def dog_pose(j):
 return np.asarray(wolf_movie().render_pillow_frame(j,width=390,height=390))

def sticker(self,i,f):
 # Template matching against the user's 180-frame TGS puts the device's
 # sticker canvas at x=25 and the artwork at tick i-722. On the listed
 # ticks the Android recording reused a texture from the preceding draw.
 recovered={796:(73,636),799:(76,628),806:(83,600),807:(84,600),812:(89,600),
            817:(94,600),823:(100,600),826:(104,636),827:(104,633),828:(104,615),
            829:(104,587),830:(104,564),831:(105,542),832:(106,523)}
 if i not in recovered:return
 source,old=recovered[i]
 top=old
 if i>=826:
  # Sending the message closes a two-line editor before the list rises.
  # Continue the movement immediately, avoiding a one-line downward jump.
  top=(598,592,581,566,550,534,521)[i-826]
  delta=600-top
  start=207 if i<829 else 332
  f[start:653]=self.still(825)[start+delta:653+delta]
  if i<829:
   # The real notice is partly clipped on the first frame it is drawn.
   # Ease the complete card in over the moving, intact date and message.
   dy=(8,4,1)[i-826]
   t=ease((i-825.)/4.)
   layer=self.still(829)[223:333,28:752]
   yy,xx=np.ogrid[223:333,28:752]
   corner=np.hypot(np.maximum(0.,np.abs(xx-389.5)-331.),np.maximum(0.,np.abs(yy-277.5)-25.))
   weight=(t*np.clip(28.-corner,0.,1.))[...,None]
   area=f[223+dy:333+dy,28:752]
   # Diffuse the disappearing date through the translucent card until the
   # native text has fully settled. The row beneath it stays in focus.
   # The existing date disappears into the glass. Keep its dark ink
   # from showing through the new title on the first two exposures.
   draw=ease((i-825.)/1.55)
   we=np.clip((100.-np.abs(xx-390))/28.,0,1)*np.clip((56.-np.abs(yy-277.))/14.,0,1)*draw
   paper=self.still(686)[223+dy:333+dy,28:752]
   area[:]=np.uint8(.5+area+(paper.astype('f')-area)*we[...,None])
   blurred=cv.GaussianBlur(area,(0,0),7.+15.*t)
   under=area+(blurred.astype('f')-area)*np.clip(5.5*weight,0.,1.)
   area[:]=np.uint8(.5+under+(layer.astype('f')-under)*weight)
 if not hasattr(self,'_paper'):
  plate=np.vstack([self.still(700)[:854],self.still(530)[854:]])
  plate[810:862,324:449]=self.still(789)[810:862,324:449]
  self._paper=plate
 # Mask only the old pose. The wallpaper is exposed in native frame 700
 # above the delivered message and in frame 530 below the payment card.
 m=cv.dilate(dog_pose(source)[:,:,3],np.ones((9,9),np.uint8))>1
 region=np.s_[old:old+390,25:415]
 f[region][m]=self._paper[region][m]
 pose=dog_pose(i-722)
 alpha=pose[:,:,3:4].astype('f')/255.
 out=f[top:top+390,25:415]
 out[:]=np.uint8(.5+pose[:,:,:3]*alpha+out*(1.-alpha))
