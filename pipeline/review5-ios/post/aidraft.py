"""Follow the composer's actual four lines during AI Editor expansion."""
import numpy as np, cv2 as cv
def fix(self,i,f):
 if 181<=i<=188:a=180
 elif 781<=i<=787:a=780
 else:return f
 s=f.shape[1]/390.;n=i-a-1
 def p(x):return round(s*x)
 if a==180:
  Y=[470,430,379,357,313,273,237,211]
  X=[38,34,28,25,20,16,12,9]
  leakage=[.173,.155,.137,.128,.095,.057,.022,.011]
 else:
  Y=[464,402,378,332,305,256,220]
  X=[37,31,28,22,20,14,10]
  leakage=[.193,.17,.159,.113,.087,.046,.009]
 base=self.still(a)
 l,t=p(X[n]),p(Y[n]);roi=f[t:,l:]
 # The editor's material carries the old input below the rising sheet. Remove
 # its contribution once, before carrying the actual captured ink upward.
 bg=base[t:,l:].astype('f')
 yy,xx=np.ogrid[:roi.shape[0],:roi.shape[1]]
 radius=p(26)
 alpha=np.clip((radius-np.hypot(np.maximum(0,radius-xx),np.maximum(0,radius-yy)))/(2.5*s),0,1).astype('f')
 alpha*=np.clip(np.minimum(xx,yy)/(2.5*s),0,1)
 level=leakage[n]
 if a==180 and n>=3:
  # The emoji is still playing and rotates beneath the material.
  # Use the current phase's low spatial frequencies, not stale highlights.
  damp=np.clip((148*s-xx-l)/(50*s),0.,1.)*np.clip((414*s-yy-t)/(34*s),0,1)
  level=(level*(1.-.33*damp)).astype('f')[...,None]
 panel=roi.astype('f')+(roi-bg)*(level/(1.-level))
 # Guard against sparkle movement and the dimmer changing behind each tap.
 # Use the true palette of this material in the first few defocused frames.
 if n<5:
  floor=(230,229,225,214,203)[n]
  panel=np.maximum(panel,floor)
 # Moving emoji under the dimmer cannot be exactly matched by the hold.
 # Restore just the extra material softness inside the opening bounds.
 if n<7:
  sample=cv.resize(panel,None,fx=.45,fy=.45,interpolation=cv.INTER_AREA)
  sample=cv.GaussianBlur(sample,(0,0),s*.45*(1.5,2.7,3.25,3.,2.45,1.8,1.1)[n])
  panel=cv.resize(sample,(panel.shape[1],panel.shape[0]),interpolation=cv.INTER_CUBIC)
 if n<6:
  # The draft remains on its own baseline as the rest of the editor rises.
  # Its response gets softer independently of the controls and the header.
  top,bottom=p(484),p(576)
  left,right=p(56),p(310)
  crop=base[top:bottom,left:right]
  lum=crop.max(axis=2)
  dark=np.clip((242.-lum.astype('f'))/228.,0.,1.)
  dark=cv.GaussianBlur(dark,(0,0),s*(.81,1.73,2.8,3.8,5.2,6.1)[n])
  opacity=(.95,.78,.59,.36,.17,.06)[n]
  y=top-p((1.5,9.,16.,25.,35.,43.)[n])-t
  x=left+p((0.,1.,2.,4.,6.,8.)[n])-l
  dest=panel[y:y+crop.shape[0],x:x+crop.shape[1]]
  dest*=1.-opacity*dark[...,None]
  if n<5:
   # The two real accessory controls leave behind the draft as it lifts.
   # Preserve their hue and individual centres, including the send triangle.
   for centerX,centerY,radius in ((360,499,18),(361,557,21),(319,557,12)):
    cx=p(centerX);cy=p(centerY)
    r=p(radius)
    acc=base[cy-r:cy+r,cx-r:cx+r]
    target=panel[cy-t-r:cy-t+r,cx-l-r:cx-l+r]
    yy,xx=np.ogrid[-r:r,-r:r]
    am=np.clip((r-np.hypot(xx,yy))/(3.*s),0.,1.).astype('f')
    k=(.96,.75,.51,.31,.12)[n]
    target[:]+=k*am[...,None]*(acc.astype("f")-target)
 roi[:]=np.clip(roi+(panel-roi)*alpha[...,None]+.5,0,255).astype('u1')
 return f
