"""Align the physical pixel position of the two rapid history scrolls.

All frames (including the download indicator and looping videos) retain their
original time. The code corrects only the list's measured vertical translation.
"""
import json
from pathlib import Path
from collections import deque
import numpy as np
import cv2 as cv
from export import engine,P
import motion

def ramp(v):
    t=np.clip(v,0.,1.)
    return t*t*(3.-2.*t)

class History(engine.VideoSource):
    def __init__(self,e,gaps):
        super().__init__(str(e.path))
        self.key=e.key
        self.tracks=json.loads(Path(__file__).with_name(e.key+'-travel.json').read_text())
        self.offsets={}
        for seq in self.tracks:
            src=np.asarray(seq['position'],dtype='f')
            delta=cv.GaussianBlur(src,(1,15),0,sigmaY=seq['sigma']).ravel()
            correction=src-delta
            for j,(y,dy) in enumerate(zip(src,correction)):
                self.offsets[j+seq['start']]=(float(y),float(dy))
        # Reflection padding in the Gaussian track leaves ~2.6 px at rest.
        # Ease the final six samples to the measured y of the loop endpoint.
        if self.key=='more_upload':
            for i,remaining in enumerate((20.,13.34,7.8,3.58,.91,0.),384):
                pos,_=self.offsets[i]
                self.offsets[i]=pos,pos+1554.-remaining
        self.gaps=set(gaps)
        self.upload=self.key=='more_upload'
        self.edits=sorted(self.gaps) if self.upload else []
        e.metadata.update(scroll_positions=e.key+'-travel.json',interpolated=self.edits)
    def paper(self,frame):
        # Use the supplied original solely as a matte for the stationary
        # wallpaper. Match the simulator capture's RGB transfer numerically.
        if hasattr(self,'background'):return self.background
        stem='Winter' if self.upload else 'Gaming'
        path=P/'clips'/self.key/'assets/bg4'/(stem+'.png')
        bg=cv.imread(str(path))
        bg=cv.resize(bg,(1210,2622),interpolation=cv.INTER_LINEAR)[753:2562,2:1208,::-1]
        x=bg[:1490:6,::6].reshape(-1,3).astype('f')
        x=np.column_stack((x,np.ones(len(x))))
        y=frame[:1490:6,::6].reshape(-1,3).astype('f')
        use=np.abs(x[:,:3]-y).max(axis=1)<20.
        for threshold in (12.,9.,6.,5.):
            fit=np.linalg.lstsq(x[use],y[use],rcond=None)[0]
            predicted=np.einsum('ij,jk->ik',x,fit)
            use=np.abs(predicted-y).max(axis=1)<threshold
        self.background=cv.transform(bg,fit.T.astype('f'))
        return self.background

    def steady_paper(self,src,moved,where,dx,dy):
        # Do not move any part of the chat's pattern with the correction.
        # Fill newly uncovered background from the matched user wallpaper.
        paper=self.paper(src)
        field=np.broadcast_to((where-dy)[:,None],src.shape[:2])
        ref=cv.remap(paper,dx,field,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
        diff=cv.absdiff(moved,ref)
        distance=cv.max(cv.max(diff[...,0],diff[...,1]),diff[...,2])
        inside=cv.morphologyEx((distance>14).astype('u1'),cv.MORPH_CLOSE,np.ones((7,7),'u1'))
        inside=cv.medianBlur(inside,5)
        contours,_=cv.findContours(inside,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
        cv.drawContours(inside,contours,-1,1,cv.FILLED)
        alpha=cv.GaussianBlur(cv.dilate(inside,np.ones((3,3),'u1')).astype('f'),(7,7),1.2)
        # Normally the native stationary background is already exposed.
        # Keep every one of those original pixels, including its fine grain.
        d=cv.cvtColor(cv.absdiff(src,paper),cv.COLOR_RGB2GRAY)
        original=cv.copyTo(src,(d<10).astype('u1'),paper.copy())
        cv.blendLinear(moved,original,alpha,1.-alpha,moved)
        return moved

    def frames(self,crop,start,count):
        stream=enumerate(super().frames(crop,start,count),start)
        window={}
        for j in range(start,min(start+5,start+count)):
            ix,pix=next(stream)
            window[ix]=pix
        for i in range(start,start+count):
            piece=window[i]
            if not self.upload:
                from movie import inline
                correction=inline(i,piece,window,self.offsets)
                if correction is not piece or i in (111,123,277,278):
                    self.edits.append(i)
                piece=correction
            elif i in self.gaps and i+1 in window and i-1 in window:
                y0,y1=(0,840) if self.upload else ((0,665) if i>132 else (945,1590))
                x0,x1=(85,1010)if self.upload else(4,1025)
                z=np.s_[y0:y1,x0:x1]
                piece=piece.copy()
                piece[z]=motion.between(window[i-1][z],window[i+1][z])
            pos,dy=self.offsets.get(i,(0.,0.))
            if abs(dy)>.08:
                piece=self.shift(i,piece,window,pos,dy)
            else:
                piece=piece.copy()
            yield piece
            window.pop(i-4,None)
            came=next(stream,None)
            if came is not None:window[came[0]]=came[1]
    def shift(self,i,piece,window,pos,dy):
        h,w=piece.shape[:2]
        # Only the front list travels. Keep the controls and the bottom of
        # the blur at their real display positions.
        top=1490 if self.upload and i>365 else 1600
        y=np.arange(h,dtype='f')
        mask=ramp((top+62-y)/max(152.,abs(dy)*2.95))
        where=y-dy*mask
        pad=max(0,round(dy+3))
        frame=piece
        extra=0
        if pad:
            # Whenever a row enters from above, borrow its exact upper edge
            # from the closest frame where it has already been captured.
            choices=[]
            for j in window:
                at=self.offsets.get(j,(pos,0.))[0]
                step=int(round(pos-at))
                if step>=pad:choices.append((abs(j-i),j,step))
            if choices:
                _,k,step=min(choices)
                frame=np.concatenate([window[k][step-pad:step],piece],axis=0)
                where+=pad
                extra=pad
        out=cv.remap(frame,np.broadcast_to(np.arange(w,dtype='f'),(h,w)),
            np.broadcast_to(where[:,None],(h,w)),cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        self.steady_paper(piece,out,where,np.broadcast_to(np.arange(w,dtype='f'),(h,w)),extra)
        # The right edge is unoccupied background in the ad demo.
        if not self.upload:
            a=ramp((np.arange(1084,w,dtype='f')-1084.)/58.)[None,:,None]
            fg=out[:,1084:]
            fg[:]=np.rint(fg+(piece[:,1084:].astype('f')-fg)*a).astype('u1')
        return out
