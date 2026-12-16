"""Lift each selected TGS above its receding Android palette and hold the live blur."""
import cv2 as cv
import numpy as np
from rlottie_python import LottieAnimation
from edits import ease,mix
from emoji8 import assets
from status8 import defocus


# Centers and widths measured from the live launch animations in display pixels.
DUCK=((294,229,65),(289,231,65),(280,234,65),(270,239,65),(258,246,65),
      (248,254,65),(238,264,64),(229,276,64),(220,291,63),(212,307,62),
      (202,332,60),(192,363,58),(183,396,57),(176,432,56),(171,461,55))
PUG=((575,230,210),(572,233,211),(567,241,213),(561,253,215),
     (553,268,218),(545,287,221),(537,309,224),(528,332,227),
     (518,357,230),(507,383,233),(496,409,236),(486,436,239),(476,464,242))
PUG_POSES=(64,67,72,76,78,80,82,84,86,87,88,89,90)


def init(e,first):
    rel='packsnight/DuckEmoji/04-duck.tgs' if first else 'packs6/FredThePug/16_🎉.tgs'
    e.lift=LottieAnimation.from_tgs(str(assets(e)/rel))
    grid=e.still(341 if first else 791)[:699].copy()
    if first:
        # Reveal the cell occupied by the chosen duck, preserving the pink
        # gradient on the panel. The source TGS travels along its own path.
        t=np.linspace(0.,1.,66)[None,:,None]
        grid[201:263,262:328]=np.uint8(.5+
            grid[201:263,261:262]*(1.-t)+grid[201:263,328:329]*t)
        chat=e.still(350)[:699].copy()
        # At the first clean UI tick the reaction is already over the heart.
        # Take that part of the underlying sticker from its next clean pose.
        yy,xx=np.ogrid[218:351,118:316]
        cover=ease((78.-np.hypot(xx-220.,yy-291.))/35.)[:,:,None]
        section=chat[218:351,118:316]
        donor=e.still(355)[204:337,118:316]
        section[:]=np.uint8(.5+section+(donor.astype('f')-section)*cover)
    else:
        # The long-press preview still covers its own cell on the last tick.
        # Take those cells from the final unobscured rail, prior to the press.
        grid[125:343,466:711]=e.still(717)[125:343,466:711]
        chat=e.still(804)[:699].copy()
        # Complete the body from the client before the second long press.
        chat[316:589,352:634]=e.still(494)[316:589,352:634]
    e.grid_top=grid
    e.launch_chat=chat


def animate(e,out,x,y,size,phase,a=1.,sigma=0.):
    pic=e.lift.render_pillow_frame(phase,width=2*size,height=2*size)
    layer=cv.resize(np.asarray(pic),(size,size),interpolation=cv.INTER_AREA)
    if sigma>.25:layer=cv.GaussianBlur(layer,(0,0),sigma)
    x-=size//2
    y-=size//2
    region=out[y:y+size,x:x+size]
    alpha=layer[:,:,3:]*(a/255.)
    region[:]=np.uint8(.5+region+(layer[:,:,:3].astype('f')-region)*alpha)


def apply(e,i,f):
    first=i<500
    j=i-(342 if first else 792)
    if j==0:init(e,first)
    out=f.copy()
    if j<9 or not first:
        t=j+1.
        chat=e.launch_chat.copy()
        if first and j==8:
            chat=e.still(350)[:699]
        if first and j<8:
            # Match the displacement of Maria's row as the chip expands.
            delta=(52,48,42,34,26,18,11,5)[j]
            top=cv.resize(chat[201:259],(780,58+delta),interpolation=cv.INTER_CUBIC)
            chat[259+delta:]=chat[259:699-delta].copy()
            chat[201:259+delta]=top
        # The panel loses its ink before the UI underneath regains focus.
        # This avoids both sets of labels being legible on the same frame.
        opacity=1.-ease(t/7.)
        focus=ease((t-4.)/5.)
        level=.84+.16*ease(t/9.)
        chat=cv.convertScaleAbs(chat,alpha=level)
        if focus<1.:
            chat=mix(defocus(chat,18.*(1.-focus)),chat,focus**2)
        grid=e.grid_top
        if opacity>.001:
            grid=defocus(grid,4.*ease((t-2.)/5.))
            chat=mix(chat,grid,opacity)
        y,x=np.ogrid[:699,:780]
        edge=669. if first else 698.
        matte=ease((edge-y)/24.)*ease((y-41.)/19.)*ease((674.-x)/40.)
        if not first:
            # The enlarged preview extends just beyond the picker.
            matte=np.maximum(matte,ease((715.-x)/25.)*ease((y-95.)/27.)*ease((384.-y)/34.)*ease((x-430.)/30.))
        area=out[:699]
        area[:]=np.uint8(.5+area+(chat.astype('f')-area)*matte[:,:,None])
    if first:
        animate(e,out,*DUCK[j],117+j,1.-ease((j-10.)/5.))
    else:
        animate(e,out,*PUG[j],PUG_POSES[j],sigma=.54+.46*ease((j-8.)/4.))
    return out
