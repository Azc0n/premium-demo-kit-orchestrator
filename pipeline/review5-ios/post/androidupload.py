"""Drive real gallery and document panels using the reference page offset."""
from paths import *
from cuts import curve
from filepager import X
def fix(self,i,f):
 # Damp the last 18 points of the attachment opening. Keep the live gesture bar.
 if 133<=i<=150:
  y=(25,10,2,-5,-8,-9,-9,-8,-7,-5,-4,-2,-1,-3,-2,-2,0,0)[i-133]
  ynew=(25,11,2.2,-2.9,-5.2,-6,-5.5,-4.6,-3.6,-2.6,-1.8,-1.14,-.7,-.42,-.25,-.12,-.04,0)[i-133]
  if abs(y-ynew)<.08:return f
  h,w=f.shape[:2];s=w/402.
  z=(ynew-y)*s
  S=round(91*s);E=round(514*s)
  imp=f.copy()
  imp[S:E]=cv.warpAffine(f[S:E],np.float32([[1,0,0],[0,1,z]]),(w,E-S),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
  return imp
 if not 182<=i<=217:return f
 h,w=f.shape[:2];s=w/402.
 y=round(130.75*s);z=round(515*s)
 a=self.still(181);b=self.still(209)
 out=f.copy()
 out[round(95*s):y]=a[round(95*s):y]
 # Live photo and file pages stay in a single tray. Do not replace the
 # swinging crane, the control labels, the native selection or the home bar.
 if i<210:
  travel=X[min(29,i-180)]/395.
  L=round(s*12)
  pages=np.concatenate([a[y:],np.pad(b[y+4:],((0,4),(0,0),(0,0)),mode='edge')],axis=1)
  dx=travel*w
  img=cv.warpAffine(pages,np.float32([[1,0,-dx],[0,1,0]]),(w,h-y),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
  out[y:]=img
 else:
  off=[2,2,2,2,1,1,0,0][i-210]
  if off:
   out[y:]=cv.warpAffine(f[y:],np.float32([[1,0,0],[0,1,off*s]]),(w,h-y),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 # Keep the live rounded toolbar silhouette over the travelling cells.
 yy,xx=np.ogrid[z:h,:w]
 d=np.hypot(np.maximum(np.abs(xx/s-201)-167,0),np.maximum(np.abs(yy/s-544.)-.5,0))
 alpha=np.clip((32.-d)*.27,0.,1.)
 alpha[np.broadcast_to((yy>585*s)&(yy<598*s)&(xx>132*s)&(xx<270*s),alpha.shape)]=1.
 # Keep footer and its frosted backing in the actual native capture.
 alpha=np.maximum(alpha,np.clip((yy/s-516)/12.,0.,1.))
 out[z:]=np.uint8(out[z:]+(f[z:].astype('f')-out[z:])*alpha[...,None]+.5)
 return out
