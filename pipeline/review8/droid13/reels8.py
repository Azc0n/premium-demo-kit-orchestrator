"""Follow the three native Gift Upgrade reels at their individual speeds."""
import cv2 as cv
import numpy as np
from edits import ease

# The one-pixel separators, owner, item count, names on the left and check
# buttons never enter the mask. Only the value and rarity travel together.
ROWS=(673,746,819)
X=slice(207,451)
FIRST,LAST=248,389


def step(left,right):
    def offset(a,b):
        scores=cv.matchTemplate(b,a[17:53],cv.TM_CCOEFF_NORMED).ravel()
        j=int(np.argmax(scores))
        delta=0.
        if 0<j<len(scores)-1:
            a0,b0,c0=scores[j-1:j+2]
            denom=a0-2.*b0+c0
            if abs(denom)>1e-7:
                delta=.5*(a0-c0)/denom
        return scores[j],float(j+delta-17.)
    p0,v0=offset(left,right)
    p1,v1=offset(right,left)
    return v0 if p0>p1 else -v1


def register(e):
    speed=np.zeros((LAST-FIRST+1,3),'f')
    for n,img in enumerate(e.src.frames(e.geo.crop,FIRST,len(speed))):
        strips=[img[y:y+71,X].copy() for y in ROWS]
        if n:
            speed[n]=[step(a,b) for a,b in zip(before,strips)]
        before=strips
    speed=np.minimum(speed,0.)
    position=np.cumsum(speed,axis=0)
    # Extrapolate the first display velocity so the incoming reel does
    # not slow down on its first visible tick. Each row stops separately.
    first=np.mean(speed[1:8],axis=0)
    history=np.arange(-9,0,dtype='f')[:,None]*first
    after=np.broadcast_to(position[-1:],(9,3))
    target=cv.GaussianBlur(np.vstack((history,position,after)),(1,15),2.1)[9:-9]
    delta=target-position
    ramp=ease((LAST-FIRST-np.arange(len(speed)))/5.)[:,None]
    delta*=ramp
    velocity=np.abs(np.gradient(target,axis=0))
    e.reels=(delta,velocity)
    y=np.arange(71,dtype='f')
    e.reel_edge=(ease((y+.4)/19.)*ease((70.4-y)/19.))[:,None,None]


def apply(e,i,f):
    if i==245:register(e)
    n=max(0,i-FIRST)
    delta,velocity=e.reels
    out=f.copy()
    for j,y in enumerate(ROWS):
        tile=out[y:y+71,X]
        dy=float(delta[n,j])
        rate=float(velocity[n,j])
        gain=float(ease((rate-.10)/.98))
        if gain<.001 and abs(dy)<.025:continue
        if i<FIRST:
            # The table itself is fading on at this point.
            dy=0.
        plane=255.-tile.astype('f')
        if abs(dy)>.02:
            plane=cv.warpAffine(plane,np.float32([[1.,0.,0.],[0.,1.,dy]]),
                                (tile.shape[1],71),flags=cv.INTER_CUBIC)
        # Vertical exposure ends as the wheel coasts to a stop. No blur
        # crosses a horizontal divider or runs onto the neighboring reel.
        sigma=.27*rate
        if sigma>.28:
            plane=cv.GaussianBlur(plane,(1,25),sigma,borderType=cv.BORDER_CONSTANT)
        amount=1.-(1.-e.reel_edge)*gain
        tile[:]=np.clip(255.5-plane*amount,0.,255.).astype('u1')
    return out


def trace(e):
    # The helmet carousel uses a different axis and clock from the labels.
    # Register its actual center model against the next display sample.
    v=[]
    for j,img in enumerate(e.src.frames(e.geo.crop,239,153)):
        layer=img[168:386,50:730]
        if j:
            score=cv.matchTemplate(layer,marker,cv.TM_CCOEFF_NORMED).ravel()
            k=int(score.argmax())
            v.append(float(max(0,k-195)))
        marker=layer[:,195:485].copy()
    p=np.cumsum(np.float32([0.]+v))
    # Velocity changes rapidly in the first three ticks after confirmation.
    history=np.arange(-8,0,dtype='f')*95.
    padded=np.concatenate((history,p,np.repeat(p[-1],8)))
    uniform=cv.GaussianBlur(padded[None,:],(11,1),1.62)[0,8:-8]
    e.spin_offset=uniform-p
    e.spin_speed=np.gradient(uniform)
    y,x=np.ogrid[81:437,:780]
    # Top corners and the two-line title are independent of the carousel.
    reach=np.maximum(0.,37.-np.minimum(x,779.-x))
    top=np.maximum(101.,80.+(1.-np.sqrt(np.maximum(0.,1.-(reach/37.)**2)))*35.)
    e.spin_matte=np.float32(ease((y-top)/19.)*ease((414.-y)/34.))[:,:,None]


def overflow(i,frame):
    # Keep the exact unblurred three-dot button as it enters. Remove its
    # pixels from the source seen by the shutter, otherwise a pale streak
    # trails each dot onto the surrounding background.
    center=(88,96,103,108,112,115,117.4,119.3,120.8,121.9,122.5,123.,123.5,123.7,124.)
    y0=center[min(i-240,len(center)-1)]
    y,x=np.ogrid[81:160,723:736]
    r=np.hypot(x-729.,np.min([abs(y-y0-j*11.65) for j in range(3)],axis=0))
    mask=np.float32(ease((6.0-r)/1.8))[:,:,None]
    patch=frame[:79,723:736]
    fx=np.float32((x-722.)/14.)[:,:,None]
    beneath=frame[:79,722:723]*(1.-fx)+frame[:79,736:737]*fx
    patch[:]=np.uint8(.5+patch+(beneath-patch)*mask)
    return mask


def carousel(e,i,out):
    if i==240:trace(e)
    rate=float(e.spin_speed[i-239])
    strength=ease((rate-1.)/7.)*ease((i-239.)/5.)
    if strength<=.001:return out
    dx=float(e.spin_offset[i-239])*ease((i-241.)/5.)
    surface=out[81:437]
    source=surface.copy()
    menu=overflow(i,source)
    mat=np.float32([[1.,0.,dx],[0.,1.,0.]])
    shifted=cv.warpAffine(source,mat,(780,356),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT_101)
    # Horizontal shutter on the moving models only. Shutter width goes
    # to zero before the final Solar Flare and confetti become stationary.
    sigma=.080*rate
    if sigma>.26:shifted=cv.GaussianBlur(shifted,(53,1),sigma)
    matte=e.spin_matte*strength
    matte[:79,723:736]*=1.-menu
    surface[:]=np.uint8(.5+surface+(shifted.astype('f')-surface)*matte)
    return out
