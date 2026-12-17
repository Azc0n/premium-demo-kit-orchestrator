"""Intact pack rows from this take, before the view recycler masks them.

The two pickers use the same emoji packs. Only the second one's recent
reactions and its localized search are different. Keep those from the
second opening. All coordinates below are in the 780px native AVD cut.
"""
import cv2 as cv
import numpy as np

X=slice(40,620)
Y=slice(133,644)
def page(f):
    return f[Y,X]

def locate(template,im,lo,hi):
    q=cv.matchTemplate(im[lo:hi,160:420],template,cv.TM_CCOEFF_NORMED)
    return lo+int(q.argmax()),float(q.max())

def rim(f):
    # The corner on the left is always over a dark avatar. The other
    # corner may be over a white, language-dependent message bubble.
    left=cv.cvtColor(f[283:658,40:46],cv.COLOR_RGB2GRAY).mean(axis=1)
    edges=np.flatnonzero((left[:-1]>209)&(left[1:]<210))
    if not len(edges):
        return 644
    return min(649,283+int(edges[-1])+8)

def rounded(end):
    y,x=np.ogrid[133:644,40:620]
    d=np.hypot(np.maximum(np.abs(x-329.5)-272.,0.),np.maximum(y-end+18.,0.))
    return np.clip(18.-d,0.,1.).astype('f')[...,None]

def paste(f,items,end):
    mask=rounded(end)
    target=page(f)
    for start,stop,data in items:
        lo=max(0,start)
        hi=min(stop,511,end-133)
        if hi<=lo:continue
        out=target[lo:hi]
        m=mask[lo:hi]
        out[:]=np.uint8(.5+out+(data[lo-start:hi-start].astype('f')-out)*m)

def loaded_rows(e):
    """Register fully loaded native rows by their title, before they scroll away.

    There are two chances to see each cell. AVD image receivers can be
    ready only on the second opening. Keep the search field and the native
    opening mask in the language of this take.
    """
    marks=[*range(175,189),*range(661,674)]
    e.prefetch([154,651,*marks])
    original=e.still(154)
    e.hand=page(original)[191:223,160:420].copy()
    valid=[]
    candidates=[]
    for tick in marks:
        panel=page(e.still(tick))
        y,score=locate(e.hand,panel,0,220)
        # Two paired titles still establish the exact baseline when the
        # recycler loses the end of one of them on the return scroll.
        partial=score<.64
        if partial:
            rabbit=page(original)[320:352,160:420]
            ry,rs=locate(rabbit,panel,0,353)
            if score<.22 or rs<.24 or abs(ry-y-129)>3:continue
        if not 8<=y<=191:continue
        block=panel[y-8:y+320].copy()
        # A strip over the right half of the title can be lost on the
        # very frame that finishes loading the last two hands. Keep the
        # intact title from the stationary tray in the same language.
        title=block[8:40,160:420]
        ink=(title.min(2)<168).sum()
        if partial or ink<.94*(e.hand.min(2)<168).sum():
            title[:]=e.hand
        if partial:
            block[137:169,160:420]=rabbit
        sat=cv.cvtColor(block,cv.COLOR_RGB2HSV)[:,:,1]
        hands=[(sat[45:123,8+x*70:73+x*70]>146).sum() for x in range(4)]
        rabbits=[(sat[top:top+68,8+x*70:73+x*70]>103).sum()
                 for x in range(8) for top in (174,244)]
        strong=min(float(np.partition(tile.ravel(),-500)[-500:].mean())
                   for tile in np.hsplit(sat[45:123,8:288],4))
        if not partial and min(hands)>680 and min(rabbits)>530 and strong>210.:valid.append((tick,block))
        elif min(rabbits)>530 and tick>=661:
            candidates.append((tick,block,sat))
    e.partial_first=not valid or not any(t<190 for t,_ in valid)
    e.cold_picker=not valid and bool(candidates)
    if e.cold_picker:
        # The recycler can leave a pale loading silhouette in the same
        # Hand Emoji cells on BOTH passes. Decode only the missing original
        # TGS from the pack bundled into this recording.
        from rlottie_python import LottieAnimation
        sources=sorted((e.path/'assets/apacks3/HandEmoji').glob('*.tgs'))
        if len(sources)!=4:
            raise ValueError(('Incomplete native hand pack',e.code))
        clips={}
        for seq,(tick,block,sat) in enumerate(candidates):
            for j,tile in enumerate(np.hsplit(sat[45:123,8:288],4)):
                if float(np.partition(tile.ravel(),-500)[-500:].mean())>210.:
                    continue
                if j not in clips:
                    clips[j]=LottieAnimation.from_tgs(str(sources[j]))
                x=43+70*j
                art=np.asarray(clips[j].render_pillow_frame(seq,width=64,height=64))
                band=block[50:114,x-32:x+32]
                a=art[:,:,3:4].astype('f')/255.
                tint=block[46:49,x-32:x+32].astype('f').mean(0)
                band[:]=np.uint8(.5+art[:,:,:3]*a+tint*(1.-a))
            valid.append((tick,block))
        print('PICKER TGS',e.code,sorted(clips),flush=True)
    if not valid:raise ValueError(('No complete Hand/Rabbit Emoji rows',e.code))
    e.bunnies=[without_scanlines(block) for block in intact_rows([b for _,b in valid])]
    print('LOADED PACKS',e.code,[t for t,_ in valid],flush=True)
    return original


def prepare_first(e):
    original=loaded_rows(e)
    e.first_paper=glass(original, True)
    # Missing pack icons can persist until the picker closes. The same
    # tabs appear at rest in the second opening before its own scroll.
    e.grid_tabs=[]
    # The disclosure and the tabs inflate asynchronously. Align their
    # common native expansion to the resident yellow pack icon, before
    # replacing individual unloaded neighboring tabs.
    e.prefetch(range(128,162))
    e.tab_lead=0
    for tick in range(145,155):
        region=e.still(tick)[76:118,433:489].astype('i2')
        if (region[:,:,0]-region[:,:,2]>96).sum()>250:
            e.tab_lead=max(0,tick-146)
            break
    for x in range(139,615,64):
        dst=original[70:122,x-28:x+28]
        src=e.still(698)[70:122,x-28:x+28]
        if cv.cvtColor(dst,cv.COLOR_RGB2HSV)[:,:,1].max()<96 and cv.cvtColor(src,cv.COLOR_RGB2HSV)[:,:,1].max()>128:
            e.grid_tabs.append((x,src.copy()))
    print('GRID READY',e.code,[t[0] for t in e.grid_tabs],flush=True)

def row_glass(plane, start, stop, src, edge):
    """Keep the local tint when a loaded row comes from the other opening."""
    samples=[]
    for y in (start-2,stop+1):
        if not 2<=y<min(505,edge-149):
            continue
        strip=plane[y-2:y+2].astype('f')
        visible=strip.min(2)>205
        if visible.mean()<.56:
            continue
        weights=cv.GaussianBlur(visible.astype('f'),(85,1),18.)
        color=cv.GaussianBlur(strip*visible[...,None],(85,1),18.)
        line=color.sum(axis=0)/np.maximum(.001,weights.sum(axis=0))[:,None]
        if line.min()>200:samples.append(line)
    if not samples:
        return src
    t=np.linspace(0.,1.,len(src),dtype='f')[:,None,None]
    paper=samples[0]+t*(samples[-1]-samples[0])
    # Preserve interior whites such as the teeth of the grinning rabbit.
    outline=np.uint8(src.min(2)<194)
    shapes,_=cv.findContours(outline,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
    cv.drawContours(outline,shapes,-1,1,-1)
    alpha=cv.GaussianBlur(cv.dilate(outline,np.ones((3,3),'u1')).astype('f'),(3,3),.6)
    return np.uint8(.5+paper+(src.astype('f')-paper)*alpha[...,None])


def first(e,i,f):
    if not hasattr(e,'grid_tabs'):prepare_first(e)
    if e.tab_lead and 128<=i<=160:
        advance=round(e.tab_lead*max(0.,min(1.,(i-128)/14.,(160-i)/8.)))
        if advance:f[:133]=e.still(i+advance)[:133]
    # The anti-aliased bottom edge of the tab bar can still contain one
    # scanline of the original scroll. Keep the divider on the fixed layer.
    if 155<=i<=328:f[130:133,X]=e.still(154)[130:133,X]
    # On faster openings even the second row is exposed by frame 128.
    # Wait for the physical left edge, then reveal the complete cells
    # through the native moving corner instead of waiting for a clock.
    if e.cold_picker and 145<=i<227:
        first_scroll(e,i,f)
    elif 123<=i<=188 or e.partial_first and 189<=i<=220:
        edge=rim(f)
        if i<131 and edge>=640:return f
        # The title is laid out before the cells, even on a cold cache.
        # Track it through the expanding clip; once scrolling starts use
        # the registered motion if the recycler also lost the title.
        if i<145:
            y,score=locate(e.hand,page(f),149,232)
            if score<.22:y=round(169+(i-130)*1.25)
        else:
            expected=(191+round(e.loop[2][i-145]) if e.loop is not None
                      else locate(e.hand,page(f),0,245)[0])
            y,score=locate(e.hand,page(f),max(0,expected-12),max(36,expected+44))
            if score<.72:y=expected
        if e.partial_first and i>=189 and e.loop is not None:
            y=expected
        if y>=-8 or e.partial_first and y>=-310:
            block=e.bunnies[min(len(e.bunnies)-1,max(0,i-178))]
            # Retain the title and tint of the first opening. Stop at
            # the curved bottom edge instead of covering the message.
            parts=[]
            for lo,hi in ((35,118),(162,311)):
                start=y+lo
                src=block[lo+8:hi+8]
                if e.partial_first:
                    src=row_glass(page(f),start,start+len(src),src,edge)
                if start<0:
                    src=src[-start:]
                    start=0
                if not len(src):continue
                dst=page(f)[start:start+len(src)]
                if not len(dst):continue
                # Use loaded native paper in the row, with a feather in
                # the unpainted space above and below the icons.
                mix=np.minimum(1.,np.minimum(np.arange(len(dst))+1, len(src)-np.arange(len(dst)))/6.)
                band=np.uint8(.5+dst+(src[:len(dst)].astype('f')-dst)*mix[:,None,None])
                parts.append((start,start+len(dst),band))
            paste(f,parts,edge-3)
    if e.grid_tabs and 130<=i<=348:
        # Follow the size of an already resident tab while the row opens.
        # The left side of the opening tray can contain the old avatar,
        # so measure the resident yellow icon above the plain wallpaper.
        fraction=1.
        if i<150:
            p=f[60:123,432:491].astype('i2')
            y=np.where(p[:,:,0]-p[:,:,2]>89)[0]
            if len(y)<8:return f
            fraction=min(1.,(y.max()-y.min()+1.)/41.)
        alpha=1.
        if i>=334:
            # The entire tab bar fades into the conversation together.
            # Read its opacity from the native yellow emoji next door.
            def yellow(frame):
                tile=frame[70:124,432:493].astype('f')
                return np.percentile(tile[:,:,0]-tile[:,:,2],85)
            alpha=np.clip(yellow(f)/max(1.,yellow(e.still(154))),0.,1.)
            if alpha<.04:return f
        cy=96
        nh=max(2,int(round(52*fraction/2))*2)
        nw=max(2,int(round(56*fraction/2))*2)
        for cx,icon in e.grid_tabs:
            z=icon if (nw,nh)==(56,52) else cv.resize(icon,(nw,nh),interpolation=cv.INTER_AREA)
            dst=f[cy-nh//2:cy+nh//2,cx-nw//2:cx+nw//2]
            ink=(cv.cvtColor(z,cv.COLOR_RGB2HSV)[:,:,1]>55).astype('u1')
            m=cv.dilate(ink,np.ones((5,5),'u1'))
            contours,_=cv.findContours(m,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
            cv.drawContours(m,contours,-1,1,-1)
            keep=m>0
            dst[keep]=np.uint8(.5+dst[keep]+(z[keep].astype('f')-dst[keep])*alpha)
    return first_glass(e, i, f)

def first_scroll(e,i,f):
    """Move the localized search, recent reactions and loaded packs together.

    The native scroll occasionally advances the next title 54px before
    moving the recent row by 9px. Use the two settled positions from
    this same take and the opening ease observed in the English swipe.
    """
    phase=np.clip((i-160.)/66.,0.,1.)
    top=250.*(1.-np.cos(np.pi*phase))
    # The final rest holds at frame 227 for twenty exposures. The last
    # frame lands on the identical native frog and duck poses.
    anchor=e.loop[0][227-145+min(19,abs(i-227))]
    body=np.empty((1011,580,3),'u1')
    base=page(e.still(154))
    body[:511]=base
    block=e.bunnies[min(len(e.bunnies)-1,max(0,i-160))]
    for lo,hi in ((35,118),(162,311)):
        start=191+lo
        body[start:191+hi]=row_glass(base,start,191+hi,block[lo+8:hi+8],644)
    body[511:]=anchor[11:]
    # The first tray has not finished inflating at 154. Only its inner
    # paper belongs to the scrolling gutter, never its bottom outline.
    body[502:512]=np.uint8(.5+anchor[9:13].mean(0))
    area=cv.warpAffine(body,np.float32([[1,0,0],[0,1,-top]]),(580,511),
                       flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    paste(f,[(0,511,area)],rim(f))


def prepare_second(e,pages):
    # Rest frames from the two pauses in picker one. Use consecutive
    # native emoji poses while these packs scroll through picker two.
    e.frogs=[pages[n-145][11:210].copy() for n in range(227,247)]
    e.ducks=[pages[n-145][11:421].copy() for n in range(300,326)]

def glass(frame, search):
    """Read the low-frequency glass in screen coordinates for one opening."""
    plane = page(frame)
    # Sample the exposed material around the localized text and emoji.
    # Reject both opaque highlights inside icons and warm loading shapes.
    ink = cv.inRange(plane, (235, 211, 213), (255, 255, 255))
    margin = cv.erode(ink, np.ones((9, 9), 'u1')).astype('f') / 255.
    if search:
        margin[13:91] = 0.
    margin[499:] = 0.
    packed = np.dstack((plane * margin[..., None], margin))
    low = cv.resize(packed, (58, 51), interpolation=cv.INTER_AREA)
    blur = cv.GaussianBlur(low, (0, 0), 3.6)
    color = blur[:, :, :3] / np.maximum(.0001, blur[:, :, 3:])
    return np.uint8(.5 + cv.resize(color, (580, 511)))


def neutral(band, glass):
    """Repaint the exposed glass without changing whites inside sticker art."""
    # The restored packs can come from the other opening. Only the ink
    # and its antialiased contour belong to the scrolling layer.
    outline = cv.bitwise_not(cv.inRange(band, (204, 204, 204), (255, 255, 255)))
    curves, _ = cv.findContours(outline, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    cv.drawContours(outline, curves, -1, 255, cv.FILLED)
    matte = cv.GaussianBlur(outline, (3, 3), .62)
    ink = matte.astype('f')
    return cv.blendLinear(band, glass, ink, 255.-ink)


def clean_open(e, frame):
    # The second picker reuses the first one's localized search field.
    # Transfer just its ink and shade, preserving the new glass behind it.
    e.paper = glass(e.still(698), False)
    pane = page(frame)
    diff = e.paper[:93].astype('i2') - e.first_paper[:93]
    pane[:93] = np.clip(pane[:93] + diff, 0, 255)
    pane[93:] = neutral(pane[93:], e.paper[93:])
    return frame


def without_scanlines(block):
    # The native recycler occasionally leaves one bright scanline across
    # the whole row, even inside the loaded rabbits. Repair only full-width
    # interruptions across multiple icons, never their natural highlights.
    gray = cv.cvtColor(block, cv.COLOR_RGB2GRAY).astype('i2')
    jump = np.minimum(gray[1:-1]-gray[:-2], gray[1:-1]-gray[2:])
    for y in np.flatnonzero((jump > 30).sum(1) > 96) + 1:
        block[y] = cv.addWeighted(block[y-1], .5, block[y+1], .5, 0)
    return block


def intact_rows(blocks):
    """Use the nearest intact pose of the same native row for wider tears."""
    # A second kind of recycler tear occupies two or three adjacent lines.
    # Detect it across several cells at once. Do not stretch artwork through
    # that gap, or change the timing of the other row, the title or hands.
    for start in (174, 244):
        rows = [block[start:start+70] for block in blocks]
        masks = []
        for row in rows:
            gray = cv.cvtColor(row, cv.COLOR_RGB2GRAY).astype('i2')
            damaged = np.zeros(len(row), bool)
            for distance in (1, 2, 3):
                center = gray[distance:-distance]
                jump = np.minimum(center-gray[:-2*distance], center-gray[2*distance:])
                damaged[distance:-distance] |= (jump > 30).sum(1) > 96
            masks.append(damaged)
        clean = [i for i, mask in enumerate(masks) if not mask.any()]
        if not clean:
            raise ValueError(('No intact Rabbit Emoji row', start))
        for i, mask in enumerate(masks):
            if not mask.any():
                continue
            keep = ~(mask | np.roll(mask, 1) | np.roll(mask, -1))
            source = rows[i][keep]
            def error(j):
                return cv.norm(source, rows[j][keep], cv.NORM_L1), abs(i-j)
            rows[i][:] = rows[min(clean, key=error)]
    return blocks


def first_glass(e, i, f):
    if not 126 <= i <= 329:
        return f
    plane = page(f)
    if i < 203:
        # Only the scrolling grid belongs to the glass. Preserve the native
        # search capsule until the swipe takes it underneath the pack tabs.
        offset = 0
        if i >= 145 and e.loop is not None:
            if e.cold_picker:
                offset = -round(250.*(1.-np.cos(np.pi*max(0.,i-160.)/66.)))
            else:
                offset = round(e.loop[2][i-145])
        start = max(0, 93 + offset)
    else:
        start = 0
    end = min(511, rim(f)-133)
    if end <= start:
        return f
    if i < 140 and end >= 507:
        return f
    body = plane[start:end]
    paper = e.first_paper[start:end]
    layer = neutral(body, paper)
    # During a swipe Android compresses the last visible strip into its
    # curved glass rim. Attenuate that strip in place, with the same paper.
    if 158 <= i <= 304 and e.loop is not None and len(layer) >= 11:
        speed = abs(e.loop[2][i-145] - e.loop[2][i-146])
        if e.cold_picker and i <= 226:
            speed = 12.*max(0., np.sin(np.pi*(i-160.)/66.))
        width = min(1.,speed/5.)
        fade = np.broadcast_to(np.linspace(0.,width,11,dtype='f')[:,None],(11,580))
        layer[-11:] = cv.blendLinear(layer[-11:], paper[-11:], 1.-fade, fade)
    mask = rounded(end+133)[start:end]
    body[:] = cv.blendLinear(body, layer, 1.-mask[:,:,0], mask[:,:,0])
    return f


def second(e,i,f):
    if i==651:
        e.recents=page(f)[:183].copy()
        e.prefetch([710])
        from reaction_lift import loaded_sheet
        settled=page(e.still(loaded_sheet(e)[0]))
        e.last_grid=settled[11:].copy()
        if not hasattr(e, 'paper'):
            e.paper = glass(e.still(698), False)
    if i<652:return f
    if i<698:
        # The tray is complete at 698. The chat around it keeps its own time.
        from reaction_pane import REST, outside
        if not hasattr(e,'tray_cover'):
            e.tray_cover=np.clip(.5-outside(REST,700),0.,1.)[...,None]
        area=f[:700]
        area[:]=np.uint8(.5+area+(e.still(698)[:700].astype('f')-area)*e.tray_cover)
    f[130:133,X]=e.still(710)[130:133,X]
    # The original scroll view temporarily blanked horizontal strips during
    # layout (also in English). Scroll whole native rows on a single clock.
    progress=min(1.,(i-651.)/53.)
    top=1109.*(.5-.5*np.cos(np.pi*progress))
    h=int(top)
    body=np.empty((1620,580,3),'u1')
    body[:183]=e.recents
    body[183:511]=e.bunnies[min(i-652,len(e.bunnies)-1)]
    body[511:710]=e.frogs[min(max(i-654,0),len(e.frogs)-1)]
    body[710:1120]=e.ducks[min(max(i-665,0),len(e.ducks)-1)]
    body[1120:]=e.last_grid
    area=body[h:h+511].copy()
    lo=max(0,93-h)
    hi=min(511,1620-h)
    if hi>lo:area[lo:hi]=neutral(area[lo:hi],e.paper[lo:hi])
    if abs(top-h)>.01:
        area=cv.warpAffine(area,np.float32([[1,0,0],[0,1,h-top]]),(580,511),
                           flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    paste(f,[(0,511,area)],rim(f))
    return f
