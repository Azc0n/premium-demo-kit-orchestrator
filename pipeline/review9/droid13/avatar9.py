"""Synchronize Premium badges with the active page in the video portrait."""
import cv2 as cv
import numpy as np


def badges(e,frame,edge):
    # Both list emblems are static. The chat title uses the original
    # pink badge, and the profile keeps its original white artwork.
    if not hasattr(e,'badge_images'):
        ref = e.still(0)
        e.badge_images = []
        for x,y,w,h in ((228,136,36,36),(359,690,32,31)):
            area = ref[y:y+h,x:x+w].astype('f')
            bg = np.median(area[:2],axis=(0,1))
            alpha = np.clip((bg[1]-area[:,:,1])/(bg[1]-87.),0.,1.)
            blue = np.float32([43.,155.,226.])
            e.badge_images.append((x,y,np.uint8(.5+bg+(blue-bg)*alpha[:,:,None])))
    for x,y,icon in e.badge_images:
        width = min(icon.shape[1],edge-x)
        if width>0:
            frame[y:y+len(icon),x:x+width] = icon[:,:width]


def apply(e,i,frame):
    if 241<=i<447:
        return frame
    out = frame.copy()
    if i<=120 or i>=447:
        changes = np.flatnonzero(np.min(frame[17:23].mean(0),axis=-1)<242)
        edge = changes[0] if changes.size else 780
        badges(e,out,edge)
    else:
        edge = 0
    # Match the real Android clock on the list and on light pink glass.
    # Switch back to the white native ink as the dark portrait passes
    # under the glyphs. Keep the system position and glyph weights fixed.
    if 103<=i<=240:
        if not hasattr(e,'dark_symbols'):
            e.dark_symbols = []
            for a,b in ((48,130),(663,737)):
                area = e.still(0)[31:67,a:b].astype('f').mean(2)
                bg = np.median(area)
                alpha = np.clip((bg-area-2.)/151.,0.,1.).astype('f')
                mask = cv.dilate(np.uint8(alpha>.012),np.ones((5,5),'u1'))
                e.dark_symbols.append((a,b,alpha[:,:,None],mask))
        for a,b,alpha,mask in e.dark_symbols:
            if edge>=b:continue
            area = out[31:67,a:b]
            flat = cv.inpaint(area,mask,3.,cv.INPAINT_NS)
            page = np.clip((np.arange(a,b,dtype='f')+2.-edge)*.25,0.,1.)[None,:,None]
            target = 13.+85.*(1.-page)
            plate = np.uint8(.5+flat+(target-flat)*alpha)
            area[mask>0] = plate[mask>0]
    return out
