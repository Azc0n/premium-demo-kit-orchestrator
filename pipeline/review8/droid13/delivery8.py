"""Render both newly received replies on the native chat's common spring."""
import cv2 as cv
import numpy as np
from edits import ease

# Registered against the displacement of the date, message text and two
# timestamps. The final eleven pixels used to have multiple one-tick holds.
Y=(113.16,112.62,110.65,106.48,99.42,89.48,77.46,65.08,53.62,44.,36.04,
   29.71,24.66,20.49,16.96,13.94,11.36,9.12,7.2,5.55,4.12,2.91,1.88,
   1.07,.48,.12,0.)


def arrive(e,i,f):
    from reply8 import symbol
    if i==117:
        blank=e.still(0).copy()
        blank[:911]=e.still(114)[:911]
        content=symbol(e,e.still(156))
        # Stay inside each balloon. Only the moving foreground and its
        # small shadow travel over the fixed wallpaper, never the pattern.
        y,x=np.ogrid[761:1057,:780]
        boxes=((x>=318)&(x<462)&(y<873))|((x>410)&(y>=863)&(y<943))|((x<519)&(y>=941))
        tiles=content[761:1057]
        delta=cv.absdiff(tiles,blank[761:1057]).max(2)
        mask=cv.dilate(np.float32((delta>9)&boxes),np.ones((3,3),'u1'))
        e.reply_tiles=tiles,mask,blank
    tiles,mask,base=e.reply_tiles
    dy=Y[max(0,i-119)]
    offset=np.float32([[1.,0.,0.],[0.,1.,dy]])
    alpha=cv.warpAffine(mask,offset,(780,306),flags=cv.INTER_LINEAR)
    shifted=cv.warpAffine(tiles,offset,(780,306),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    # The incoming line comes up under the frosted composer. Preserve the
    # native input controls and ease the disappearing strip into that glass.
    y=np.arange(1033,1067)
    p=np.float32(ease((y-1046.)/21.)*ease(dy/23.)*ease((y-939.-dy)/7.))
    alpha[-34:]*=1.-p[:,None]
    low=shifted[-34:]
    soft=cv.GaussianBlur(low,(17,17),4.)
    low[:]=np.uint8(.5+low+(soft.astype('f')-low)*p[:,None,None])
    out=f.copy()
    src=base[761:1067]
    out[761:1067]=np.uint8(.5+src+(shifted.astype('f')-src)*alpha[:,:,None])
    if i<121:
        out[761:1067]=cv.addWeighted(e.still(116)[761:1067],1.-ease((i-116.)/5.),
                                        out[761:1067],ease((i-116.)/5.),0.)
    return out
