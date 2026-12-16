"""Align native profile openings to the English expansion clock."""
import cv2 as cv
import numpy as np


def phase_offsets(batch, ios):
    # Track the transition at six levels using only pixels that differ
    # between the stable chat and profile. This is independent of names,
    # bidi order and wallpaper hue.
    start, end = batch[2], batch[58]
    moving = abs(start-end)>43.
    if not moving.any():
        raise ValueError('Missing chat to profile transition')
    left = abs(batch[:,moving]-start[moving])
    right = abs(batch[:,moving]-end[moving])
    amount = np.mean(left/np.maximum(.1,left+right), axis=1)
    if amount[-4:].mean()<.86:
        raise ValueError('Missing steady profile in native take')
    reference = (31,33,34,36,40,44) if ios else (40,41,42,43,46,48)
    measured = [int(np.argmax(amount>=threshold))+19
                for threshold in (.08,.23,.43,.65,.86,.95)]
    offsets = np.subtract(measured,reference)
    # Android starts with a translucent fade. Favor its central exposures
    # over the low-opacity tails, which depend on the wallpaper contrast.
    if not ios:
        offsets = np.r_[offsets, offsets[2], offsets[2], offsets[3]]
    delta = int(np.rint(np.median(offsets)))
    return delta, measured


def presentation(i,lag,ios):
    # Change the idle intervals around the animation, keeping every
    # consecutive exposure during expansion and the two taps on time.
    if not lag:return i
    if ios:
        if not 27<=i<=83:return i
        return min(i+min(i-26,lag),83)
    if not 30<=i<=60:return i
    return max(30,min(60,i+lag))


def keep_sticker(selected, current, i):
    # The iOS sticker is playing before the profile covers it. Preserve its
    # original clock where visible. Never replace the edge of the new page.
    if i<=31:
        selected[535:]=current[535:]
    elif i<35:
        region=np.s_[520:904,404:738]
        snap=selected[region].astype('f')
        r,g,b=cv.split(snap)
        panel=((r>169)&(r<240)&(b>125)&(b-g>21)&(g>75)&(g<196)&(r-g>39)&(r-g<154)).astype('u1')
        panel=cv.morphologyEx(panel,cv.MORPH_CLOSE,np.ones((5,5),'u1'))
        _,labels,stats,_=cv.connectedComponentsWithStats(panel)
        protect=np.zeros_like(panel)
        for n,(x,y,w,h,count) in enumerate(stats[1:],1):
            if y<10 and count>960 and w>40 and h>45:protect[labels==n]=1
        protect=cv.dilate(protect,np.ones((10,10),'u1'))
        weight=cv.GaussianBlur(protect.astype('f'),(11,11),1.8)[...,None]
        selected[region]=np.rint(snap*weight+current[region]*(1.-weight))


class Opening:
    def __init__(self,take):
        self.ios=take.ios
        self.lag=0
        self.batch={}
        if take.code=='en':return
        samples=[]
        for frame in take.stream(19,84):
            area=cv.resize(frame,(156,234),interpolation=cv.INTER_AREA)
            samples.append(cv.cvtColor(area[20:180,4:152],cv.COLOR_RGB2GRAY))
        lag,measured=phase_offsets(np.asarray(samples,dtype=np.float32),take.ios)
        if -1<=lag<=1:return
        if (take.ios and -2<=lag<=4 or not take.ios and -10<=lag<=6) and measured[4]-measured[0]>=3:
            self.lag=lag
        else:
            raise ValueError(('Unexpected profile timing',take.code,lag,measured))
        active={presentation(i,lag,take.ios)for i in range(27,84)if presentation(i,lag,take.ios)!=i}
        self.batch={k:f for k,f in enumerate(take.stream(min(active),max(active)+1),min(active))if k in active}

    def apply(self,i,frame):
        source=presentation(i,self.lag,self.ios)
        if source==i:return i,frame
        image=self.batch[source].copy()
        if self.ios and self.lag>0:keep_sticker(image,frame,i)
        return source,image
