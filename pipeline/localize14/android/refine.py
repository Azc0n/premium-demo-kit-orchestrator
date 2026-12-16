"""Layout-aware finishing for the Telegram Premium locale passes."""
from pathlib import Path
import numpy as np
import cv2 as cv

def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)

def tint_upload(area):
    r,g,b=area.astype('f').transpose(2,0,1)
    mask=smooth((g-r-2.)/16.)*smooth((g-b-8.)/16.)
    rows=np.where((mask>.58).sum(1)>165)[0]
    if len(rows):
        color=area.astype('f')
        light=.299*r+.587*g+.114*b
        k=smooth((light-107.)/133.)
        paper=np.float32([214.,236.,255.])
        accent=np.float32([49.,151.,223.])
        fill=accent+(paper-accent)*k[...,None]
        m=np.zeros_like(mask)
        m[max(0,rows[0]-7):rows[-1]+1]=mask[max(0,rows[0]-7):rows[-1]+1]
        area[:]=np.clip(.5+color+(fill-color)*m[...,None],0,255).astype('u1')

def upload(e,i,f):
    # The shot now starts at the actual bottom of the AVD; register the
    # Review 9 wheel using its little white stop square rather than fixed Y.
    import r9progress
    if 120<=i<=218:
        import upload14
        return upload14.sheet(e,i,f)
    if 275<=i<307:
        import upload14
        f=upload14.closing(e,i,f)
    if 307<=i<365:f[:,772:]=e.clean_edge
    if 361<=i<=389:
        import upload14
        return upload14.travel(e,i,f)
    if 6<i<72:
        if not hasattr(e,'spinner'):
            src=e.still(20)
            v=cv.cvtColor(src[225:570,115:200],cv.COLOR_RGB2GRAY)
            holes=cv.connectedComponentsWithStats(np.uint8(v>231))
            items=[(cx+115,cy+225) for (x,y,w,h,area),(cx,cy) in zip(holes[2],holes[3]) if 9<=w<=18 and 9<=h<=18 and area>85 and abs(w-h)<4]
            e.spinner=min(items,key=lambda p:abs(p[0]-156.)) if items else (156.,451.)
        x,y=map(round,e.spinner)
        d=(x-156,y-500)
        roi=np.s_[470+d[1]:596+d[1],126+d[0]:252+d[0]]
        aligned=np.zeros_like(f)
        aligned[470:596,126:252]=f[roi]
        r9progress.progress(i,aligned)
        f[roi]=aligned[470:596,126:252]
    if 280<=i<380 and i>=e.settled:
        # The localized caption may wrap. Follow the native green surfaces
        # all the way to the composer and preserve text coverage underneath.
        area=f[508:1039,24:774]
        tint_upload(area)
    return f

def last_seen(e,i,f):
    import r8privacy,privacy_slide
    f=privacy_slide.apply(e,i,f)
    if 129<i<161:
        # This viewport is exactly 303 pixels shorter than the first
        # privacy page. Register the travel from the two full-size views.
        if not hasattr(e,'privacy_page'):
            e.prefetch([129,161,306,357,555,591,764,830,878,892])
            start=e.still(129)
            end=e.still(161)
            match=cv.matchTemplate(end[:,40:712],start[912:1044,40:712],cv.TM_CCOEFF_NORMED)
            dy=912-int(match.argmax())
            e.privacy_page=(start,dy,np.vstack([start,end[-dy:]])) if match.max()>.80 and 215<dy<=395 else None
        if e.privacy_page is not None:
            start,dy,page=e.privacy_page
            u=(i-129.)/32.
            distance=dy*u**3*(10.+u*(6.*u-15.))
            shifted=cv.warpAffine(page,np.float32([[1,0,0],[0,1,-distance]]),(780,1170),flags=cv.INTER_CUBIC)
            cover=smooth((220.-np.arange(220,dtype='f'))/29.)[:,None,None]
            shifted[:220]=np.uint8(.5+shifted[:220]+(start[:220].astype('f')-shifted[:220])*cover)
            return shifted
    if 307<i<350:
        # Review 13 moves the live phone's static RecyclerView content
        # under the header in a 43-frame ease. Register its lower edge
        # against the native endpoint instead of hardcoding English rows.
        if not hasattr(e,'settings'):
            a=e.still(306)
            b=e.still(357)
            match=cv.matchTemplate(b[:,40:730],a[818:928,40:730],cv.TM_CCOEFF_NORMED)
            amount=818-int(match.argmax())
            if match.max()>.84 and 35<=amount<=480:
                e.settings=(a,amount,np.vstack([a,b[-amount:]]))
            else:e.settings=None
        if e.settings is not None:
            a,amount,page=e.settings
            dy=amount*(1.-(1.-smooth((i-307.)/43.))**1.6)
            moved=cv.warpAffine(page,np.float32([[1,0,0],[0,1,-dy]]),(780,1170),flags=cv.INTER_CUBIC)
            u=smooth((217.-np.arange(217,dtype='f'))/35.)[:,None,None]
            moved[:217]=np.uint8(.5+moved[:217]+(a[:217].astype('f')-moved[:217])*u)
            return moved
    if i<730:return r8privacy.last_seen(e,i,f)
    if i>=951:r8privacy.status(e,i,f)
    if 805<=i<882:
        if not hasattr(e,'readrow'):
            # Find the local menu by the width of its translucent light
            # background just above and below the first divider.
            src=e.still(830)
            luma=cv.cvtColor(src,cv.COLOR_RGB2GRAY)
            region=luma[382:935]
            light=(region>188).astype('u1')
            light=cv.morphologyEx(light,cv.MORPH_CLOSE,np.ones((25,55),'u1'))
            count,labels,stats,_=cv.connectedComponentsWithStats(light)
            items=[(x,y+382,w,h) for x,y,w,h,area in stats[1:] if 270<=w<=710 and h>260]
            e.readrow=max(items,key=lambda p:p[3]) if items else (117,543,387,425)
        x,y,w,h=e.readrow
        # Reaction panel occasionally shares the mask; the first menu row
        # sits at y=446 or y=543 on the current AVD, depending on row count.
        x=max(1,x)
        x1=min(779,x+w)
        if y<413:y+=66
        tile=f[y:y+69,x:x1]
        if tile.size==0:return f
        yy,xx=np.ogrid[:tile.shape[0],:tile.shape[1]]
        distance=np.minimum(np.minimum(xx,w-xx),np.minimum(yy,69-yy))
        phase=(i-819)*(w+88)/43.-45.+(34.-yy)*.57-xx
        stripe=smooth((46.-np.abs(phase))/6.)*smooth(distance/12.)
        light=tile.astype('f')
        opacity=.35*stripe*smooth((light.mean(2)-35.)/132.)
        tile[:]=np.uint8(np.clip(.5+light+(np.float32([74.,189.,113.])-light)*opacity[...,None],0.,255.))
    return f

def ai_sticker_turn(e,first,last,turns):
    """Recover the live sticker ticks hidden by a synchronous AI sheet layout.

    These two 60 fps TGS tracks repeat after 144 and 180 ticks. The native
    camera recorded the same poses elsewhere in this same chat. Locate both
    bounding poses, including the shift caused by the growing composer.
    Never re-time the sheet, header, tap, message text or the background.
    """
    count=last-first
    e.prefetch([first,first+1,last]+[t+i for _,t in turns for i in range(-1,count+2)])
    before=e.still(first)
    after=e.still(last)
    y,z,x,r=turns[0][0]
    if cv.absdiff(before[y:z,x:r],e.still(first+1)[y:z,x:r]).mean()>.15:
        return []
    patches=[]
    for (y,z,x,r),t in turns:
        # The status glass ends at row 200. Remain below that boundary.
        def locate(t):
            region=before[y:z,x:r]
            score=cv.matchTemplate(e.still(t)[y-4:z+84,x:r],region,cv.TM_CCOEFF_NORMED)
            dy=int(score.argmax())-4
            end=e.still(t+count)[y+dy:z+dy,x:r]
            last_score=float(cv.matchTemplate(end,after[y:z,x:r],cv.TM_CCOEFF_NORMED)[0,0])
            return min(float(score.max()),last_score),t,dy
        match,t,dy=max(locate(t+q) for q in (-1,0,1))
        if match<.975:
            raise ValueError(('AI sticker poses',e.code,first,t,dy,match))
        frames=[e.still(t+j)[y+dy:z+dy,x:r] for j in range(count+1)]
        if any(cv.absdiff(a,b).mean()<.18 for a,b in zip(frames,frames[1:])):
            raise ValueError(('AI sticker reference paused',e.code,first,t))
        # Keep only the changing silhouette. An unchanged part of the
        # background under a shifted sticker must never move with it.
        spread=(np.maximum.reduce(frames)-np.minimum.reduce(frames)).max(2)
        motion=cv.dilate(np.float32(spread>19),np.ones((7,7),'u1'))
        alpha=cv.GaussianBlur(motion,(7,7),1.25)[:,:,None]
        patches.append(((slice(y,z),slice(x,r)),frames,alpha))
    return patches


def ai_compose(e,i,f):
    # Use the actual top of each language's sheet to avoid cutting long
    # headers, and animate the entire settlement from its own original plane.
    import ai8
    from android_ink import protect
    if e.rtl:
        # Compare exact native loop phases. The second sheet sits one
        # message row higher and YUM is sampled three cycles earlier.
        for start,end,turns in (
            (176,182 if e.code=='fa' else 184,
             [((200,508,320,754),32),((588,835,15,278),536)]),
            (634,640,[((200,431,320,754),490),((500,756,15,278),94)]),
        ):
            if not start<i<end:continue
            if i==start+1:e.ai_turn=ai_sticker_turn(e,start,end,turns)
            for region,frames,alpha in e.ai_turn:
                target=f[region]
                target[:]=np.uint8(.5+target+(frames[i-start].astype('f')-target)*alpha)
    if not hasattr(e,'send'):
        e.send=[round(t['t']*60) for t in e.taps if t['x']>349 and t['y']>525]
    for start in e.send:
        if i==start:
            face=e.still(max(0,start-1))
            top=np.where((face.min(2)>220).sum(1)>710)[0]
            y=int(top[0]) if len(top)>0 else 338
            e.dismissal=(start,y,face[y:].copy())
        if not start<i<start+16:continue
        if not hasattr(e,'dismissal') or e.dismissal[0]!=start:continue
        _,y,sheet=e.dismissal
        u=(i-start)/16.
        p=1.-(1.-u)**3*(1.+2.*u)
        top=y+(1170-y)*p
        n=int(top)
        if n>=1170:continue
        h=1170-n
        region=f[n:]
        material=cv.warpAffine(sheet,np.float32([[1,0,0],[0,1,top-n]]),(780,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        material=cv.GaussianBlur(material,(0,0),max(.08,p*3.))
        yy,xx=np.ogrid[n:1170,:780]
        alpha=np.clip(45.5-np.hypot(np.maximum(0.,abs(xx-389.5)-345.),np.maximum(top+45.-yy,0.)),0.,1.)
        alpha*=smooth((16.-(i-start))/5.)
        region[:]=np.uint8(.5+region+(material.astype('f')-region)*alpha[...,None])
    ai8.wait_glint(i,f)
    # The last slot must repeat the first. Both stickers loop at 1080,
    # so advance one tick at the blink's pause, while both eyes are shut.
    # Keep each native exposure intact. Dissolving shows two faces at once.
    if i>=1073:
        e.prefetch(range(1074,1081))
        f=e.still(i+1).copy()
    return protect(f, light=True)

def reply(e,i,f):
    # The native exit already moves both replies and reveals the sticker.
    # Preserve each exposure. Blending stills here doubles the moving text.
    if i==0:e.header=f[:105].copy()
    f[:105]=e.header
    return f

def userpics(e,i,f):
    from portrait14 import apply
    return apply(e,i,f)
