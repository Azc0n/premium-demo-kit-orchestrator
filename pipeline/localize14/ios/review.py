"""Localized adaptations of the motion and polish passes in Review 13."""
import numpy as np,cv2 as cv,importlib.util
from functools import lru_cache
from native import R,I,P,read,write
from pathlib import Path

@lru_cache(None)
def script(relative):
    path=R/'pipeline'/relative
    spec=importlib.util.spec_from_file_location('ios_'+path.stem,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module

def touches(root,name):
    events=read(root/'taps.json');t=events['taps']
    if name=='gifts':
        for event in t[1:4]:event['y']-=221.
        for event in t[4:6]:event['y']=500.
        # Native collection centres can fall beyond the horizontal scroll
        # view on longer translations. Press the visible part of the tab.
        for event in t[6:]:
            if event.get('y')==197:
                event['x']=min(event['x'],383.)
    if name=='no_ads':
        # The press belongs above the card that leaves with the duck.
        t.clear()
    if name=='more_upload':
        t[0]['x']=48.;t[1]['x']=127.;t[2]['x']=123.
    if name=='wallpapers':
        t[2]['x']=282.
        t[3].update(t=232./60.,x=201.,y=561.)
        t[4].update(t=266./60.,x=221.5)
        t[3:3]=[dict(kind='tap',t=180./60.,x=291.2,y=469.5),
                dict(kind='tap',t=206./60.,x=201.,y=469.5)]
        t[:]=[e for e in t if e.get('kind')!='drag']
        from wallpaper_clock import assign_taps
        assign_taps(t)
    if name=='animated_userpics':
        t[0].update(x=126.,y=342.);t[1].update(x=357.,y=87.5)
    if name=='emoji_status':
        # A locale may need earlier or later recognition on the live
        # grid. Keep its visible hold on the same frame as English.
        if round(t[3]['t']*60)!=418:t[3]['t']=418./60.
        t[3]['hold']=.585
        t[4]['y']=470.
    path=root/'review13-taps.json'
    write(path,events);return path

def pin(f):
    # The active profile contains a compact photo strip. Replace the red
    # marker only, leaving all pink bakery imagery at its original hue.
    area=f[542:1112,630:728]
    r,g,b=cv.split(area)
    red=np.int16(r)-np.int16(g)
    mask=np.uint8((r>135)&(red>33)&(np.int16(r)-np.int16(b)>25))
    contours=cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)[0]
    for c in contours:
        x,y,w,h=cv.boundingRect(c)
        if not (38<w<93 and 35<h<100 and abs(x+w/2.-48)<19 and cv.contourArea(c)>950):continue
        patch=area[max(0,y-4):y+h+5,max(0,x-4):x+w+5]
        rgb=patch.astype('f')
        alpha=np.clip((rgb[...,0]-rgb[...,1]-10.)/163.,0.,1.)
        target=np.float32([1,135,255])
        patch[:]=np.clip(rgb+(target-np.float32([249,68,75]))*alpha[...,None]+.5,0,255).astype('u1')

def shine(frame,i):
    # Apply the same 70-tick sweep, registered to the native status row at
    # device resolution to avoid blurring the surrounding context menu.
    if not 806<i<882:return
    readtime=script('review9/ios17/readtime.py')
    y,x=np.ogrid[487:582,294:754]
    xx=(x+.5)*1206./780;yy=(y+.5)*1206./780
    dx=np.maximum(np.abs(xx-810.)-257.,0.)
    dy=np.maximum(852.-yy,0.)
    ramp=readtime.ramp
    curve=ramp((97.-np.hypot(dx,dy))/3.)*ramp((899.-yy)/2.)
    axis=xx+(yy-822.)*.568
    x=np.interp(i,[810,820,825,830,835,840,845,850,855,860,865,870,876],
                    [55,112,126,143,164,192,226,269,311,347,374,397,421])
    cover=ramp((axis-x*3+12)/16)*ramp(((x+65)*3-axis+11)/16)
    sweep=(curve*cover*ramp((i-811)/7)*ramp((877-i)/5))[...,None]
    body=frame[507:557,369:686]
    weight=np.clip((215.-body[:,:,1].astype('f'))/155.,0.,1.)
    dark=cv.GaussianBlur(cv.dilate(weight,cv.getStructuringElement(cv.MORPH_ELLIPSE,(3,3))),(3,3),.4)
    body[:]=np.minimum(body,np.rint(247.*(1.-dark[...,None]*.56*ramp((i-806)/11)*ramp((882-i)/10)))).astype('u1')
    row=frame[487:582,294:754]
    row[:]=np.rint(row*(1.-sweep*np.float32([.191,.081,.184]))).astype('u1')

@lru_cache(None)
def gold():
    import sys,os
    os.environ.update(P=str(I/'project'),U=str(I/'raw'),F=str(I/'work'))
    sys.path.insert(0,str(R/'pipeline/review7/ios'))
    return script('review9/ios17/privacy.py')
def payment(f,i):
    for start in [695,846]:
        if start-10<=i<min(960,start+129):gold().flights(f,i-start)

def photos(stream):
    # Preserve the selected photo as rendered in its localized native sheet.
    # Remove the preset dialog and bridge into the preview at its real cadence.
    gallery=script('review13/motion/gallery.py')
    it=iter(stream)
    for i in range(157):yield next(it)
    back=next(it)
    yield back.copy()
    for i in range(158,276):next(it)
    sheet=next(it)
    up=lambda f:cv.resize(f,(1206,1809),interpolation=cv.INTER_CUBIC)
    big=up(sheet);plate=up(back)
    for i in range(158,178):
        render=gallery.lift_photos(plate,big,i)
        yield cv.resize(render,(780,1170),interpolation=cv.INTER_AREA)
    for i in range(178,239):yield sheet.copy()
    next(it);next(it)
    for i in range(279,310):
        live=next(it)
        yield live.copy()
    for i in range(270,310):yield live.copy()
    yield from it

def menu(stream,root):
    # Both states are captured using the real client menu component and its
    # own pressed-state material in an isolated simulator probe.
    path=I/'timer'/root.parent.name
    assert (path/'ok.json').exists(),path
    def plate(name):
        frame=cv.imread(str(name))[:1809]
        return cv.resize(cv.cvtColor(frame,cv.COLOR_BGR2RGB),(780,1170),interpolation=cv.INTER_AREA)
    card=plate(path/'idle.png');down=plate(path/'pressed.png')
    ground=plate(I/'timer/TimerProbe.app/Backdrop.png')
    ease=script('review13/motion/table.py').ease
    it=iter(stream)
    for j in range(447):yield next(it)
    shots=[next(it) for _ in range(447,534)]
    phase=root/'menu-phase.json'
    import json
    begin=json.loads(phase.read_text())['start'] if phase.exists() else 462
    # The simulator can begin a long press earlier in some locales. On
    # the approved English clock the 15 native pickup positions begin at
    # 465, and the press resolves at 503. Equalize only the idle interval
    # around the pickup. Never repeat or drop a position of the flight.
    from timer_motion import Notebook
    actor=Notebook()
    origin=465
    if not 458<=begin<=origin:
        raise ValueError(('Missed native status hold',begin))
    def sample(n):
        if n<origin:return shots[min(n,begin-1)-447].copy()
        if n<origin+18:return shots[begin+n-origin-447].copy()
        if n<503:
            idx=round((begin+18)+(n-origin-18)*(503-begin-18)/(503-origin-18))
            return shots[idx-447].copy()
        return shots[n-447]
    picker=shots[begin-447].copy()
    # At pickup the selected cell becomes empty. Use the exposed cell
    # from the same recording so a second duck cannot linger in the grid.
    empty=shots[begin+4-447][710:785,482:561].astype('f')
    adj=picker[782:785,482:561].astype('f').mean((0,1))-empty[-3:].mean((0,1))
    picker[710:785,482:561]=np.clip(np.rint(empty+adj),0,255)
    down[:865]=card[:865]
    down[959:]=card[959:]
    def match(f,layer,y,stop):
        # Match the low-frequency material to the live screen by column.
        # The gap under the notebook is shorter than a blur radius.
        # A direct splice here gives the appearance of a clipped shadow.
        error=f[y:y+4].astype('f').mean(0)-layer[y:y+4].astype('f').mean(0)
        error=cv.GaussianBlur(error[None],(33,1),7.)
        t=np.float32(ease(np.arange(stop-y)[:,None,None]/float(stop-y)))
        layer[y:stop]=np.rint(np.clip(layer[y:stop]+error*(1.-t),0,255))
    for index in range(447,534):
        f=sample(index)
        j=index-origin+462
        if 466<=j<476:
            p=ease((j-465.)/11.);k=ease((j-465.)/9.)
            h=581
            yy,xx=np.ogrid[h:1170,:780]
            matte=actor.mask(f,j-462,h)
            # The original background is still in motion. Measure the
            # live fade outside both the duck and the native popup.
            sides=np.r_[:104,676:780]
            start=picker[h:,sides].astype('f')
            delta=ground[h:,sides].astype('f')-start
            proj=(f[h:,sides].astype('f')-start)*delta
            fade=float(np.clip(proj.sum()/max(1.,(delta*delta).sum()),0.,1.))
            base=cv.addWeighted(picker[h:],1.-fade,ground[h:],fade,0.)
            width=.67+.33*k+.038*np.sin(np.pi*p)
            top=(948.+70.*(1.-p))*780/1206.
            m=np.float32([[width,0.,390.*(1-width)],[0.,width,top-h-613.*width]])
            layer=cv.warpAffine(card,m,(780,1170-h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
            weight=ease((264*width-np.abs(xx-390.))/17.)*ease((yy-top+8.)/7.)*ease((top+442.*width-yy)/11.)*k
            base=cv.blendLinear(base,layer,np.float32(1.-weight),np.float32(weight))
            edge=np.float32((1.-matte)*ease((yy-h)/19.))
            f[h:]=cv.blendLinear(f[h:],base,1.-edge,edge)
        elif j>=476 and index<=505:
            layer=(down if index>=503 else card).copy()
            match(f,layer,584,663)
            edge=np.broadcast_to(np.float32(ease(np.arange(21)[:,None]/20.)),(21,780))
            f[582:603]=cv.blendLinear(f[582:603],layer[582:603],1.-edge,edge)
            f[603:]=layer[603:]
        elif 506<=index<=529:
            # Defocus the pressed row before resolving the settings text.
            t=ease((index-505.)/11.)
            turn=ease((index-505.)/7.)
            focus=ease((index-509.)/8.)
            def blur(img,r):
                if r<.19:return img
                w=img.shape[1];h=img.shape[0]
                small=cv.resize(img,(w//4,h//4),interpolation=cv.INTER_AREA)
                return cv.resize(cv.GaussianBlur(small,(0,0),r/4.),(w,h),interpolation=cv.INTER_LINEAR)
            old=down[563:].copy();new=shots[532-447][563:]
            old[:23]=old[23:24]
            m=cv.getRotationMatrix2D((390.,271.),0.,1.-.078*t)
            old=cv.warpAffine(old,m,(780,len(old)),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
            lower=cv.addWeighted(blur(old,15.5*turn),1.-t,blur(new,(1.-focus)**1.55*23.),t,0.)
            edge=np.float32(ease(np.arange(len(lower))[:,None]/42.)*ease((index-504.)/2.))
            edge=np.broadcast_to(edge,lower.shape[:2])
            f[563:]=cv.blendLinear(f[563:],lower,1.-edge,edge)
        yield f
    yield from it

def article(stream):
    """Track the first actual header rule, then uncover localized table cells through the original lens."""
    from scroll_timing import article_scroll
    it=iter(article_scroll(stream))
    ease=script('review13/motion/table.py').ease
    for j in range(365):
        f=next(it)
        if j==299:bar=f[1015:].copy()
        yield f
    seq=[next(it) for j in range(365,402)]
    def line(f):
        band=f[290:1020,52:728]
        grey=cv.cvtColor(band,cv.COLOR_RGB2GRAY)
        rows=np.where(((grey>224)&(grey<247)&(band.max(2)-band.min(2)<5)).mean(1)>.71)[0]
        return 290+int(rows[0]) if len(rows) else 1098
    settled=seq[35];floor=line(settled)
    if not 312<floor<940:raise ValueError(('No localized article rule',floor))
    source=settled[floor:1000,31:749].copy()
    h,w=source.shape[:2]
    bg=settled[max(0,floor-8),8]
    for t,f in enumerate(seq):
        if t>=36:yield f;continue
        top=max(floor+(35-t)*13,line(f))
        f[max(0,top-4):1019]=bg
        f[1015:]=bar
        u=min(1.,t/35.)
        win=34.+(w-34.)*(1.-(1.-u)**2.7*(1.+1.52*u))
        ht=34.+(h-34.)*(1.-(1.-u)**3.15*(1.+1.31*u))
        r=min(win/2.,ht/2.,15.5+94.*(1.-ease((t-11.)/23.)))
        cy=1115.-212.*(1.-(1.-u)**3.8)+(floor+h*.5-903.)*u**5.5
        lo=max(0,int(cy-ht/2.)-62);hi=min(1170,int(cy+ht/2.)+62)
        yy,xx=np.ogrid[lo:hi,:780]
        dx,dy=xx.astype('f')-389.5,yy.astype('f')+.5-cy
        x,y=dx*(2./win),dy*(2./ht)
        d=np.hypot(np.maximum(abs(dx)+r-win/2.,0.),np.maximum(abs(dy)+r-ht/2.,0.))-r
        power=1.-ease((t-12.)/23.)
        sx=w*.5+141.*power+dx*(1.-power*(.22+.14*x**4-.165*y*y))
        sy=h*.5-22.*power+dy*(1.-power*(.11+.135*y**4-.138*x*x))
        sy-=max(0.,h/2.-22.*power-ht*.5*(1.-.245*power)-8.)*ease((t-6.)/8.)*np.maximum(0.,-y)**1.4
        lens=cv.remap(source,np.float32(sx-.5),np.float32(sy-.5),cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        base=f[lo:hi]
        if t<28:
            edge=np.float32(np.clip(1.-abs(d)/17.,0.,1.)*ease(t/8.)*(1.-ease((t-19.)/9.)))
            cv.blendLinear(base,cv.GaussianBlur(base,(31,31),4.5),1.-edge,edge,base)
            cv.blendLinear(lens,cv.GaussianBlur(lens,(17,17),2.6),1.-edge*.73,edge*.73,lens)
        shade=.139*ease(t/6.)*(1.-ease((t-23.)/12.))
        shadow=1.-shade*np.exp(-np.square(np.maximum(0.,d)/23.))
        alpha=np.float32(ease(t/3.)*np.clip(.5-d,0.,1.))
        cv.blendLinear(lens,np.uint8(np.rint(base*shadow[...,None])),alpha,1.-alpha,base)
        weight=np.broadcast_to(ease(np.arange(len(bar),dtype='f')[:,None]/60.),bar.shape[:2]).copy()
        cv.blendLinear(bar,f[1015:],weight,1.-weight,f[1015:])
        yield f
    yield from it
