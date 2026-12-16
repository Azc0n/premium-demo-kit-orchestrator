from pathlib import Path
from functools import lru_cache
import sys, os, cv2 as cv,numpy as np,json,importlib.util
import finish_clip as engine
P=Path(os.environ['P'])/'pipeline'
def focus(name):
 spec=importlib.util.spec_from_file_location('_focus'+name,P/'review5-ios/post/focus'/(name+'.py'))
 mod=importlib.util.module_from_spec(spec)
 sys.modules[spec.name]=mod
 spec.loader.exec_module(mod)
 return mod
class Timeline:
 kind='video';r_frame_rate='60/1';width=1206;height=2622;tags_note='simulator timeline at native 3x'
 def __init__(self,edit,recipe):
  self.k=edit.key
  self.a,self.b,u,n=self.time=recipe
  self.count=n
  self.ua,self.ub=u
  self.first=self.a[2]-self.a[1]+1
  self.second=self.b[2]-self.b[1]+1
  self.limit=self.first+self.ua+self.second+self.ub
  assert self.limit<=n
  self.src=[]
  edit.taps={'screen_width_pt':402,'taps':[]}
  for j,part in enumerate((self.a,self.b)):
   tag,lo,hi=part
   src=edit.d/tag/'source'
   v=engine.VideoSource(str(src/'take.mp4'))
   self.src.append(v)
   assert hi<v.count
   for t in json.loads((src/'taps.json').read_text())['taps']:
    frame=round(t['t']*60)
    if lo<=frame<=hi:
     tapbias={'last_seen':{269:3,378:5,549:8,898:3},'message_privacy_legacy':{360:1},'message_privacy':{45:1,584:2,674:2}}[self.k].get(frame,0)
     t['t']=(frame+tapbias-lo+(self.first+self.ua if j else 0))/60
     edit.taps['taps'].append(t)
  edit.path=Path(self.src[0].path)
  self.effect=focus('legacy' if self.k=='message_privacy_legacy'else 'finish_clip')
  edit.metadata['timeline']=recipe
  if self.k=='last_seen':
   d=json.loads((edit.d/'B/board.json').read_text())['delta']
   self.jump=int(np.argmax(d[560:590])+560)
   edit.metadata['badge']=self.jump
 @lru_cache(maxsize=12)
 def still(self,j,n,full=False):
  return self.src[j].frame((0,0,1206,2622 if full else 1809),n)
 def frame(self,crop,n):
  assert n==0 or n>=self.limit,(n,self.limit)
  return self.still(0,self.a[1]).copy()
 def change(self,outtag,a,b,n):
  legacy=self.k=='message_privacy_legacy'
  incoming=1-outtag
  before=self.still(outtag,a,legacy);after=self.still(incoming,b,legacy)
  for index in range(n):
   u=(index+1)/(n+1)
   if legacy:
    result=self.effect.flip_frame(before,after,u,'right'if outtag else'left')
   elif self.k=='last_seen':
    result=self.effect.swap_frame(before,after,u,1206/780,'down'if outtag else'up')
   else:
    q=engine.ease_cubic_bezier(.42,0.,.58,1.,u)
    result=engine.cube_frame(before,after,q,'right'if outtag else'left')
   yield result.copy()if not result.flags.writeable else result
 def frames(self,crop,start,count):
  from updates import smooth,mix
  assert start==0 and count==self.count-1
  for j,part in enumerate((self.a,self.b)):
   tag,lo,hi=part
   values=self.src[j].frames(crop,lo,hi-lo+1)
   for n,f in enumerate(values,lo):
    if self.k=='message_privacy_legacy'and j==0 and 360<=n<372:
     # Fade out the old check and ease the newly selected state in.
     f=mix(self.still(0,358),self.still(0,374),smooth((n-359)/12))
    if self.k=='message_privacy'and j==0 and 46<=n<62:
     before=self.still(0,44);after=self.still(0,63)
     f=mix(before,after,smooth((n-45)/13))
     y=1180
     u=smooth((n-47)/15)
     dy=round(64*(1-u))
     f[y:]=mix(before[y:],after[y-dy:len(after)-dy],u)
    if self.k=='last_seen'and j==1 and self.jump-7<=n<self.jump+35:
     # The native subtitle jumps to a blank placeholder. Show old and
     # new labels on either side of a brief fading transition.
     cut=np.s_[1219:1315,85:1122]
     m=np.s_[1105:1219,320:914]
     original=self.still(1,self.jump-10)
     a=original[cut]
     b=self.still(1,self.jump+3)[cut]
     c=self.still(1,self.jump+35)[cut]
     # During an account state refresh the entire native label (incl.
     # name) momentarily disappears. Keep its name while the subtitle changes.
     f[m]=mix(original[m],f[m],smooth((n-self.jump-26)/8))
     f[cut]=mix(a,b,smooth((n-self.jump+7)/10)) if n<=self.jump+2 else mix(b,c,smooth((n-self.jump-2)/16))
    if self.k=='last_seen'and j==1 and n==775:
     from motion import between
     f=between(self.still(1,774),self.still(1,776))
    yield f
   yield from self.change(j,hi,(self.b if not j else self.a)[1],self.ub if j else self.ua)
  for _ in range(count-self.limit):yield self.still(0,self.a[1]).copy()
def join(edit):
 recipes={'message_privacy_legacy':(('A',300,404),('B',106,235),(51,51),360),
          'message_privacy':(('S',0,232),('C',447,849),(30,30),720),
          'last_seen':(('A',227,448),('B',482,950),(33,31),780)}
 recipe=recipes[edit.key]
 edit.timeline=Timeline(edit,recipe)
 edit.region='top'; edit.n=recipe[-1]
