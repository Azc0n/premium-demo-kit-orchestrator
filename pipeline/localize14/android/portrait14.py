"""Native avatar flight geometry and the approved return to the chat list."""
import cv2 as cv
import numpy as np

# Measured seam of the sliding profile, beginning at f447.
RETURN=(1,32,122,218,290,382,468,533,585,637,666,697,717,730,742,752,759,763,769,775,777,779,780)

def rtl_pose(i):
    from portrait8 import feather
    lift=feather((i/60.-.355)/.46)
    t=np.clip((i/60.-1.765)/.665,0.,1.)
    travel=t*t*(3.-2.*t)
    bend=4.*travel*(1.-travel)
    expand=feather((i/60.-2.72)/.52)
    x=(365.-28.*lift)*(1.-travel)+81.*travel+26.*bend
    y=376.66667*(1.-travel)+80.*travel-23.*bend
    r=(26.+34.*lift)*(1.-travel)+(62./3.)*travel+3.5*bend
    s=780./402.
    return (x+(84.-x)*expand)*s-.5,(y+(109.-y)*expand)*s-.5,(r+(54.-r)*expand)*s

def clear_status(e,f):
    # Remove only system glyphs, which remain in physical screen space.
    if not hasattr(e,'icon_alpha'):
        e.icon_alpha=[]
        for x,stop in ((38,145),(650,748)):
            src=e.still(0)[27:71,x:stop]
            alpha=np.clip((255.-src.mean(2))/155.,0.,1.)
            halo=cv.dilate(np.uint8(alpha>.035),np.ones((5,5),'u1'))
            e.icon_alpha.append((x,stop,alpha[...,None],halo,src))
    out=f.copy()
    for x,stop,_,halo,_ in e.icon_alpha:
        out[27:71,x:stop]=cv.inpaint(out[27:71,x:stop],halo,2.8,cv.INPAINT_TELEA)
    return out

def returning(e,i,f):
    if not hasattr(e,'avatar_base'):
        e.prefetch([0,446,470])
        e.avatar_base=clear_status(e,e.still(446))
        e.avatar_list=e.still(470)
    edge=RETURN[i-447]
    actual=np.flatnonzero(f[11:18].mean((0,2))<220.)
    start=int(actual[0]) if actual.size else 780
    # Keep the native video phase whenever visible. If the physical device
    # moved a few columns ahead, the occluded edge is present in the
    # exposure immediately before the back navigation.
    out=e.avatar_list.copy()
    visible=min(edge,start)
    out[:,:visible]=f[:,:visible]
    if edge<780:
        out[:,edge:]=e.avatar_base[:,:780-edge]
        width=780-max(start,edge)
        if width>0:
            live=clear_status(e,f)
            out[:,edge:edge+width]=live[:,start:start+width]
    for x,stop,alpha,_,ink in e.icon_alpha:
        band=out[27:71,x:stop]
        mask=np.clip((np.arange(x,stop)-edge+2.)/4.,0.,1.)[None,:,None]
        photo=band+(255.-band)*alpha
        band[:]=np.uint8(.5+ink+(photo-ink)*mask)
    return out

def list_badges(e,i,f):
    # Derive both masks from the real localized first frame. The camera
    # stays in list coordinates during the push and the final dismissal.
    if not hasattr(e,'list_stars'):
        e.list_stars=[]
        for t,b in ((120,185),(665,740)):
            raw=e.still(0)[t:b]
            r,g,blue=raw.astype('f').transpose(2,0,1)
            mask=np.uint8((r-g>46)&(blue-g>28)&(r>149)&(blue>112))
            stats=cv.connectedComponentsWithStats(mask)[2][1:]
            for x,y,w,h,n in stats:
                if not (13<=w<=40 and 12<=h<=40 and n>=116 and 117<x<646):continue
                ys=slice(t+y-2,t+y+h+2);xs=slice(x-2,x+w+2)
                tile=e.still(0)[ys,xs].astype('f')
                opacity=np.clip((255.-tile[:,:,1])/168.,0.,1.)
                alpha=(tile[:,:,0]>tile[:,:,1]+3)&(tile[:,:,2]>tile[:,:,1]+1)
                e.list_stars.append((ys,xs,opacity*alpha))
        print('LIST STARS',e.code,[(a.start,b.start)for a,b,_ in e.list_stars],flush=True)
    for ys,xs,opacity in e.list_stars:
        tile=f[ys,xs]
        r,g,b=tile.astype('f').transpose(2,0,1)
        live=(r-g>2.)&(b-g>1.)&(r>124.)&(b>95.)
        keep=(opacity>.007)&live
        sky=255.+(np.float32([43.,155.,226.])-255.)*opacity[...,None]
        tile[keep]=np.uint8(.5+sky[keep])
    return f

def sticker_bounds(frame):
    # Localized text above the sticker changes the message height. Locate
    # its white rounded background independently of the moving artwork.
    band = frame[525:1132, 269:766]
    paper = np.uint8((band.min(2) > 209) & (band[:, :, 1] > 218))
    contours, _ = cv.findContours(paper, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    boxes = [(x+269, y+525, w, h) for x, y, w, h in map(cv.boundingRect, contours)
             if 388 <= w <= 392 and 388 <= h <= 392]
    if len(boxes) != 1:
        raise ValueError(('conversation sticker bounds', boxes))
    return boxes[0]


def sticker_frame(animation, tick):
    # rlottie returns premultiplied RGB for the translucent white tile.
    # Restore color and replace the native ink fully inside the rounded rim.
    image = animation.render_pillow_frame(tick, width=780, height=780)
    tile = cv.resize(np.asarray(image), (390, 390), interpolation=cv.INTER_AREA)
    alpha = tile[:, :, 3:].astype('f')
    ink = np.minimum(255., tile[:, :, :3]*(255./np.maximum(1., alpha)))
    return ink, np.clip((alpha-215.)/28., 0., 1.)


def conversation(e, i, frame):
    from portrait8 import feather
    from rlottie_python import LottieAnimation
    if not hasattr(e, 'sticker_clock'):
        animation = LottieAnimation.from_tgs(str(e.path/'assets/avatar-conversation.tgs'))
        x, y, _, _ = sticker_bounds(e.still(200))
        # Join the actual animation phase on the profile's first native
        # exposure. The AVD can hold one or two ticks during navigation.
        native = e.still(225)[y+8:y+382, x+8:x+382].astype('f')
        error, end = min((np.abs(sticker_frame(animation, t)[0][8:-8, 8:-8]-native).mean(), t)
                         for t in range(104, 110))
        if error > 9.:
            raise ValueError(('conversation phase mismatch', e.code, error, end))
        e.sticker_clock = animation, x, y, end
    animation, x, y, end = e.sticker_clock
    area = frame[y:y+390, x:x+390]
    ink, alpha = sticker_frame(animation, end+i-225)
    if i < 135:
        alpha *= feather((i-125.)/10.)
    area[:] = np.uint8(.5+area+(ink-area)*alpha)
    return frame


def flight(e, i, frame):
    import portrait8, userpics
    if 126 <= i < 225:
        frame = conversation(e, i, portrait8.avatar(e, i, frame))
        return userpics.reveal(e, i, frame) if i >= 218 else frame
    return userpics.apply(e, i, frame)


def apply(e,i,f):
    import userpics,portrait8,avatar9
    if 447<=i<=469:
        out=returning(e,i,f)
    elif e.rtl and i<=224:
        previous=portrait8.pose
        try:
            portrait8.pose=rtl_pose
            out=flight(e,i,f)
            if i<24:out=f
        finally:portrait8.pose=previous
    else:
        out=flight(e,i,f)
    if i<=120 or i>=447:out=list_badges(e,i,out)
    if 122<i<241:out=avatar9.apply(e,i,out)
    return out
