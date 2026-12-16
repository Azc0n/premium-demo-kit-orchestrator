"""Use the 824pt simulator take for both the native gift and the tall profile."""
from native import *
from locale_polish import sm
from review import script
import cv2 as cv,numpy as np

def labels(lang):
    if lang=='en':return []
    result=[]
    for n in range(3):
        im=cv.imread(str(I/'upgrade'/lang/f'{n}.png'),cv.IMREAD_UNCHANGED)
        result.append(cv.resize(im[:,:,3],(607,41),interpolation=cv.INTER_AREA).astype('f')/255.)
    return result

def strings(f,typeset,amount=1.):
    # The offline branch hardcodes three English captions even in fully
    # translated builds. Use the same UIKit renderer on the simulator.
    for j,ink in enumerate(typeset):
        y=1102+132*j
        area=f[y:y+41,141:748]
        paper=np.median(f[y:y+41,720:752],axis=1)
        text=paper[:,None,:]+(np.float32([141,141,145])-paper[:,None,:])*ink[...,None]*amount
        area[:]=np.rint(text).astype('u1')

def clip(base,sheet,top):
    top=round(top)
    if top>=1170:return base
    h=min(1170-top,len(sheet))
    if h<=0:return base
    area=base[top:top+h]
    r=57.
    y,x=np.ogrid[:min(61,h),:780]
    d=np.hypot(np.maximum(0.,r-np.minimum(x,779.-x)),np.maximum(0.,r-y))
    mask=np.float32(sm((r+.4-d)/1.55))
    area[:len(mask)]=cv.blendLinear(sheet[:len(mask)],area[:len(mask)],mask,1.-mask)
    area[len(mask):]=sheet[len(mask):h]
    return base

def firstrow(f):
    y=np.flatnonzero((f[453:837,66:708].min(2)>227).mean(1)>.94)
    return 453+int(y[0]) if len(y) else 530

def table_offset(frame):
    # The visibility note can wrap to a second line, shifting the full
    # native card (including the divider and controls) up by one line.
    table=frame[993:1067,55:710].mean(2)
    rules=np.flatnonzero((table<235).mean(1)>.88)
    if not len(rules):
        raise ValueError('Missing native gift table separator')
    dy=1054-(993+int(rules[0]))
    if abs(dy)<=2:return 0
    if not 28<=dy<=44:
        raise ValueError('Unexpected native gift table offset '+str(dy))
    return dy

def register_table(frame,n,dy):
    if not dy:return
    if n<257:
        rows=np.flatnonzero((frame[890:1032,115:659].min(2)>220).mean(1)>.94)
        phase=(131-int(rows[0]))/(74.+dy) if len(rows) else (n-251.)/6.
        dy=round(dy*np.clip(phase,0.,1.))
    if dy>0:
        frame[420+dy:1396]=frame[420:1396-dy].copy()

def reels(frame,n):
    # The native roulette clips a 40 pt row but advances by just one
    # line. Close its vertical mask on the chosen value as each reel
    # stops. Find the divider in this language before touching the ink.
    if n<257:return
    column=frame[986:1360:5,130:474].mean(2)
    x0=130+int(np.argmin(np.quantile(column,.9,axis=0)))+8
    for y,stop in zip((1094,1171,1249),(426,383,336)):
        strength=sm((n-256.)/7.)*sm((stop-n)/27.)
        settled=sm((n-stop+13.)/10.)
        patch=frame[y-36:y+36,x0:734]
        blur=patch
        if strength>.001:
            blur=cv.GaussianBlur(patch,(1,21),.01,sigmaY=.13+3.42*strength)
        offset=np.arange(-36,36,dtype='f')
        above=sm((offset+36.-18.6*settled)/(8.-7.*settled))
        below=sm((36.-14.*settled-offset)/(8.-5.*settled))
        band=above*below
        paper=np.median(frame[y-36:y+36,698:731],axis=1).astype('f')[:,None,:]
        patch[:]=np.rint(paper+(blur-paper)*band[:,None,None]).astype('u1')

def result_top(n):
    return round(134.-33.*sm((n-251.)/8.))

def result_lip(frame,n):
    # The actual edge of the result in a tall iPhone take is y=482,
    # 48 pixels higher than the received-gift sheet. During the change,
    # register the animated edge from the first white row below the art.
    if n>=259:return 482
    white=np.flatnonzero((frame[930:1032,115:659].min(2)>220).mean(1)>.94)
    if len(white):
        return 482+round(82.*np.clip((int(white[0])-17.)/74.,0.,1.))
    return round(564.-82.*sm((n-251.)/7.))

def result_sheet(frame,n):
    # Keep the real top of the sheet, including both glass buttons.
    # Collapse the profile visibility link in the whitespace under the
    # table, leaving the native bottom button and tap in their old place.
    top=result_top(n)
    lip=result_lip(frame,n)
    sheet=frame[lip:lip+1170-top].copy()
    seam=990-top
    footer=frame[429+990:429+1170].copy()
    # Restore blank native paper and the top of the button shadow.
    # Some languages place the profile link on the same rows as the
    # shadow during the upgrade animation.
    ground=np.median(sheet[seam-2:seam+1,55:725],axis=(0,1))
    paper=np.median(footer[24:26,252:528],axis=(0,1))
    q=np.linspace(0.,1.,25,dtype='f')[:,None,None]
    footer[:25]=np.rint((1.-q)*ground+q*paper).astype('u1')
    sheet[seam:]=footer
    return sheet,top

def native(stream,root):
    incoming=iter(stream)
    typeset=labels(root.parent.name)
    material=script('review9/studio/gift8.py')
    # Until the user's first gift press the upper edge is the real viewport.
    from gift_motion import opening,appearance
    for i,f in enumerate(opening(incoming)):
        if i==0:profile=f[:120].copy()
        if i==120:grid=f.copy()
        yield f
    # Capture the nominal sheet and incoming media, not the transient
    # white gap present during the first native layout transaction.
    section=[next(incoming) for _ in range(156-125)]
    lip=firstrow(section[-1])
    # Follow the measured sheet's top tangent through the last short
    # settle. Real labels and the supplied moving model share this offset.
    motion=(1170,1170,1170,1170,1112,1052,998,934,842,736,632,530,442,365,317,277,247,226,
            210,188,177,169,157,148,142,137,134,132,130,129,128,127,126,125,124,123,
            122,121,120,119,117,115,114,112,110,108,106,105,104,103,102,101)
    target=101
    for n,frame in enumerate(section):
        h=motion[min(n,len(motion)-1)]
        y=h+(target-101)*sm((n-8.)/14.)
        u=sm((n-2.)/20.)
        backing=cv.convertScaleAbs(grid,alpha=1.-.38*u)
        visible=frame[:1170]
        # Recover true foreground content when it is already laid out.
        head=firstrow(frame)
        body=section[-1][lip:]
        if n>=21 and abs(head-lip)<78 and len(frame)-head>=1170-round(y):body=frame[head:]
        if n>=23:backing[:100]=visible[:100]
        yield clip(backing,body,y)
    block=[next(incoming) for _ in range(265-156)]
    # Set the translated confirmation page once. The controls remain fixed
    # while the actual model in the upper half keeps rotating.
    corrected=block[206-156].copy()
    strings(corrected,typeset)
    settled=block[259-156].copy()
    dy=table_offset(settled)
    register_table(settled,259,dy)
    reels(settled,259)
    result,_=result_sheet(settled,259)
    for n,frame in enumerate(block,156):
        if 186<=n<=197:
            phase=sm((n-185.)/10.)
            src=corrected[1032:1413]
            white=np.broadcast_to(np.uint8([251,251,251]),src.shape).copy()
            frame[1032:1413]=cv.addWeighted(white,1.-phase,src,phase,0.)
        elif 198<=n<=248:strings(frame,typeset)
        if n>=249:
            register_table(frame,n,dy)
            reels(frame,n)
            sheet,top=result_sheet(frame,n)
            if n<259:
                # The first translated rows can arrive up to three frames
                # before the English header, with both layouts briefly
                # overlapping. Stage the localized labels once per page.
                white=np.flatnonzero((frame[930:1032,115:659].min(2)>220).mean(1)>.94)
                edge=930+int(white[0])-result_lip(frame,n) if len(white) else 465
                area=sheet[edge:990-top]
                h=len(area)
                area[:]=np.median(settled[954:966,50:640],axis=(0,1))
                if n<=254:
                    prior=corrected[1021:1413]
                    fade=sm((n-250.)/5.)
                    area[:len(prior)]=cv.addWeighted(prior,1.-fade,area[:len(prior)],fade,0.)
                else:
                    fresh=result[465:465+h]
                    fade=sm((n-254.)/5.)
                    area[:]=cv.addWeighted(area,1.-fade,fresh,fade,0.)
                sheet[990-top:1038-top]=result[889:937]
            yield clip(frame[:1170].copy(),sheet,top)
            continue
        if lip<530 and n<=196:
            # Longer gift descriptions raise the real lip. It moves again
            # during the handoff to the blue page, when searching for white
            # would lose the close button. Follow the horizontal edge.
            band=np.median(frame[440:610,70:710:3],axis=(1,2))
            head=441+int(np.argmax(np.diff(band)))
        elif n<=183:head=max(530,firstrow(frame))
        elif n<=190:head=max(530,round(lip+(563-lip)*sm((n-183.)/7.)))
        else:head=563
        backing=frame[:1170].copy()
        base_y=motion[n-125] if n<125+len(motion) else max(101,head-429)
        sheet=frame[head:]
        yield clip(backing,sheet,base_y)
    for n in range(265,475):
        frame=next(incoming)
        register_table(frame,n,dy)
        reels(frame,n)
        sheet,top=result_sheet(frame,n)
        yield clip(frame[:1170].copy(),sheet,top)
    # One eased dismissal, preserving the real confetti above the sheet.
    release=[next(incoming) for _ in range(492-475)]
    register_table(release[0],475,dy)
    reels(release[0],475)
    source,_=result_sheet(release[0],475)
    for n,frame in enumerate(release,475):
        t=sm((n-475.)/13.)
        base=grid
        clean=cv.convertScaleAbs(base,alpha=.61+.39*t)
        out=clip(clean,source,101+1069*t)
        yield out
    yield from appearance(incoming,grid)
    from gift_motion import choices
    yield from choices(incoming)
    end_of_swipe=697
    for n in range(698,1140):
        if n<=end_of_swipe:continue
        if n==1012:
            from gift_motion import market
            end_of_swipe=1102
            yield from market(incoming,next(incoming))
            continue
        frame=next(incoming)[:1170].copy()
        # Retain both native app drawers underneath the page turn without
        # the off-screen "Apply Style" button or a rounded lower corner.
        if n in (698,895,1106):
            from gift_motion import navigation
            end_of_swipe={698:728,895:926,1106:1138}[n]
            yield from navigation(incoming,frame,n,end_of_swipe,profile)
            continue
        # The app can start moving the first row before the 737 tap.
        # Register the outgoing page at its actual resting position. Taking
        # its pixels from the moving view would add up to 122 px of native
        # travel before the common curve even begins. Keep the live header.
        if n==732:first_grid=frame[416:].copy()
        if 733<=n<=736:frame[416:]=first_grid
        if n in (736,824):
            path=material.PEPE if n==736 else material.INDIGO
            offsets=material.curve(path)*780/1206.
            end_of_swipe=n+len(path)-1;pre=frame.copy()
            secondary=[next(incoming)[:1170].copy() for j in range(1,len(path))]
            end=secondary[-1]
            mosaic=np.hstack((pre[416:],end[416:]))
            yield pre
            for t,v in enumerate(secondary,1):
                v[416:]=cv.warpAffine(mosaic,np.float32([[1,0,-offsets[t]],[0,1,0]]),(780,754),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
                yield v
            continue
        yield frame


def apply(stream,root):
    # A networkless take can exhibit a blank initial preview and unloaded
    # models on the reel. The original on-device pass already contains all
    # of the supplied TGS art. Use only its text-free header. The position
    # of the title and the space for localized fields follow the live sheet.
    from sources import gift_reel
    donor=gift_reel()
    try:
        for i,frame in enumerate(native(stream,root)):
            if 184<=i<475:
                tile=next(donor)
                q=float(sm((i-251.)/5.))
                head=round(563.-82.*sm((i-252.)/6.))
                source_y=max(head,530)
                top=max(101,head-429)
                stop=min(445,top+round(310.-32.*q))
                if i>=249:
                    source_y=result_lip(tile,i)
                    top=result_top(i)
                    stop=top+round(310.+18.*q)
                backdrop=tile[source_y:source_y+stop-top]
                zone=frame[top:stop]
                y,x=np.ogrid[:len(zone),:780]
                r=57.
                edge=np.hypot(np.maximum(0.,r-np.minimum(x,779.-x)),np.maximum(0.,r-y))
                # Carry the last clean row's hue through the title to avoid
                # an abrupt change from the client's unloaded placeholder.
                opacity=sm((i-187.)/7.)
                lower=round(592.-26.*q)
                correction=frame[stop-25:lower]
                source=backdrop[-11:].astype('f')
                anchors=frame[stop-11:stop].astype('f')
                shift=np.median(source-anchors,axis=(0,1))
                if np.max(np.abs(shift))>3.:
                    ink=sm((244.-correction.min(2).astype('f'))/65.)
                    fall=sm((np.arange(stop-25,lower)-stop+25.)/4.)
                    fade=sm((lower-np.arange(stop-25,lower))/12.)
                    gain=(ink*(fall*fade)[:,None]*opacity)[...,None]
                    correction[:]=np.rint(np.clip(correction+shift*gain,0,255)).astype('u1')
                ramp=sm((r+1.-edge)/1.7)*sm((len(zone)-y)/24.)
                w=np.float32(ramp*opacity)
                zone[:]=cv.blendLinear(backdrop,zone,w,1.-w)
            if 475<=i<557:
                from gift_motion import confetti
                confetti(frame,next(donor)[:1170],i)
            yield frame
    finally:
        donor.close()
