"""Per-scene adjustments to recorded iOS frames, before rendering touches."""
import json
from pathlib import Path
import numpy as np
import cv2 as cv
from export import mix,smooth
import motion

def stage(edit):
    k=edit.key
    if k=='rich_formatting':
        edit.shifts=json.loads(Path(__file__).with_name('article-motion.json').read_text())
        edit.metadata['scroll_alignment']=edit.shifts
        edit.metadata['heading_tap']=round(edit.taps['taps'][2]['t']*60)
    if k=='business_links':
        edit.metadata["header"]="stable"

def edge(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2.*t)

def business_pause(e,i,f):
    if not 310<i<338:return f
    # The stock crossfade superimposes the two titles. Retain the same glass
    # and exact foreground pixels, with separate timings for the two labels.
    region=np.s_[334:527,:]
    first=e.still(310)[region]
    last=e.still(338)[region]
    u=smooth((i-314)/16.)
    card=mix(first,last,u)
    label=np.s_[96:154,183:674]
    if not hasattr(e,'bot_empty'):
        a=first[label].copy()
        mask=cv.dilate(np.uint8(a[...,1]<201),np.ones((7,7),'u1'))
        e.bot_empty=cv.inpaint(a,mask,7,cv.INPAINT_NS)
    t=smooth((321-i)/7) if i<321 else smooth((i-321)/8)
    card[label]=mix(e.bot_empty,first[label] if i<321 else last[label],t)
    # The right edge is anchored. Keep straight SF glyphs while the pill widens.
    old=i<321
    source=(first if old else last)
    chip=source[37:145,754:1042].copy()
    core=chip[32:79,84:238]
    plate=np.median(chip[24:29,84:238],axis=0).astype('u1')
    core[:]=mix(np.broadcast_to(plate[None],core.shape).copy(),core,t)
    width=(192.+24.*u)/(192 if old else 216)
    tx=(1020.-754)*(1-width)
    mat=np.float32([[width,0,tx],[0,1,0]])
    chip=cv.warpAffine(chip,mat,(288,108),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    # A subdued spring in the fill indicates contact with no duplicate titles.
    glow=.185*smooth((i-310.)/5)*smooth((329.-i)/10.)
    b=chip.astype('f')
    ink=edge((b[...,2]-b[...,0]-30)/100)[...,None]
    chip[:]=np.rint(b+(np.float32([195,240,235])-b)*glow*ink).astype('u1')
    card[37:145,754:1042]=chip
    y=np.arange(len(card),dtype=np.float32)
    mask=edge(y/18.)*edge((len(card)-1-y)/16.)
    f[region]=np.rint(f[region]+(card.astype('f')-f[region])*mask[:,None,None]).astype('u1')
    return f

def formatting_bar(e,i,f):
    # Leave a single native toolbar as the last menu recedes. The stock
    # intermediate material contains a vertical neck attached to the menu
    # which would hang in midair once the heading transition is shortened.
    area=np.s_[1320:,181:1028]
    dest=e.still(268)[area]
    u=smooth((i-244.)/17.)
    phase=smooth((i-256.)/9.)
    scale=.64+.36*u+.018*np.sin(phase*np.pi)
    alpha=smooth((i-244.)/10.)
    mat=cv.getRotationMatrix2D((422.,388.),0.,scale)
    bar=cv.warpAffine(dest,mat,dest.shape[1::-1],flags=cv.INTER_CUBIC,
                      borderMode=cv.BORDER_CONSTANT,borderValue=tuple(map(int,dest[30,421])))
    if u<.97:bar=cv.GaussianBlur(bar,(0,0),5.*(1.-u))
    base=np.empty_like(bar)
    base[:]=dest[30,421]
    f[area]=mix(base,bar,alpha)

def article(e,i,f):
    if 257<=i<266:formatting_bar(e,i,f)
    if 235<i<257:
        # Real selected and typeset states of the same article, before and
        # after the native format sheet. The 144 px reflow travels with the
        # second line of the heading instead of snapping at the menu tap.
        a=e.still(187); b=e.still(255).copy()
        heading_flag(e,255,b)
        pane=np.s_[392:1040,:]
        paper=tuple(map(int,a[400,720]))
        txt=np.empty_like(a[pane]);txt[:]=paper
        old=i<=242
        dissolve=smooth((243-i)/6.) if old else smooth((i-242)/8.)
        top=574 if old else 675
        heading=(a if old else b)[392:top].copy()
        blur=5.15*(1.-dissolve)
        if blur>.15:heading=cv.GaussianBlur(heading,(0,0),blur)
        # The two text widths never appear on top of one another.
        txt[:top-392]=mix(txt[:top-392],heading,dissolve)
        t=smooth((i-238)/15.)
        t+=.032*np.sin(np.pi*smooth((i-248)/9.))
        dist=144*t
        style=smooth((i-237)/12.)
        body=mix(a[580:872],b[724:1016],style)
        blur=1.75*np.sin(np.pi*style)
        if blur>.15:body=cv.GaussianBlur(body,(0,0),blur)
        origin=580-392+dist
        mat=np.float32([[1.,0.,0.],[0.,1.,origin]])
        txt=cv.warpAffine(body,mat,(txt.shape[1],txt.shape[0]),dst=txt,
                          flags=cv.INTER_CUBIC,borderMode=cv.BORDER_TRANSPARENT)
        # Keep the original touch feedback, highlight, shadow and menu collapse
        # as a separate overlay over the smoothly flowing paper.
        y=np.arange(392,1040,dtype='f')[:,None]
        x=np.arange(txt.shape[1],dtype='f')[None,:]
        if i>=242:
            # Isolate a real glass menu from before reflow. Let it recede
            # towards the format control without stacking the two paragraphs.
            f[1040:]=b[1040:]
            formatting_bar(e,i,f)
            f[pane]=txt
            t=smooth((i-243)/11.)
            if t>=1:return f
            scale=1.-.95*t
            sheet=e.still(242)[842:1791,267:939]
            tx=603.-336.*scale
            ty=842.+t*805.
            width=round(scale*672); height=round(scale*949)
            X=round(tx); Y=round(ty)
            U=np.arange(width,dtype='f')[None,:]
            V=np.arange(height,dtype='f')[:,None]
            rad=99.*scale
            dist=np.hypot(np.maximum(np.abs(U-width/2)-(width/2-rad),0),
                          np.maximum(np.abs(V-height/2)-(height/2-rad),0))
            keep=edge((rad-1.-dist)/3.)*smooth((254-i)/7.)
            fg=cv.resize(sheet,(width,height),interpolation=cv.INTER_AREA)
            if i>243:fg=cv.GaussianBlur(fg,(0,0),t*8)
            mask=np.zeros(f.shape[:2],'f')
            mask[Y:Y+height,X:X+width]=keep
            shadow=cv.resize(cv.GaussianBlur(cv.resize(mask,(201,302)),(0,0),6.),f.shape[1::-1])
            f=np.rint(f*(1.-.084*shadow[...,None])).astype('u1')
            cur=f[Y:Y+height,X:X+width]
            cur[:]=np.rint(cur*(1.-keep[...,None])+fg*keep[...,None]).astype('u1')
            return f
        corner=np.hypot(np.maximum(np.abs(x-603)-236.,0),np.maximum(940.-y,0))
        keep=edge((96.-corner)/3.)
        shadow=.052*np.exp(-np.maximum(corner-96,0)**2/3900.)
        out=txt.astype('f')*(1.-shadow[...,None])
        q=keep[...,None]
        out=out*(1.-q)+f[pane]*q
        blend=edge((y-1000.)/40.)[...,None]
        f[pane]=np.rint(out*(1.-blend)+f[pane]*blend).astype('u1')
    if 257<=i<=344:heading_flag(e,i,f)
    if 305<=i<=719:
        dy=e.shifts.get(str(i),0)
        if dy:
            h,w=f.shape[:2]
            y=np.arange(h,dtype=np.float32)
            m=edge((y-358)/66)*edge((1658-y)/103)
            # Displace just the text pane and its scrolling images. Header
            # controls, paper edges and toolbar icons stay at screen pixels.
            yy=y-dy*m
            f=cv.remap(f,np.broadcast_to(np.arange(w,dtype='f'),(h,w)),np.broadcast_to(yy[:,None],(h,w)),cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
        if 297<i<715:
            toolbar=e.still(718)[1566:]
            y=np.arange(1566,len(f),dtype='f')
            amount=edge((y-1566)/60.)*smooth((i-297)/12)*smooth((715-i)/12)*.948
            amount=amount[:,None,None]
            f[1566:]=np.rint(f[1566:]*(1-amount)+toolbar*amount).astype('u1')
    return f

def polish(edit,i,f):
    if edit.key=='todo' and 32<=i<97:
        from glass import checklist,gallery_tabs
        if 85<=i<=95:f=checklist(edit,i,f)
        return gallery_tabs(i,f)
    if edit.key=='effects' and i>=1011:
        from round8 import retain_controls
        return retain_controls(edit,i,f)
    if edit.key=='effects' and 62<=i<=81:
        from glass import present_menu
        return present_menu(edit,i,f)
    if edit.key=='effects' and 595<=i<=607:
        from glass import send_menu
        return send_menu(edit,i,f)
    if edit.key=='effects' and 608<=i<=615:
        from glass import lift_draft
        return lift_draft(edit,i,f)
    if edit.key=='translations' and 451<=i<=459:
        from glass import language_picker
        return language_picker(edit,i,f)
    if edit.key=='no_ads':
        from movie import close_control
        return close_control(edit,i,f,123)
    if edit.key=='more_upload':
        from upload8 import polish as finish_upload
        return finish_upload(edit,i,f)
    if edit.key=='translations':
        from chat_transition import language
        return language(edit,i,f)
    if edit.key=='wallpapers':
        import papers
        return papers.polish(edit,i,f)
    if edit.key=='quick_replies':
        import replies8
        f=replies8.polish(edit,i,f)
        for key,span in ((298,355),(449,44)):
            if key-4<=i<key+4:
                # Lift away the slash and the short command as the panel is
                # dismissed. Keep the moving list underneath the live glass.
                reg=np.s_[1689:1744,184:184+span]
                a=edit.still(key-4)[reg];b=edit.still(key+4)[reg]
                f[reg]=mix(a,b,smooth((i-key+4)/8.))
                break
    if edit.key=='business_bots':return business_pause(edit,i,f)
    if edit.key=='business_links':
        if 88<=i<98:
            bar=np.s_[133:202,:]
            f[bar]=mix(f[bar],edit.still(99)[bar],smooth((i-88)/10))
        if 387<i<392:
            bottom=np.s_[1390:,:]
            a,b=edit.still(387)[bottom],edit.still(392)[bottom]
            f[bottom]=mix(a,b,1.-((392-i)/5.)**1.65)
        if 531<i<539:
            f=mix(f,edit.still(0),smooth((i-531)/8))
        return f
    if edit.key=='rich_formatting':return article(edit,i,f)
    return f


def heading_flag(e,i,f):
    # Keep the originally recorded SF flag. Its default font is inherited
    # from the 17 pt body even after the surrounding heading becomes bold.
    # Increase its cap height from 44 to 58 native pixels. Use one clean
    # frame while stationary so that the blinking caret never crosses it.
    paper=e.still(278)
    if i<=305:
        src=paper;centre=582.
    else:
        src=f
        sample=src[200:651,510:528].astype('f')
        red=np.maximum(0.,sample[...,0]-sample[...,1]-13.).sum(1)
        if red.sum()<40.:return
        centre=200.+np.dot(red,np.arange(len(red)))/red.sum()-1.5
    # Keep the natural fade and occlusion when the line reaches the
    # editor's navigation bar. Do the enlargement before stabilising it.
    mid=round(centre)
    top=max(200,mid-50);end=mid+65
    y,x=np.ogrid[top:end,494:629]
    scale=1.345
    sx=(510.+(x-508.)/scale).astype('f')
    sy=(centre+(y-centre)/scale).astype('f')
    region=f[top:end,494:629]
    # Do not sample the blue insertion handle at x582.
    enlarged=cv.remap(src,np.broadcast_to(np.minimum(sx,577.),region.shape[:2]),
                       np.broadcast_to(sy,region.shape[:2]),cv.INTER_CUBIC)
    alpha=edge((x-494.)/10.)*edge((629.-x)/18.)*edge((58.-np.abs(y-centre))/4.)
    alpha=alpha.astype('f')
    cv.blendLinear(enlarged,region,alpha,1.-alpha,region)
