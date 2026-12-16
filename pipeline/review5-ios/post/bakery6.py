"""Business-hours disclosure and the place preview use the original phone rows."""
import numpy as np,cv2 as cv
from functools import lru_cache

def _ease(t):
 t=max(0.,min(1.,t));return t*t*(3.-2*t)

def _address(frame):
 # The current single-line address almost touches the pin. Reflow the
 # original city and country glyphs below the street without typesetting.
 h,w=frame.shape[:2];r=lambda v:round(v*w/402)
 y=r(331);gap=r(18);out=frame.copy()
 out[y+gap:]=frame[y:-gap]
 out[y:y+gap]=frame[y:y+1]
 top,bottom=r(311),r(332)
 x,z=r(228),r(311)
 out[top:bottom,x:z]=frame[top:bottom,r(320):r(320)+1]
 left=r(28)
 out[top+gap:bottom+gap,left:left+z-x]=frame[top:bottom,x:z]
 # Centre the thumbnail on both lines of the address.
 out[r(304):r(375),r(325):r(380)]=frame[r(302),r(376)]
 out[r(304)+gap//2:r(359)+gap//2,r(325):r(380)]=frame[r(304):r(359),r(325):r(380)]
 return out

@lru_cache(maxsize=4)
def _screen(edit,t):
 return _address(edit.still(t))
_REVEAL=[0,1,4,10,22,41,67,95,117,134,148,159,168,176,183,189,193,198,201,205,207,210,212,213.5,215,216.1,217,217.6,218]
_FOLD=[218,217,214,208,196,176,147,119,97,79,66,54,48,41,34,29,24,20,16,13,10,8,6,4,3,2,1,.3,0]
def _hours(edit,i,frame):
 compact=_screen(edit,0)
 if i<=30 or i>=177:return compact.copy()
 h,w=frame.shape[:2];s=w/402.
 q=(_REVEAL[min(i-30,len(_REVEAL)-1)] if i<149 else _FOLD[i-149])/218.
 spread=edit.still(92)
 cut=round(299*s)
 out=spread.copy()
 # The chevron rotates once while the rows are being uncovered.
 l,r,t,b=[round(v*s) for v in (363,381,269,287)]
 origin=compact[t:b,l:r]
 m=cv.getRotationMatrix2D(((r-l-1)/2,(b-t-1)/2),180*q,1.)
 out[t:b,l:r]=cv.warpAffine(origin,m,(r-l,b-t),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 y=cut+round(q*207*s)
 # A six-point light fade ends pattern fragments cleanly at the fold.
 if y>cut:
  band=min(round(7*s),y-cut)
  alpha=(np.arange(band,dtype='f')/max(1,band))[:,None,None]
  roi=out[y-band:y,round(22*s):round(380*s)]
  roi[:]=np.uint8(roi+(255.-roi)*alpha+.5)
 out[y:]=compact[cut:cut+h-y]
 return out

# Position of the pin relative to the original map, from hand-keyed frames.
_OPEN=[356,354,349,336,308,276,260,246,235,227,221,216,212,209,206,204,202,201,200.4,200]
_CLOSE=[200,201,207,222,251,276,299,313,323,331,337,342,345,349,351,353,354,355,355.6,356]
@lru_cache(maxsize=1)
def _map(edit):
 view=edit.still(86).copy()
 s=view.shape[1]/402.;h=round(54*s)
 # Use the profile's uniform material to key the actual status glyphs.
 # At this viewport the clock spans 20–30dp, the radio and battery 19–32dp.
 # Remove them from the moving layer, keeping its map colours intact.
 unscaled=edit.still(0)[:h]
 area=np.zeros((h,view.shape[1]),dtype=np.uint8)
 for l,r in ((24,66),(341,379)):
  area[round(16*s):round(35*s),round(l*s):round(r*s)]=1
 level=unscaled.astype('f').mean(2)
 profile=np.median(level[area>0])
 mask=cv.dilate(np.uint8((level<profile-8)*area),np.ones((3,3),np.uint8))
 clean=cv.inpaint(view[:h],mask,round(3*s),cv.INPAINT_TELEA)
 # Retain the unscaled map's own native status edges above its moving pixels.
 # At rest this ratio reconstructs the source exactly, including antialiasing.
 ratio=np.clip(view[:h].astype('f')/np.maximum(clean.astype('f'),1.),0.,1.12)
 view[:h]=clean
 return view,ratio
def _place(edit,i,frame):
 if 49<=i<=150:return edit.still(86).copy()
 base=_screen(edit,0).copy()
 if i<=30 or i>=169:return base
 full,ratio=_map(edit)
 h,w=frame.shape[:2];s=w/402.
 u=(356-(_OPEN[i-30] if i<49 else _CLOSE[i-150]))/156.
 x=352.-151.*u
 centre=335.-143.*u
 # Crop a single native map around the marker. The controls and footer
 # only appear when the viewport has grown sufficiently to contain them.
 x0=(330.*(1-u))*s;x1=(374.+28.*u)*s
 y0=(317.*(1-u))*s;y1=(361.+242.*u)*s
 l,r=max(0,int(x0)),min(w,round(x1));a,b=max(0,int(y0)),min(h,round(y1))
 scale=.36+.64*u
 # A centred zoom continues underneath the moving crop.
 # Centre the camera without cropping the leading edge of the footer.
 tx=(x-201*scale)*s-l;ty=(centre-192*scale)*s-a
 mat=np.float32([[scale,0,tx],[0,scale,ty]])
 tile=cv.warpAffine(full,mat,(r-l,b-a),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 # While the map is still small, clip tools rather than showing tiny replicas.
 rr=(5.+13.*_ease(u*3))*s*_ease((1-u)*13)
 yy,xx=np.ogrid[:b-a,:r-l]
 dx=np.maximum(rr-np.minimum(xx+.5,r-l-xx-.5),0.).astype('f')
 dy=np.maximum(rr-np.minimum(yy+.5,b-a-yy-.5),0.).astype('f')
 # A radius below half a pixel does not cut any pixel centre. Do not
 # apply the subpixel corner alpha to the entire interior of the map.
 mask=np.ones((b-a,r-l),dtype='f') if rr<.5 else np.clip(rr+.5-np.hypot(dx,dy),0.,1.)
 mask*=_ease(u*7.)
 # The fixed profile already has its own status. Apply the foreground only
 # to the patch covering it, never twice over the underlying screen.
 if a<len(ratio):
  h1=min(len(ratio),b)
  tile[:h1-a]=np.uint8(.5+np.clip(tile[:h1-a]*ratio[a:h1,l:r],0.,255.))
 shade=.19*_ease(u/.34)*_ease((1.-u)/.29)
 if shade>0:base=cv.convertScaleAbs(base,alpha=1.-shade)
 patch=base[a:b,l:r];patch[:]=np.uint8(.5+patch+(tile.astype('f')-patch)*mask[...,None])
 return base

def fix(self,i,f):
 return _hours(self,i,f) if self.key=='business_hours' else _place(self,i,f)
