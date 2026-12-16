"""Bottom-shot choreography. All captions, buttons and flying cells are native simulator pixels."""
from review import script
import numpy as np,cv2 as cv,re
from channel import wallpaper,matte
import json
from native import read,P
GEOMETRY=read(P.parent/'bootstrap/scenes.json')['geometry']
WIDTH,HEIGHT=GEOMETRY['width'],GEOMETRY['height']
RATIO=WIDTH/GEOMETRY['ios_width_pt']
INSET_PT=GEOMETRY['ios_bottom_inset_pt']
MARGIN=round(INSET_PT*RATIO)
RADIUS=round(GEOMETRY['ios_button_diameter_pt']*RATIO/2.)
BUTTON_Y=HEIGHT-MARGIN-RADIUS
LEFT=MARGIN+RADIUS
RIGHT=WIDTH-LEFT
SHIFT=round((INSET_PT-8)*RATIO)
PITCH=round((GEOMETRY['ios_button_diameter_pt']+6)*RATIO)


def scale(t):
    q=np.clip(t,0.,1.)
    return q*q*(3.-2.*q)
def mix(a,b,amt):
    q=np.broadcast_to(amt,a.shape[:2]).astype('f')
    return cv.blendLinear(a,b,q,1.-q)
def locate(f):
    y=np.where((f[:,100:652].min(2)>226).mean(1)>.78)[0]
    spans=[p for p in np.split(y,np.where(np.diff(y)>1)[0]+1) if len(p)>=7]
    return next(int(p[0]) for p in spans if p[0]>505)
def translate(f,y):
    return cv.warpAffine(f,np.float32([[1,0,0],[0,1,y]]),(WIDTH,HEIGHT),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
def draft_rows(f,top,rtl):
    # Locate the gutters on the actual UIKit raster. The party animation is
    # part of the text run. Its first coloured pixel can precede the baseline.
    count=1+round((1038-top)/39.)
    ink=f[:,124:611].min(2)<165
    cuts=[top+11]
    for n in range(1,count):
        center=round(top+17+n*39.5)
        band=np.arange(center-5,center+6)
        gap=band[~ink[band].any(1)]
        if not len(gap):raise ValueError(('No gap between upload draft rows',n,center))
        cuts.append(int(gap[len(gap)//2]))
    rows=[]
    for start,end in zip(cuts,cuts[1:]+[1105]):
        y,x=np.where(ink[start:end])
        if not len(y):raise ValueError(('Missing upload draft row',start,end))
        first,last=int(x.min())+124,int(x.max())+124
        final=end==1105
        # Right-aligned Arabic and Persian move with the trailing controls.
        # Hebrew can be left-aligned. Never squeeze letters to absorb insets.
        dx=-SHIFT if final and rtl and first>=208 else SHIFT
        if first+dx<162 or last+dx>(568 if final else 648):
            raise ValueError(('Reflow the native upload draft before capture',start,end,first,last))
        rows.append((start,end,dx,int(y.max())+start))
    return rows

def draft_ink(src,glass,dst,alpha=None):
    # Keep the simulator's fully covered pixels. At a glyph's antialiased
    # edge only the transmitted part changes with the glass underneath.
    source=src.astype('f')
    through=np.minimum(1.,(source/np.maximum(glass,1)).min(2))
    adjusted=source+(dst.astype('f')-glass)*through[:,:,None]
    ink=np.uint8(np.clip(adjusted+.5,0.,255.))
    dst[:]=ink if alpha is None else mix(ink,dst,alpha)

def controls(f,dst,top,send=True,rows=None,empty=False,material=None):
    y0=top-9
    y,x=np.ogrid[y0:HEIGHT,:WIDTH];y=y.astype('f');x=x.astype('f')
    small=not send
    right=WIDTH-MARGIN-(PITCH if small else 0)
    roundness=float(RADIUS)
    lx=np.maximum(0.,np.maximum(LEFT+PITCH-x,x-right+roundness))
    ly=np.maximum(0.,np.maximum(top+roundness-y,y-BUTTON_Y))
    body=(lx**2.6+ly**2.6)**(1/2.6)-roundness
    carry=np.hypot(x-LEFT,y-BUTTON_Y)-roundness
    edge=np.minimum(body,carry)
    if small:edge=np.minimum(edge,np.hypot(x-RIGHT,y-BUTTON_Y)-roundness)
    # Match the 28 pt outer margins, preserving circle radii and real text.
    if send:
        # Register the entire glass surface with one continuous horizontal
        # map. Its ends translate rigidly with the clip and send buttons.
        # The real text and the animated party emoji stay at native scale.
        surface=f[y0:].copy()
        if not empty:
            blank,_=material if material is not None else draft_material(f,rows)
            a,b=rows[0][0],rows[-1][1]
            surface[a-y0:b-y0,124:611]=blank[a:b,124:611]
        sx=x+SHIFT*(2.*scale((x-195.)/365.)-1.)
        sample=cv.remap(surface,np.broadcast_to(sx,body.shape),
                       np.broadcast_to(y-y0,body.shape),cv.INTER_LINEAR,
                       borderMode=cv.BORDER_REPLICATE)
        if not empty:
            for a,b,dx,_ in rows:
                draft_ink(f[a:b,124:611],blank[a:b,124:611],
                          sample[a-y0:b-y0,124+dx:611+dx])
    else:
        left=np.roll(f,SHIFT,axis=1)
        right_img=np.roll(f,-SHIFT,axis=1)
        sample=mix(right_img[y0:],left[y0:],scale((x-500.)/17.))
    alpha=scale((4.-edge)/5.)*scale((y-top+2.)/2.)
    if send:
        # At the upper corners the source contains caption ink directly
        # outside the glass. Never blend those pixels into the wallpaper.
        arc=np.hypot(lx,np.maximum(0.,top+roundness-y))-roundness
        lip=scale((.85-arc-1.35*scale(lx/12.))/1.3)*scale((y-top+.1)/1.1)
        join=scale((y-top-roundness)/22.)
        field=lip*(1.-join)+scale((4.-body)/5.)*join
        alpha=np.maximum(field,scale((.9-carry)/1.3))
    dst[y0:]=mix(sample,dst[y0:],alpha)

def gallery_top(frame):
    # The first light row spreads across the gallery, including the empty
    # side gutters of the chat. It may arrive a refresh later on RTL phones.
    band=frame[412::1,::3]
    white=band.min(2)
    paper=((white>217)&(band.max(2)-white<16)).mean(1)
    rows=np.flatnonzero(paper>.834)
    spans=np.split(rows,np.where(np.diff(rows)>1)[0]+1)
    for span in spans:
        if len(span)>=6 or (len(span) and span[-1]==len(paper)-1):
            return int(span[0])+412
    return HEIGHT

def lay_gallery(stage,live,lip):
    if lip>=HEIGHT:return stage
    # Clip only at the actual outside corners of the sheet. Do not sample
    # from the outer, unstaged native composer across the edited glyphs.
    y,x=np.ogrid[:HEIGHT,:WIDTH]
    radius=66.
    outside=np.maximum(0.,radius-np.minimum(x,WIDTH-1-x))
    distance=np.hypot(outside,np.maximum(0.,lip+radius-y))
    return mix(live,stage,scale((radius+.75-distance)/1.45))

def tab(f,i):
    from upload_files import inset
    inset(f,i,(INSET_PT-22.)*RATIO)

def intro(f,paper,extra,body,first,edge,top,maxx):
    # Register movie and caption independently, to tolerate both localized
    # line counts and variable height of the native composer.
    new_end=top-round(12*RATIO)
    placed=new_end-edge
    shift=placed-first
    current=paper.copy()
    x0=85
    until=first+3
    seg=f[349:until,x0:maxx].copy()
    current[349+shift:until+shift,x0:maxx]=seg
    current[placed:new_end+1,x0:maxx]=body[:edge+1,x0:maxx]
    # Outside the lower corners the wallpaper is stationary.
    pad=24
    patch=current[new_end-pad:new_end+1,x0:maxx]
    corner=body[edge-pad:edge+1,x0:maxx]
    weight=scale((corner.min(2).astype('f')-207.)/33.)
    weight[:,:39]=np.maximum(weight[:,:39],(np.arange(39)[None,:]>23).astype('f'))
    weight[:,39:-30]=1.
    patch[:]=mix(corner,paper[new_end-pad:new_end+1,x0:maxx],weight)
    # Pin the sender to the same row. Radius and colour remain unchanged.
    yo=top-61
    x,y=np.meshgrid(np.arange(90),np.arange(-37,38))
    face=f[yo-37:yo+38,:90]
    region=current[new_end-88:new_end-13,:90]
    if len(face)==75:region[:]=mix(face,region,scale((32.8-np.hypot(x-46.,y))/1.65))
    # Include the part of the actual sticker originally above the crop.
    sticker=extra[83:478,77:498]
    mask=np.uint8((sticker[...,0].astype('i')-sticker[...,2].astype('i')>18)|(sticker[...,1].astype('i')-sticker[...,0].astype('i')>15)|(sticker.max(2)<187))
    fg=cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((7,7),'u1'))
    cc=cv.findContours(fg,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0];fg[:]=0
    cv.drawContours(fg,[c for c in cc if cv.contourArea(c)>244.],-1,1,cv.FILLED)
    h=349+shift-19;w=round(421*h/395.)
    sprite=cv.resize(sticker,(w,h),interpolation=cv.INTER_AREA)
    ink=cv.resize(cv.GaussianBlur(fg.astype('f'),(5,5),.7),(w,h),interpolation=cv.INTER_AREA)
    current[19:19+h,85:85+w]=mix(sprite,current[19:19+h,85:85+w],ink)
    return current

def pages(before,after,live,i):
    # The localized native Photos header finishes at y=151 here, 39 px
    # higher than the old 3x crop. Keep a single title, pan both pages
    # below it and let the system tab bar continue independently.
    import upload8
    n=i-182
    progress=upload8.X[n]/395.
    dy=round(upload8.LIP[i-180]*WIDTH/1206.)
    split=151
    end=1039
    y=split+dy
    cut=round(WIDTH*(1.-progress))
    out=live.copy()
    pane=np.hstack((before[split:split+end-y,WIDTH-cut:],after[split:split+end-y,:WIDTH-cut]))
    out[y:end]=mix(pane,live[y:end],scale((end-np.arange(y,end,dtype='f')[:,None])/32.))
    amount=float(scale(n/14.))
    header=cv.addWeighted(before[:split],1.-amount,after[:split],amount,0.)
    title=before if n<=6 else after
    z=scale(n/6.) if n<=6 else 1.-scale((n-6.)/7.)
    distance=(-1. if n<=6 else 1.)*47.*z
    label=title[54:143,142:631]
    blank=cv.resize(label[:,:14],label.shape[1::-1])
    shifted=cv.warpAffine(label,np.float32([[1.,0.,distance],[0.,1.,0.]]),label.shape[1::-1],flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    header[54:143,142:631]=cv.addWeighted(shifted,1.-z,blank,z,0.)
    out[max(0,dy):y]=header[max(0,-dy):]
    from upload_files import protect
    return protect(out,live)

def flight(seq,root):
    values=list(seq)
    if values[0].shape[0]!=1298:raise ValueError('Expanded upload take required')
    raw=[g[128:] for g in values]
    # If iOS displays a system gesture indicator across the real tab
    # text, those glyphs were never recorded. Reject the take at source.
    for frame in raw[160:265:4]:
        dark=frame[1108:1166,278:502].max(2)<120
        if (dark.sum(1)>=212).sum()>=4:
            raise ValueError('Attachment tabs covered by system gesture indicator')
    log=(root/'autopilot.log').read_text()
    match=next(x for x in log.splitlines() if x.startswith('geometry t0:'))
    top=round((float(re.search(r'composer=([.0-9]+)',match)[1])-271)*RATIO)
    rect=list(map(float,re.search(r'msg1009=([.,0-9]+)',match)[1].split(',')))
    maxx=min(750,round((rect[0]+rect[2]+3)*RATIO))
    rtl=root.parent.name in ('he','ar','fa')
    rows=draft_rows(raw[0],top,rtl)
    material=draft_material(raw[0],rows)
    paper=wallpaper(raw[0],raw[349],'more_upload/assets/bg4/Winter.png')
    first=locate(raw[0])
    donor=raw[374];start=locate(donor)
    body=donor[start:]
    # Find the bottom tangent of the native white card between two bubbles.
    run=np.flatnonzero((body[:250,146:589].min(2)>221).mean(1)<.36)
    expected=round((rect[1]+rect[3]-271)*RATIO)-first
    near=run[(run>expected-18)&(run<expected+15)]
    edge=int(near[0])-1 if len(near) else expected-2
    print('upload geometry',top,first,start,edge,maxx,flush=True)
    from walls import Edit,original,down
    original()
    import upload8
    before=raw[180].copy();after=raw[212].copy()
    b=script('review11/ios/bottom.py')
    # Output frames share storage with raw. Preserve the native field before
    # the sheet pass paints over its source at frame 350.
    paused=raw[350].copy()
    held_row=raw[268].copy()  # preserve the selected item before the tap is painted
    opening_picker=True
    for i,f in enumerate(raw):
        lip=gallery_top(f) if opening_picker and i>=122 else HEIGHT
        if i>=128 or lip<=top-154:opening_picker=False
        if opening_picker:
            under=raw[min(i,121)]
            stage=intro(under,paper,values[i],body,first,edge,top,maxx)
            if 6<=i<=16:
                hud(stage,raw[5],top-round(12*RATIO)-edge-first,i)
            if i==0:opening=stage.copy()
            controls(under,stage,top,rows=rows,material=material)
            if i>=122:
                stage=lay_gallery(stage,f,lip)
            yield stage;continue
        # The actual gallery and file controls emerge on separate native
        # tracks. Move each by the original Review 13 offset at every PTS.
        if 182<=i<=210:
            f=pages(before,after,f,i)
        if 127<=i<=283:tab(f,i)
        if 270<=i<=356:
            b.bubble(f[611:1035,65:])
        if 270<=i<=274:
            from upload_files import release_row
            release_row(f,i,held_row)
        if 271<=i<=281:
            if i==271:
                plate=message(raw[316].copy(),b)
                flight_path=landing(raw,plate)
            f=pickup(f,plate,flight_path,i)
        elif 282<=i<=304:
            settle(f,plate,flight_path,i,paper)
        if 284<=i<=356:
            # The sheet uncovers one stationary, already inset composer.
            # Keep the closing surface above it until its actual last row.
            native=f.copy()
            if i<290:
                band=native[1009:,75:173]
                white=(band.min(2)>217)&(band.max(2)-band.min(2)<17)
                rows_seen=np.flatnonzero(white.mean(1)>.79)
                lip=1009+int(rows_seen[0]) if len(rows_seen) else HEIGHT
            f[1015:]=paper[1015:]
            controls(paused,f,1038,False)
            if i<290:f=lay_gallery(f,native,lip)
            if i==356:closed=f.copy()
        if 357<=i<390:
            # Use a single eased scroll for the two adjacent native runs.
            # No following reply should peek into the gap beneath the video.
            # The native whale stops when slideReset snapshots the chat.
            # Take the last moving pose and start the return immediately.
            p=scale((i-356.)/31.)
            q=1.-(1.-p)**1.96
            if i==357:
                marker=closed[8:64,116:639]
                scores=cv.matchTemplate(donor[:,116:639],marker,cv.TM_CCOEFF_NORMED)
                match=int(scores.argmax())-8
                overlap=match-start-edge
                if not (scores.max()>.67 and 16<=overlap<=205):overlap=88
            span=top-23+overlap
            offset=round(span*q)
            y=np.arange(HEIGHT,dtype='f')[:,None]
            if i==357:
                # Recover the whole quoted message from the nearest unclipped
                # exposure. Keep one copy of each sender and its avatar.
                stack=np.vstack((opening[:top-23],paper[:overlap],closed[:1017]))
                quote=raw[374]
                y0=start+edge+8
                hh=overlap-8
                if hh>=8:stack[top-15:top-15+hh]=quote[y0:y0+hh]
                wall=np.vstack((paper[:top-23],paper[:overlap],paper[:1017]))
                cover=matte(stack,wall)
                cover[top-23:top-15]=0.
            start_y=span-offset
            stage=mix(stack[start_y:start_y+HEIGHT],paper[:min(HEIGHT,len(stack)-start_y)],cover[start_y:start_y+HEIGHT])
            if len(stage)<HEIGHT:stage=np.vstack((stage,paper[len(stage):]))
            size=1.-(1.-scale((i-361.)/15.))**2.
            start_top=round(1038.+(top-1038.)*size)
            # The chat travels behind the composer. The fade starts just
            # before the glass and continues below it, including the gaps
            # around the buttons. Keep the stationary draft clear of the
            # next message only when the loop actually comes to rest.
            depth=scale((y-start_top+27.)/135.)
            clear=scale((i-372.)/8.)*scale((y-offset+overlap)/8.)
            stage=mix(paper,stage,np.maximum(depth,clear))
            backdrop=stage[start_top:].copy()
            if i<361:
                controls(paused,stage,1038,False)
                if i>=358:
                    # Retire the placeholder before the first new letter.
                    placeholder=stage[1045:1108,160:571]
                    active=(placeholder.min(2)<158).astype('u1')
                    cleaned=cv.inpaint(placeholder,cv.dilate(active,np.ones((5,5),'u1')),4,cv.INPAINT_NS)
                    placeholder[:]=mix(cleaned,placeholder,scale((i-357.)/3.))
                    recede=scale((i-358.)/3.)
                    change_icon(stage,RIGHT,29,1.-recede)
                    change_icon(stage,RIGHT-PITCH,22,1.-recede)
            else:
                # Follow the real type reveal until the field reaches full
                # height. Keep the lower controls anchored throughout.
                # Reconstruct the localized input from its real settled
                # exposure. A common reveal clock ties the layer height and
                # the advance of each visible row together, and removes the
                # outgoing bubble which would otherwise appear inside it.
                stage=typing(raw[0],stage,start_top,top,i,rtl,rows,material)
            if 357<=i<387:
                # Transmit the live chat tint through the native material.
                # Never feed label ink or another copy of the controls back.
                field=stage[start_top:]
                live=backdrop.astype('f')-paper[start_top:]
                soft=cv.GaussianBlur(cv.resize(live,(78,12),interpolation=cv.INTER_AREA),(0,0),1.4)
                tint=cv.resize(soft,(WIDTH,len(field)),interpolation=cv.INTER_LINEAR)
                glass=scale((cv.absdiff(field,backdrop).max(2).astype('f')-5.)/18.)
                glass=cv.GaussianBlur(glass,(0,0),4.)
                bright=scale((field.min(2).astype('f')-157.)/48.)
                field[:]=np.clip(field+.11*tint*(glass*bright)[:,:,None]+.5,0,255)
            f=stage
        yield f

def hud(f,donor,shift,i):
    k=(1.012,1.055,1.101,1.148,1.193,1.238,1.282,1.326,1.37,1.408,1.445)[i-6]
    field=donor[365:437,107:363]
    w,h=round(252*k),round(68*k)
    enlarged=cv.resize(field,(w,h),interpolation=cv.INTER_CUBIC)
    img=f[365+shift:365+shift+h,107:107+w]
    y,x=np.ogrid[:h,:w]
    alpha=scale((x/k-72.)/7.)*scale((248.-x/k)/5.)*scale((y/k-33.)/4.)*scale((67.-y/k)/5.)
    ink=np.clip((enlarged.astype('f')-np.median(field[38:70,69:245],axis=(0,1)).astype('f'))/116.,0.,1.)
    tint=np.median(img[round(37*k):,round(75*k):],axis=(0,1)).astype('f')
    text=tint+(253.-tint)*ink
    img[:]=np.rint(img+(text-img)*alpha[...,None]).astype('u1')

def message(f,b):
    g=f[...,1].astype('i')
    mark=np.uint8((g-f[...,2]>19)&(g-f[...,0]>10)&(g>163))
    contour=max(cv.findContours(mark,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0],key=cv.contourArea)
    x,y,w,h=cv.boundingRect(contour)
    mask=np.zeros_like(mark)
    cv.drawContours(mask,[contour],0,1,cv.FILLED)
    card=f[y:y+h,x:x+w].copy()
    b.bubble(card)
    return x,y,w,h,card,cv.GaussianBlur(mask[y:y+h,x:x+w].astype('f'),(5,5),.8)

def landing(raw,plate):
    # The path of the real file varies with the translated caption width.
    # Register the visible upper part even while the sheet covers its tail.
    x,y,w,h=plate[:4]
    path={}
    for i in range(279,282):
        r,g,b=raw[i][600:1025].astype('i2').transpose(2,0,1)
        mark=np.uint8((g-r>19)&(g-b>10)&(g>163))
        areas=[cv.boundingRect(c) for c in cv.findContours(mark,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]]
        boxes=[(a,b+600,c) for a,b,c,d in areas if abs(c-w)<36 and d>=12 and abs(y-b-600)<28]
        if boxes:path[i]=min(boxes,key=lambda rect:abs(rect[2]-w))
    # If a translucent exposure covered the whole card, continue the
    # trajectory measured as soon as its leading corner becomes visible.
    for i in range(281,278,-1):
        if i in path:continue
        x1,y1,w1=path.get(i+1,(x-28,y,w))
        path[i]=(x1-10,y1-2,w1-2)
    end_x,end_y,end_w=path[279]
    for i in range(271,279):
        t=(i-270.)/9.
        step=scale(t)
        tangent=t*t*(t-1.)*9.
        path[i]=(round(47+(end_x-47)*step+(path[280][0]-end_x)*tangent),
                 round(642+(end_y-642)*step),round(369+(end_w-369)*step))
    return path


def pickup(f,plate,path,i):
    x,y,w,h,c,mask=plate
    if 271<=i<=281:
        px,py,ww=path[i]
        # Lift from the centre of the original 78 px document icon.
        py-=round(22.*(1.-scale((i-270.)/5.)))
        hh=round(99.+(h-99.)*scale((i-270.)/9.))
        n=h if i>=279 else min(h,round(w*hh/ww))
        copy=c[:n].copy()
        if i<279 and n>119:
            strip=copy[119:]
            alpha=scale((i-271.5-np.arange(len(strip),dtype='f')[:,None]/70.)/3.8)
            strip[:]=mix(strip,np.broadcast_to(np.uint8([214,236,255]),strip.shape).copy(),alpha)
        item=cv.resize(copy,(ww,hh),interpolation=cv.INTER_AREA)
        opacity=cv.resize(mask[:n],(ww,hh),interpolation=cv.INTER_LINEAR)
        yy,xx=np.ogrid[:hh,:ww]
        edge=np.hypot(np.maximum(0,25-np.minimum(xx,ww-1-xx)),np.maximum(0,25-np.minimum(yy,hh-1-yy)))
        opacity=np.minimum(opacity,scale((25.-edge)/2.))
        region=f[py:py+hh,px:px+ww]
        if i==271:
            # Let the pale fill appear under the file. Its ink remains
            # legible on every exposure, even before the glass settles.
            opacity=opacity*(.5+.5*scale((210.-item.min(2).astype('f'))/45.))
        region[:]=mix(item,region,opacity)
    return f


def settle(f,plate,path,i,paper):
    # A native send hands the file layer to the chat cell several frames
    # after the attachment panel starts closing. Its horizontal spring is
    # correct, but the cell changes vertical origin by ~11 px in one frame.
    # Carry the same localized glyphs and document through that handoff.
    x,y,w,h,card,mask=plate
    a=max(0,x-165)
    b=min(780,x+w+21)
    patch=f[y-39:y+147,a:b]
    ref=card[12:101,14:min(245,w-10),1]
    match=cv.matchTemplate(patch[:,:,1],ref,cv.TM_CCOEFF_NORMED)
    _,quality,_,(col,row)=cv.minMaxLoc(match)
    if quality<.72:
        raise ValueError(('Unregistered attachment handoff',i,quality))
    left=a+col-14
    native_y=y-39+row-12
    if abs(native_y-y)>25 or abs(left-x)>144:
        raise ValueError(('Unexpected attachment displacement',i,left-x,native_y-y))
    start_y=path[281][1]
    target=round(start_y+(y-start_y)*scale((i-281.)/8.))
    lo=left;hi=min(780,left+w)
    # The relinquished lower edge is above the composer. Keep the glass
    # and gallery intact at both sides of the native attachment.
    if native_y>target:
        bottom=min(native_y+h,1015)
        if bottom>target+h:
            f[target+h:bottom,lo:hi]=paper[target+h:bottom,lo:hi]
    elif native_y<target:
        f[native_y:target,lo:hi]=f[native_y-1:native_y,lo:hi]
    if abs(target-native_y)>0:
        # Follow the existing sides so an old corner cannot remain just
        # outside the registered silhouette as the title lands.
        d=abs(target-native_y)
        old_mask=mask[:,:hi-lo]
        remainder=np.clip(np.roll(old_mask,native_y-target,axis=0)-old_mask,0.,1.)
        if native_y>target:remainder[:d]=0.
        else:remainder[-d:]=0.
        region=f[target:target+h,lo:hi]
        region[:]=mix(paper[target:target+h,lo:hi],region,remainder)
    region=f[target:target+h,lo:hi]
    region[:]=mix(card[:,:hi-lo],region,mask[:,:hi-lo])

def draft_material(typed,rows):
    # Once per take, recover just the empty glass behind the text. Each
    # reveal then draws the real native pixels above the moving material.
    first,last=rows[0][0],rows[-1][1]
    blank=typed.copy()
    patch=blank[first:last,124:611]
    mask=cv.dilate(np.uint8(patch.min(2)<184),np.ones((7,7),'u1'))
    patch[:]=cv.inpaint(patch,mask,4,cv.INPAINT_NS)
    return blank,mask

def change_icon(canvas,cx,radius,amount,height=None):
    # Shrink the actual recorded symbol into the material, without
    # crossfading the outgoing and incoming controls over each other.
    if amount>=.999:return
    height=height or radius
    yy,xx=np.ogrid[-height:height+1,-radius:radius+1]
    area=canvas[BUTTON_Y-height:BUTTON_Y+height+1,cx-radius:cx+radius+1]
    # The send glyph lives on a capsule with a flat middle section.
    distance=np.hypot(np.maximum(0.,abs(xx)-(radius-height)),yy)+radius-height
    base=np.median(area[distance>radius-1.5],axis=0)
    mat=np.broadcast_to(np.uint8(base),area.shape).copy()
    if amount>.04:
        size=max(.15,amount)
        matrix=cv.getRotationMatrix2D((radius,height),0.,size)
        icon=cv.warpAffine(area,matrix,(area.shape[1],len(area)),flags=cv.INTER_AREA,borderMode=cv.BORDER_REPLICATE)
        mat=mix(icon,mat,amount*scale((height*size-np.hypot(np.maximum(0.,abs(xx)-(radius-height)*size),yy)+1.)/2.))
    area[:]=mix(mat,area,scale((radius+1.-distance)/2.))


def typing(typed,canvas,top,settled,i,rtl,rows,material):
    if i>=377:
        controls(typed,canvas,settled,rows=rows,material=material)
        return canvas
    # Keep native glyphs on the moving text plane. A stationary split at
    # the smile button would shear the penultimate line during expansion.
    first=rows[0][0]
    offset=top-settled
    blank,mask=material
    pixel=blank.copy()
    y0=top-9
    pixel[y0:]=blank[y0-offset:HEIGHT-offset]
    yy,xx=np.ogrid[y0:HEIGHT,:WIDTH]
    fixed=scale((yy-1033.)/24.)*np.maximum(1.-scale((xx-106.)/15.)*scale((635.-xx)/42.),scale((yy-1102.)/8.))
    # The paperclip stays on the bottom rail even as the field grows up.
    fixed=np.maximum(fixed,1.-scale((xx-97.)/8.))
    pixel[y0:]=mix(blank[y0:],pixel[y0:],fixed)
    controls(pixel,canvas,top,rows=rows,empty=True)
    # Delay the trailing portion until the complete line clears the smile
    # control. A line never changes its horizontal anchor once it is visible.
    x=np.arange(124,611,dtype='f')
    phase=(x-124.)/487.
    for n,(a,b,dx,bottom) in enumerate(rows):
        if bottom+offset>1105:continue
        u=(n+(1.-phase if rtl else phase))/len(rows)
        reveal=scale((i-360.-14.*u)/3.)
        reveal*=scale((1106.-bottom-offset)/6.)
        if n<len(rows)-1:
            clearance=scale((1060.-bottom-offset)/5.)
            reveal*=1.-(1.-clearance)*scale((x+dx-470.)/94.)
        alpha=mask[a-first:b-first]*reveal
        view=canvas[a+offset:b+offset,124+dx:611+dx]
        draft_ink(typed[a:b,124:611],blank[a:b,124:611],view,alpha)
    if i<366:
        grow=scale((i-360.)/6.)
        change_icon(canvas,RIGHT-6,43,grow,36)
        change_icon(canvas,RIGHT-PITCH,22,grow)
    return canvas
