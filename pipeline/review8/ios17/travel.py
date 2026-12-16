"""Register consecutive positions of simulator layers at native 3× resolution.

A 60 Hz source can occasionally arrive a fraction of a tick early or late.
Match the same text or edge across the adjacent captures. Move only that
layer along its native path, leaving glass, typography and the 60 Hz clock
intact. Offsets here are pixels of the original 1206 × 1809 crop.
"""
import numpy as np
import cv2 as cv


def ramp(u):
    u=np.clip(u,0.,1.)
    return u*u*(3.-2.*u)


def translate(f,dy=0.,dx=0.):
    if float(dx).is_integer() and float(dy).is_integer():
        method=cv.INTER_NEAREST
    else:
        method=cv.INTER_CUBIC
    return cv.warpAffine(f,np.float32([[1,0,dx],[0,1,dy]]),f.shape[1::-1],
                         flags=method,borderMode=cv.BORDER_REPLICATE)


def combine(source,base,alpha):
    weight=np.asarray(np.broadcast_to(alpha,source.shape[:2]),dtype='f',order='C')
    return cv.blendLinear(source,base,weight,1.-weight)


def tangent(y,x,top,radius=130.,power=2.4):
    # Height of the continuous corner in the captured sheet.
    dx=np.maximum(0.,1.-np.minimum(x,1205.-x)/radius)
    return y-top-radius*(1.-np.maximum(0.,1.-dx**power)**(1./power))


def wallpaper(e,i,f):
    edge=(1630.,1560.,1486.,1408.,1286.,1236.,1190.,1158.,1104.,1084.,
          1064.,1042.,1034.,1028.,1008.,1005.,998.,994.)
    correction=(-4.,-10.,-16.,26.,6.,-2.,-13.,6.,-1.,-2.,4.,-1.,-6.,5.)
    if 161<=i<=174:
        dy=correction[i-161]
        y,x=np.ogrid[:1809,:1206]
        top=edge[i-160]
        z=tangent(y,x,top,105.,2.7)
        moved=translate(f,dy)
        if dy<0:
            # At the crop edge, borrow the actual incoming row from the
            # next source exposure. Align it to the very same plate.
            next_dy=dy+top-edge[i-159]
            next_frame=translate(e.still(i+1),next_dy)
            moved=combine(next_frame,moved,ramp((y-1770.)/19.))
        else:
            # Restore the strip of chat that would otherwise be obscured.
            moved=combine(moved,e.still(i-1),ramp((z-dy+8.)/6.))
        return combine(moved,f,ramp((z-min(0.,dy)+7.)/6.))
    if i in (208,209):
        # Match the unobstructed ends of the horizontal theme carousel
        # before and after the single late display refresh.
        delta=10 if i==208 else -6
        other=translate(e.still(207 if i==208 else 210),dx=-28 if i==208 else 27)
        y,x=np.ogrid[:1809,:1206]
        rail=translate(f,dx=delta)
        rail=combine(other,rail,ramp(((22.-x) if i==208 else (x-1183.))/9.))
        f[1190:1546]=rail[1190:1546]
    if i==249:
        # Full-width photo sheet. The native edge was at 633, 595, 476 px.
        upper=translate(f,-49.)
        lower=translate(e.still(250),70.)
        y,x=np.ogrid[:1809,:1206]
        plate=combine(upper,lower,ramp((1040.-y)/125.))
        return combine(plate,f,ramp((tangent(y,x,546.)+6.)/5.))
    return f


def gallery(e,i,f):
    if i!=41:return f
    # The Recents sheet moves 50 px, its tab strip only 8 px. Keep the two
    # layers independent. Use the same photo grid in its settled state to
    # recover pixels covered by the attachment bar in the current frame.
    y,x=np.ogrid[:1809,:1206]
    upper=translate(f,-32.)
    out=combine(upper,f,ramp((tangent(y,x,370.)+6.)/5.))
    clean=translate(e.still(47),148.)
    region=ramp((y-1494.)/18.)*ramp((1693.-y)/24.)
    out=combine(clean,out,region)
    lower=translate(f,-4.)
    edge=np.hypot(np.maximum(np.abs(x-602.5)-444.,0.),y-1673.5)
    coverage=np.maximum(ramp((98.-edge)/5.),ramp((y-1725.)/17.))
    return combine(lower,out,coverage)


def replies(e,i,f):
    # UI scroll inside the fixed shell. The physical captured y positions
    # of the reservation thumbnail were 894, 894, 863, 806, 780 px.
    # Restore the intervening slot without optical flow across the letters.
    if i not in (123,124):return f
    y,x=np.ogrid[:1809,:1206]
    edge=np.hypot(np.maximum(0.,54.-(y-364.)),np.maximum(0.,54.-np.minimum(x-162.,1181.-x)))
    inside=ramp((53.-edge)/3.)*ramp((1666.-y)/10.)
    if i==123:
        surface=e.still(124)
    else:
        # The top row scrolls under the radius, the last row under the input.
        top=translate(f,-29.)
        bottom=translate(e.still(125),28.)
        surface=combine(top,bottom,ramp((850.-y)/80.))
    return combine(surface,f,inside)


def business(e,i,f):
    # Track the actual leading edge of the incoming message, then the same
    # corners of the two embedded photos as the next two bubbles arrive.
    dy={128:-5.,129:-14.,130:6.,131:4.,132:-14.,133:30.,134:-21.,135:-2.,
        136:3.,137:4.,181:-2.,182:6.,183:3.,184:1.,262:-1.,263:5.,264:3.,265:1.}.get(i)
    if not dy:return f
    y,x=np.ogrid[:1809,:1206]
    from paper8 import matched,recover
    paper=matched(f,'Default')
    if dy<0:
        # Keep the edge of the composer stationary, including its thin
        # white rim. Compress only the last 60 px of the incoming photo.
        my=np.asarray(y-dy*ramp((1655.-y)/65.),dtype='f')
        def warp(a):
            return cv.remap(a,np.broadcast_to(x.astype('f'),f.shape[:2]),np.broadcast_to(my,f.shape[:2]),cv.INTER_CUBIC)
        moved,registered=warp(f),warp(paper)
    else:
        moved,registered=translate(f,dy),translate(paper,dy)
    moved=recover(f,moved,paper,registered)
    if i<140:
        edge=(1288,1270,1188,1106,1031,896,866,766,683,616)[i-128]
        # Keep the wallpaper above the bubble stationary. The date tag
        # departs with it before the first image enters the conversation.
        top=edge-39.
        weight=ramp((y-top+(125. if i<=130 else 46.))/19.)*ramp((1661.-y)/12.)
        right=ramp((x-1070.)/18.)*ramp((top+336.-y)/14.)
        left=ramp((252.-x)/12.)*ramp((y-top-406.)/21.)
        weight=weight*(1.-np.maximum(left,right))
    else:
        weight=ramp((y-469.)/29.)*ramp((1659.-y)/23.)
    return combine(moved,f,weight)


def correct(e,i,f):
    k=e.key
    if k=='business_intro':
        from intro8 import title_at
        return title_at(e,i,f)
    if k=='effects':return effect(e,i,f)
    if k=='pm_noforwards':
        from elevation import sharing
        return sharing(e,i,f)
    if k=='rich_formatting':
        from elevation import article
        return article(e,i,f)
    if k in ('business_links','translations','last_seen'):
        import navigation
        return navigation.correct(e,i,f)
    if k=='quick_replies':return replies(e,i,f)
    if k=='business_bots':return business(e,i,f)
    if k=='todo':return gallery(e,i,f)
    if k=='wallpapers':return wallpaper(e,i,f)
    return f


def vertical(f,dy,window,stem="Default",overlay=None):
    """Shift the native chat with the keyboard and shared controls pinned."""
    if not dy:return f
    y,x=np.ogrid[:1809,:1206]
    source=(y-dy*window).astype('f')
    if source.shape[1]==1:source=np.broadcast_to(source,f.shape[:2])
    grid=np.broadcast_to(x.astype('f'),f.shape[:2])
    from paper8 import matched,recover
    paper=matched(f,stem)
    def shift(a):
        return cv.remap(a,grid,source,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    registered=recover(f,shift(f),paper,shift(paper))
    if overlay is not None:
        edit,frame=overlay
        if frame>=1019:
            from paper8 import preserve_dust
            return preserve_dust(f,registered,paper)
        from hearts8 import restore
        return restore(edit,f,registered,frame,dy,paper)
    return registered


def payment(i,f):
    # Native message arrival has a partial tick followed by a long one.
    # The star flight is composed later and keeps its own continuous clock.
    if 708<=i<=714:
        dy=(4,6,5,5,3,-21,-6)[i-708]
        y,x=np.ogrid[:1809,:1206]
        # The timestamp ends 5 source pixels above the stationary glass.
        # Extend that padding without stretching any of the glyphs.
        tail=np.clip((1661.-y)/max(5.,float(-dy)),0.,1.) if dy<0 else ramp((1662.-y)/13.)
        mask=ramp((y-1011.)/107.)*tail
        return vertical(f,dy,mask)
    if 802<=i<=806:
        # One new row of input. The existing text moves up with the chat.
        # Keep the arriving line, payment button and attachment button fixed.
        dy=(4,3,7,0,1)[i-802]
        y,x=np.ogrid[:1809,:1206]
        lower=(1758.,1747.,1737.,1727.,1717.)[i-802]
        mask=ramp((y-314.)/32.)*ramp((lower-y)/22.)
        buttons=np.maximum(ramp((192.-x)/16.),ramp((x-929.)/28.))*ramp((y-1629.)/24.)
        return vertical(f,dy,mask*(1.-buttons))
    return f


def effect(e,i,f):
    # Registration of the messages around the round video. The native
    # camera image, reaction, particle field and playback time stay live.
    offsets={899:-3,900:-1,901:-7,902:8,903:2,904:-1,905:-17,906:25,907:-8,
             908:-6,909:7,911:-2,912:-1,913:1,914:-2,915:1,916:-1,917:1,
             1019:10,1020:-11,1021:3,1022:-2,1023:-4,1024:8,1025:3,1026:-6,
             1027:1,1028:-2,1029:1,1030:-1,1032:2,1033:-1,
             1054:-1,1055:-1,1056:4,1057:1,1058:2}
    dy=offsets.get(i,0)
    if not dy:return f
    y,x=np.ogrid[:1809,:1206]
    # The top material and the lower input are separate physical layers.
    band=ramp((y-300.)/51.)*ramp((1310.-y)/78.)
    return vertical(f,dy,band,"Math",(e,i))
