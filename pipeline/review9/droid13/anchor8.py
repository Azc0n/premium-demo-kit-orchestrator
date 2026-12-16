"""Vertical tracking of the two real scrolls and the second reaction reply."""
import cv2 as cv
import numpy as np
from edits import ease, lead, mix

# Absolute y of the Charlie message, relative to the initial displayed frame.
FIRST=np.float32([
    -0.0, -0.68, -2.61, -9.05, -12.95, -23.25, -36.89, -47.18, -66.64, -84.75,
    -101.55, -123.53, -148.08, -163.65, -209.55, -239.95, -271.66, -291.02, -338.91, -373.14,
    -408.08, -442.34, -483.1, -503.14, -541.98, -566.57, -601.47, -628.67, -653.89, -672.65,
    -693.97, -712.75, -732.8, -746.32, -758.67, -767.73, -775.44, -779.3, -783.19, -784.52,
])
EXPAND=np.float32([
    -784.52, -784.52, -785.84, -789.72, -792.94, -796.13, -800.03, -801.98, -803.92, -805.88,
    -807.83, -808.43, -809.77, -810.35, -811.02, -811.7, -811.7, -811.7, -811.71, -811.71,
    -811.71, -811.71, -811.71, -811.71, -811.71, -811.71, -811.7, -811.7, -811.7, -811.7,
    -811.7, -811.7, -811.7, -812.28, -814.92, -818.82, -823.27, -827.16, -829.8, -833.0,
    -835.61, -837.53, -838.85, -839.46, -840.77, -841.36, -842.02, -842.71,
])
LAST=np.float32([
    -842.72, -812.29, -773.52, -755.38, -725.01, -695.23, -666.13, -631.9, -603.4, -586.63,
    -554.23, -532.94, -505.79, -480.55, -445.64, -435.93, -431.36, -379.68, -357.01, -334.34,
    -309.12, -288.43, -280.04, -252.9, -237.32, -219.21, -205.02, -184.97, -172.03, -148.09,
    -134.53, -121.61, -111.9, -100.91, -91.16, -82.11, -74.34, -69.17, -63.35, -61.42,
    -59.5, -58.18, -58.18, -56.93, -54.98, -51.77, -51.77, -33.66, -27.84, -21.31,
    -20.04, -15.53, -9.73, -6.45, -5.14, -2.61, -1.25, -0.67, 0.0, 0.0,
])


def move(page,dy):
    if abs(dy)<.032:return page
    return cv.warpAffine(page,np.float32([[1.,0.,0.],[0.,1.,dy]]),
                         (780,1170),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)


def prepare(e,start,track):
    from emoji8 import assets
    if not hasattr(e,'beach'):
        wall=cv.cvtColor(cv.imread(str(assets(e)/'review-bg/Beach.png')),cv.COLOR_BGR2RGB)
        e.beach=cv.resize(wall,(782,1695))[:1170,1:781].copy()
    e.chat=[frame.copy() for frame in e.src.frames(e.geo.crop,start,len(track))]


def on_wall(e,frame,dy):
    # Match against the exact supplied background. Keep the wallpaper fixed
    # as the native foreground scrolls over it, with the shadows from the take.
    if abs(dy)<.15:return frame
    wall=e.beach
    diff=cv.absdiff(frame,wall)
    mask=cv.max(cv.max(diff[:,:,0],diff[:,:,1]),diff[:,:,2])
    mask=cv.dilate(mask,np.ones((3,3),np.uint8))
    mask=ease((mask.astype('f')-3.)/10.)[:,:,None]
    fixed=move(wall,-dy)
    return np.uint8(.5+fixed+(frame.astype('f')-fixed)*mask)


def sampled(e,track,value):
    increasing=1 if track[-1]>track[0] else -1
    j=max(1,min(len(track)-1,int(np.searchsorted(track*increasing,value*increasing))))
    a,b=float(track[j-1]),float(track[j])
    t=float(np.clip((value-a)/(b-a),0.,1.)) if a!=b else 1.
    phase=t
    before=move(on_wall(e,e.chat[j-1],value-a),value-a)
    after=move(on_wall(e,e.chat[j],value-b),value-b)
    # Interpolate registered frames only. Prefer the source that covers
    # the newly exposed strip at either edge of the viewport.
    y=np.arange(1170,dtype='f')
    if increasing>0:
        lo,hi=before,after
        top,bottom=value-a,b-value
    else:
        lo,hi=after,before
        top,bottom=value-b,a-value
        t=1.-t
    mask=ease((y-202.-top)/15.)*ease((1167.-bottom-y)/10.)
    w=1.-(1.-t)*mask
    w[950:]=t*mask[950:]
    result=np.uint8(.5+lo+(hi.astype('f')-lo)*w[:,None,None])
    # Use the original header at the *same scroll position*. For the
    # negative space between the circles, take a complete native strip
    # from the neighboring display tick that reveals the moving content.
    head=mix(e.chat[j-1][:200],e.chat[j][:200],phase)
    if not hasattr(e,'gaps'):
        y,x=np.ogrid[:200,:780]
        dx=np.minimum(np.minimum(abs(x-56.),abs(x-723.)),np.maximum(0.,abs(x-389.5)-232.))
        alpha=ease((np.hypot(dx,y-154.)-44.6)/2.1)
        e.gaps=(alpha*ease((y-109.)/12.)).astype('f')[:,:,None]
    if min(t,1.-t)>.001:
        covering=np.where(track>=value+97.)[0]
        if len(covering):
            source=int(covering[0 if increasing>0 else -1])
            offset=value-float(track[source])
            a=int(-offset)-1
            strip=e.chat[source][a:a+204]
            clear=cv.warpAffine(strip,np.float32([[1.,0.,0.],[0.,1.,offset+a]]),(780,200),flags=cv.INTER_CUBIC)
            # Keep the wallpaper phase behind the exposed portions.
            mask=cv.absdiff(clear,move(e.beach,offset)[:200]).max(axis=2)
            valid=ease((cv.dilate(mask,np.ones((3,3),np.uint8)).astype('f')-3.)/10.)[:,:,None]
            clear=e.beach[:200]+(clear.astype('f')-e.beach[:200])*valid
            head=np.uint8(.5+head+(clear-head)*e.gaps)
    result[:200]=head
    return result


def apply(e,i,f):
    if 441<=i<=480:
        if i==441:prepare(e,441,FIRST)
        if i==480:del e.chat;return f
        p=.5-.5*np.cos((i-441.)/39.*np.pi)
        layer=sampled(e,FIRST,float(FIRST[-1])*p)
    elif 829<=i<960:
        if i==829:
            e.charlie=f[:277].copy()
        amount=float(EXPAND[0]-EXPAND[min(i-829,len(EXPAND)-1)])
        if amount<.1:return f
        if i in (848,849):
            f=mix(e.still(847),e.still(850),(i-847)/3.)
        layer=move(on_wall(e,f,amount),amount)
        layer[:277]=e.charlie
    elif 960<=i<=1018:
        if i==960:prepare(e,960,LAST)
        p=lead((i-960.)/59.)
        y=float(EXPAND[0])*(1.-p)
        layer=sampled(e,LAST,y)
        if i>=1005:
            # Near the end, the last physical distance is below one pixel.
            # Let the two stickers finish on live device time.
            delta=y-LAST[i-960]
            live=move(on_wall(e,f,delta),delta)
            gate=ease((i-1005.)/10.)
            layer[230:]=mix(layer[230:],live[230:],gate)
    else:return f
    return layer
