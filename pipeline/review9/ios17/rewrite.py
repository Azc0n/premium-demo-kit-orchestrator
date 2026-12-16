"""Coherent changes of language on two live chat bubbles.

UIKit briefly lays out the original Chinese text between English and
Arabic. Reuse the two stable native language states. Interpolate their
insets in 3x coordinates so a word never appears under the next one.
"""
from functools import lru_cache
import cv2 as cv
import numpy as np
from export import mix,smooth

def edge(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2.*t)

# top, first base, second origin and final base, then right margins
CHINESE=(520,814,834,1335,1065,1083)
ENGLISH=(497,856,876,1584,1077,1068)
ARABIC=(485,821,841,1467,1062,1077)
def rules(geometry):
    a,b,c,d,_,_=geometry
    return (477,a,a+64,b-92,b,c,c+180,d-82,d,d+11)

@lru_cache(6)
def layer(edit,at,bounds):
    a,b,c,d,_,_=bounds
    src=edit.still(at)[477:d+16].copy()
    y,x=np.ogrid[477:d+16,:1206]
    # Leave both senders, timestamps, pills and profile pictures intact.
    strip=edge((x-165)/12.)*edge((1056-x)/15.)
    line=edge((y-a-57)/12.)*edge((b-12-y)/9.)
    quote=edge((y-c-124)/9.)*edge((c+187-y)/11.)
    main=edge((y-c-207)/11.)*edge((d-7-y)/15.)
    ink=strip*np.maximum(line,np.maximum(main,quote))
    # Timestamps stay visible and keep the same weight in both messages.
    stamp=edge((x-899.)/19.)
    clock=edge((y-b+69.)/13.)*edge((b-y)/7.)+edge((y-d+69.)/13.)*edge((d-y)/7.)
    ink=ink*(1.-stamp*clock)
    blur=cv.GaussianBlur(src,(0,0),8.8)
    blurred=cv.blendLinear(src,blur,(1.-ink).astype('f'),ink.astype('f'))
    return src,blurred

def remap(edit,at,bounds,target,blur):
    a,b=layer(edit,at,bounds)
    src=mix(a,b,blur)
    h=round(target[3])+10-477
    x=np.arange(1206,dtype='f')[None,:]
    y=np.arange(h,dtype='f')[:,None]+477.
    yy=np.interp(y,rules(target),rules(bounds)).astype('f')-477.
    if bounds==ARABIC:
        # The Arabic locale rounds the first timestamp down by one raster row.
        yy-=edge((y-target[1]+71.)/13.)*edge((target[1]-y)/16.)
    # Keep text full-size until the change is obscured by the same softened
    # field. The final two edits share the native rounded outer border.
    f=edge((y-target[1])/15.)
    dx=(bounds[4]-target[4])*(1.-f)+(bounds[5]-target[5])*f
    xx=x+dx*edge((x-716.)/174.)*edge((1140.-x)/51.)
    return cv.remap(src,xx.astype('f'),np.broadcast_to(yy,xx.shape),cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)

def chat(edit,i,f):
    if i<400:
        # A larger English paragraph expands from the top of the reply.
        start,end,src,dst=302,345,CHINESE,ENGLISH
        progress=smooth((i-317)/15.)
        progress+=.012*np.sin(smooth((i-327)/12.)*np.pi)
        weight=smooth((i-315)/12.)
        blur=smooth((i-302)/10.)*smooth((343-i)/15.)
    else:
        # A single direct English -> Arabic change, bypassing the intermediate
        # untranslated state. A brief overshoot settles before the next tap.
        start,end,src,dst=462,496,ENGLISH,ARABIC
        progress=smooth((i-463)/12.)
        progress+=.126*np.sin(smooth((i-470)/20.)*np.pi)
        weight=smooth((i-467)/12.)
        blur=smooth((i-462)/8.)*smooth((494-i)/15.)
    target=tuple(a+(b-a)*progress for a,b in zip(src,dst))
    if i>400:
        # Retain the native material under the translation bar as the first
        # message settles. Its text and controls do not change here.
        topbar=np.s_[300:477,:]
        f[topbar]=mix(edit.still(start)[topbar],edit.still(end)[topbar],weight)
    y=round(target[3])
    top=477
    crop=np.s_[top:y+10,:]
    if weight<=0:plate=remap(edit,start,src,target,blur)
    elif weight>=1:plate=remap(edit,end,dst,target,blur)
    else:plate=mix(remap(edit,start,src,target,blur),remap(edit,end,dst,target,blur),weight)
    # Preserve the original sticker and the exposure of its sparkles. Fill
    # a short reveal of stationary wallpaper at the bottom of the reply.
    paper=f[1250:1650,164:182].min(2)>212
    lower=1251+np.where(paper.sum(1)>14)[0].max(initial=0)
    if lower>y+4:
        end_y=min(len(f),lower+91)
        sel=f[lower+4:end_y]
        f[y+4:end_y]=cv.resize(sel,(1206,end_y-y-4),interpolation=cv.INTER_LINEAR)
    cy,cx=np.ogrid[top:y+10,:1206]
    mat=edge((cy-top)/7.)*edge((y+10-cy)/6.)
    mat=mat*edge((1137.-cx)/31.)
    # Avoid changing the sticker avatar anchored to the lower screen edge.
    mat=np.where((cx<124)&(cy>1125),0.,mat).astype('f')
    cv.blendLinear(plate,f[crop],mat,1.-mat,f[crop])
    return f
