"""Preserve 24 fps in-message video timing on the simulator's 60 fps timeline."""
import cv2 as cv
import numpy as np
from functools import lru_cache

def registered(i,window,offsets):
    y=offsets.get(i,(0.,0.))[0]
    if i<68:
        y=978-round(y)
    elif i>257:
        y=978-(round(y)-1582)
    else:
        y={141:229,142:231,143:233,144:235,145:237,146:237}.get(i,238)-round(y)
    return np.s_[y:y+552,33:1017]

def synthesize(a,b,phase):
    # The gameplay itself contains some very fast camera cuts. Only use
    # motion compensation for a corresponding point visible on both sides.
    h,w=a.shape[:2]
    def mono(z):
        return cv.resize(cv.cvtColor(z,cv.COLOR_RGB2GRAY),(w//2,h//2),interpolation=cv.INTER_AREA)
    u,v=mono(a),mono(b)
    xx,yy=np.meshgrid(np.arange(w,dtype='f'),np.arange(h,dtype='f'))
    xy=np.dstack((xx,yy))
    def flow(x,y):
        algorithm=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
        algorithm.setFinestScale(0)
        vectors=algorithm.calc(x,y,None)
        return cv.resize(cv.GaussianBlur(vectors,(0,0),2.6),(w,h))*2.
    x,y=flow(u,v),flow(v,u)
    def warp(z,field,reverse,t):
        back=cv.remap(reverse,xy+field,None,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
        error=np.linalg.norm(field+back,axis=2)
        confidence=1./(1.+(error/28.)**2)
        confidence=cv.GaussianBlur(confidence,(0,0),6.)
        distance=(.56+.44*confidence)*t*falloff()
        q=xy-field*distance[...,None]
        return cv.remap(z,q,None,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    first=warp(a,x,y,phase)
    second=warp(b,y,x,1.-phase)
    mixed=cv.addWeighted(first,1.-phase,second,phase,0.)
    # The game itself has a long shutter. Match that blur in intermediate
    # images with very high relative speed and poor correspondence.
    residual=cv.mean(cv.absdiff(u,v))[0]
    if residual>35.:
        mixed=cv.GaussianBlur(mixed,(0,0),min(1.65,(residual-35.)*.08))
    return mixed

@lru_cache(1)
def falloff():
    y,x=np.ogrid[:552,:984]
    edge=np.minimum(np.minimum(x,983-x),np.minimum(y,551-y))
    # Reduce optical displacement smoothly towards the duration chip,
    # media corners and adjacent text. Match the real edges exactly.
    clearance=np.hypot(np.maximum(0,x-175.),np.maximum(0,y-66.))
    alpha=np.clip(np.minimum((edge-17.)/78.,(clearance-15.)/80.),0.,1.).astype('f')
    return alpha*alpha*(3.-2.*alpha)

@lru_cache(1)
def mask():
    y,x=np.ogrid[:552,:984]
    border=np.hypot(np.maximum(0,45.-np.minimum(x,983-x)),np.maximum(0,45.-y))
    edge=np.minimum(np.minimum(45.-border,np.minimum(y,551-y)),np.minimum(x,983-x))
    return np.clip(edge/4.,0.,1.).astype('f')

def inline(i,frame,window,offsets):
    if not (1<=i<=38 or 145<=i<=235 or 270<=i<=277):return frame
    def view(n):
        return window[n][registered(n,window,offsets)]
    def is_new(n):
        return cv.mean(cv.absdiff(view(n-1)[70:545:4,::4,1],view(n)[70:545:4,::4,1]))[0]>3.75
    if is_new(i):return frame
    a=i-1
    while a-1 in window and a>i-4 and not is_new(a):a-=1
    b=i+1
    while b in window and not is_new(b):b+=1
    if b not in window or b-a>5:return frame
    phase=(i-a)/(b-a)
    piece=frame.copy()
    roi=piece[registered(i,window,offsets)]
    new=synthesize(view(a),view(b),phase)
    keep=mask()
    cv.blendLinear(new,roi,keep,1.-keep,roi)
    return piece

def close_control(e,i,f,base):
    # The native close/ellipsis capsule vanishes in a single run loop.
    # Keep the original control through contact and let it soften into
    # its own background as the native card starts travelling.
    if i==0:
        # The app applies the initial pose on its second refresh.
        f[:104]=e.still(1)[:104]
    if 276<i<279:
        start=registered(0,None,{})
        current=f[start]
        new=synthesize(e.still(276)[start],e.still(0)[start],(i-276)/3.)
        alpha=mask()
        cv.blendLinear(new,current,alpha,1.-alpha,current)
    if i in (111,123):
        from motion import between
        slot=np.s_[:(1169 if i==123 else 234),:]
        f[slot]=between(e.still(i-1)[slot],e.still(i+1)[slot])
    if base<i<base+8:
        bounds=np.s_[1171:1376,849:969]
        patch=e.still(base)[bounds]
        u=(i-base)/8.
        u=u*u*(3.-2.*u)
        scale=1.-.48*u
        matrix=np.float32([[scale,0.,60.*(1.-scale)],[0.,scale,57.*(1.-scale)]])
        card=cv.warpAffine(patch,matrix,(120,205),flags=cv.INTER_CUBIC)
        y,x=np.ogrid[:205,:120]
        dy=(y-57.)/scale+57.
        dx=(x-60.)/scale
        d=np.hypot(dx,np.maximum(0.,np.abs(dy-103.)-45.))
        a=np.clip((48.-d)/4.,0.,1.).astype('f')*(1.-u)
        cv.blendLinear(card,f[bounds],a,1.-a,f[bounds])
    return f
