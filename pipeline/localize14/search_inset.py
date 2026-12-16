"""Use the native subscriber search lens at a constant distance from both edges."""
import subprocess
from pathlib import Path
import numpy as np
import cv2 as cv
from layout import split,blend,soft,scales
from scene_spec import GEOMETRY as G

W,H=G['width'],G['height']
PX=W/G['ios_width_pt']
EDGE=G['ios_bottom_inset_pt']*PX
R=G['ios_button_diameter_pt']*PX/2
CX,CY=round(W-EDGE-R),round(H-EDGE-R)
RADIUS=R+.5

def locate(luma):
    # Only the lens ink is dark inside this band. The rightmost component
    # excludes the occasional timestamp and thumbnail near the button.
    x0,y0=CX-30,CY-27
    m=np.uint8(luma[y0:CY+27,x0:W-16]<86)
    components=cv.connectedComponentsWithStats(m)[2][1:]
    for x,y,w,h,n in sorted(components.tolist(),reverse=True):
        if 35<=w<=42 and 35<=h<=42 and 200<=n<=680:
            return x0+x+(w-1)/2,y0+y+(h-1)/2
    raise ValueError('missing search glyph')

def check(luma):
    x,y=locate(luma)
    if max(abs(x-CX),abs(y-CY))>1:
        raise ValueError(f'iOS search inset changed: glyph at {x}, {y}')
    return x,y

def wallpaper(parts):
    # Fit the supplied Gaming wallpaper to the actual encoder's luma and
    # chroma. Use only exposed wallpaper to the right of the sticker.
    root=Path(__file__).resolve().parents[2]
    image=cv.imread(str(root/'pipeline/clips/no_ads/assets/bg4/Gaming.png'))
    image=cv.resize(image,(1210,2622))[813:,2:1208]
    image=cv.resize(image,(W,H),interpolation=cv.INTER_AREA)
    luma=parts[0]
    sample=np.dstack((luma,*(cv.resize(a,(W,H)) for a in parts[1:])))
    region=np.s_[353:692:3,468:764:3]
    src=image[region].reshape(-1,3).astype('f')
    observed=sample[region].reshape(-1,3).astype('f')
    matrix=np.c_[src,np.ones(len(src))]
    ok=np.ones(len(src),dtype=bool)
    for threshold in (15.,8.,5.):
        coef=np.linalg.lstsq(matrix[ok],observed[ok],rcond=None)[0]
        ok=np.max(np.abs(np.einsum('ij,jk->ik',matrix,coef)-observed),axis=1)<threshold
    if ok.mean()<.5:raise ValueError('channel backdrop registration failed')
    bg=cv.transform(image,coef.T.astype('f'))
    return (bg[:,:,0],*(cv.resize(bg[:,:,i],(W//2,H//2),interpolation=cv.INTER_AREA) for i in (1,2)))

class ChannelSearch:
    def __init__(self,src,platform,ease):
        assert platform=='iOS'
        frame=subprocess.check_output(['ffmpeg','-v','error','-nostdin','-threads','1',
            '-ss','2.033333','-i',str(src),'-frames:v','1','-f','rawvideo','-pix_fmt','yuv420p','-'])
        base=split(frame)
        ix,iy=locate(base[0])
        dx=round(ix-CX)
        if abs(iy-CY)>1 or abs(dx)>43:raise ValueError((ix,iy))
        self.delta=dx
        if not dx:return
        yy,xx=np.ogrid[:H,:W]
        old=np.hypot(xx-ix,yy-iy)
        new=np.hypot(xx-CX,yy-CY)
        cover=scales(soft((55.-old)/13.))
        alpha=scales(soft((RADIUS+1.3-new)/2.4))
        shadow=scales(.105*np.exp(-np.maximum(0,new-RADIUS)**2/224.))
        self.parts=[]
        for k,(b,bg,a,s,c) in enumerate(zip(base,wallpaper(base),alpha,shadow,cover)):
            scale=1 if k==0 else 2
            where=np.s_[1010//scale:1144//scale,614//scale:]
            crop=b[where]
            shifted=cv.warpAffine(crop,np.float32([[1,0,-dx/scale],[0,1,0]]),
                                  (crop.shape[1],crop.shape[0]),flags=cv.INTER_LINEAR)
            self.parts.append((where,bg[where].copy(),shifted,a[where].copy(),
                               s[where].copy(),c[where].copy()))
    def apply(self,data,i):
        if not self.delta:return
        for k,(plane,part) in enumerate(zip(split(data),self.parts)):
            rect,wall,button,alpha,shade,cover=part
            a=plane[rect]
            blend(a,wall,cover)
            blend(a,np.full_like(a,16 if k==0 else 128),shade)
            blend(a,button,alpha)
