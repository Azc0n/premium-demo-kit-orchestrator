import cv2 as cv
import numpy as np

def fix(self,i,f):
    if not 271<=i<=277:
        return f
    # Positions in the 3x capture's already-cropped bottom window.
    s=f.shape[1]/1206.
    def px(x):
        return round(x*s)
    if i==271:
        # A one-tick overlap between the selected row and the media portal.
        # Advance the last unambiguous row by the sheet's displacement.
        dx=px(17)
        y0,y1=px(989),px(1262)
        f[y0:y1,px(44):px(693)]=self.still(270)[y0-dx:y1-dx,px(44):px(693)]
        return f
    x,y,width=[(118,1047,655),(158,1075,699),(200,1093,729),(230,1104,748),(256,1112,762),(294,1119,768)][i-272]
    # Use the complete message on this flight and its original mask. Attach
    # each frame's own progress indicator to keep the handoff in motion.
    card=self.still(278)[px(1123):px(1555),px(314):px(1084)].copy()
    h,w=card.shape[:2]
    g=card[:,:,1].astype('i')
    green=((g-card[:,:,2]>25)&(g-card[:,:,0]>10)&(g>180)).astype('uint8')
    edge=max(cv.findContours(green,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_NONE)[0],key=cv.contourArea)
    mask=np.zeros((h,w),np.uint8)
    cv.drawContours(mask,[edge],0,255,cv.FILLED)
    mask=cv.GaussianBlur(mask,(0,0),max(.4,.85*s))
    card[px(31):px(187),px(20):px(176)]=f[px(y)+px(31):px(y)+px(187),px(x)+px(20):px(x)+px(176)]
    # Uncover the caption as a single object rather than clipping its last
    # letters or showing the three lines at full contrast on the first tick.
    if i<275:
        opacity=(.23,.58,.88)[i-272]
        ink=card[px(203):px(412),px(20):px(747)]
        plate=card[px(73):px(81),px(684):px(692)].astype('f').mean((0,1))
        ink[:]=np.uint8(plate+(ink.astype('f')-plate)*opacity+.5)
    screen_w,screen_h=px(width),px(width*432/770.)
    color=cv.resize(card,(screen_w,screen_h),interpolation=cv.INTER_AREA)
    a=(cv.resize(mask,(screen_w,screen_h),interpolation=cv.INTER_AREA).astype('f')/255.)[...,None]
    out=f[px(y):px(y)+screen_h,px(x):px(x)+screen_w]
    # The source's clipped square corner can peek through a larger
    # radius. Restore this plain patch of sheet from its adjacent column.
    if 274<=i<=276:
        r=px(55)
        out[:r,-r:]=f[px(y):px(y)+r,px(x)+screen_w:px(x)+screen_w+r]
    out[:]=np.uint8(out+(color.astype('f')-out)*a+.5)
    return f
