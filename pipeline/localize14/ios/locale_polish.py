"""Production fixes measured in localized native views."""
import cv2 as cv,numpy as np,json
from pathlib import Path

def sm(t):q=np.clip(t,0,1);return q*q*(3.-2.*q)
def slide(im,dy):
    return cv.warpAffine(im,np.float32([[1,0,0],[0,1,dy]]),(780,1170),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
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
        if j>N-1-fade:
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
    yield from seq
