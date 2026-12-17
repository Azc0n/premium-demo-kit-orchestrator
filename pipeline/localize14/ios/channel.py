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
