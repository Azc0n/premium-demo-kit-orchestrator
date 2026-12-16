"""AI editor heights and live dismissals, before adding the two sets of taps."""
import cv2 as cv
import numpy as np
from edits import ease, lead, mix, translate
from glass8 import status


def locate(img,template,x,y,span):
    h,w=template.shape[:2]
    first=max(0,y-span)
    block=np.ascontiguousarray(img[first:y+h+span,x:x+w])
    score=cv.matchTemplate(block,template,cv.TM_CCOEFF_NORMED).ravel()
    idx=int(np.argmax(score))
    if score[idx]<.76:return None
    phase=0.
    if 0<idx<len(score)-1:
        a,b,c=map(float,score[idx-1:idx+2])
        if b>max(a,c):phase=.5*(c-a)/(2*b-a-c)
    return first+idx+phase-y


def spring(t,n,rate):
    def response(x):return 1.-(1.+x)*np.exp(-x)
    return response(rate*t)/response(rate*n)


def reposition(f,dy,initial,final,refine=0.):
    if max(abs(dy),abs(refine))<.034:return f
    start=max(0,round(initial)-10)
    end=min(len(f),round(final)+20)
    y=np.arange(start,end,dtype='f')
    ramp=ease((y-initial+9.)/8.)*ease((final+19.-y)/18.)
    bias=dy+refine*ease((initial+170.-y)/70.)
    xmap=np.broadcast_to(np.arange(780,dtype='f'),(len(y),780))
    ymap=np.broadcast_to((y-ramp*bias).astype('f')[:,None],xmap.shape)
    out=f.copy()
    out[start:end]=cv.remap(f,xmap,ymap,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    return out


def editor(e,i,f):
    # Let the first change of height finish before the next two start.
    # Match the native title and the toolbar independently, as Android
    # rounds them to different pixel grids on this display.
    if i==221:
        e.ai_title=f[358:393,25:220].copy()
        e.ai_tabs=f[442:550,70:706].copy()
    for a,b,old,new,rate in ((245,253,0.,.67,.48),(301,325,.67,42.02,.283),

                              (719,726,0.,-.69,.5)):
        if not a<i<b:continue
        title=locate(f,e.ai_title,25,358,88)
        if title is None:return f
        toolbar=locate(f,e.ai_tabs,70,442,88) if i<700 else title
        if toolbar is None:toolbar=title
        target=old+(new-old)*spring(i-a,b-a,rate)
        return reposition(f,target-toolbar,338+title,977 if i<700 else 916,toolbar-title)
    return f


def dismiss(e,i,f):
    # Use a scan of the native sheet at the instant of contact. The app
    # otherwise covers the first 150–240px of its travel in one display tick.
    start=441 if i<670 else 894
    resting=381 if i<670 else 338
    if i==start:
        e.face=f[resting:].copy()
        e.face[:46,:46]=e.face[:46,46:47]
        e.face[:46,-46:]=e.face[:46,-47:-46]
        return f
    if not start<i<start+18:return f
    p=lead((i-start)/18.)
    top=resting+(1170.-resting)*p
    row=int(top)
    if row>=1170:return f
    h=1170-row
    layer=cv.warpAffine(e.face,np.float32([[1,0,0],[0,1,top-row]]),
                        (780,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    sigma=4.1*p
    if sigma>.23:layer=cv.GaussianBlur(layer,(0,0),sigma)
    y,x=np.ogrid[row:1170,:780]
    radius=45.
    dx=np.maximum(0.,abs(x-389.5)-(390.-radius))
    dy=np.maximum(0.,top+radius-y-.5)
    matte=np.clip(radius+.5-np.hypot(dx,dy),0.,1.).astype('f')
    if sigma>.23:matte=cv.GaussianBlur(matte,(0,0),sigma*.55)
    out=f.copy()
    # Only the new message glides. The upper history, TGS and the composer
    # keep their own clock. Start the first bubble with the actual glyphs
    # already loaded, rather than empty cells waiting for an emoji update.
    age=i-start
    if age>=8:
        y0=943 if start==441 else 905
        hold=459 if start==441 else 911
        settled=e.still(hold)[y0:1066]
        phase=ease((age-13.)/4.)
        stable=mix(settled,f[y0:1066],phase)
        dy=14.*(1.-ease((age-7.)/11.))
        out[y0:1066]=cv.warpAffine(stable,np.float32([[1.,0.,0.],[0.,1.,dy]]),
                                (780,1066-y0),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    dest=out[row:]
    dest[:]=np.uint8(.5+dest+(layer.astype('f')-dest)*matte[:,:,None])
    return out


def apply(e,i,f):
    if 178<=i<182 or 638<=i<642:intro(e,i,f)
    f=editor(e,i,f)
    if 242<=i<=250:heading(e,i,f)
    if 370<=i<394:emojify(e,i,f)
    if 709<=i<727:f=fix_page(e,i,f)
    wait_glint(i,f)
    if 441<=i<459 or 894<=i<912:f=dismiss(e,i,f)
    if 728<=i<=815:f=correction(e,i,f)
    if i==1079:return status(e,e.still(0),ink=12.)
    if i==1057:
        from pre8 import get
        e.loop=get(e,22)
    if 1057<=i<1079:
        f=mix(f,e.loop[i-1057],ease((i-1057.)/5.))
    return status(e,f,ink=12.)


# Native Fix replaces text in a single vsync. Retain the unaffected words
# and animate only the corrected token, its underline and the reflowing suffix.
CORRECTIONS=(
    (737,830,189,229,268,686),
    (752,830,403,450,457,686),
    (762,873,66,180,182,694),
    (774,873,245,372,372,376),
    (791,873,402,484,506,697),
    (811,915,65,150,168,661),
)


def correction(e,i,f):
    if i==728:
        e.ai_samples={j:a[830:966, :].copy() for j,a in enumerate(
            e.src.frames(e.geo.crop,730,91),730) if j in {q+d for q,*_ in CORRECTIONS for d in (-1,1)}}
    for t,y,left,old_end,new_end,right in CORRECTIONS:
        if not t-4<=i<=t+4:continue
        d=y-830
        height=42 if t!=811 else 50
        before=e.ai_samples[t-1][d:d+height].copy()
        after=e.ai_samples[t+1][d:d+height].copy()
        phase=ease((i-t+5.)/10.)
        dist=new_end-old_end
        if dist:
            # Use the original glyph pixels, without resizing the letters.
            a=before.copy()
            b=after.copy()
            a[:,old_end:]=255
            b[:,new_end:]=255
            before[:,:old_end]=255
            after[:,:new_end]=255
            advance=ease((i-t+5.)/7.)
            token=ease((i-t+2.)/5.)
            if dist>=9:
                # Keep each letter at its native width. Only exchange tokens
                # once the new word has room without touching the suffix.
                old_word=i<=t
                k=(i-t-.5)/3.
                opacity=.25+.75*ease(abs(k))
                words=mix(np.full_like(a,255),a if old_word else b,opacity)
            else:
                words=mix(a,b,token)
            suffix=mix(translate(before,x=dist*advance),translate(after,x=dist*(advance-1.)),advance)
            layer=cv.min(words,suffix)
        else:layer=mix(before,after,phase)
        f[y:y+height,left:right]=layer[:,left:right]
        if t==811:f[915:965,662:740]=mix(before[:,662:740],after[:,662:740],phase)
    return f


def fix_page(e,i,f):
    # Switch the two native card interiors as pages. The Android transition
    # paints the new text on top of the style buttons for its first 10 ticks,
    # and drops the emojify control a frame before the selected tab moves.
    body=np.s_[623:964,24:756]
    if i==709:
        e.style_page=f[body].copy()
        e.result_page=e.still(722)[body].copy()
        return f
    incoming=e.result_page if i<722 else f[body]
    strip=np.hstack([e.style_page,incoming])
    dx=732.*lead((i-710.)/17.)
    f[body]=cv.warpAffine(strip,np.float32([[1.,0.,-dx],[0.,1.,0.]]),(732,341),
                         flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    return f


def wait_glint(i,f):
    # The native sparkle remains live. Attenuate just the leading and final
    # three ticks of its compact loading indicator as the sheet changes size.
    for start,end,lo,hi in [(243,301,364,429),(371,380,404,502),(710,722,364,429)]:
        if not start<=i<=end:continue
        amount=ease((1.+min(i-start,end-i))/4.)
        if amount>=1.:continue
        area=f[lo:hi,193:248]
        mask=np.uint8(area[...,0].astype('f')-area[...,2]>29.)
        mask=cv.dilate(mask,np.ones((7,7),'u1'))[:,:,None]
        area[:]=np.uint8(.5+area+(area[:,-1:].astype('f')-area)*mask*(1.-amount))


def intro(e,i,f):
    # Share the first four ticks of motion before both editor sheets become
    # fully legible. Use the live Android title and controls, already frosted.
    anchor=182 if i<300 else 642
    row=(1166,1148,1108,1042)[i-anchor+4]
    h=1170-row
    tile=e.still(anchor)[941:941+h].copy()
    tile[:43,:46]=tile[:43,47:48]
    tile[:43,-46:]=tile[:43,-48:-47]
    yy,xx=np.ogrid[:h,:780]
    dx=np.maximum(abs(xx-389.5)-345.,0.)
    dy=np.maximum(44.5-yy,0.)
    cover=np.clip(45.5-np.hypot(dx,dy),0.,1.).astype('f')
    mask=cv.GaussianBlur(np.pad(cover,((16,0),(0,0))),(0,0),5.3)
    dst=f[row-16:]
    sheet=np.pad(tile,((16,0),(0,0),(0,0)),mode='edge')
    dst[:]=np.uint8(.5+dst+(sheet.astype('f')-dst)*mask[...,None])


def heading(e,i,f):
    # One heading at a time at the Short tap.
    roi=np.s_[763:813,50:207]
    before=i<=245
    cover=ease((abs(i-245.5)+.32)/4.45)
    label=e.still(241 if before else 252)[roi]
    f[roi]=np.uint8(.5+255.-(255.-label)*cover)


def emojify(e,i,f):
    # Move only "or Saturday afternoon". All other letters stay in place.
    # Reveal the exact moon and sun from Android once the word gap is wide
    # enough. The two native TGS continue in phase as the movement settles.
    source=e.still(368)
    target=f.copy() if i>=390 else e.still(390)
    block=np.s_[862:967,49:731]
    f[block]=source[block]
    phase=lead((i-370.)/14.)
    suffix=np.s_[912:963,187:562]
    crop=source[suffix].copy()
    crop[:,329:]=255
    shift=np.float32([[1.,0.,45.*phase],[0.,1.,0.]])
    f[suffix]=cv.warpAffine(crop,shift,(375,51),flags=cv.INTER_CUBIC,
                            borderMode=cv.BORDER_CONSTANT,borderValue=(255,255,255))
    if i>=382:
        roi=np.s_[912:963,232:562]
        f[roi]=mix(f[roi],target[roi],ease((i-382.)/5.))
    for t,x,left,right in ((377,210,187,232),(381,583,562,609)):
        age=i-t
        if age<=0:continue
        u=min(1.,age/10.)
        zoom=1.+(u-1.)**2*(1.53*(u-1.)+.95)
        matte=target[912:963,left:right].copy()
        mat=cv.getRotationMatrix2D((x-left,24.),0.,zoom)
        symbol=cv.warpAffine(matte,mat,(right-left,51),flags=cv.INTER_CUBIC,
                             borderMode=cv.BORDER_CONSTANT,borderValue=(255,255,255))
        dest=f[912:963,left:right]
        dest[:]=cv.min(dest,np.uint8(.5+255.-(255.-symbol)*ease(age/6.)))
    if i>=389:f[block]=mix(f[block],target[block],ease((i-389.)/5.))
