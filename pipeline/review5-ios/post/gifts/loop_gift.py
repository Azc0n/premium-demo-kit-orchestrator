import os
from pathlib import Path
import numpy as np
class ReturnGifts:
    # The source screen moves behind the dismissal. These are its measured
    # native-pixel translations and the left edge of the foreground sheet.
    origin=1096
    dx=[-318,-277,-229,-190,-156,-105,-87,-73,-60,-38,-32,-21,-17,-14,-9,-7,-5,-4,-3,-2,-1,-1,-1,-1]
    cutoff=[145,283,442,573,685,854,914,962,1006,1078,1098,1136,1148,1157,1174,1181,1186,1192]
    dim=[.915,.923,.935,.95,.958,.968,.975,.98,.984,.987,.991,.994,.995,.996,.997,.998,.999]
    def __init__(self,folder,source):
        path=Path(folder)
        pts=np.loadtxt(Path(__file__).parent/'time.txt')
        # The clip has a 1.63 s pre-roll. Keep actual motion as the list
        # returns and use its immediate predecessors, not a frozen frame 0.
        target=1.63+(np.arange(self.origin,1140)-1139)/60
        ids=np.argmin(abs(pts[:,None]-target[None,:]),axis=0)
        self.ids=ids.tolist()
        self.pieces={}
        boxes=[(38,497,115,581),(157,495,245,582),(142,440,193,478),
               (37,131,89,182),(68,95,114,144),(103,51,156,106),
               (220,139,337,225),(221,87,318,147)]
        self.boxes=[]
        for x,y,r,b in boxes:
            x,y,r,b=(a*3 for a in (x,y,r,b))
            xx=np.arange(r-x);yy=np.arange(b-y)
            fade=np.minimum(np.minimum(xx+1,r-x-xx)[None,:],np.minimum(yy+1,b-y-yy)[:,None])
            alpha=np.clip(fade.astype('f')/13,0,1)
            self.boxes.append((x,y,r,b,(alpha*alpha*(3-2*alpha))[:,:,None]))
        raw=source(str(path/'take.raw.mp4'))
        for n,im in enumerate(raw.frames((0,0,1206,1809),int(ids.min()),int(ids.max()-ids.min()+1)),int(ids.min())):
            if n in ids:self.pieces[n]=[im[y:b,x:r].copy() for x,y,r,b,_ in self.boxes]
        print('Gifts loop: using only this recording, from native pre-roll frames',self.ids)
    def paint(self,i,frame):
        if i<self.origin:return
        t=i-self.origin
        dx=self.dx[t] if t<len(self.dx) else 0
        end=self.cutoff[t] if t<len(self.cutoff) else 1206
        gain=self.dim[t] if t<len(self.dim) else 1
        src=self.pieces[self.ids[t]]
        for (x,y,r,b,fade),pic in zip(self.boxes,src):
            # The moving sheet exposes the bottom of the second cell
            # through a rounded corner two frames before the full reveal.
            corner=(i in (1097,1098) and x==157*3)
            a=max(0,x+dx);e=min(r+dx,end+(38 if corner else 0))
            if e<=a:continue
            start=a-x-dx
            s=slice(start,start+e-a)
            cast=gain
            if end<1206 and e>end-49:
                cast=gain-.020*np.clip((np.arange(a,e,dtype='f')-end+49)/49,0,1)[None,:,None]**2
            old=frame[y:b,a:e]
            alpha=fade[:,s]
            # Do not paint the stationary navigation glass as the profile
            # passes behind it. Keep all native flying artwork until its
            # visible pose has settled, then join just the sparkles.
            if corner:
                h=np.arange(y,b,dtype='f')/3.
                extra=np.interp(h,[516,520,525,530,535,540,545,550,555,560,565,570,575,580],
                                   [0,1,1,3,3,4,5,7,9,13,17,22,29,37])
                alpha=alpha*np.clip(end+extra[:,None,None]-np.arange(a,e)[None,:,None]+.5,0,1)
            if y<132*3:
                if i<1108:continue
                f=min(1.,(i-1107)/9.)
                alpha=alpha*(f*f*(3-2*f))
            old[:]=np.clip(old*(1-alpha)+pic[:,s]*alpha*cast+.5,0,255).astype('u1')
