"""Register native review effects to localized Android exposures."""
from stage import *
import cv2 as cv,numpy as np
from functools import lru_cache
S=780./402.
def ease(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)
def prepare(e):
    if e.key=='todo':
        e.taps[1]['y']-=5./S
    elif e.key=='infinite_reactions':
        # At both selections the picker is already clear of the camera.
        # Keep the press on its cell as the foreground emoji takes off.
        e.taps[2]['y']+=48./S
        e.taps[-1]['y']+=48./S
    elif e.key=='wallpapers':
        import wallpaper_presets
        wallpaper_presets.taps(e)
    elif e.key=='message_privacy_legacy':
        for tap,x in zip(e.taps,(146.,70.,356.)):tap['x']=402.-x if e.rtl else x
    elif e.key=='message_privacy':
        for t,x in zip(e.taps,(356.,356.,214.,353.,None,353.)):
            if x is None or t.get('kind')=='drag':continue
            if t['t']<5. and e.rtl:x=402.-x
            t['x']=x
        import payment14
        payment14.prepare(e)
    elif e.key=='gifts':
        e.taps.insert(3,dict(t=464./60.,x=201.,y=567.,kind='tap'))
        import gift14
        for frame,x in zip((737,826),gift14.prepare_collections(e)):
            e.taps.append(dict(t=frame/60.,x=x/S,y=476/S,kind='tap'))

def apply(e,i,f):
    return globals()[e.key](e,i,f)

def task_sticker(e,i,f):
    # A burst of gallery I/O can repeat the last native Lottie frame.
    # Reuse just the sticker changes from the clean Android capture after
    # confirming the same pose at f24. Nothing here touches the caption.
    if not 24<=i<=55:return f
    if not hasattr(e,'horn'):
        e.horn={}
        e.task_header=float(f[147:171,152:452,0].mean())
        film=cv.VideoCapture(str(reference('todo')),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
        film.set(1,24)
        try:
            for k in range(24,36):
                ok,p=film.read()
                if not ok:break
                img=p[:,:,::-1].copy()
                if k==24:
                    ref=img[586:907,137:502,1]
                    result=cv.matchTemplate(f[464:1016,112:532,1],ref,cv.TM_CCOEFF_NORMED)
                    y,x=np.unravel_index(result.argmax(),result.shape)
                    dy,dx=int(y)-122,int(x)-25
                    print('CHECKLIST STICKER',e.code,dy,dx,round(float(result.max()),3),flush=True)
                    if result.max()<.92 or abs(dx)>6 or abs(dy)>80:break
                    continue
                top=567
                # Original gallery enters at y916,754,626; do not copy
                # any of its material into a translated UI.
                low=(915,753,625)[k-33] if k>=33 else 938
                e.horn[k]=(slice(top+dy,low+dy),slice(118+dx,520+dx),img[top:low,118:520].copy())
        finally:film.release()
    # The live dimmer starts when the gallery thumbnails finish
    # preloading. Tie it to the original sheet curve in r8todo, using
    # the luminosity of this translated header as the exposure meter.
    if i>=30:
        ratio=(223,217,211,207,200,197,193,191,187,186,184,182,181,180)[min(i-30,13)]/225.
        actual=float(f[147:171,152:452,0].mean())
        goal=e.task_header*ratio
        if actual>150 and abs(actual-goal)>1.5:
            cv.convertScaleAbs(f,dst=f,alpha=goal/actual)
    if i not in e.horn:return f
    rows,cols,sample=e.horn[i]
    patch=f[rows,cols]
    diff=np.max(cv.absdiff(sample,patch),axis=2)
    if .006<(diff>55.).mean()<.48:
        mask=cv.dilate(np.float32(diff>42.),np.ones((5,5),'u1'))
        weight=cv.GaussianBlur(mask,(5,5),.8)[...,None]
        patch[:]=np.uint8(.5+patch+(sample.astype('f')-patch)*weight)
    return f

def task_footer(e,i,f):
    # Inserting a task may hold the Add Task button still while the
    # localized text is already rolling in. Place the filmed action row
    # below the text using the same easing for each newly allocated line.
    if not 157<=i<=213:return f
    if not hasattr(e,'task_anchor'):
        base=e.still(149)
        end=e.still(217)
        x0,x1=(255,746) if e.rtl else (33,526)
        ref=base[708:753,x0:x1,1].copy()
        m=cv.matchTemplate(end[628:,x0:x1,1],ref,cv.TM_CCOEFF_NORMED)
        height=int(m.argmax())+628-708
        e.task_anchor=(base,ref,x0,x1,height) if 350<height<415 and m.max()>.78 else None
        print('CHECKLIST ROW',e.code,height,round(float(m.max()),3),flush=True)
    if e.task_anchor is None:return f
    base,ref,x0,x1,height=e.task_anchor
    score=cv.matchTemplate(f[663:,x0:x1,1],ref,cv.TM_CCOEFF_NORMED)
    actual=int(score.argmax())+663-708
    if not -1<=actual<=height+6 or score.max()<.78:return f
    progress=[np.clip((i-161.-j*12.)/13.,0.,1.)for j in range(4)]
    desired=round(height*sum(1.-(1.-p)**2.5 for p in progress)/4.)
    delta=desired-actual
    if delta==0 or abs(delta)>60:return f
    src=683+actual
    dst=683+desired
    # Keep the Android text and check count from the current exposure.
    # If part of Settings is uncovered, use only the rows hidden below
    # this exposure in the existing localized Settings block.
    n=1170-max(src,dst)
    out=f.copy()
    out[dst:dst+n]=f[src:src+n]
    if dst>src:out[src:dst]=base[691:692]
    if dst+n<1170:out[dst+n:]=base[1170-actual:1170-desired]
    return out

def today_bounds(frame):
    # White letters over a dark rose capsule centered on the wallpaper.
    # Language changes both the width and the preceding chat layout.
    mask = np.uint8(frame[245:449, 245:535, 0] < 165)
    contours, _ = cv.findContours(mask, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)
    boxes = [(y+245, w) for x, y, w, h in map(cv.boundingRect, contours)
             if 55 <= w <= 252 and 40 <= h <= 47 and abs(x+w/2-145) < 2]
    if len(boxes) != 1:
        raise ValueError(('Today capsule', boxes))
    return boxes[0]


def todo(e,i,f):
    import panels,r8todo,services
    if not hasattr(e,'checklist'):
        panels.install_checklist()
        e.checklist=True
    frame=task_footer(e,i,task_sticker(e,i,f))
    if i<=38 or i>=562:
        if not hasattr(e,'today'):
            e.today=today_bounds(e.still(0))
        y,w=e.today
        # Tint the divider before laying the gallery over it. At f38 the
        # gallery edge already intersects some of the translated labels.
        gain=float(np.percentile(frame[y:y+43,390-w//2:390+w//2,1],98)/255.) if 30<=i<=38 else 1.
        strength=1. if i<=38 else services.smooth((i-562.)/22.)
        services.chip(frame,y,w,gain=gain,strength=strength,particles=562<=i<=586)
    frame=r8todo.fix(e,i,frame)
    if i>=266:
        from android_ink import protect
        protect(frame, light=False)
    from service14 import checklist, finish_particles
    return finish_particles(e,checklist(frame,i),i)

def wallpapers(e,i,f):
    import r8walls as native
    if not hasattr(e,'wall'):
        from importlib.util import spec_from_file_location,module_from_spec
        spec=spec_from_file_location('gallery_lift',PIPE/'review13/motion/gallery.py')
        e.wall=module_from_spec(spec)
        spec.loader.exec_module(e.wall)
    import gallery14
    native.preview=gallery14.preview
    import wallpaper_presets as wp
    if i<=wp.GALLERY:
        from android_ink import protect
        return protect(f,light=False) if i<98 else wp.enter(e,i,f)
    if i<wp.SETTLED:
        return gallery14.lift_gallery(e, i)
    if i<=wp.PHOTO:return native.gallery(e).copy()
    if i<298:return native.present(e,i)
    return gallery14.finish(e,i,f)

def message_privacy(e,i,f):
    import r8stars
    if not hasattr(e,'pay_config'):
        e.pay_config=True
        # R8 had a specific list of stale Lottie uploads. The new display
        # cadence is live and must keep its own TGS pose and geometry.
        r8stars.sticker=lambda *a:None
    import payment14
    if 91<=i<=130:f=payment14.animate_lock(e,i,f)
    if 239<=i<415:f=payment14.price_star(f)
    if 838<=i<=989:f=payment14.empty_composer(e,i,f)
    if 586<=i<=685:
        e.prefetch([530,584,600,674,686,825])
        return payment14.draw(e,i,f)
    return r8stars.fix(e,i,f, service=payment14.service_glass)

def message_privacy_legacy(e,i,f):
    # Review 13 uses two independent faces of the same perspective flip.
    # Each one is sampled from this language's actual AVD cut.
    import cuts
    if not hasattr(e,'legacy_source'):
        @lru_cache(maxsize=4)
        def legacy_source(idx):
            return cv.copyMakeBorder(e.still((379,436,436,0)[idx]),0,570,0,0,cv.BORDER_REPLICATE)
        e.legacy_source=legacy_source
    if i<380:
        if not hasattr(e,'legacy_clock'):e.legacy_clock=e.still(0)[:73].copy()
        f[:73]=e.legacy_clock
    from glide14 import register
    f=register(e,i,f,[(150,232)])
    return cuts.Edit.legacy(e,i,f)

def emoji_status(e,i,f):
    import status14
    return status14.apply(e,i,f)

def rich_formatting(e,i,f):
    import article14
    return article14.draw(e,i,f)

def gifts(e,i,f):
    from gift14 import Gift
    if not hasattr(e,'gift'):e.gift=Gift(e)
    return e.gift.draw(i,f)


@lru_cache(maxsize=1)
def tag_clock():
    # Android has a separate polish.py. Limit the search path to this import.
    sys.path.insert(0,str(PIPE/'localize14/polish'))
    try:
        import tagclock
        return tagclock
    finally:
        sys.path.pop(0)


def saved_tags(e,i,f):
    if 59<=i<127:
        if not hasattr(e,'tag_entry'):
            e.tag_entry=tag_clock().Entrance(e)
            e.note+=' EN entrance clock, registered opening on native chat and status layers.'
        f=e.tag_entry.draw(i,f)
        if i==126:del e.tag_entry
    if 134<=i<207:
        if not hasattr(e,'checkmark'):
            from tag_sticker import Checkmark
            e.checkmark=Checkmark(e)
            e.note+=' Telegram TGS checkmark synchronized with the menu.'
        f=e.checkmark.draw(i,f)
    if 565<=i<=598:
        if not hasattr(e,'tag_return'):
            e.tag_return=tag_clock().Dismissal(e)
            if e.tag_return.use:e.note+=' Return synchronized to English.'
        f=e.tag_return.draw(i,f)
    # Keep the native localized markdown and popup. Stabilize the status
    # glyphs while the list leaves. The search strip is handled in delivery.
    if i<59:
        if not hasattr(e,'list_status'):e.list_status=f[:76].copy()
        f[:76]=e.list_status
    if 213<=i<=224:
        if not hasattr(e,'tag_menu'):
            e.tag_menu=tag_clock().MenuExit(e)
            e.note+=' Menu glass registered to the recorded cards and moving checkmark.'
        return e.tag_menu.draw(i,f)
    return f


def infinite_reactions(e,i,f):
    # Preserve the live size and text wrapping of the selected message. In
    # particular the whole picker and its emoji remain native, so dynamic
    # spacing from long localized rows is never clipped by a fixed mask.
    import reaction14
    from android_ink import protect
    f=reaction14.draw(e,i,f)
    import reaction_glass
    f=reaction_glass.draw(e,i,f)
    if not (118<=i<=353 or 621<=i<=810):
        return protect(f, light=False)
    return f

def translations(e,i,f):
    # The stock header already renders the moving history underneath. Only
    # register the localized label between languages and keep the same chips.
    import translate_title
    from channel_push import apply as register_push
    from glide14 import register
    f=register(e,i,f,[(0,96),(164,213),(263,288)])
    f=register_push(e,i,f)
    translate_title.title(e,i,f)
    from android_ink import protect
    return protect(f, light=True)
