"""Close the file demo on the native preroll of this exact take."""
import cv2 as cv,numpy as np
from refine import smooth

# Measured on the Android Review 13 return. Reusing this travel avoids the
# reversal caused when Android remeasures the last line of localized input.
PATH=(-772,-710,-644,-562,-500,-429,-360,-292,-254,-215,-181,-151,-125,-104,-87,-72,-59,-47,-36,-26,-18,-12,-7,-3,-1,0,0,0,0)

def setup(e):
    path=e.out/'rewind.mov'
    if not path.exists():raise RuntimeError('Native player preroll required')
    s=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    e.pre=[]
    for j in range(32):
        ok,r=s.read()
        if not ok:raise RuntimeError(('missing preroll',e.code,j))
        e.pre.append(cv.cvtColor(r,cv.COLOR_BGR2RGB))
    s.release()
    a=e.still(0)
    components=cv.connectedComponentsWithStats(np.uint8(a.min(2)>217))[2][1:]
    bubbles=[(y+h,x+w)for x,y,w,h,area in components if 430<=w<=686 and h>240 and x>20]
    inputs=[y for x,y,w,h,area in components if w>690 and y>755]
    if not (bubbles and inputs):raise RuntimeError(('no media or input',e.code,bubbles,inputs))
    e.bottom,e.right=map(int,max(bubbles))
    e.composer=int(max(inputs))
    e.reply_ref=a[e.bottom-174:e.bottom-51,149:636,1].copy()
    sky=cv.imread(str(path.parent.parent/'assets/review-bg/Winter.png'))
    e.sky=cv.resize(sky,None,fx=.664,fy=.6637)[526:1696,2:782,::-1].copy()
    # A short RTL caption can reveal the underlying cell one to three
    # ticks later. Require a complete, matching witness of both replies.
    e.nextrow=None
    for slot in (364,365,363,366,362,367,368):
        nextrow=e.still(slot)
        found=cv.matchTemplate(nextrow[:880,149:636,1],e.reply_ref,cv.TM_CCOEFF_NORMED)
        at=int(found.argmax())+174
        if found.max()>.81 and at<610:
            group=nextrow[at:at+311]
            co=cv.connectedComponentsWithStats(np.uint8(group.min(2)>220))[2][1:]
            end=next((int(y+h+6) for _,y,w,h,_ in co if y<55 and w>418 and h>113),None)
            if end is not None:
                e.nextrow=group.copy()
                e.nextstart=at
                e.nextend=end
                e.whale_face=e.still(365)[919:1003,10:94].copy()
                break
    print('PREROLL' ,e.code,e.bottom,e.right,e.composer,round(float(cv.absdiff(e.pre[-1],a).mean()),3),flush=True)

def travel(e,i,f):
    if not hasattr(e,'pre'):setup(e)
    lead=e.pre[i-358]
    if i>=385:return lead.copy()
    # The third reply is still crossing the composer until exposure 364.
    # Preserve the original full-width animation until it is underneath.
    if i<365:return f
    # Frame-local position of the incoming video in the rolling chat.
    match=cv.matchTemplate(f[:978,149:636,1],e.reply_ref,cv.TM_CCOEFF_NORMED)
    actual=int(match.argmax())-e.bottom+174
    dest=PATH[i-361]
    if i<369 and (match.max()<.81 or abs(actual-dest)>160):return f
    if i<369:dest=round(actual+(dest-actual)*smooth((i-364.)/5.))
    if abs(actual-dest)>141:actual=dest
    # The input can have fewer visible lines than the current media layout
    # reserves. Follow the clear left shoulder of the actual glass.
    edge=np.flatnonzero((f[788:1055,28:93].min(2)>211).sum(1)>34)+788
    spans=np.split(edge,np.where(np.diff(edge)>1)[0]+1)
    top=next((int(s[0])-2 for s in spans if len(s)>8 and s[-1]>1045),None)
    if top is None:raise ValueError(('upload input',e.code,i))
    line=e.bottom+dest
    if line<3 or line>top or dest>0:return f
    out=f.copy()
    limit=top+48
    field=out[:limit]
    field[:]=e.sky[:limit]

    def layer(source,old,y,x,width):
        h=min(len(source),limit-y)
        if h<=0:return
        tile=source[:h,x:x+width]
        bg=e.sky[old:old+h,x:x+width]
        alpha=smooth((cv.absdiff(tile,bg).max(2).astype('f')-7.)/12.)
        alpha=cv.morphologyEx(alpha,cv.MORPH_CLOSE,np.ones((7,7),'u1'))
        alpha=cv.dilate(alpha,np.ones((3,3),'u1'))
        target=field[y:y+h,x:x+width]
        target[:]=np.uint8(.5+target+(tile.astype('f')-target)*alpha[...,None])

    # The surrounding wallpaper stays fixed while the video and complete
    # reply move. A quote may be wider than the video in this language.
    layer(lead[-dest:e.bottom],-dest,0,0,e.right+2)
    if e.nextrow is None:raise ValueError(('upload quote',e.code))
    layer(e.nextrow[5:e.nextend],e.nextstart+5,line+5,101,626)
    end=line+e.nextend
    # Keep the native whale in motion but leave the floating paperclip in
    # screen coordinates. Never scroll a second copy out of the composer.
    origin=e.bottom+actual+e.nextend
    if end<top and 0<=origin<top:
        # Never lift the bottom edge of a partially obscured sticker
        # above the input. There are no pixels beneath it in the take.
        layer(f[origin:top],origin,max(end,origin),101,559)

    def avatar(sprite,center):
        height=min(len(sprite),limit-center+42)
        if height<=0:return
        target=field[center-42:center-42+height,10:94]
        dy,dx=np.ogrid[-42:-42+height,-42:42]
        weight=np.clip(42.-np.hypot(dy,dx),0.,1.)[...,None]
        target[:]=np.uint8(.5+target+(sprite[:height].astype('f')-target)*weight)

    # Each group avatar sticks to the bottom of its own visible row until
    # the next row pushes it behind the rounded corners of the input.
    avatar(e.nextrow[e.nextend-86:e.nextend-2,10:94],max(line+57,min(end-44,top-58)))
    avatar(e.whale_face,max(end+44,top-58))

    # Keep the entire input exposure, including its native background.
    control=f
    if i>=380:
        control=cv.addWeighted(f,1.-smooth((i-380.)/5.),lead,smooth((i-380.)/5.),0.)
        out[limit:]=control[limit:]
    yy,xx=np.ogrid[-95:48,:780]
    xdist=np.maximum(np.abs(xx-389.5)-332.,0.)
    mask=np.clip((46.-np.hypot(xdist,np.maximum(46.-yy,0.)))/1.5,0.,1.)
    mask=np.maximum(mask,np.clip((40.-np.hypot(yy+52.,xx-718.))/2.,0.,1.))
    area=out[top-95:limit]
    area[:]=np.uint8(.5+area+(control[top-95:limit].astype('f')-area)*mask[...,None])
    return out

# Distance from the native resting position on each Review 13 exposure.
ARRIVAL=(931.,745.,533.,411.,294.,189.,121.,76.,28.,5.5,-8.,-14.7,-17.85,-17.08,-15.3,-12.9,-10.,-7.2,-5.,-3.2,-2.,-1.1,-.55,-.25,-.10,0.,0.)
DARK=(1.,1.,.985,.955,.930,.910,.890,.870,.858,.848,.833,.828,.818,.813,.808,.803,.803,.798)

def sheet(e,i,f):
    if not hasattr(e,'upload_pages'):
        e.prefetch([0,20,*range(94,104),114,119,158,181,214,274,289,*range(297,308),342,364])
        original=e.still(181)
        rows=np.flatnonzero((original[:410].min(2)>221).sum(1)>620)
        if not rows.size:raise RuntimeError('missing gallery')
        y=int(rows[0])-3
        if not 170<y<258:raise RuntimeError(('gallery edge',y))
        # The size pulse begins at f215. Keep the row at native size
        # throughout the slide, then use every actual pulse exposure.
        e.upload_pages=(y,original,e.still(214))
        e.light=e.still(119)[60:115,712:748].mean()
    y,gallery,files=e.upload_pages
    if i<157:
        target=DARK[min(len(DARK)-1,max(0,i-120))]
        ratio=target*e.light/max(1.,f[60:115,712:748].mean())
        out=cv.convertScaleAbs(f,alpha=ratio)
        if i>=125:
            delta=ARRIVAL[min(i-125,len(ARRIVAL)-1)]
            start=y+int(np.floor(delta))
            if start>=1170:return out
            frac=delta-np.floor(delta)
            # The live tab bar, gallery rows and sheet handle travel together.
            page=cv.warpAffine(gallery[y:],np.float32([[1.,0.,0.],[0.,1.,frac]]),(780,1170-start),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
            j,k=np.ogrid[:1170-start,:780]
            edge=45.-np.hypot(np.maximum(0.,45.-np.minimum(k+.5,780.-k-.5)),np.maximum(0.,45.+frac-j-.5))
            alpha=np.clip(edge+.8,0.,1.).astype('f')[...,None]
            out[start:]=np.uint8(.5+out[start:]+(page.astype('f')-out[start:])*alpha)
        return out
    if i<181:return f
    if i<=214:
        from filepager import X
        # Keep the gallery-to-file transition in the same fitted sheet.
        top=y+40
        distance=780.*X[min(29,i-181)]/395.
        layers=np.concatenate((gallery[top:],files[top:]),1)
        row=cv.warpAffine(layers,np.float32([[1.,0.,-distance],[0.,1.,0.]]),(780,1170-top),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        f[y:top]=gallery[y:top]
        w=smooth((np.arange(top,1170,dtype='f')-977.)/20.)[:,None,None]
        f[top:]=np.uint8(.5+row+(f[top:].astype('f')-row)*w)
    return f

DISMISS=(0,33,119,243,390,546,698,835)
SCROLL=(0,0,0,4,68,162,239,389,512,615,698,765,817,859,887,913,931,945,953,955,957,959,959)
def closing(e,i,f):
    # The file sheet used to obscure a relayout of the Android cell stack.
    # Measure the common reply in two native views to obtain the exact
    # distance between the initial video and the newly posted file.
    if not hasattr(e,'pre'):setup(e)
    if not hasattr(e,'wave'):
        from rlottie_python import LottieAnimation
        e.wave=LottieAnimation.from_tgs(str(e.out.parent/'assets/whale.tgs'))
        # A longer caption can postpone the native layout by several
        # exposures. Follow both reply edges until they stop, so the
        # composited dismissal cannot jump back to an earlier position.
        def placement(j):
            shot=e.still(j)
            co=cv.connectedComponentsWithStats(np.uint8(shot.min(2)>220))[2][1:]
            upper=next((int(y+h) for x,y,w,h,n in co if y==0 and 438<w<657 and h<260),None)
            reply=next((int(y) for x,y,w,h,n in co if 380<y<830 and 285<w<686 and h>96),None)
            return upper,reply
        settled=placement(307)
        e.settled=307
        for j in reversed(range(297,307)):
            if placement(j)!=settled:break
            e.settled=j
        end=e.still(e.settled)
        co=cv.connectedComponentsWithStats(np.uint8(end.min(2)>220))[2][1:]
        cut=next((int(y+h)for x,y,w,h,area in co if y==0 and 438<w<657 and h<260),None)
        if e.nextrow is None or cut is None: raise RuntimeError(('upper reply',e.code,cut))
        co=cv.connectedComponentsWithStats(np.uint8(e.nextrow.min(2)>220))[2][1:]
        stop=next((int(y+h)for x,y,w,h,area in co if y<55 and w>418 and h>113),None)
        if stop is None:raise RuntimeError(('second bubble',e.code))
        e.depth=e.bottom+stop-cut
        e.end_top=cut
        e.cells=end.copy()
        e.clean_edge=e.still(342)[:,772:].copy()
        first=e.still(289)
        # Locate the file from its native surface. Its height depends on
        # the localized caption. Follow the original progress arc throughout
        # the landing, including the first fully visible exposure.
        r,g,b=end.astype('i2').transpose(2,0,1)
        green=(g-r>5)&(g-b>10)&(g>216)
        components=cv.connectedComponentsWithStats(np.uint8(green))[2][1:]
        outgoing=[(w,int(x),int(y)) for x,y,w,h,n in components if y>550 and w>220 and h>105]
        if not outgoing:raise ValueError(('missing file surface',e.code))
        _,x,y=max(outgoing)
        e.upload_anchor=(x,y,end[y+8:y+58,x+114:x+264,1].copy())
        score=cv.matchTemplate(first[515:1022,x+114:x+264,1],e.upload_anchor[2],cv.TM_CCOEFF_NORMED)
        top=515+int(score.argmax())-8
        if score.max()>.93 and top+113<1017:
            e.cells[y+12:y+113,x+17:x+115]=first[top+12:top+113,x+17:x+115]
        e.character=end[cut+16:cut+406,118:508].copy()
        plate=e.sky[cut+16:cut+406,118:508]
        e.body=smooth((cv.absdiff(e.character,plate).max(2).astype('f')-9.)/14.)
        e.body=cv.morphologyEx(e.body,cv.MORPH_CLOSE,np.ones((5,5),'u1'))
        # The registered TGS in the app is 202 dp with 8 dp breathing
        # room above it. Its lower half was covered by the reply until
        # this measured cell settled. Use its own original asset there.
        e.cells[cut+4:cut+416,101:526]=e.sky[cut+4:cut+416,101:526]
        e.progress=e.still(114).copy()
        # The same complete duck pose occurs 180 ticks earlier, while
        # no sheet conceals it. Match the first phase by the visible face.
        panel=cv.convertScaleAbs(e.still(274)[:196,132:508],alpha=1.25)
        e.duck_start=min(range(94,97),key=lambda j:float(cv.absdiff(e.still(j)[:196,132:508],panel).mean()))
        e.progress[:,678:]=e.sky[:,678:]
        print('DISMISS',e.code,cut,stop,e.depth,flush=True)
    if i>=e.settled:
        f[:,772:]=e.clean_edge
        return f
    step=i-275
    scroll=round(e.depth*SCROLL[min(step,len(SCROLL)-1)]/SCROLL[-1])
    slide=e.depth-scroll
    out=e.sky.copy()
    def place(image,start,end,at):
        low=max(0,at);high=min(1066,at+end-start)
        if high<=low:return
        patch=image[start+low-at:start+high-at,:772]
        old=e.sky[start+low-at:start+high-at,:772]
        weight=smooth((cv.absdiff(patch,old).max(2).astype('f')-8.)/18.)
        weight=cv.morphologyEx(weight,cv.MORPH_CLOSE,np.ones((7,7),'u1'))
        weight=cv.dilate(weight,np.ones((3,3),'u1'))
        dst=out[low:high,:772]
        dst[:]=np.uint8(.5+dst+(patch.astype('f')-dst)*weight[...,None])
    line=e.bottom-scroll
    if line>0:
        # The paper does not move with the messages. A recorded slice of
        # the prior scene supplies the video before it passes the shutter.
        if scroll<404:
            e.progress[:401]=e.still(min(103,e.duck_start+i-274))[:401]
        place(e.progress,0,e.bottom,-scroll)
        if e.end_top+slide>0:
            n=min(1066-line,e.end_top+slide-line)
            if n>0:out[line:line+n,:707]=e.nextrow[:n,:707]
    elif e.end_top+slide>0:
        n=e.end_top+slide
        out[:n,:707]=e.nextrow[-line:-line+n,:707]
    if slide<1066:
        x,y,title=e.upload_anchor
        if y+slide<1066:
            score=cv.matchTemplate(f[515:1022,x+114:x+264,1],title,cv.TM_CCOEFF_NORMED)
            top=515+int(score.argmax())-8
            if score.max()>.93 and top+113<1017:
                e.cells[y+12:y+113,x+17:x+115]=f[top+12:top+113,x+17:x+115]
        place(e.cells,e.end_top,1013,slide+e.end_top)
    whale_y=e.end_top+16+slide
    if whale_y<1020:
        region=out[whale_y:min(1020,whale_y+390),118:508]
        n=len(region)
        if i<287:
            rgba=np.asarray(e.wave.render_pillow_frame(max(158,161+i-284),width=390,height=390))
            source=rgba[:n,:,:3]
            alpha=rgba[:n,:,3:].astype('f')/255.
        else:
            # The native sticker runs behind the incoming quoted reply.
            # That reply had been sampled as part of the whale on a few
            # frames. Keep the unobstructed body, animate its fountain with
            # the original TGS, then hand off to the live native pose.
            source=e.character[:n].copy()
            alpha=e.body[:n].copy()[...,None]
            spray=min(n,112)
            if spray and i<297:
                stamp=np.asarray(e.wave.render_pillow_frame(161+i-284,width=390,height=390))
                area=np.s_[:spray,34:249]
                source[area]=stamp[area][:,:,:3]
                alpha[area]=stamp[area][:,:,3:].astype('f')/255.
        region[:]=np.uint8(.5+region+(source.astype('f')-region)*alpha)
    # Recolor the whole moving bubble before compositing the control.
    # Otherwise the thin crescents beside the rounded microphone can
    # fall below the minimum row width of the outgoing color detector.
    from refine import tint_upload
    tint_upload(out[508:1066,24:774])
    # Restore the actual rounded composer, not a horizontal cut across
    # the chat. Only clear the margin below the input once the bubble has
    # passed behind it. Never introduce a scrollbar on the handoff frame.
    rows,columns=np.ogrid[1020:1066,:780]
    edge=np.hypot(np.maximum(0.,np.abs(columns-389.5)-333.),1063.-rows)
    a=np.clip((44.-edge)/1.8,0.,1.)[...,None]
    bottom=out[1020:1066]
    bottom[:]=np.uint8(.5+bottom+(e.cells[1020:1066].astype('f')-bottom)*a)
    out[1066:]=e.cells[1066:]
    out[:,772:]=e.clean_edge
    if step<9:out=cv.convertScaleAbs(out,alpha=.8+.2*smooth(step/8.))
    if step<len(DISMISS):
        y=e.upload_pages[0]
        shift=DISMISS[step];size=1170-y-shift
        if size>0:
            row,col=np.ogrid[:size,:780]
            alpha=np.clip(45.6-np.hypot(np.maximum(0.,abs(col-389.5)-345.),np.maximum(0.,45.-row)),0.,1.)[...,None]
            dst=out[y+shift:]
            paper=e.still(274)[y:y+size]
            dst[:]=np.uint8(.5+dst+(paper.astype('f')-dst)*alpha)
    return out
