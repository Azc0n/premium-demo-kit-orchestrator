"""Keep the animated profile palettes, without their decorative emoji pattern."""
import cv2 as cv
import numpy as np


def prepare(e):
    h = 478
    dots = [(296,99),(483,99),(390,122),(188,145),(591,145),(266,200),
            (514,200),(110,262),(203,262),(576,262),(669,262),(266,324),
            (506,324),(188,378),(591,378),(390,403),(296,426),(483,426)]
    mask = np.zeros((h,780),'u1')
    for x,y in dots:
        cv.circle(mask,(x,y),33,1,-1)
    cv.circle(mask,(390,262),94,0,-1)
    valid = 1.-mask.astype('f')
    cv.circle(valid,(390,262),96,0,-1)
    valid[:81] = 0.
    valid[110:202,:104] = 0.
    valid[110:202,-104:] = 0.
    valid[382:469,272:518] = 0.
    weight = np.minimum(1.,cv.distanceTransform(mask,cv.DIST_L2,5)/5.)
    e.peer_surface = valid,weight
    e.peer_slides = {}


def surface(e,frame):
    # Estimate local colour from pixels on the same gradient. Avoid
    # neighbouring control strokes, the avatar, title and live glyph.
    valid,alpha = e.peer_surface
    scene = frame[:len(alpha)].astype('f')
    samples = np.dstack((scene*valid[:,:,None],valid))
    wide = cv.blur(cv.blur(samples,(187,187)),(113,113))
    samples = cv.blur(cv.blur(samples,(69,69)),(45,45)) + .035*wide
    clean = samples[:,:,:3]/samples[:,:,3:]
    weight = alpha.copy()
    # Antialiased name in the original white ink, and the live hand.
    text = np.s_[393:428,274:451]
    luminance = (scene[text]-clean[text])/np.maximum(255.-clean[text],5.)
    coverage = np.min(luminance,axis=2)
    weight[text] *= np.clip((.20-coverage)*8.,0.,1.)
    hand = np.s_[382:439,456:514]
    r,g,b = cv.split(scene[hand])
    stroke = np.float32((r>192.) & (r>b+57.) & (g>112.))
    stroke = cv.dilate(stroke,np.ones((3,3),'u1'))
    weight[hand] *= 1.-stroke
    weight[439:,336:445] = 0.
    return (clean-scene)*weight[:,:,None]


def remove(e,i,frame,x):
    if x>=706:
        return frame
    if not hasattr(e,'peer_surface'):
        prepare(e)
    # Both transitions are translations of an exact captured endpoint.
    # Compute the gradient on the full native surface before the screen
    # clips its edge. A partial slide must not sample the chat behind it.
    endpoint = 235 if i<=239 else 378 if i>=379 else None
    if endpoint is None:
        residual = surface(e,frame)
    else:
        if endpoint not in e.peer_slides:
            e.peer_slides[endpoint] = surface(e,e.still(endpoint))
        residual = e.peer_slides[endpoint][:,:780-x]
    out = frame.copy()
    target = out[:len(residual),x:]
    target[:] = np.clip(.5+target+residual,0.,255.).astype('u1')
    return out
