"""Sparse midpoints at measured stalls. Native timing and unchanged areas preserved."""
import numpy as np, cv2 as cv, finish_clip as engine
from pathlib import Path
import json,os
def between(a,b):
 h,w=a.shape[:2];r=(w//2,h//2)
 def small(x):return cv.cvtColor(cv.resize(x,r,interpolation=cv.INTER_AREA),cv.COLOR_RGB2GRAY)
 u,v=map(small,[a,b])
 if cv.mean(cv.absdiff(u,v))[0]<.46:
  return cv.addWeighted(a,.5,b,.5,0)
 def mid(x,u,v):
  algo=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
  algo.setFinestScale(0)
  m=algo.calc(u,v,None)
  q=cv.resize(m,(w,h))
  q*=-1.
  q[:,:,1]+=np.arange(h,dtype='f')[:,None]
  q[:,:,0]+=np.arange(w,dtype='f')
  return cv.remap(x,q,None,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
 y,z=mid(a,u,v),mid(b,v,u)
 out=cv.addWeighted(y,.5,z,.5,0)
 return out
class Midpoints(engine.VideoSource):
 def __init__(self,edit,frames):
  super().__init__(str(edit.path))
  self.cues=sorted(set(frames))
  edit.metadata['interpolated']=self.cues
 def frames(self,crop,start,count):
  prior=None
  stream=super().frames(crop,start,count)
  now=next(stream)
  for n in range(start,start+count):
   future=next(stream,None)
   if n in self.cues and prior is not None and future is not None:
    shot=between(prior,future)
   elif n+1 in self.cues:
    shot=now.copy()
   else:shot=now
   yield shot
   prior,now=now,future
def prepare(edit):
 k=edit.key
 if k not in ('wallpapers','business_bots','pm_noforwards','todo','effects','rich_formatting','business_links','quick_replies'):return
 board=json.loads((edit.d/'board.json').read_text())
 q=board['jitters']
 if k=='rich_formatting' and edit.revision!='v1' and edit.take=='eighth':
  from scrolling import setup
  setup(edit)
  q=[n for n in q if not (300<n<523)]
 if k=='pm_noforwards':
  bias=[2,5,3,2,0]
  for t,m in zip(edit.taps['taps'],bias):t['t']=(round(t['t']*60)+m)/60
 if k=='todo' and edit.take=='seventh':
  edit.n-=3;edit.extra=['--start-frame','3']
  for t in edit.taps['taps']:t['t']=(round(t['t']*60)-3)/60
  q+=[447]
 if k=='effects':
  # Heavy expansion builds the pane 2–3 frames after the touch.
  edit.taps['taps'][1]['t']+=1/60
 fixes={'second/business_bots':[290,299]}
 q+=fixes.get(edit.take+'/'+k,[])
 if k=='rich_formatting' and edit.revision=='v3':
  q+=[277,279,304]
  edit.shifts={i:x for i,x in edit.shifts.items()if int(i)>=306}
  edit.metadata['scroll_alignment']=edit.shifts
 if k=='business_links' and edit.revision=='v2':q+=[56]
 if k=='wallpapers' and edit.revision=='v2':q+=[456]
 if k=='todo' and edit.revision=='v2':q+=[28]
 if k=='pm_noforwards' and edit.revision=='v3':q+=[9,25,119,207,372]
 if k=='quick_replies' and edit.revision=='v3':edit.metadata['hand_only']=[41,111]
 extra=json.loads(Path('holds.json').read_text())
 q+=extra.get(edit.take+'/'+k,[])
 edit.timeline=Midpoints(edit,q)
