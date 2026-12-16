"""Present the localized pages on the English 60 Hz transition clock.

One native capture supplies both sides of each page change. The animated
stickers, outgoing message and file preview move as one native chat page.
"""
import numpy as np
import cv2 as cv

# Horizontal edges measured from the approved Pixel capture. Zero means
# that the page has reached its final position. System chrome stays put.
SETTINGS=(727,614,570,457,393,326,271,240,184,144,108,80,57,47,32,24,17,11,8,5,3,2,1,1,0)
CHAT=(763,685,654,576,507,428,358,293,222,174,138,115,88,70,53,39,29,22,18,12,10,7,5,4,2,1,1,0)
def edge(frame):
    a=frame[238:586:2].astype('i2')
    wallpaper=(a[:,:,1]-a[:,:,0]>5)&(a[:,:,1]-a[:,:,2]>15)
    x=np.flatnonzero(wallpaper.mean(0)>.88)
    return int(x[0]) if len(x) else 780

def locate(f,steady):
    x=edge(f)
    if x in (0,780):return x
    span=min(260,775-x)
    if span<8:return x
    return min(range(max(x-2,0),x+3),key=lambda j:
        cv.absdiff(f[112:234,j+2:j+2+span],steady[112:234,2:2+span]).mean())

def panel(src,start,stop,origin,curve):
    # The settings screen is static during navigation. Both pages have
    # the same status background, and the system clock is a separate layer.
    before,after=src[start],src[stop]
    chat=curve is CHAT
    if chat:
        basis=after.copy()
        ink=np.zeros((90,780),'u1')
        for x in (43,657):
            ink[19:80,x:x+100]=np.uint8(after[19:80,x:x+100].min(2)>195)*255
        ink=cv.dilate(ink,np.ones((5,5),'u1'))
        portrait=before.copy()
        portrait[:90]=cv.inpaint(before[:90],ink,4,cv.INPAINT_TELEA)
        basis[:90]=cv.inpaint(after[:90],ink,4,cv.INPAINT_TELEA)
        # The fixed glyphs are white on the portrait and the wallpaper.
        lum=after[:90].astype('f').mean(2)
        bg=basis[:90].astype('f').mean(2)
        alpha=(np.clip((lum-bg)/np.maximum(255.-bg,1.),0.,1.)*(ink>0))[:,:,None]
        offsets={j:locate(src[j],after) for j in range(start,stop+1)}
        if offsets[stop]>1 or offsets[start]<779:
            raise ValueError(('Unexpected privacy page geometry',offsets[start],offsets[stop]))
    for i in range(start,stop+1):
        if i<origin:
            yield before
            continue
        if i>=origin+len(curve)-1:
            if not chat or offsets[i]==0:
                yield src[i] if chat else after
                continue
            x=0
        else:x=curve[i-origin]
        frame=before.copy()
        if not chat:
            frame[94:,x:]=after[94:,:780-x]
        else:
            frame[:90,:x]=portrait[:90,:x]
            # The AVD is still laying out this chat vertically on entry.
            # Taking fixed sticker rectangles from a different instant can
            # copy a second, sliced-off message and clip the dog's feet.
            # Register the entire visible page to one native exposure,
            # retaining the fixed status-bar glyphs over the moving page.
            j=next(k for k in range(i,stop+1) if offsets[k]<=x)
            old=offsets[j]
            frame[:90,x:]=basis[:90,:780-x]
            frame[90:,x:]=src[j][90:,old:old+780-x]
            frame[:90]=np.rint(frame[:90]+alpha*(255.-frame[:90])).astype('u1')
        yield frame

def apply(e,i,f):
    if 73<=i<=113:args=(73,113,82,SETTINGS)
    elif 673<=i<=722:args=(673,722,683,CHAT)
    else:return f
    start,stop=args[:2]
    if i==start:
        e.prefetch(range(start,stop+1))
        # Preserve a native push that already follows the reference.
        _,_,at,curve=args
        matched=(curve is CHAT and all(abs(edge(e.samples[at+k])-x)<=4
                                       for k,x in enumerate(curve)))
        if curve is SETTINGS:
            base=e.samples[stop][128:345,:121]
            def position(k):
                roi=e.samples[k][128:345]
                return cv.minMaxLoc(cv.matchTemplate(roi,base,cv.TM_CCOEFF_NORMED))[3][0]
            matched=all(abs(position(k)-curve[k-at])<=3 for k in (84,87,90,94,100))
        e.page=(iter(e.samples[j] for j in range(start,stop+1)) if matched
                else panel(e.samples,*args))
    frame=next(e.page).copy()
    if i==stop:
        del e.page
        for j in range(start,stop+1):e.samples.pop(j,None)
    return frame
