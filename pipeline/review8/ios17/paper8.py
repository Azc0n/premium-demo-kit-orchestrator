"""Separate the simulator paper from a moving foreground."""
from functools import lru_cache
import cv2 as cv
import numpy as np

@lru_cache(2)
def template(name):
    from export import P
    path=P/'clips/wallpapers/assets/bg4'/(name+'.png')
    f=cv.imread(str(path))
    if f is None:raise ValueError('Missing '+str(path))
    return np.ascontiguousarray(cv.resize(f,(1210,2622))[:1809,2:1208,::-1])

def matched(frame,stem):
    # Calibrate the wallpaper color transform against the recording.
    # The original PNG has not passed through the client's RGB/YUV path.
    bg=template(stem)
    frame=frame[:len(bg)]
    x=bg[362:1575:5,::5].reshape(-1,3).astype('f')
    x=np.column_stack((x,np.ones(len(x))))
    y=frame[362:1575:5,::5].reshape(-1,3).astype('f')
    use=np.abs(x[:,:3]-y).max(axis=1)<23.
    for threshold in (12.,8.,6.,4.):
        if use.sum()<310:raise ValueError('Mismatch '+stem+': need unobstructed background')
        fit=np.linalg.lstsq(x[use],y[use],rcond=None)[0]
        predicted=np.einsum('ij,jk->ik',x,fit)
        use=np.abs(predicted-y).max(axis=1)<threshold
    return cv.transform(bg,fit.T.astype('f'))

def distance(x,y):
    d=cv.absdiff(x,y)
    return cv.max(cv.max(d[:,:,0],d[:,:,1]),d[:,:,2])

def recover(original,moved,paper,registered):
    # Match each sample with its wallpaper location before correction. In
    # open chat areas keep every original pixel. Fill newly exposed edge
    # pixels from the same wallpaper according to the measured transfer.
    diff=distance(moved,registered)
    shape=(diff>14).astype('u1')
    shape=cv.morphologyEx(shape,cv.MORPH_CLOSE,np.ones((5,5),'u1'))
    shape=cv.medianBlur(shape,5)
    shape=cv.dilate(shape,np.ones((3,3),'u1'))
    alpha=cv.GaussianBlur(shape.astype('f'),(7,7),1.2)
    base=cv.copyTo(original,(distance(original,paper)<10).astype('u1'),paper.copy())
    corrected=cv.blendLinear(moved,base,alpha,1.-alpha)
    unchanged=(distance(moved,original)==0).astype('u1')
    return cv.copyTo(original,unchanged,corrected)


def preserve_dust(f,out,paper):
    from travel import ramp,combine
    # Preserve free particles beyond the moving history. Both positions
    # of a bubble form one continuous, locally opaque foreground.
    strong=cv.max(distance(f,paper),distance(out,paper))>43
    dense=cv.blur(strong.astype('f'),(29,29))
    m=ramp((dense-.50)/.29).astype('f')
    m=cv.dilate(m,np.ones((39,39),'u1'))
    alpha=cv.GaussianBlur(m,(9,9),1.6)
    return combine(out,f,alpha)
