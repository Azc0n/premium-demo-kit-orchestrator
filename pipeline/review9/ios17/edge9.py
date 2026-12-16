"""Use app-rendered iOS chat edge materials from the second simulator take.

The two native 3x recordings have a common trigger and script clock.
Transfer only the height of the material, before UI motion corrections.
Do not filter the replacement, especially the chat behind the glass.
"""
import cv2 as cv
import numpy as np
from functools import lru_cache
from export import engine,U,smooth,sha
from travel import ramp

TERMS={'message_privacy':'C','message_privacy_legacy':'B','last_seen':'B'}

WINDOWS={
    # On joined timelines replace only the uncovered chat. The two
    # UIKit sheets and the perspective turn stay on the original clock.
    'last_seen':[(702,711,778,784,352)],
    'message_privacy_legacy':[(438,448,556,567,357)],
    'message_privacy':[(91,99,171,179,349),(420,430,576,591,349),(688,700,949,958,351)],
    'business_intro':[(-1,0,540,541,340)],
    'business_links':[(383,396,517,532,344)],
    'business_bots':[(116,126,399,410,505)],
    'pm_noforwards':[(-1,0,27,33,362),(315,324,401,408,360),(595,602,624,631,360),(769,775,780,781,360)],
    'quick_replies':[(-1,0,110,115,338),(217,232,600,601,341)],
    'translations':[(-1,0,211,216,468),(270,277,502,506,469),(524,531,540,541,468)],
    'effects':[(-1,0,54,61,341),(609,621,896,902,339),(922,927,1011,1020,335),(1057,1076,1080,1081,339)],
    # Start, fully visible, last fully visible, out. End of feather in px.
    'rich_formatting': [(-1,0,122,127,377),(725,730,840,841,379)],
    'todo':[(-1,0,34,40,365),(246,253,520,531,359),(575,598,600,601,335)],
    'wallpapers':[(-1,0,54,60,364),(161,168,239,247,358),(615,621,870,871,359)],
}

class NativeEdge:
    def __init__(self,e):
        self.name=e.key
        self.windows=WINDOWS[self.name]
        key=self.name+'/'+TERMS[self.name] if self.name in TERMS else self.name
        file=U/'takes/edge35'/key/'source/take.mp4'
        self.source=engine.VideoSource(str(file))
        e.metadata['edge']={'build':'b35','input':str(file.relative_to(U)),'sha256':sha(file)}
        h=max(window[4] for window in self.windows)
        self.crop=(0,0,1206,h)
        self.y=np.arange(h,dtype='f')[:,None]
        self.last=-1
        self.stream=None

    @lru_cache(5)
    def fetch(self,index):
        if self.last<0 or index<self.last or index==self.source.count-1:
            if self.last<0:self.last=0
            return self.source.frame(self.crop,index)
        if self.stream is None:
            self.stream=iter(enumerate(self.source.frames(self.crop,0,self.source.count)))
            self.last=-1
        while self.last<index:
            self.last,self.image=next(self.stream)
        return self.image

    def paste(self,i,f,ref=False):
        for a,b,c,d,end in self.windows:
            if not a<i<d:continue
            t=smooth((i-a)/(b-a))*smooth((d-i)/(d-c))
            at=i
            if self.name=='message_privacy_legacy':at-=332
            if self.name=='quick_replies' and 300<=i<=328:at+=1
            if self.name=='translations' and 125<=i<=150:at-=1
            if self.name=='effects' and 922<i<=1011:at=998
            if ref:new=self.source.frame(self.crop,at)
            else:new=self.fetch(at)
            alpha=(ramp((end-self.y[:end])/35.)*t).astype('f')
            layer=f[:end]
            alpha=np.broadcast_to(alpha,layer.shape[:2]).copy()
            if self.name=='effects' and 922<i<=1011:
                # Keep the independently timed burst of hearts above the
                # registered native top surface. Use a matte from this take.
                hue=layer[...,0].astype('f')-layer[...,1]
                hearts=cv.dilate((hue>49).astype('f'),cv.getStructuringElement(cv.MORPH_ELLIPSE,(19,19)))
                alpha*=1.-cv.GaussianBlur(hearts,(17,17),3.0)
            cv.blendLinear(new[:end],layer,alpha,1.-alpha,layer)
            break
        return f
