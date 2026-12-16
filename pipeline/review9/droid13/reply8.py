"""Keep the typed draft, two bubbles, and bakery's genuine inline emoji aligned."""
import cv2 as cv
import numpy as np
from rlottie_python import LottieAnimation
from android_render import Edit as Legacy
from emoji8 import assets
from edits import ease,mix


def recipe(e):
    night=e.key=='away_message'
    x=389 if night else 436
    name='moon' if night else 'cake'
    tgs=LottieAnimation.from_tgs(str(assets(e)/'review8'/(name+'.tgs')))
    image=tgs.render_pillow_frame(0,width=172,height=172)
    rgba=cv.resize(np.asarray(image),(42,42),interpolation=cv.INTER_AREA)
    e.inline_tgs=rgba
    e.inline_x=x
    e.inline_template=e.still(156)[959:996,x-19:x+19].copy()
    e.inline_ground=np.median(e.still(156)[961:964,x-18:x-6],axis=(0,1))
    e.split=241 if night else 239
    e.out_x=423 if night else 416
    e.in_w=436 if night else 501
    # The wallpaper and system bar do not move in either empty chat.
    # Keep the glyphs sharp, including the dark-mode minute separator.
    from glass8 import status
    ground=e.still(0)
    status(e,ground,light=night)
    alpha=e.system_matte
    e.system_matte=alpha*np.clip((alpha-.033)/.052,0.,1.)
    e.bakery_bar=status(e,ground,light=night)[:110].copy()


def symbol(e,f):
    x=e.inline_x
    # The mailbox message approaches from under the composer. Register
    # against the native inline image itself so the surrounding ink stays put.
    crop=f[942:1067,x-19:x+19]
    ref=e.inline_template[:21]
    score=cv.matchTemplate(crop,ref,cv.TM_CCOEFF_NORMED).ravel()
    y=int(score.argmax())+961
    if score.max()<.91:return f
    b=min(1067,y+21)
    design=e.inline_tgs[:b-y+21].astype('f')
    rgb=design[:,:,:3]
    matte=design[:,:,3:]/255.
    out=f.copy()
    out[y-21:b,x-21:x+21]=np.uint8(.5+e.inline_ground+(rgb-e.inline_ground)*matte)
    return out


def split(e,i,f):
    # Remove only the original chat bubble pixels from the accelerated
    # return. Preserve the moving empty-chat sticker, date and input box.
    t=(i-e.split)/14.
    shift=ease(t)
    if i==e.split:
        clear=e.still(0).copy()
        clear[:918]=e.still(114)[:918]
        e.clear=clear
        e.bubbles=symbol(e,e.still(156))
    if i==e.split:return e.bubbles.copy()
    if t>=1.:return f
    out=f.copy()
    def move(x,y,r,b,direction):
        clean=e.clear[y:b]
        shot=e.bubbles[y:b]
        dest=out[y:b]
        if direction<0:
            dest[:,:r]=clean[:,:r]
        else:
            # The native bubble leaves to the right. Release the bottom of
            # the warm-up card as soon as the native bubble has passed it.
            d=cv.absdiff(dest[36:51],clean[36:51]).max(2)
            ix=np.flatnonzero(np.mean(d>.4*60.,0)>.48)
            current=ix[ix>=x]
            if current.size:dest[:,max(x,int(current[0])-6):]=clean[:,max(x,int(current[0])-6):]
        diff=cv.absdiff(shot[:,x:r],clean[:,x:r]).max(2)
        mask=np.float32(diff>10)
        mask=cv.dilate(mask,np.ones((3,3),np.uint8))
        tile=shot[:,x:r].copy()
        dx=x+direction*shift*(r if direction<0 else 780.-x)
        mat=np.float32([[1.,0.,dx],[0.,1.,0.]])
        alpha=cv.warpAffine(mask,mat,(780,b-y))
        layer=cv.warpAffine(tile,mat,(780,b-y),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        if 0.07<t<.94:
            sigma=.59*np.sin(t*np.pi)
            if sigma>.23:layer=cv.GaussianBlur(layer,(5,1),sigma)
        dest[:]=np.uint8(.5+dest+(layer.astype('f')-dest)*alpha[:,:,None])
    move(e.out_x,866,780,940,1)
    move(0,942,e.in_w,1054,-1)
    return out


def apply(e,i,f):
    if not hasattr(e,'inline_x'):recipe(e)
    if 117<=i<=144:
        import delivery8
        out=delivery8.arrive(e,i,f)
    elif 145<=i<e.split:out=symbol(e,f)
    elif e.split<=i<=e.split+14:out=split(e,i,f)
    elif (91<=i<=101 and e.key=="greeting_message") or (92<=i<=102 and e.key=="away_message"):out=sent(e,i,f)
    else:out=Legacy.__call__(e,i,f)
    out=out.copy()
    out[:110]=e.bakery_bar
    return out


def sent(e,i,f):
    # The two captured drafts and the eventual chat bubbles use the same
    # letter spacing. Move those original glyphs first, grow the fill around
    # them and expose the timestamp once the bubble clears the input field.
    night=e.key=='away_message'
    j=i-(91 if night else 90)
    if not 1<=j<=11:return f
    card=e.still(116)
    base=e.still(0)
    draft=e.still(90 if night else 89)
    x0=425 if night else 417
    y0=980
    tile=card[y0:1052,x0:770].copy()
    h,w=tile.shape[:2]
    out=f.copy()
    out[895:]=base[895:]
    out[895:980]=mix(base[895:980],card[895:980],ease((j-2.)/9.))
    cue=out[1085:1132,94:297]
    clear=np.broadcast_to(base[1085:1132,337:338],cue.shape)
    cue[:]=mix(clear,cue,ease((j-5.)/5.))
    out[1054:,547:]=mix(draft[1054:,547:],base[1054:,547:],ease((j-6.)/2.))
    u=j/15.
    p=(1.-(1.-u)**3*(1.+1.8*u))*(.22+.78*ease(j/7.5))
    x=round(87.+(x0-87.)*p)
    y=round(1074.-94.*ease(j/13.)-5.*np.sin(np.pi*j/16.))
    yy,xx=np.ogrid[:h,:w]
    r=31.8
    dx=np.maximum(r-np.minimum(xx-3.,w-xx-11.65),0.)
    dy=np.maximum(r-np.minimum(yy-1.35,h-yy-2.52),0.)
    shape=np.clip(r+.5-np.hypot(dx,dy),0.,1.).astype('f')[:,:,None]
    field=out[y:y+h,x:x+w]
    # The source tick/check marks are drawn on a flat native fill.
    start=232 if night else 239
    stamp=tile[32:59,start:start+92]
    clean=np.broadcast_to(tile[32:59,start:start+1],stamp.shape)
    stamp[:]=mix(clean,stamp,ease((j-4.)/7.))
    fill=ease(j/5.)
    surface=field.astype('f')+(tile.astype('f')-field)*fill
    if fill<1.:
        ink=tile[15:56,17:start,1:2].astype('f')
        matte=np.clip((ink-109.)/146. if night else 1.-ink/255.,0.,1.)
        # Retain the original text edges at every step of the colour ramp.
        typed=surface[15:56,17:start]
        under=field[15:56,17:start]
        typed[:]+=(1.-fill)*(255.*float(night)-under)*matte
    field[:]=np.clip(.5+field+(surface-field)*shape,0.,255.).astype('u1')
    return out
