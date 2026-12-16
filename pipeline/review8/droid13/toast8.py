"""Separate the captured Gift Upgraded notice from the scrollable sheet."""
import cv2 as cv
import numpy as np
from edits import ease


def prepare(e):
    # The emulator draws this dark material at 92 percent. The remaining
    # eight percent is the sharp Quantity line. The clean exposure is
    # still available three ticks before the check ring opens.
    roi=np.s_[886:1054,:]
    base=e.still(408)[roi].astype('f')
    soft=cv.GaussianBlur(base,(0,0),15.)
    tone=np.float32([35.7,43.3,52.1])
    dark=tone+.08*base
    white=255.-dark
    # One settled title plate avoids carrying the native one-pixel wobble
    # through the opening. The animated arrow is sampled separately.
    image=e.still(438)[roi].astype('f')
    alpha=np.clip(((image-dark)/white).mean(2),0.,1.)
    alpha[alpha<.017]=0.
    mask=np.zeros_like(alpha)
    mask[32:138,143:697]=alpha[32:138,143:697]
    x=np.arange(780,dtype='f')[None,:]
    y=np.arange(886,1054,dtype='f')[:,None]
    xdist=np.maximum(np.abs(x-389.5)-317.5,0.)
    e.upgrade=(base,soft,dark,white,mask,xdist,y,tone+.08*soft)


def apply(e,i,f,out):
    if not hasattr(e,'upgrade'):prepare(e)
    base,soft,dark,white,mask,xdist,y,material=e.upgrade
    phase=min(1.,(i-405.)/13.,(465.-i)/16.)
    opacity=float(ease(phase))
    dy=15.*(1.-opacity)-2.5*np.sin(np.pi*opacity)
    # The actual ring contracts into the original three animated chevrons.
    current=e.still(411) if i<411 else (e.still(450) if i>450 else f)
    icon=np.s_[45:125,64:136]
    pixels=current[886:1054][icon].astype('f')
    mask[icon]=np.clip(((pixels-dark[icon])/white[icon]).mean(2),0.,1.)
    ink=mask.copy()
    ink[:,143:]*=float(ease((opacity-.31)/.54))
    if dy>.015:
        ink=cv.warpAffine(ink,np.float32([[1.,0.,0.],[0.,1.,dy]]),
                          (780,168),flags=cv.INTER_CUBIC)
        ink=np.clip(ink,0.,1.)
    panel=material+(255.-material)*ink[:,:,None]
    ydist=np.maximum(np.abs(y-971.5-dy)-36.,0.)
    distance=np.hypot(xdist,ydist)-30.
    edge=np.clip(.5-distance,0.,1.)[:,:,None]
    # The background loses focus first, including beneath both upper
    # corners. Keep the button, particles and all external strokes native.
    focus=ease((13.-distance)/16.)[:,:,None]*ease(phase/.375)
    backdrop=base+(soft-base)*focus
    visible=backdrop+(panel-backdrop)*edge*opacity
    out=out.copy()
    out[886:1054]=np.uint8(np.clip(visible+.5,0.,255.))
    if i>=462:out[886:902]=f[886:902]
    return out
