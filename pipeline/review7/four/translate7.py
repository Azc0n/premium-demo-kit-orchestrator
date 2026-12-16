"""Reduce fast per-pixel dust in the simulator's translating paragraphs.

Keep native subviews, loading timing, moving quotes, bubble boundaries and the
sticker. Transition from crisp original glyphs to soft animated lines and back.
"""
import cv2 as cv,numpy as np
cv.setNumThreads(1)

def ease(x):
    t=np.clip(x,0,1)
    return t*t*(3.-2.*t)

def plan(e):
    e.extra=['--start-frame','28']
    e.n=361
    a=e.taps['taps'][0]
    a['t']=34/60
    e.taps['taps'].append(dict(a,t=288/60))
    e.metadata['finish']='translate7.py'

def focus(f,old,y0,y1,t,u):
    if t<=0 or y0>=y1:return
    # Only inside message lines. Do not soften the title, reply, date or avatars.
    area=(slice(y0,y1),slice(158,1046))
    img=f[area]
    h,w=img.shape[:2]
    y,x=np.ogrid[:h,:w]
    mask=ease(np.minimum(x,w-1-x)/10.)*ease(np.minimum(y,h-1-y)/13.)
    if y1==1198:mask*=1.-ease((x-716)/31.)*ease((y+y0-1146)/13.)
    if y1==680:mask*=1.-ease((x-716)/31.)*ease((y+y0-625)/14.)
    # A single diagonal highlight follows the change of language. It fades
    # before the native English glyphs settle and does not repeat.
    lum=np.exp(-((x/w+.19*y/h+0.15-u*1.48)/.20)**2)
    if old is not None:
        layer=old[area]
        soft=cv.GaussianBlur(layer,(27,27),6.45)
    else:
        soft=cv.GaussianBlur(img,(23,23),5.25)
    background=cv.resize(cv.resize(soft,(10,18),interpolation=cv.INTER_AREA),(w,h),interpolation=cv.INTER_CUBIC)
    soft=cv.addWeighted(soft,.8,background,.2,0.)
    if old is not None:
        soft=cv.addWeighted(layer,.09,soft,.91,0.)
    amt=(t*mask)[:,:,None].astype('f')
    result=soft+(255.-soft)*(.57*lum[:,:,None].astype('f'))
    if old is not None:img[:]=old[area]
    img[:]=np.uint8(np.clip(img+(result-img)*amt+.5,0,255))

def correct(edit,i,f):
    if 37<=i<=66:
        old=edit.still(28+39) if i<58 else None
        amount=float(ease((i-37)/6.)*ease((66-i)/6.))
        u=(i-39)/22.
        offset=(0,16,52,104,153,200,242,265,286,302)[max(0,i-57)]
        focus(f,old,477,680-offset,amount,u)
        focus(f,old,852-offset,1198,amount,u)
    if 289<=i<=299:
        amount=float(ease((i-288)/4.)*ease((300-i)/6.))
        offset=(0,16,37,62,96,141,200,248,275,291,301,307)[i-288]
        focus(f,None,555+offset,1198,.94*amount,1)
    return f
