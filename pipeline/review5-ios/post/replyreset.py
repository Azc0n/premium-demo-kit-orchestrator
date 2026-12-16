"""Keep the pre-scroll messages below the input on Quick Replies iOS."""
import numpy as np, cv2 as cv
def fix(self,i,f):
 if not 552<=i<=559:return f
 # The prepend first lays out the old chat at its pre-animation position,
 # then pushes it *down* for 8 frames. The foreground is already on its
 # correct trajectory. Preserve the foreground and its measured displacement.
 old=self.still(551)
 if i==552:return old.copy()
 plate=self.still(562)
 s=f.shape[1]/1206.
 dy=round(s*(2,9,20,35,56,81,111)[i-553])
 x0=round(245*s);x1=round(286*s)
 y0=round(770*s); y1=round(1550*s)-dy; y2=round(1638*s)-dy
 # Same captured wallpaper, including the unobstructed input glass.
 f[y0:,:x0]=plate[y0:,:x0]
 f[y2:]=plate[y2:]
 # Around the left edge and below the caption, use the clean edge of the
 # exact same bubble. Inside the bubble keep the original subpixel text.
 f[y0:y1,x0:x1]=old[y0+dy:y1+dy,x0:x1]
 a=f[y1:y2,x0:]
 b=old[y1+dy:y2+dy,x0:]
 ramp=np.clip((np.arange(len(a),dtype='f')[:,None]-6*s)/(22*s),0.,1.)
 ramp=np.maximum(ramp,np.clip((np.arange(a.shape[1],dtype='f')[None,:]*-1+67*s)/(24*s),0.,1.))
 a[-round(12*s):]=plate[y2-round(12*s):y2,x0:]
 ramp=np.minimum(ramp,np.clip((len(a)-1-np.arange(len(a),dtype="f")[:,None])/(11*s),0.,1.))[...,None]
 a[:]=np.uint8(a*(1.-ramp)+b*ramp+.5)
 return f
