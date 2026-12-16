"""Restore the approved movie clock inside native, translated channel posts."""
from pathlib import Path
import numpy as np
import cv2 as cv
from common import soft,blit
ROOT=Path(__file__).resolve().parents[3]

def boundary(image,expected):
    # Locate the white bottom border of the poll directly above the movie.
    # The caption and vote counts can wrap differently in every language.
    y=np.flatnonzero((image[:949,80:518].min(2)>188).mean(1)>.675)
    runs=np.split(y,np.flatnonzero(np.diff(y)>21)+1)
    candidates=[int(run[-1])+1 for run in runs if len(run)>24 and int(run[-1])<944]
    if not candidates:return None
    z=min(candidates,key=lambda b:abs(b-expected))
    return z if abs(z-expected)<114 else None

class Movie:
    def __init__(self,ios):
        self.ios=ios
        from plates import channel_plate
        self.v=cv.VideoCapture(str(channel_plate('iOS' if ios else 'Android')),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
        self.y=594 if ios else 556
        self.ybase=self.y
        self.extent=58 if ios else 50
        self.last=0
        self.right=658 if ios else 664
        self.left=23 if ios else 26
        self.h=355 if ios else 357
        y,x=np.ogrid[:self.h,:self.right-self.left]
        # Leave the native counter, separator, round corners and speaker ink.
        dx=np.maximum(0,np.abs(x-64.)-40.)
        self.a=soft((np.hypot(dx,y-27.)-21.)/3.)*soft((y-2.)/3.)*soft((self.h-y-2.)/3.)
        self.a*=soft((np.minimum(x,self.right-self.left-x)-1.)/2.)
        self.a*=soft((14.-np.hypot(np.maximum(14-y,0),np.maximum(14-np.minimum(x,self.right-self.left-x),0)))/2.)
    def register(self,src,platform):
        # The previous text, mute indicator and rounded corners belong
        # to this locale. Locate both edges while the full movie is visible.
        import json
        m=json.loads((ROOT/'pipeline/localize14/bootstrap/channel-motion.json').read_text())[platform]
        self.phase=m['phase']
        self.edges=dict(enumerate(m['edges'],m['first']))
        self.left2,self.right2,self.h2=(20,660,353) if self.ios else (21,666,356)
        tick=73 if self.ios else 61
        for t in (tick,tick-1,tick+1,tick-2,tick+2):
            shot=src.frame(None,t)
            r=np.flatnonzero((shot[:987,50:549].min(2)>187).mean(1)>.57)
            gaps=np.flatnonzero((np.diff(r)>346)&(np.diff(r)<371)&(r[:-1]>100))
            if len(gaps)==1:
                end=int(r[gaps[0]+1])
                self.previous=shot[:end-self.h2].copy()
                self.trim=shot[end-self.h2:end,self.left2:self.right2].copy()
                break
        else:raise ValueError('No complete localized gameplay post')
        y,x=np.ogrid[:self.h2,:self.right2-self.left2]
        radius=23
        rim=np.hypot(np.maximum(radius-np.minimum(x,self.right2-self.left2-1-x),0),
                     np.maximum(radius-y,0))
        keep=soft((rim-radius+5.)/5.)
        ui=soft((22.-np.hypot(np.maximum(0,np.abs(x-61.)-40.),y-28.))/3.)
        if not self.ios:
            # A 22 px radius copied still video below the 16 px timer.
            # Read the first dark scanline in the text-free gap so even
            # a one-row change in the native crop cannot leave a shadow.
            band=self.trim[:12,64:72].mean((1,2))
            first=int(np.argmin(np.diff(band[3:10])))+4
            center=np.clip(first,5,6)+16.
            ui=soft((16.65-np.hypot(np.maximum(0.,np.abs(x-63.)-35.),y-center))/1.15)
            self.timer=ui[:58,:144].astype('f')
            self.timer_ink=soft((self.trim[:58,:144].min(2).astype('f')-100.)/69.)
            ui=soft((16.-np.hypot(self.right2-self.left2-x-22.,y-31.))/3.)
        self.restore=np.maximum(keep,ui)
        video=ROOT/'pipeline/clips/no_ads/assets/review/duck-souls.mp4'
        self.player=cv.VideoCapture(str(video),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
        self.loop=int(self.player.get(cv.CAP_PROP_FRAME_COUNT))
        if self.loop!=84 or abs(self.player.get(cv.CAP_PROP_FPS)-60)>.01:
            raise ValueError('Expected the 84-frame Duck Souls source at 60 Hz')
    def picture(self,i):
        index=(i+self.phase)%self.loop
        if self.player.get(1)!=index:self.player.set(1,index)
        ok,f=self.player.read()
        if not ok:raise ValueError(('short gameplay',i,index))
        movie=cv.resize(f,(self.right2-self.left2,self.h2),interpolation=cv.INTER_AREA)[:,:,::-1].copy()
        if not self.ios:
            # The timer belongs to the captured UI, but the movie behind
            # it advances on every tick. Restore only its ink and tint the
            # uncovered clock surface with the matching live game frame.
            tile=movie[:58,:144]
            material=cv.convertScaleAbs(cv.GaussianBlur(tile,(53,53),10.),alpha=.56)
            blit(material,self.trim[:58,:144],self.timer_ink)
            blit(tile,material,self.timer)
        blit(movie,self.trim,self.restore)
        return movie
    def draw(self,out,i,bottom):
        if bottom<=0:return
        movie=self.picture(i)
        top=max(0,bottom-self.h2)
        if top>len(self.previous):raise ValueError(('insufficient preceding rows',top,len(self.previous)))
        if top:out[:top]=self.previous[-top:]
        out[top:bottom,self.left2:self.right2]=movie[top-bottom:]
    def apply(self,i,f):
        if self.extent<=i<261:return f
        if i<self.extent:
            ok,b=self.v.read()
            if not ok:raise ValueError('short 13 channel')
            baseline=boundary(b,self.ybase)
            if baseline is None:raise ValueError(('channel registration',i))
            self.ybase=baseline
            raw=b[baseline:baseline+self.h,self.left:self.right,::-1].copy()
            movie=cv.resize(raw,(self.right-self.left,self.h),interpolation=cv.INTER_LANCZOS4)
            if i==0:
                self.first=movie
                self.home=boundary(f,self.y)
                if self.home is None:raise ValueError('poll border not found')
                self.y=self.home
            alpha=soft((self.extent-i)/5.)
            if i+1==self.extent:self.v.release()
        else:
            # The app resets the incoming video to its thumbnail on the
            # loop. Match that pose in both the previous and first frames.
            if i==261:self.y=780
            movie=self.first
            alpha=soft((i-261.)/13.)
        y=boundary(f,self.y)
        if y is None:return f
        self.y=y
        h=min(self.h,992-y)
        if h<14:return f
        area=f[y:y+h,self.left:self.right]
        blit(area,movie[:h],self.a[:h]*alpha)
        return f
