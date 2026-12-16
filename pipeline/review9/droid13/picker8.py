"""Optical registration of native picker content across skipped display updates."""
import cv2 as cv
import numpy as np
from edits import ease

# Inter-frame y offsets measured against the scrolling portion of each panel.
# Never transform the fixed rail, the corners or the dimmed chat.
SCROLL = {
    145: [
        0.13, 0.14, 0.17, 0.18, 0.16, 0.13, 0.11, 0.1, 0.1, 0.09, 0.09, 0.08, 0.07, 0.05,
        0.03, 0.01, -0.0, 1.92, 2.53, 1.19, 4.4, 3.1, 1.84, 1.81, 6.29, 6.98, 5.72, 6.31,
        6.31, 3.81, 7.69, 9.65, 7.06, 9.69, 10.32, 11.01, 14.8, 7.01, 6.47, 11.6, 10.87, 13.62,
        14.91, 9.71, 13.59, 11.64, 12.15, 12.76, 11.4, 14.77, 9.64, 14.88, 6.45, 16.22, 10.32, 12.95,
        11.67, 12.94, 8.35, 10.27, 7.8, 12.2, 8.38, 8.36, 7.13, 8.41, 4.55, 7.09, 7.8, 6.49,
        4.61, 4.63, 5.22, 2.69, 3.27, 3.27, 3.98, 1.99, 0.65, 0.6, 0.58, 0.61, -0.06, -0.1,
        -0.1, -0.05, -0.04, -0.06, -0.04, 0.02, 0.03, 0.01, -0.0, 0.04, 0.06, 0.02, 0.0, 0.03,
        -0.0, -0.09, -0.0, -0.05, 0.62, 1.96, 1.23, 3.19, 3.93, 2.62, 2.64, 3.27, 3.23, 2.64,
        2.67, 3.18, 5.1, 2.56, 3.88, 5.11, 3.17, 4.48, 4.54, 6.54, 3.27, 5.93, 3.32, 7.21,
        4.01, 7.91, 3.99, 4.63, 7.82, 3.17, 6.38, 4.42, 5.75, 3.79, 4.37, 3.84, 4.5, 5.16,
        2.0, 5.21, 3.97, 2.61, 3.35, 0.69, 4.62, 3.21, 1.94, 4.48, 0.69, 1.15, 1.85, 1.14,
        1.14, 0.55, 0.69, 0.56, 1.14, 0.0, 1.17, 0.63, -0.03, -0.04, -0.04, -0.03, -0.0, 0.07,
        0.07, 0.03, 0.06, 0.04, 0.01, 0.01, -0.01, -0.01,
    ],
    645: [
        -0.05, -0.08, 0.08, 0.04, 0.01, 0.03, 0.01, 0.01, 0.02, 0.0, 0.01, 0.04, -0.07, -0.03,
        0.01, 51.07, 0.06, -0.06, 0.0, 53.73, 17.41, 0.01, 0.15, 60.65, 0.0, 51.95, 17.45, 0.32,
        54.65, 16.34, 38.8, 0.01, 49.77, 20.04, 22.65, 16.15, 20.73, 31.16, 25.89, 80.16, 59.71, 67.36,
        52.45, 67.25, 50.4, 45.92, 34.93, 32.37, 29.71, 21.99, 7.8, 7.09, 3.9, 0.0, 0.0, 0.0,
        0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
    ],
}


def prepare(e,start):
    positions=np.maximum.accumulate(np.cumsum([0.]+SCROLL[start]))
    if start==145:
        # Keep the Froggo pause, but remove whole pixel rounding from
        # both scrolls before and after it.
        target=cv.GaussianBlur(positions[None,:],(15,1),2.28)[0]
    else:
        phase=np.clip((np.arange(len(positions))+start-651.)/53.,0.,1.)
        target=positions[-1]*(.5-.5*np.cos(phase*np.pi))
    pane=[x[133:644,40:620].copy() for x in e.src.frames(e.geo.crop,start,len(positions))]
    y,x=np.ogrid[:511,:580]
    corners=np.hypot(np.maximum(abs(x-289.5)-276.,0.),np.maximum(y-496.,0.))
    matte=ease((14.-corners)/2.).astype('f')[:,:,None]
    if start==645:
        # Some native frames move Search without moving the groups below.
        # Use the adjacent complete display ticks for this part of the path.
        valid=[i for i in range(len(positions)) if not 653<=start+i<=660 and not 662<=start+i<=664]
        positions=positions[valid]
        pane=[pane[i] for i in valid]
    return positions,target,pane,matte


def apply(e,i,f):
    start=145 if i<400 else 645
    if not start<=i<=start+len(SCROLL[start]):return f
    if i==244:
        return cv.addWeighted(e.still(243),.5,e.still(245),.5,0.)
    if i==start:e.picker=prepare(e,start)
    if i==start+len(SCROLL[start]):
        del e.picker
        return f
    pos,target,pane,matte=e.picker
    j=i-start
    speed=(target[j+1]-target[max(0,j-1)])*.5
    t=target[j]
    if speed<.15 or (start==145 and abs(t-pos[j])<.22 and speed<2.1):return f
    a=max(0,min(len(pos)-2,int(np.searchsorted(pos,t))-1))
    b=a+1
    if pos[b]-pos[a]<.05:return f
    phase=(t-pos[a])/(pos[b]-pos[a])
    y=np.arange(511,dtype='f')
    def move(k):
        mat=np.float32([[1.,0.,0.],[0.,1.,pos[k]-t]])
        return cv.warpAffine(pane[k],mat,(580,511),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    # Fill newly uncovered rows from their undamaged neighbor, including the
    # bottom rounded corner. The rest advances with the original TGS motion.
    fade=ease((y-pos[b]+t-3.)/14.)
    blend=(1.-(1.-phase*fade)*ease((510.+pos[a]-t-14.-y)/10.)).astype('f')
    left,right=move(a),move(b)
    if start==645 and i<=658:
        # Avoid doubling the moving hands while Search leaves the panel.
        blend[:173]=0.
    layer=np.uint8(.5+left+(right.astype('f')-left)*blend[:,None,None])
    if speed>8:
        layer=cv.GaussianBlur(layer,(1,9),min(1.7,speed*.05))
    dest=f[133:644,40:620]
    dest[:]=np.uint8(.5+dest+(layer.astype('f')-dest)*matte)
    return f
