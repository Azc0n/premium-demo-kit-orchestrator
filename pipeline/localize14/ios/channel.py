"""Isolate foreground cards from the supplied fixed Gaming wallpaper."""
from pathlib import Path
import numpy as np,cv2 as cv

def wallpaper(first,last,path='no_ads/assets/bg4/Gaming.png'):
    file=Path(__file__).resolve().parents[3]/'pipeline/clips'/path
    wall=cv.imread(str(file))[:,:,::-1]
    wall=cv.resize(wall,(1210,2622))[813:,2:1208]
    wall=cv.resize(wall,(780,1170),interpolation=cv.INTER_AREA)
    model=np.c_[wall[::5,::5].reshape(-1,3),np.ones(156*234)]
    samples=np.vstack([f[::5,::5].reshape(-1,3) for f in (first,last)])
    model=np.vstack((model,model))
    keep=np.abs(model[:,:3]-samples).max(1)<26.
    for margin in (11.,7.,5.):
        matrix=np.linalg.lstsq(model[keep],samples[keep],rcond=None)[0]
        keep=np.abs(np.einsum("ij,jk->ik",model,matrix)-samples).max(1)<margin
    assert keep.mean()>.12
    return cv.transform(wall,matrix.T.astype('f'))

def matte(f,wall):
    diff=cv.absdiff(f,wall).max(2)
    fg=cv.morphologyEx(np.uint8(diff>23),cv.MORPH_CLOSE,np.ones((5,5),'u1'))
    shapes,_=cv.findContours(fg,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
    fg.fill(0)
    cv.drawContours(fg,[k for k in shapes if cv.contourArea(k)>80],-1,1,cv.FILLED)
    return cv.GaussianBlur(fg.astype('f'),(5,5),.68)

def hide_share(f,wall):
    # Different locales move the native channel controls vertically. Determine
    # the forward button from its colour and centre, not the message height.
    region=f[:1052,416:485]
    delta=cv.absdiff(region,wall[:1052,416:485])
    blue=(region[...,2].astype('f')-region[...,0]>73)&(delta[...,0]>29)
    cnt=cv.findContours(blue.astype('u1'),cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
    for contour in cnt:
        x,y,w,h=cv.boundingRect(contour)
        if not (48<=w<=67 and 43<=h<=69 and abs(x+.5*w-34)<6):continue
        a,b=max(0,y-14),min(1040,y+h+14)
        if b<=a:continue
        patch=f[a:b,400:500]
        crop=wall[a:b,400:500]
        yy,xx=np.ogrid[a:b,400:500]
        fall=np.clip((39.-np.hypot(yy-(y+h*.5),xx-(416+x+w*.5)))/5.,0.,1.).astype('f')
        patch[:]=cv.blendLinear(crop,patch,fall,1.-fall)
