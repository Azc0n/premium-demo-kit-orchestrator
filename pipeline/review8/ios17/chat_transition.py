"""Finish the actual iOS navigation slides as they leave the cropped display."""
import cv2 as cv
import numpy as np
from export import mix, smooth
from motion import between

def extend_wall(f,ref):
    # While pushing and popping, the real iOS rounded windows expose a sliver
    # of the white UIHostingController. Replace just that white surround using
    # the same chat's unoccluded top corners, leaving all nav ink intact.
    for x0 in (0,996):
        area=f[:180,x0:x0+210]
        ground=ref[:180,x0:x0+210]
        white=(np.min(area,axis=2)>231).astype('u1')
        ids,labels,stats,_=cv.connectedComponentsWithStats(white)
        if ids<=1:continue
        mask=np.zeros_like(white)
        for j in range(1,ids):
            if stats[j,1]<4 and stats[j,4]>=24:mask[labels==j]=1
        if mask.any():
            w=cv.GaussianBlur(cv.dilate(mask,np.ones((7,7),'u1')).astype('f'),(7,7),1.4)
            area[:]=np.rint(area+(ground.astype('f')-area)*w[...,None]).astype('u1')
    return f

def language(edit,i,f):
    if 213<=i<=244:
        from notification8 import banner
        return banner(edit,i,f)
    if 302<i<345 or 462<i<496:
        from rewrite import chat
        return chat(edit,i,f)
    if 255<=i<=282:
        extend_wall(f,edit.still(287))
    if 501<=i<=506:
        # The UI blocks briefly on the pop. Ease out the dragon pose over
        # those six slots, keeping the live text and timestamps in place.
        idx=[501,502,502,503,503,504][i-501]
        if i in (503,505):
            area=np.s_[1465:,38:775]
            a=edit.still(idx)[area]
            b=edit.still(idx+1)[area]
            f[area]=between(a,b)
        elif idx!=i:
            f=edit.still(idx).copy()
    if 507<=i<=539:
        extend_wall(f,edit.still(0))
        if i>530:
            f=mix(f,edit.still(0),smooth((i-530)/8))
    return f
