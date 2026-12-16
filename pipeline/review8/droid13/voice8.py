"""Shared transcription cue and the supplied thumb burst on the live voice chat."""
import os
from pathlib import Path
import sys
import cv2 as cv
import numpy as np
from glass8 import status
from edits import ease
root=Path(os.environ['ANDROID_PROJECT'])
sys.path.insert(0,str(root/'pipeline/review8/studio'))
from voice3d import overlay


def button(e,i,out):
    # Remove the small violet A and arrow only while the same symbol
    # is airborne. Keep the native button, waveform and time intact.
    area=out[938:971,373:420]
    bg=np.median(area[:3].reshape(-1,3),0)
    amount=ease((i-76.)/6.)*ease((138.-i)/6.)
    depth=(area[:,:,2].astype('f')-area[:,:,1])
    mask=cv.dilate(np.float32(depth>24.),np.ones((3,3),'u1'))
    area[:]=np.uint8(.5+area+(bg-area)*(amount*mask[:,:,None]))
    overlay(out,i,root/'.local/review8/studio/voice',(204.3,492.),dx=23.,dy=-56.,width=147.,start=76,rgb=True)


def burst(e,i,out):
    # Same 0.342 time base as iOS. Sample the unmodified 180-frame
    # "SUPER" animation, including its existing skin tones and particles.
    path=root/'.local/review8/droid13/pre/thumb-burst'/f'{i-550:03}.png'
    image=cv.imread(str(path),cv.IMREAD_UNCHANGED)
    if image is None:raise FileNotFoundError(path)
    tile=cv.cvtColor(image,cv.COLOR_BGRA2RGBA).astype('f')
    size=tile.shape[0]
    x,y=184,801
    h=min(size,1170-y)
    area=out[y:y+h,x:x+size]
    opacity=ease((i-550.)/4.)*ease((594.-i)/10.)
    alpha=tile[:h,:,3:]*(opacity/255.)
    area[:]=np.uint8(.5+area+(tile[:h,:,:3]-area)*alpha)


def apply(e,i,f):
    out=status(e,f)
    if i<=174:recording(e,i,out)
    if 198<=i<=205:transcript(e,i,out)
    if 300<=i<=310:record_timer(e,i,out)
    if 76<=i<=138:button(e,i,out)
    if 550<=i<=594:burst(e,i,out)
    return out


def recording(e,i,out):
    # Android briefly reverts to "online" between the first and second
    # recordings. Continue the captured pulse, matched to the entry/exit
    # phase of the live icon. Both states are on the same settled glass.
    area=out[159:195,208:578]
    if i==76:
        e.pulses=[f[159:195,208:578].copy() for f in e.src.frames(e.geo.crop,128,8)]
    if 76<=i<84:
        area[:]=e.pulses[i-76]
        return
    # Exchange the baseline on consecutive frames. No simultaneous letters
    # from two strings, and no opacity change to the avatar or title.
    t=i-(6.5 if i<60 else 168.5)
    if abs(t)>5.:return
    phase=.12+.88*ease((abs(t)-.3)/5.)
    y=np.linspace(0.,1.,len(area),dtype='f')[:,None,None]
    ground=area[:1]*(1.-y)+area[-1:]*y
    ink=(area-ground)*ease(12.*y)*ease(12.*(1.-y))
    shift=np.float32([[1.,0.,0.],[0.,1.,np.sign(t)*2.35*(1.-phase)]])
    layer=cv.warpAffine(ink,shift,(area.shape[1],area.shape[0]),flags=cv.INTER_CUBIC)
    area[:]=np.clip(.5+ground+phase*layer,0.,255.).astype('u1')


def transcript(e,i,out):
    # The first line is wider than its bubble for several ticks. Keep
    # the time in its own measured corner. Expose the end of the line
    # once it has cleared the baseline of the timestamp.
    width=(489,514,536,555,571,584,596,605)[i-198]
    y=(1025,1014,1004,996,989,982,978,974)[i-198]
    clean=e.still(197)[y:1044,380:464].copy()
    clean[:max(0,1011-y)]=255
    crop=out[y:1044,35:width]
    target=np.full_like(crop,255)
    safe=np.ones(crop.shape[:2],'f')
    safe[:,-84:]=(clean.min(-1)>225)
    safe[1014-y:1036-y,-81:-17]=1.
    target[:,-84:]=clean
    x=np.arange(35,width,dtype='f')
    late=ease((x-249.)/179.)
    coverage=ease((i-198.)/4.)*(1.-late)+ease((i-202.)/4.)*late
    fade=1.-ease((np.arange(y,1044,dtype="f")[:,None]-1025.)/17.)*(1.-ease((i-202.)/4.))
    coverage=coverage*fade
    crop[:]=np.uint8(.5+crop+(target.astype('f')-crop)*((1.-coverage)*safe)[:,:,None])


def record_timer(e,i,out):
    # Move the hint out before bringing the actual timer in. Its final
    # zero is the same zero glyph as the seconds digit on the native readout.
    field=out[1083:1140,36:299]
    ground=field[:2].mean(0).astype('f')
    if i<=302:
        k=ease((303.-i)/4.)
        field[:]=np.uint8(.5+ground+(field-ground)*k)
        return
    if i==303:
        template=e.still(313)[1083:1140].copy().astype('f')
        clean=template[:2].mean(0)
        e.counter=template[:,102:182]-clean[102:182]
        e.dot=template[:,39:93]-clean[39:93]
    p=ease((i-302.)/8.)
    q=ease((i-302.)/6.)
    counter=e.counter.copy()
    if i<308:counter[:,62:78]=counter[:,26:42]
    dx=round(30.*(1.-p))+66
    plate=np.broadcast_to(ground,field.shape).copy()
    plate[:,dx:dx+80]+=counter*p
    plate[:,3:57]+=e.dot*q
    field[:]=np.clip(.5+plate,0.,255.).astype('u1')
