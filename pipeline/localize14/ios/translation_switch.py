"""Register two native presentations of the translated Chinese replies."""
import cv2 as cv
import numpy as np
from itertools import islice

def geometry(frame):
    # Measure the white bubble rows and their right edges. Both widths
    # depend on the actual text and may change during language selection.
    roi=frame[311:958,96:730]
    mask=cv.inRange(roi,(208,208,208),(255,255,255))
    hit=cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((3,22),'u1'))
    # Pink wallpaper forms a continuous separator to the left of the
    # bubble edge. A dark or blurred line of text is never a separator.
    c0,c1,c2=roi[:,:470].astype('i2').transpose(2,0,1)
    filled=((c0+c2-2*c1)>41).sum(1)<264
    gaps=np.flatnonzero(np.diff(np.r_[0,~filled,0])).reshape(-1,2)
    gaps=[(int(a+311),int(b+311)) for a,b in gaps if b-a>7 and 335<a+311<598]
    if len(gaps)!=1:raise ValueError(('Reply gap',gaps))
    a,b=gaps[0]
    last=311+np.flatnonzero(filled)[-1]
    def right(start,end):
        return np.flatnonzero((hit[start-311:end-311]>0).mean(0)>.72)[-1]+96
    first=right(311,a)
    second=right(b,last)
    if not(603<first<719 and 623<second<719 and 768<last<946):
        raise ValueError(('Unregistered reply',first,second,last))
    return np.float32([a,b,last,first,second])

def smooth(t):
    t=np.clip(t,0.,1.)
    return t*t*(3.-2.*t)

def align(frame,source,goal,radius):
    a,b,last,r1,r2=goal
    aa,bb,end,w1,w2=source
    y=np.arange(214,936,dtype='f')[:,None];x=np.arange(780,dtype='f')[None,:]
    # The row's top corners, sender, reply strip and footer remain at
    # their measured height. The caption is briefly defocused between
    # languages, never shown interleaved with the temporary original.
    dy=aa-a
    sy=y+np.clip((y-307.)/(a-339.),0.,1.)*dy
    sy+=smooth((y-a)/(b-a))*((bb-b)-dy)
    sy+=smooth((y-b-102)/(last-b-142))*((end-last)-(bb-b))
    sy-=np.clip((y-last-3)/(932.-last),0.,1.)*(end-last)
    sx=x+smooth((x-99)/527)*smooth((777.-x)/73.)*np.where(y<(a+b)*.5,w1-r1,w2-r2)*smooth((y-308)/26)*smooth((last+30-y)/21)
    # Anchor the actual avatar to the lower corner of its bubble.
    sy=np.where((x<85)&(y<a+15)&(y>307),np.maximum(308.,y+dy),sy)
    patch=cv.remap(frame,np.float32(sx),np.float32(sy),cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    if radius>.12:
        edge=np.where(y<(a+b)*.5,r1,r2)
        vertical=np.where(y<(a+b)*.5,smooth((a-y-2)/19.),smooth((y-b-3)/18.)*smooth((last-y)/18.))
        ink=np.float32(vertical*smooth((y-307)/20.)*smooth((x-95.)/12.)*smooth((edge-x-2)/13.))
        soft=cv.GaussianBlur(patch,(0,0),float(radius))
        patch=cv.blendLinear(soft,patch,ink,1.-ink)
    return patch

def avatar(shown,plate,after,source,goal,i):
    # A short first reply can put the upper part of its avatar behind
    # the translate bar. Use the unoccluded native avatar once and carry
    # it in front of the same stationary wallpaper at each step.
    y,x=np.mgrid[276:511,0:83].astype('f')
    dy=float(source[0]-goal[0])
    raw=cv.remap(after,x,y+dy,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    dist=np.hypot(x-46.1,y-goal[0]+32.2)
    face=np.clip((33.8-dist)/1.8,0.,1.).astype('f')
    patch=cv.blendLinear(raw,plate,face,1.-face)
    radius=np.hypot(np.maximum(75.-x,0.),y-264.)
    amount=smooth((radius-43.)/2.)*smooth(min(i,38-i)/3.)
    amount=amount.astype('f')
    roi=shown[276:511,:83]
    roi[:]=cv.blendLinear(patch,roi,amount,1.-amount)

def switch(hold,plate):
    before=hold[0];after=hold[-1]
    start=geometry(before);end=geometry(after)
    # On shorter lines the next row may already enter the donor. Pick
    # the clear strip below the higher of the two stationary avatars.
    clear=before if start[0]<=end[0] else after
    plate[474-276:]=clear[474:511,:83]
    print('Chinese reply positions',start.tolist(),end.tolist(),flush=True)
    for i,live in enumerate(hold):
        phase=smooth((i-2.)/33.)
        weight=smooth((i-13.)/11.)
        soft=6.3*(smooth((i-1.)/14.)*smooth((36.-i)/14.))
        pos=(1.-phase)*start+phase*end
        if weight<1.:top=align(before,start,pos,soft)
        if weight>0.:
            second=align(after,end,pos,soft)
            top=second if weight>=1. else cv.addWeighted(top,1.-weight,second,weight,0.)
        shown=live.copy()
        # Keep the live animation below both white replies, including
        # when the localized article ends higher than the source.
        gray=np.min(live[681:958,116:610],axis=2)
        foot=681+np.flatnonzero((gray>205).sum(1)>262)[-1]
        join=min(928,round(max(foot,pos[2]))+4)
        cut=join-214
        shown[214:join]=top[:cut]
        for j in range(6):
            shown[join+j]=cv.addWeighted(top[cut+j],(6-j)/7.,live[join+j],(1+j)/7.,0.)
        # The wallpaper and right-hand gutter do not move with the list.
        shown[511:936,:83]=before[511:936,:83] if i<38 else live[511:936,:83]
        shown[308:936,712:]=live[308:936,712:]
        avatar(shown,plate,after,end,pos,i)
        yield shown

def direct(seq):
    source=iter(seq)
    for i,frame in enumerate(islice(source,458)):
        if i==295:plate=frame[276:511,:83].copy()
        yield frame
    hold=list(islice(source,39))
    yield from switch(hold,plate)
    yield from source
