"""Scale the player's recorded download wheel with the native glass readout."""
import numpy as np
import cv2 as cv
from functools import lru_cache

# Width of the real progress capsule on the emulator, measured at y495.
# Above 1.97×, measure the unrounded equator of the plate to include its
# last pixels. No angular interpolation is applied to the rotating arc.
width = [270,282,296,311,326,341,357,369,385,396,411,422,431,446,
         456,465,475,486,495,502,509,517,523,528,532,536,539]+[540]*27+[
         535,521,504,485,456,419,391,352,328,305,285,275,270]

@lru_cache(1)
def wheel():
 # A quadratic fitted to visible portions of the player's blurred field
 # estimates the pixels concealed by the small wheel. Both its faint
 # track and the stop control are retained from this exact exposure.
 y,x=np.mgrid[:57,:57].astype('f')-28.05
 r=np.hypot(x,y)
 phi=np.stack([np.ones_like(x),x,y,x*y,x*x,y*y],axis=-1)
 clear=((r>12.)&(r<17.))|((r>25.)&(r<27.5)&((x>-11)|(y>-11)))
 operator=cv.invert(phi[clear],flags=cv.DECOMP_SVD)[1]
 return phi,operator,clear,r

def progress(i,f):
 if not 6<i<72:return f
 scale=width[i-6]/270.
 src=f[472:529,128:185]
 phi,operator,clear,r=wheel()
 values=src[clear].astype('f')
 field=np.einsum('ijk,kp->ijp',phi,np.einsum('kj,jp->kp',operator,values))
 # The source includes antialiasing and the gray arc. Estimate white
 # coverage in that field, leaving the plate and its texture in place.
 ink=np.clip(np.mean((src-field)/np.maximum(1.,255.-field),axis=2),0.,1.)
 geometry=((r<11.7)|((r>17.)&(r<24.95)))
 ink*=geometry
 # Suppress residual compression noise outside the stroke.
 ink=np.clip((ink-.012)/.988,0,1)
 erase=np.clip((27.-r)/3.,0.,1.)[...,None]
 src[:]=np.clip(.5+src+(field-src)*erase,0,255).astype('u1')
 # Use the exact same top left anchor as the native label and time.
 area=f[470:596,126:252]
 y,x=np.mgrid[:126,:126].astype('f')
 moved=cv.remap(ink,(x+.5)/scale-2.5,(y+.5)/scale-2.5,cv.INTER_CUBIC,borderMode=cv.BORDER_CONSTANT)
 area[:]=np.uint8(.5+area+(255.-area)*np.clip(moved,0,1)[...,None])
 return f
