"""Carry the photo sheet and the file selection on independent native layers."""
from functools import lru_cache
import cv2 as cv
import numpy as np
from export import P,mix,smooth
import sys
sys.path.append(str(P/'review5-ios/post'))
from filepager import X

# Measured sheet lip including the spring on release, in 3x pixels.
LIP=(0,0,0,0,1,3,4,9,14,16,22,26,27,29,30,30,30,26,13,2,-1,-4,-2,-1,0,1,1,0,0,0,0)
def ramp(q):
    a=np.clip(q,0.,1.)
    return a*a*(3.-2.*a)

def pages(e,i,f):
    n=i-182
    before,after=e.still(180),e.still(212)
    dy=LIP[i-180]
    # The full-width native page runs underneath the fixed glass tab bar.
    # A common y line removes both overlapping UIKit titles before the swipe.
    y=294+dy
    end=1606
    cut=round(1206*(1.-X[n]/395.))
    pane=np.hstack((before[294:294+end-y,1206-cut:],after[294:294+end-y,:1206-cut]))
    cover=ramp((end-np.arange(y,end,dtype='f'))/45.)[:,None,None]
    part=f[y:end]
    part[:]=np.rint(part+(pane.astype('f')-part)*cover).astype('u1')
    # Keep both sets of glyphs crisp as one title leaves and the next arrives.
    src=before if n<=6 else after
    a=smooth(n/6.) if n<=6 else 1.-smooth((n-6)/7.)
    sign=-1. if n<=6 else 1.
    title=src[155:263,301:905].copy()
    clear=cv.resize(title[:,:21],(title.shape[1],title.shape[0]))
    mat=np.float32([[1.,0.,74.*a*sign],[0.,1.,0.]])
    slide=cv.warpAffine(title,mat,title.shape[1::-1],flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    f[155+dy:263+dy,301:905]=mix(slide,clear,a)
    return f

@lru_cache(1)
def fileplate(e):
    # A complete green message captured after the sheet has passed its title.
    frame=e.still(284)
    z=frame[1182:1628,388:1170].copy()
    g=z[...,1].astype('i')
    mark=((g-z[...,2]>19)&(g-z[...,0]>10)&(g>172)).astype('u1')
    contour=max(cv.findContours(mark,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_NONE)[0],key=cv.contourArea)
    alpha=np.zeros_like(mark)
    cv.drawContours(alpha,[contour],0,255,cv.FILLED)
    return z,cv.GaussianBlur(alpha,(5,5),1.)

def fly(e,i,f):
    # The selected items vanish from their row in a single native refresh.
    # Keep that exact icon for the pickup, then uncover the real caption.
    if i==271:
        f[1026+16:1177+16,70:646]=e.still(270)[1026:1177,70:646]
        return f
    x,y,w,h=((90,1064,571,171),(132,1090,618,242),(173,1114,673,307),
             (214,1138,712,363),(248,1154,742,401),(278,1167,760,424),
             (302,1176,771,438),(318,1180,778,444),(336,1180,782,446),(354,1182,782,446))[i-272]
    card,alpha=fileplate(e)
    card=card.copy()
    if i<279:
        yline=np.arange(193,len(card),dtype='f')
        show=ramp((i-272.65-(yline-193.)/100.)/3.5)[:,None,None]
        slot=card[193:,17:743]
        paper=card[193:,13:17].mean(axis=1,dtype='f')[:,None,:]
        slot[:]=np.rint(paper+(slot-paper)*show).astype('u1')
    use_h=min(len(card),round(h*782./w))
    msg=cv.resize(card[:use_h],(w,h),interpolation=cv.INTER_AREA)
    matte=cv.resize(alpha[:use_h],(w,h),interpolation=cv.INTER_LINEAR).astype('f')/255.
    if i<278:
        a,b=np.ogrid[:h,:w]
        edge=np.hypot(np.maximum(0,46-np.minimum(b,w-1-b)),np.maximum(0,46-np.minimum(a,h-1-a)))
        matte=np.minimum(matte,ramp((42.-edge)/2.))
    target=f[y:y+h,x:x+w]
    target[:]=np.rint(target+(msg.astype('f')-target)*matte[...,None]).astype('u1')
    return f

@lru_cache(1)
def bottom_paper(e):
    # The following row sits just below the visible edge of history at
    # rest. Use the same exposed patch of wallpaper from after the upload.
    clear=e.still(332)[1430:1648,:173].copy()
    return cv.GaussianBlur(clear,(0,0),13.)

def pin_avatar(e,i,f):
    # UIKit pins the avatar to the composer before the bubble has finished
    # settling. Preserve that constraint independently of the scroll filter.
    if i<379:return
    center=1452.-(49.,31.,17.,8.,3.,.7,0.,0.,0.,0.,0.)[i-379]
    top=round(center-66.)
    src=e.still(0)[1386:1518,:140]
    mat=np.float32([[1.,0.,0.],[0.,1.,center-66.-top]])
    face=cv.warpAffine(src,mat,(140,132),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    y,x=np.ogrid[:132,:140]
    mask=ramp((63.-np.hypot(y-66.,x-72.5))/7.).astype('f')
    patch=f[top:top+132,:140]
    cv.blendLinear(face,patch,mask,1.-mask,patch)

def bottom_edge(e,i,f):
    edge=1503.
    if i>=376:
        pos,snap=e.timeline.offsets[i]
        edge-=1554.+pos-snap
    y,x=np.ogrid[1430:1648,:173]
    a=ramp((y-np.maximum(edge+5.,1440.))/19.)*ramp((y-1440.)/78.)
    a*=ramp((1639.-y)/38.)
    a=a*ramp((161.-x)/27.)
    zone=f[1430:1648,:173]
    zone[:]=np.rint(zone+(bottom_paper(e)-zone.astype('f'))*a[...,None]).astype('u1')

def polish(e,i,f):
    if i<=124 or i>=376:bottom_edge(e,i,f)
    pin_avatar(e,i,f)
    if 6<=i<=16:magnified_size(e,i,f)
    if 182<=i<=210:return pages(e,i,f)
    if 271<=i<=281:return fly(e,i,f)
    if 381<=i<389:
        # Restore the original inline playback phase without ghosting the
        # skyline. First register the plate with the moving list in 3x px.
        y,dy=e.timeline.offsets[i]
        offset=1554.+y-dy
        mat=np.float32([[1.,0.,0.],[0.,1.,-offset]])
        first=cv.warpAffine(e.still(0),mat,f.shape[1::-1],flags=cv.INTER_CUBIC)
        # The sticker runs in real time above the incoming file. Its eyelids
        # close across the seam, so keep the native transition intact.
        slot=np.s_[round(580.-offset):round(1370.-offset),148:1043]
        f[slot]=mix(f[slot],first[slot],smooth((i-381)/8.))
    return f

def magnified_size(e,i,f):
    # The simulator briefly resets the downloaded-size font while scaling
    # the HUD. Register the actual 1.5 GB line to its continuously zooming
    # native parent until the next value, 1.6 GB, is rendered at full scale.
    scale=(1.012,1.055,1.101,1.148,1.193,1.238,1.282,1.326,1.37,1.408,1.445)[i-6]
    left,top=165,624
    field=e.still(5)[top:top+111,left:left+396]
    w,h=round(390*scale),round(105*scale)
    transform=np.float32([[scale,0.,0.],[0.,scale,0.]])
    enlarged=cv.warpAffine(field,transform,(w,h),flags=cv.INTER_CUBIC)
    img=f[top:top+h,left:left+w]
    y,x=np.ogrid[:h,:w]
    matte=ramp((x/scale-112.)/11.)*ramp((384.-x/scale)/7.)
    matte=matte*ramp((y/scale-52.)/6.)*ramp((103.-y/scale)/7.)
    # The current material follows the New York footage independently of
    # its white type. Keep that color while recovering the old-size glyphs.
    ink=np.clip((enlarged.astype('f')-np.median(field[59:108,107:380],axis=(0,1)).astype('f'))/116.,0.,1.)
    tint=np.median(img[round(57*scale):,round(116*scale):],axis=(0,1)).astype('f')
    text=tint+(253.-tint)*ink
    img[:]=np.rint(img+(text-img)*matte[...,None]).astype('u1')
