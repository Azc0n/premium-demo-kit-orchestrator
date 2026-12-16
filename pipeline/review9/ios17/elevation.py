"""Motion of the profile, its sharing sheet, and the article formatting menu."""
import math
import cv2 as cv
import numpy as np
from travel import combine, ramp, translate


def profile(f):
    # The avatar's horizontal and title's vertical springs shared a late
    # frame at f35 on the device. Register the original three layers
    # separately. The status glyphs and back arrow stay attached to the glass.
    y,x=np.ogrid[:1809,:1206]
    sx=np.broadcast_to(x.astype('f'),f.shape[:2])
    sy=np.broadcast_to(y.astype('f'),f.shape[:2])
    # The bottom of the profile card progresses 1265 → 1343 → 1710 px.
    # Recover the edge one display tick before the body of the profile.
    py=y-122.*ramp((y-681.)/568.)
    stretch=cv.remap(f,sx,np.broadcast_to(py.astype('f'),sy.shape),
                     cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    # Measured left-hand tangent of the rounded window. Only the card
    # expands. The chat, its animated sticker and the call stay put.
    contour=np.interp(py,[1120,1150,1187,1225,1255,1287,1300,1316,1320,1325,1330,1335,1340,1342],
        [122,123,126,136,150,175,190,213,220,232,246,267,294,331])
    edge=np.minimum(x,1212.-x)-contour
    weight=ramp((edge+3.)/3.)*ramp((1345.-py)/4.)*ramp((y-675.)/23.)
    body=combine(stretch,f,weight)
    # Move the original heading and attached music carousel as rigid layers.
    # Fill the old ink with the same unobstructed gradient at each height.
    for t,b,left,right,scale in [(390,536,373,879,1.024),(552,666,135,1068,1.)]:
        box=body[t:b+30,left:right]
        orig=f[t:b,left:right]
        bg=f[t:b+30,321:339] if t==390 else f[t:b+30,138:148]
        base=np.broadcast_to(np.median(bg,axis=1,keepdims=True),box.shape).astype('u1').copy()
        transform=np.float32([[scale,0.,(603.-left)*(1.-scale)],[0.,1.,28.]])
        card=cv.warpAffine(orig,transform,box.shape[1::-1],flags=cv.INTER_CUBIC,
                           borderMode=cv.BORDER_REPLICATE)
        q=np.arange(len(box),dtype='f')[:,None]
        amount=ramp((q-27.)/3.)*ramp((b-t+30.-q)/5.)
        box[:]=combine(card,base,amount)
    # The circular highlight and the original image scale together.
    top,bottom,left,right=154,420,529,924
    region=body[top:bottom,left:right]
    xx=x[:,left:right]
    yy=y[top:bottom]
    old=np.hypot(xx-757.,yy-278.)
    mask=ramp((118.-old)/4.)
    bg=np.broadcast_to(np.median(f[top:bottom,488:520],axis=1,keepdims=True),region.shape).astype('u1')
    region[:]=combine(bg,region,mask)
    k=1.065
    image=cv.remap(f,(757.+(sx[top:bottom,left:right]-721.)/k).astype('f'),
                   (278.+(sy[top:bottom,left:right]-289.)/k).astype('f'),cv.INTER_CUBIC)
    alpha=ramp((123.-np.hypot(xx-721.,yy-289.))/5.)
    region[:]=combine(image,region,alpha)
    return body


def sharing(e,i,f):
    if i==35:return profile(f)
    if not 183<=i<=196:return f
    # The moving sheet is opaque at its top edge. Its dynamic wave icon,
    # lettering and controls remain a single layer from the same exposure.
    edge=(1187,1047,924,819,638,561,500,406,368,315,294,260,246,230,217,211)
    offsets=(6,-3,-28,31,5,-17,9,-6,6,-5,4,-2,0,1)
    dy=offsets[i-183]
    if not dy:return f
    from navigation import sources
    frames=sources(e,182,len(edge))
    j=i-182
    top=edge[j]
    y,x=np.ogrid[:1809,:1206]
    # The sharing sheet extends beyond the crop. Measure the visible
    # contour rather than assuming a corner aligned to the screen edge.
    arc=np.interp(np.minimum(x,1205.-x),[0,1,3,8,16,24,32,48,64,80,100],
                  [35,33,31,25,18,13,9,4,2,1,0])
    z=y-top-arc
    plate=translate(f,dy)
    if dy<0:
        next_img=translate(frames[j+1],dy+top-edge[j+1])
        plate=combine(next_img,plate,ramp((y-1745.)/29.))
    else:
        previous=frames[j-1]
        sample=np.s_[top-54:top-24,39:1149]
        gain=np.median((f[sample].astype('f')+1.)/(previous[sample]+1.))
        prior=cv.convertScaleAbs(previous,alpha=float(np.clip(gain,.90,1.)))
        plate=combine(plate,prior,ramp((z-dy+4.)/4.))
    return combine(plate,f,ramp((z-min(0.,dy)+8.)/7.))


def article(e,i,f):
    if not 188<=i<=213:return f
    # The native glass transition momentarily stretches the first and last
    # line of the menu. Use the settled measured glass as one rigid pane.
    # It leaves the toolbar in the same time, with a small spring at rest.
    final=e.still(221)
    region=np.s_[852:1809,184:1022]
    layer=final[region]
    n=i-187.
    speed=.325
    phase=.239
    pos=1.-math.exp(-speed*n)*(math.cos(n*phase)+speed/phase*math.sin(n*phase))
    scale=.093+.907*pos
    dy=744.*max(0.,1.-pos)
    # The top edge rests below the last line of the article. On overshoot
    # the glass widens by about one percent, never crossing that line.
    mat=np.float32([[scale,0.,419.*(1.-scale)],[0.,scale,dy]])
    paper=tuple(map(int,final[1045,102]))
    card=cv.warpAffine(layer,mat,layer.shape[1::-1],flags=cv.INTER_CUBIC,borderValue=paper)
    haze=8.*ramp((198.-i)/9.)
    if haze>.2:card=cv.GaussianBlur(card,(0,0),haze)
    strength=ramp((i-187.)/3.)
    f[region]=cv.addWeighted(card,strength,f[region],1.-strength,0.)
    # Keep the text immediately above the glass stationary during the lift.
    if 192<=i<=213:
        field=np.s_[647:852,184:1022]
        u=ramp((i-192.)/6.)
        f[field]=cv.addWeighted(e.still(191)[field],1.-u,final[field],u,0.)
    return f
