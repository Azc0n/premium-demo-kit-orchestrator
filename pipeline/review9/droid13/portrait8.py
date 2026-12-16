"""Filter the decoded portrait in its own moving circular coordinates."""
from functools import lru_cache
import cv2 as cv
import numpy as np


def feather(t):
    v=np.clip(t,0.,1.)
    return v*v*v*(10.+v*(-15.+6.*v))


def pose(i):
    # Positions recorded by the native flight. All values are dp before
    # conversion to 780 x 1170. The same arc is used by the demo client.
    t=i/60.
    lift=feather((t-.355)/.460)
    q=np.clip((t-1.765)/.665,0.,1.)
    travel=q*q*(3.-2.*q)
    bend=4.*travel*(1.-travel)
    expand=feather((t-2.72)/.52)
    x=((37.+28.*lift)*(1.-travel)+81.*travel+35.*bend)*(1.-expand)+84.*expand
    y=(376.66667*(1.-travel)+80.*travel)*(1.-expand)+109.*expand
    r=((26.+34.*lift)*(1.-travel)+(62./3)*travel+3.5*bend)*(1.-expand)+54.*expand
    s=780./402.
    return x*s-.5,y*s-.5,r*s


def phase(i,f):
    # During travel between two windows the presented Choreographer tick
    # is not exactly at the frame centre. Fit that fractional offset to
    # the edge of the captured video rather than to its internal motion.
    if not (22<=i<49 or 105<=i<147 or 163<=i<195):return i
    dt=np.arange(-120,121,2,dtype='f')/100.
    x,y,r=pose(i+dt[:,None,None])
    t=np.linspace(0.,2.*np.pi,80,endpoint=False,dtype='f')
    radii=r+np.asarray([-1.,1.],dtype='f')[None,:,None]
    grid=np.stack([x+radii*np.cos(t),y+radii*np.sin(t)],axis=-1).reshape(len(dt),-1,2)
    pairs=cv.remap(f,grid.astype('f'),None,cv.INTER_LINEAR).reshape(len(dt),2,-1,3)
    delta=cv.absdiff(pairs[:,0],pairs[:,1]).mean(-1)
    score=np.minimum(109.,delta).mean(-1)-1.3*dt**2
    return i+float(dt[score.argmax()])


def setup(e):
    e.portrait=[]
    for i,f in enumerate(e.src.frames(e.geo.crop,0,226)):
        x,y,r=pose(phase(i,f))
        x=int(x*256.)/256.
        y=int(y*256.)/256.
        x0=max(0,int(x-r)-3)
        y0=max(0,int(y-r)-3)
        tile=f[y0:int(y+r)+4,x0:int(x+r)+4].copy()
        e.portrait.append((x0,y0,x-x0,y-y0,r,tile))


def avatar(e,i,f):
    if i==0:setup(e)
    x0,y0,x,y,r,tile=e.portrait[i]
    h,w=tile.shape[:2]
    kernel=(.04,.19,.54,.19,.04)
    lo,hi=0,225
    out=tile.astype('f')*kernel[2]
    for step in (-2,-1,1,2):
        j=min(hi,max(lo,i+step))
        _,_,a,b,q,source=e.portrait[j]
        factor=q/r
        mat=np.float32([[factor,0.,a-factor*x],[0.,factor,b-factor*y]])
        sample=cv.warpAffine(source,mat,(w,h),flags=cv.WARP_INVERSE_MAP|cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        out+=sample.astype('f')*kernel[step+2]
    yy,xx=np.ogrid[:h,:w]
    opacity=feather((r-1.-np.hypot(xx-x,yy-y))/2.5)
    # Do not touch the live online indicator, which is drawn above the
    # small initial avatar. Nor the outside text, shadow or painted edge.
    if i<24:
        opacity*=feather((np.hypot(xx+x0-111.,yy+y0-769.)-15.)/3.)
    if i>=218:opacity*=feather((225.-i)/7.)
    opacity=opacity.astype('f')[:,:,None]
    copy=f.copy()
    copy[y0:y0+h,x0:x0+w]=np.uint8(.5+tile+(out-tile)*opacity)
    if i==224:del e.portrait
    return copy


def profile(e,i,f):
    if i==251:
        e.stream=e.src.frames(e.geo.crop,249,198)
        e.gray=[next(e.stream)[:779].copy()for _ in range(4)]
    if i<445:e.gray.append(next(e.stream)[:779].copy())
    else:e.gray.append(e.gray[-1])
    # Integrate the actual camera exposures. The controls are stationary
    # throughout these frames. Stop before the interactive pop starts.
    l,a,c,b,r=e.gray
    near=cv.addWeighted(a,.5,b,.5,0.)
    far=cv.addWeighted(l,.5,r,.5,0.)
    m=cv.addWeighted(near,.74,far,.26,0.)
    out=f.copy()
    out[:779]=cv.addWeighted(c,.74,m,.26,0.)
    e.gray.pop(0)
    if i==446:
        del e.gray
        e.stream.close()
    return out


def conversation(e,i,f):
    # The native sticker is the supplied AniDucks/021, exactly 390 px
    # wide in this capture. It presents repeated ticks at 165, 169, 172,
    # 191, 193 and 223. Keep its 60 Hz clock continuous at native size
    # between the end of the push and the start of the profile reveal.
    from emoji8 import assets
    from rlottie_python import LottieAnimation
    if not hasattr(e,'conversation'):
        e.conversation=LottieAnimation.from_tgs(str(assets(e)/'avatar-conversation.tgs'))
    image=e.conversation.render_pillow_frame(i-118,width=780,height=780)
    tile=cv.resize(np.asarray(image),(390,390),interpolation=cv.INTER_AREA)
    area=f[636:1026,357:747]
    alpha=np.clip((tile[:,:,3:4].astype('f')-218.)/37.,0.,1.)
    if i<135:alpha*=feather((i-125.)/10.)
    area[:]=np.uint8(.5+area+(tile[:,:,:3].astype('f')-area)*alpha)
    return f
