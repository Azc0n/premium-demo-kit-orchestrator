"""Move settings below a growing search result before its text becomes visible."""
import numpy as np,cv2 as cv

def ease(v):
 t=min(1.,max(0.,v))
 return t*t*(3-2*t)
def bots(self,i,f):
 import r8glide
 self.prefetch([32,62,103,108,123,128,143]+r8glide.requested(self.key))
 f=r8glide.scroll(self,i,f)
 if 103<i<123:
  return r8glide.slide(self,i,f)
 if 129<i<142:f=reply(self,i,f)
 if 130<=i<=419:
  from r8glass import bot_header
  f=bot_header(self,i,f)
 if 38<=i<55:
  old=self.still(32)
  ready=self.still(62)
  # Native Android recycler inserts the answer immediately over its help row.
  # Stretch the blank section at the bottom of the input and move the help
  # row with its original card edge. Let the actual answer rise into the gap.
  y=712
  depth=round(112*ease((i-38)/14.))
  f[y:y+depth]=old[659:660]
  f[y+depth:]=old[y:1170-depth]
  for side in (slice(None,49),slice(730,None)):
   f[699:y,side]=old[659:660,side]
  if depth:
   top=714
   bottom=y+depth+24
   t=ease((depth-21)/85.)
   piece=ready[top+112-depth:bottom+112-depth].copy()
   # Fade the last curved corner with the rest of the row.
   f[top:bottom]=cv.addWeighted(f[top:bottom],1.-t,piece,t,0)
  if depth==112:f[712:]=ready[712:]
 return f

def reply(self,i,live):
 # Track an invariant row of pixels in the left photograph. The anchors
 # are measured at y=1108 and y=442 before and after the chat scroll.
 # An Android hitch at 135 stopped the reply for an entire source frame.
 y=[1108,1066,978,869,761,666,589,533,497,473,456,447,443,442][i-129]
 prior=self.still(128)
 arrived=self.still(143)
 out=prior.copy()
 # Behind the travelling bubbles the wallpaper stays fixed in chat space.
 # Restore its visible side strips from the two natural resting positions.
 out[763:1055,:158]=arrived[763:1055,:158]
 out[763:1055,158:710]=prior[461:753,158:710]
 out[:307]=live[:307]
 # Round the chat surfaces with their actual antialiased edges.
 def layer(src,dy,L,T,R,B,r,kind):
  top=max(307,T+dy-3);bot=min(1170,B+dy+3)
  if top>=bot:return
  x0=max(0,L-14);x1=min(780,R+5)
  yy,xx=np.ogrid[top:bot,x0:x1]
  xx=xx.astype('f')+.5;yy=yy.astype('f')+.5-dy
  edge=r+1.-np.hypot(np.maximum(0.,r-np.minimum(xx-L,R-xx)),np.maximum(0.,r-np.minimum(yy-T,B-yy)))
  if kind=='incoming':
   tail=np.clip((yy-B+19.)/3.,0,1)*np.clip((L+25.-xx)/4.,0,1)*np.clip((B+1.-yy),0,1)
   edge=np.maximum(edge,tail)
  q=out[top:bot,x0:x1]
  s=src[top-dy:bot-dy,x0:x1]
  q[:]=np.uint8(.5+q+(s.astype('f')-q)*np.clip(edge,0.,1.)[...,None])
 layer(prior,y-1108,338,778,443,823,21,'date')
 layer(prior,y-1108,21,835,677,1048,32,'incoming')
 layer(arrived,y-442,159,393,759,1048,32,'reply')
 # Use the real glass, including the moving colour under the input.
 yy,xx=np.ogrid[1060:1170,:780]
 dx=np.maximum(0.,np.abs(xx-389.5)-327.)
 bar=np.hypot(dx,yy-1111.)
 w=np.clip((48.-bar)*.32,0.,1.)
 # A tiny amount of camera defocus near the moving lower lip.
 chrome=live[1060:].astype('f')
 q=out[1060:]
 q[:]=np.uint8(.5+q+(chrome-q)*w[...,None])
 return out
