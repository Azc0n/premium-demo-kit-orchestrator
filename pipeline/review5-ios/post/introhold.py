"""Preserve the outgoing native sticker's final expression as its layer recedes."""
from paths import *
from functools import lru_cache
@lru_cache(maxsize=4)
def layer(obj,anchor):
 # No unrelated pixels: foreground sampled from the last expressive pose
 # of the same sticker; backing inferred from its own neutral chat material.
 fr=obj.still(anchor).astype('f')
 if anchor==304:x,y,z,b=99,280,298,482
 else:x,y,z,b=118,285,291,471
 return fr[3*y:3*b,3*x:3*z]
def material(f,Y,X):
 # Fit the card backdrop from quiet bands to either side of the artwork.
 Y=np.clip(Y,270*3,490*3)
 l=f[Y,282:302].mean(axis=1,dtype='f');r=f[Y,906:926].mean(axis=1,dtype='f')
 return l[:,None,:]+(r-l)[:,None,:]*((X-292.)[None,:,None]/624.)
def fix(self,i,f):
 if not (306<=i<=315 or 486<=i<=495):return f
 first=i<340; anchor=304 if first else 484
 if first:x,y,z,b=99,280,298,482
 else:x,y,z,b=118,285,291,471
 n=i-anchor-2
 a=[1.,1.,.996,.973,.922,.842,.748,.655,.569,.506][n]
 g=([.985,.961,.933,.835,.687,.516,.344,.196,.094,.033] if first else [.988,.969,.933,.831,.655,.47,.298,.162,.071,.022])[n]
 # The pivot and the progress are measured on the live frames. The next
 # sticker remains live and no lettering is ever sampled into this patch.
 px=201.*3;py=(374.5 if first else 375.)*3
 left=round(px+(x*3-px)*a);right=round(px+(z*3-px)*a)
 top=round(py+(y*3-py)*a);bot=round(py+(b*3-py)*a)
 coords=np.float32([[a,0,px+(3*x-px)*a-left],[0,a,py+(3*y-py)*a-top]])
 src=layer(self,anchor)
 yy0=np.arange(3*y,3*b);xx0=np.arange(3*x,3*z,dtype='f')
 plate=material(self.still(anchor),yy0,xx0)
 ink=src-plate
 if n>=2:ink=cv.GaussianBlur(ink,(0,0),.28+(1.-g)*3.24)
 detail=cv.warpAffine(ink,coords,(right-left,bot-top),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 xx=np.arange(left,right,dtype='f');yy=np.arange(top,bot,dtype='f')
 other=material(f,yy.astype('i'),xx)
 width=float(9.*a)
 mix=(np.clip(np.minimum(xx-left,right-1-xx)/width,0,1)[None,:]*np.clip(np.minimum(yy-top,bot-1-yy)/width,0,1)[:,None])[...,None]
 region=f[top:bot,left:right]
 region[:]=np.uint8(np.clip(region+(other+g*detail-region)*mix+.5,0,255))
 return f
