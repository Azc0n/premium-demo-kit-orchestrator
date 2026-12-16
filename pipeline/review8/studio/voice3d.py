"""Shared 3D transcription cue. Coordinates and dimensions are in 402 pt/dp space."""
import cv2 as cv
import numpy as np
from pathlib import Path
from math import cos,sin,pi
def ease(t):
    t=max(0.,min(1.,t))
    return t*t*(3.-2.*t)

def overlay(image,frame,src,origin,dx=26.,dy=-61.,width=154.,start=76,rgb=True):
    j=frame-start
    if not 0<=j<=62:return image
    t=j/62.
    p=ease(t/.325)*ease((1-t)/.405)
    height=1.0+.036*sin(2*pi*t)
    scale=image.shape[1]/402.
    cx=(origin[0]+p*dx+p*8.*sin(t*pi*2))*scale
    cy=(origin[1]+p*dy*height)*scale
    w=(21.+(width-21.)*p)*scale
    a=ease(t/.09)*ease((1-t)/.135)
    if a==0:return image
    # Scale about the geometric centre and keep alpha premultiplied.
    path=Path(src)/f'{j:03d}.png'
    icon=cv.imread(str(path),cv.IMREAD_UNCHANGED)
    if icon is None:raise FileNotFoundError(path)
    if rgb:icon=cv.cvtColor(icon,cv.COLOR_BGRA2RGBA)
    pixel=icon.astype('f')
    pixel[:,:,3:]*=a/255.
    pixel[:,:,:3]*=pixel[:,:,3:]
    x0=max(0,int(cx-w*.57));x1=min(image.shape[1],int(cx+w*.57)+1)
    y0=max(0,int(cy-w*.427));y1=min(image.shape[0],int(cy+w*.427)+1)
    pw,ph=x1-x0,y1-y0
    s=max(8,int(w*1.44/3.))*3
    tex=cv.resize(pixel,(s,s*2//3),interpolation=cv.INTER_AREA)
    k=w/s
    transform=np.float32([[k,0,cx-x0-w*.5+.5*(k-1.)],[0,k,cy-y0-w/3.+.5*(k-1.)]])
    fg=cv.warpAffine(tex,transform,(pw,ph),flags=cv.INTER_CUBIC)
    alpha=np.clip(fg[:,:,3],0,1)
    shadow=cv.GaussianBlur(alpha,(0,0),max(1.5,3.8*scale))
    shadow=np.roll(shadow,round(3.1*scale),axis=0)
    shadow[:round(3.1*scale)]=0
    layer=image[y0:y1,x0:x1]
    factor=(1-alpha)*(1-.21*p*shadow)
    layer[:]=np.clip(np.rint(layer*factor[:,:,None]+fg[:,:,:3]),0,255).astype('uint8')
    return image
