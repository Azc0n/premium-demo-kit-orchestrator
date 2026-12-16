"""Open the live bakery map directly out of the unchanged profile thumbnail."""
import cv2 as cv
import numpy as np
from edits import ease
from emoji8 import assets


def arc(t):
    q=np.clip(t,0.,1.)
    x=7.8*q
    return (1.-(1.+x)*np.exp(-x))/(1.-8.8*np.exp(-7.8))


def prepare(e,large):
    # Underlying artwork in the APK, registered to the captured streets.
    # Restore only what the control surfaces and the pin normally occlude.
    photo=cv.cvtColor(cv.imread(str(assets(e)/'map-full.jpg')),cv.COLOR_BGR2RGB)
    t=np.float32([[.646764,0,-393.644],[0,.646764,-422.429]])
    plate=cv.warpAffine(photo,t,(780,1170),flags=cv.INTER_LINEAR)
    overlay=large.copy()
    overlay[318:462,341:440]=plate[318:462,341:440]
    e.bakery=plate,overlay,[cv.resize(photo,None,fx=1./k,fy=1./k,
                          interpolation=cv.INTER_AREA) for k in (2,4,8)]


def sample(e,large,w,h,x,y,u):
    if not hasattr(e,'bakery'):prepare(e,large)
    plate,overlay,pyramid=e.bakery
    # Keep the glass controls in frame through the whole disclosure. Zoom
    # to the corresponding place on the supplied map as the thumbnail opens.
    scale=(86.+694.*u)/780.
    if u<.5:
        camera=.646764*scale*(.53+.47*ease(u/.49))
        # Prevent the camera from revealing the repeated edge of the source
        # at the bottom of the card as its aspect ratio changes.
        camera=max(camera,(h-y+1.5)/1396.,(y+1.5)/1242.)
        level=0 if camera>.228 else (1 if camera>.113 else 2)
        src=pyramid[level]
        z=camera*(2<<level)
        x0=(1211.5/(2<<level))-.5
        y0=(1247.5/(2<<level))-.5
        matrix=np.float32([[z,0.,x-x0*z],[0.,z,y-y0*z]])
    else:
        p=ease((u-.52)/.445)
        src=cv.addWeighted(plate,1.-p,overlay,p,0.)
        matrix=np.float32([[scale,0.,x-390.*scale],[0.,scale,y-384.*scale]])
    tile=cv.warpAffine(src,matrix,(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    # One marker at all times. It grows independently of the map zoom.
    # Its native shadow and edge samples come from the settled pin.
    s=.244+.756*u
    mat=np.float32([[s,0.,x-49.*s],[0.,s,y-66.*s]])
    a,b=max(0,int(x-51.*s)),max(0,int(y-67.*s))
    c,d=min(w,int(x+52.*s)),min(h,int(y+80.*s))
    mat[:,2]-=(a,b)
    area=tile[b:d,a:c]
    pin=large[318:462,341:440]
    mask=np.uint8(pin[...,0].astype('f')-pin[...,1]>46.)
    mask[108:126,34:67]=1
    mask=cv.dilate(mask,np.ones((5,5),'u1')).astype('f')
    image=cv.warpAffine(pin,mat,(c-a,d-b),flags=cv.INTER_CUBIC)
    alpha=cv.warpAffine(mask,mat,(c-a,d-b),flags=cv.INTER_LINEAR)[:,:,None]
    area[:]=np.uint8(.5+area+(image.astype('f')-area)*alpha)
    # The smaller native pin has a cut-out centre. Let this one detail
    # change in the same place as the final scale resolves.
    if u<.09:
        tx=np.float32([[1.,0.,x-43.],[0.,1.,y-38.]])
        thumb=e.still(0)[597:683,640:726]
        patch=cv.warpAffine(thumb,tx,(w,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        yy,xx=np.ogrid[:h,:w]
        alpha=(ease((.09-u)/.08)*ease((31.-np.hypot(xx-x,yy-y))/16.))[:,:,None]
        tile[:]=np.uint8(.5+tile+(patch.astype('f')-tile)*alpha)
    return tile


def apply(e,i,f):
    from bakery6 import _map
    if i<=31 or i>=174:return e.still(0).copy()
    if 53<=i<=151:return e.still(86).copy()
    opening=i<53
    t=(i-31.)/22. if opening else (i-151.5)/22.
    q=arc(t)
    u=q if opening else 1.-q
    large,ratio=_map(e)
    l=640.*(1.-u);r=726.+54.*u
    top=597.*(1.-u);bottom=683.+487.*u
    x=683.-293.*u
    y=635.-251.*u
    a,b=max(0,int(l)),max(0,int(top))
    width=min(780,int(np.ceil(r)))-a
    height=min(1170,int(np.ceil(bottom)))-b
    tile=sample(e,large,width,height,x-a,y-b,u)
    yy,xx=np.ogrid[b:b+height,a:a+width]
    if b<len(ratio):
        h=min(len(ratio)-b,height)
        tile[:h]=np.clip(.5+tile[:h]*ratio[b:b+h,a:a+width],0.,255.).astype('u1')
    corner=(10.+25.*ease(u*3.))*ease((1.-u)*13.)
    dx=np.maximum(corner-np.minimum(xx+.5-l,r-xx-.5),0.)
    dy=np.maximum(corner-np.minimum(yy+.5-top,bottom-yy-.5),0.)
    alpha=np.clip(corner+.5-np.hypot(dx,dy),0.,1.) if corner>=.5 else np.ones((height,width),'f')
    alpha*=ease(u/.015)
    shade=.16*ease(u/.34)*ease((1.-u)/.29)
    base=cv.convertScaleAbs(e.still(0),alpha=1.-shade)
    area=base[b:b+height,a:a+width]
    area[:]=np.uint8(.5+area+(tile.astype('f')-area)*alpha[:,:,None])
    return base
