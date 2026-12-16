"""Production fixes measured in localized native views."""
import cv2 as cv,numpy as np,json
from pathlib import Path

def sm(t):q=np.clip(t,0,1);return q*q*(3.-2.*q)
def slide(im,dy):
    return cv.warpAffine(im,np.float32([[1,0,0],[0,1,dy]]),(780,1170),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
def scroll_end(tail,first,wall):
    """Register the final native scroll to the opening poll, independent of language line count."""
    def mono(f):return cv.cvtColor(f[:960,56:560],cv.COLOR_RGB2GRAY)
    g=[mono(f) for f in tail]
    def step(a,b):
        scores=cv.matchTemplate(a,b,cv.TM_CCOEFF_NORMED)
        return scores.argmax(),float(scores.max())
    shifts=[0]
    for a,b in zip(g,g[1:]):
        y,score=step(a,b[:352])
        if score<.72:
            y2,w=step(a[175:],b[175:492])
            if w>score:y,score=y2,w
        if score<.3 or y>520:y=0
        shifts.append(shifts[-1]+y)
    anchor=mono(first)[:305]
    missing=[]
    for k,v in enumerate(g):
        if shifts[k]>235:
            y,score=step(v,anchor)
            if score>.87:missing.append(y+shifts[k])
    if not missing:raise ValueError('Could not locate the repeated poll')
    length=round(float(np.median(missing)))
    if length<710 or length>1410:raise ValueError(('Unexpected scroll',length))
    # Preserve static toolbar and background. Sample each moving section only
    # where the original glass has not clipped the source first.
    canvas=np.empty((length+1170,780,3),'uint8')
    from channel import matte
    mask=np.zeros(canvas.shape[:2],'f')
    canvas[:1170]=tail[0]
    mask[:1170]=matte(tail[0],wall)
    last=0
    for n,dy in enumerate(shifts):
        if dy<=last or dy>length-130:continue
        join=min(745,920-dy+last)
        canvas[dy+join:dy+1080]=tail[n][join:1080]
        mask[dy+join:dy+1080]=matte(tail[n],wall)[join:1080]
        last=dy
    canvas[length:]=first
    mask[length:]=matte(first,wall)
    y=np.arange(1170,dtype='f')[:,None]
    for j,f in enumerate(tail):
        t=max(0.,min(1.,(j-5.)/(len(tail)-10.)))
        q=4*t**3 if t<.5 else 1.-4*(1.-t)**3
        pos=length*q
        if pos<=.1:yield f;continue
        if length-pos<=.1:yield first.copy();continue
        top=int(pos);a=pos-top
        layer=cv.addWeighted(canvas[top:top+1170],1.-a,canvas[top+1:top+1171],a,0.)
        weights=cv.addWeighted(mask[top:top+1170],1.-a,mask[top+1:top+1171],a,0.)
        layer=cv.blendLinear(layer,wall,weights,1.-weights)
        # Keep a single registered exposure across the visible list.
        # The frozen opening title must never blend with its moving copy.
        blend=sm((1071-y)/35.)
        base=cv.addWeighted(tail[0],1.-q,first,q,0.)
        result=cv.blendLinear(layer,base,np.broadcast_to(blend,(1170,780)).copy(),np.broadcast_to(1.-blend,(1170,780)).copy())
        yield result

def disclosure(stream,root):
    # Geometry of the native row changes with bio length. Match the map thumbnail
    # between the two end states and move the address with the expanding card.
    seq=list(stream)
    rest=seq[3];opened=seq[100]
    y=round(json.loads((root/'taps.json').read_text())['taps'][0]['y']*780/402)
    d=round(522*780/1206)
    origin=y+38
    x=round(364*780/402)
    # Follow Review 4's measured spring, including the chevron.
    motion=(0,26,64,103,146,190,234,271,301,324,343,358,369,378,386,391,396,399,402,404,406)
    fade=(0,.072,.194,.307,.442,.562,.686,.784,.882,.93,.986,1)
    for i in range(len(seq)):
        if i<=29 or i>=168:yield rest.copy();continue
        t=i-(29 if i<149 else 148)
        p=motion[min(t,len(motion)-1)]/406.;alpha=fade[min(t,len(fade)-1)]
        if i>=149:p,alpha=1.-p,1.-alpha
        if p>=1:yield opened.copy();continue
        f=rest.copy()
        h=round(d*p)
        if h:
            strip=opened[origin:origin+h]
            f[origin:origin+h]=cv.addWeighted(strip,alpha,np.repeat(opened[origin:origin+1],h,0),1.-alpha,0.)
            f[origin+h:]=rest[origin:1170-h]
        patch=f[y-11:y+11,x-15:x+15]
        mat=cv.getRotationMatrix2D((14.5,10.5),180*p,1.)
        patch[:]=cv.warpAffine(patch,mat,(30,22),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        yield f

def smoothloop(seq,N,name):
    """Join the duplicate chat reset on the actual opening frame over the final display ticks."""
    for j,f in enumerate(seq):
        if j==0:first=f.copy()
        fade=13 if name in ('todo','ai_compose','animated_emoji','saved_tags') else 7
        if j>N-1-fade and name not in ('no_ads',):
            a=sm((j-N+1+fade)/fade)
            f=cv.addWeighted(f,1.-a,first,a,0.)
        yield f
def links(stream):
    """Align the editor dismissal to the first web page at native speed."""
    from itertools import islice
    source=iter(stream)
    yield from islice(source,194)
    # Wait for the real Teleport page to cross the middle of the shot.
    # This happens independently of localized editor height and language.
    window=list(islice(source,34))
    mid=next((194+i for i,f in enumerate(window)
              if np.mean(f[544:590:3,::6,1]<115)>.5),None)
    if mid is None or abs(mid-217)>5:
        raise ValueError(('Unregistered business link dismissal', mid))
    lag=mid-217
    if abs(lag)<=1:
        yield from window
        yield from source
        return
    # Keep all gestures and all traveling sheet positions. Only redistribute
    # the idle time on the already-typed text and the loaded website.
    def rest(shots,delta):
        size=len(shots)
        for t in np.rint(np.linspace(0,size-1,size+delta)).astype(int):
            yield shots[t].copy()
    print('Editor dismissal',mid,'to',217,flush=True)
    yield from rest(window[:13],-lag)
    yield from window[13:]
    yield from islice(source,125)  # up to the tap on the finished page
    yield from rest(list(islice(source,8)),lag)
    yield from source

def edit(seq,name,N,root):
    if name=='translations':
        from translation_switch import direct
        yield from direct(seq);return
    if name=='ai_compose' and root.parent.name in ('ar','fa','he'):
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'polish'))
        from ai_tabs import apply
        yield from apply(seq,root.parent.name);return
    if name=='infinite_reactions':
        from picker import restore
        yield from restore(seq,root.parent.name!='en');return
    if name=='gifts':
        from gifts import apply
        yield from apply(seq,root);return
    if name=='animated_userpics':
        from portrait import flight,closing,conversation
        yield from closing(conversation(flight(seq,root)),root);return
    if name=='advanced_chat_management':
        from drag import drag
        yield from drag(seq);return
    if name=='more_upload':
        from upload import flight
        yield from flight(seq,root);return
    if name in ('todo','business_links'):
        from walls import controls
        if name=='business_links':
            from link_sheet import clean
            seq=clean(links(seq))
            if root.parent.name in ('ar','he','tr','be','ms','uk'):
                from link_sheet import uncover_send
                seq=uncover_send(seq)
        yield from controls(seq,name);return
    if name=='rich_formatting':
        from review import article
        from walls import controls
        yield from controls(article(seq),name);return
    if name=='emoji_status':
        from review import menu
        from returns import finish
        from status_arrival import arrive
        yield from finish(arrive(menu(seq,root)),True);return
    if name=='business_bots':
        from returns import finish
        from bouquet import bloom
        yield from finish(bloom(seq),False);return
    if name=='folder_tags':
        from folders import spotlight
        yield from spotlight(seq,root);return
    if name=='wallpapers':
        from walls import gallery
        yield from gallery(seq,root);return
    if name=='quick_replies':
        from replies import drawer
        yield from drawer(seq);return
    if name=='business_location':
        from location import atlas
        yield from atlas(seq);return
    if name=='business_hours':yield from disclosure(seq,root);return
    if name=='no_ads':
        from channel import hide_share,wallpaper
        tail=[];buffer=[]
        for i,f in enumerate(seq):
            if i==0:first=f.copy()
            if i<75:yield f
            elif i<100:buffer.append(f)
            else:
                if i==100:
                    wall=wallpaper(first,f)
                    for z in buffer:hide_share(z,wall);yield z
                    buffer.clear()
                hide_share(f,wall)
                if i<225:yield f
                else:tail.append(f)
        yield from scroll_end(tail,first,wall)
        return
    yield from seq
