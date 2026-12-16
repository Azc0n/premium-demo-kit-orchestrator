from pathlib import Path
import os,sys,subprocess,json,functools
base=Path(os.environ['ANDROID7_OUT'])
project=Path(os.environ['ANDROID7_PROJECT'])
tools=project/'pipeline/tools'
post=project/'pipeline/review5-ios/post'
android=project/'pipeline/review5-android'
os.environ['PW']=str(project)
os.environ['PATH']=str(project/'pipeline/bin')+':'+os.environ['PATH']
sys.path[:0]=[str(tools),str(android/'post'),str(post)]
import finish_clip as engine
import cv2 as cv,numpy as np
from cuts import Edit as Old
cv.setNumThreads(1)
def load(name,changes):
 s=(android/'post'/f'{name}.py').read_text()
 for x,y in changes:assert x in s;s=s.replace(x,y)
 box={}
 exec(s,box)
 return box['fix']
intro=load('intros6',[('[(126,107,177),(306,279,354),(482,450,530)]','[(126,107,177),(303,279,343)]'),('182*s','193*s'),('281*s','267*s')])
from up7 import fix as uploader
effects=load('effects6',[
 ('4,239,400,301','4,187,400,246'),
 ('40,143,383,239','40,94,383,187'),
 ('129,302,356,407','129,246,356,407'),
 ('dy=140*(1-k)','dy=183*(1-k)'),
 ('(1-z)+90*(1-k)','(1-z)+118*(1-k)'),
 ('(284-T)','(215-T)'),
 ('v=ease((t-9)/11.)','v=ease((t-14)/7.)'),
 ('depth=cv.resize(cv.resize(src,(12,18),interpolation=cv.INTER_AREA),(w,h),interpolation=cv.INTER_CUBIC)','''depth=src.copy()
 r0,r1=round(86*s),round(417*s)
 depth[r0:r1]=cv.resize(np.vstack([src[r0-1:r0],src[r1:r1+1]]),(w,r1-r0),interpolation=cv.INTER_LINEAR)
 depth=cv.GaussianBlur(depth,(0,0),2.8*s)'''),
 ('q[:]=cv.addWeighted(q,1-alpha,area,alpha,0.)','''yy,xx=np.ogrid[:th,:tw]
  edge=np.minimum(np.minimum(xx+.5,tw-xx-.5),np.minimum(yy+.5,th-yy-.5)).astype('f')
  weight=(np.clip(edge/(4*s),0,1)*alpha)[...,None]
  q[:]=np.uint8(.5+q+(area.astype('f')-q)*weight)''')
]+[(str(a),str(b))for a,b in [(625,463),(631,471),(617,457),(644,484),(1050,690),(1058,698),(1069,709),(1072,712)]])
import scroll6,todo7,translate7,scroll7,walls7
def upload(self,i,frame):
    if 366 <= i <= 389:
        lead = self.rewind[i-358]
        if i >= 385:
            frame = lead.copy()
        else:
            offsets = np.arange(-512,95)
            template = lead[850:875,135:631:8,1].astype(np.int16)
            values = frame[offsets[:,None]+np.arange(850,875),135:631:8,1]
            diff = np.abs(values-template).mean((1,2))
            offset = int(offsets[np.argmin(diff)])
            print("preroll frame",i,offset,diff.min())
            assert diff.min() < 16.
            frame = frame.copy()
            top = max(408, -offset)
            frame[top+offset:830+offset,115:676] = lead[top:830,115:676]
    return uploader(self,i,frame)
def finish_chat(self,i,f):
 # Keep the captured sticker moving as the notice leaves. At the cut the
 # photographed message and call still have nine pixels of travel left.
 # Move them into register separately, never cross-fade two copies of text.
 first=self.still(0)
 def smooth(x):
  t=min(1.,max(0.,x));return t*t*(3-2*t)
 # Vertical offsets measured on the lower edge of the photo in this take.
 native=(59,58,55,52,49,46,43,39,37,35,31,29,26,24,21,19,17,15,13,11,9,8)[i-638]
 travel=(59,58,56,53,49,45,41,36,31,26,22,18,14,11,8,6,4,3,2,1,0,0)[i-638]
 shift=native-travel
 result=f.copy()
 # The top 200 pixels include the fixed glass header.
 result[:200]=mix(f[:200],first[:200],smooth((i-640)/18))
 result[200:905-travel]=f[200-shift:905-native]
 # The notice disintegrates over the call in the AVD. Let it fade below
 # the moving bubble on a clean patch of the recorded wallpaper.
 result[905-travel:1065-travel]=first[905:1065]
 if travel:
  y=1065-travel
  result[y:1065]=cv.resize(first[1050:1065],(780,travel),interpolation=cv.INTER_LINEAR)
 if i<648:
  offset=59-travel
  y=991+offset
  end=min(1064,1054+offset)
  result[y:end,167:612]=mix(self.still(637)[991:991+end-y,167:612],result[y:end,167:612],smooth((i-638)/10))
 # Reuse uncovered wallpaper at the same screen coordinates. The recorded
 # chat is pink and low contrast. Exclude the photos, controls, sticker,
 # incoming call and notice from both the sample and its destination.
 def background(rgb):
  r,g,b=cv.split(rgb[200:1065])
  m=((r>148)&(r<246)&(g>69)&(g<198)&(b>105)&(b<215)).astype('uint8')
  m[:300,:628]=0
  return cv.erode(m,np.ones((7,7),'u1'))
 if not hasattr(self,'underlay'):
  late=self.still(637)
  clear=background(first)
  available=np.maximum(clear,background(late))
  self.underlay=np.where(clear[:,:,None]!=0,first[200:1065],late[200:1065])
  self.available=available
 mask=cv.GaussianBlur((self.available*background(result)).astype('f'),(5,5),1.)
 if i<648:
  mask[y-200:end-200,167:612]=0
 area=result[200:1065]
 area[:]=np.uint8(.5+area+(self.underlay.astype('f')-area)*mask[:,:,None])
 result[1065:]=mix(f[1065:],first[1065:],smooth((i-640)/18))
 if i>=657:
  result[200:520]=first[200:520] if i>=658 else mix(result[200:520],first[200:520],.45)
 return result

def mix(a,b,u):return cv.addWeighted(a,1-u,b,u,0.)
class Edit:
 r=26
 pl='Android'
 ios=False
 def __init__(self,key):
  self.key=key;self.iterator=None
 @functools.lru_cache(maxsize=16)
 def still(self,i):return self.src.frame(self.geo.crop,i)
 def legacy_source(self,idx):return cv.copyMakeBorder(self.still([109,166,294,0][idx]),0,570,0,0,cv.BORDER_REPLICATE)
 def next(self,i,offset,count):
  if self.iterator is None:self.iterator=self.src.frames(self.geo.crop,i+offset,count)
  return next(self.iterator)
 def text(self,f,i,a,b,x,y,X,Y):
  if a<i<b:
   u=(i-a)/(b-a);u=u*u*(3-2*u)
   r=np.s_[y:Y,x:X]
   f[r]=mix(self.still(a)[r],self.still(b)[r],u)
 def __call__(self,src,geo,i,f):
  self.src=src;self.geo=geo;self.crop=geo.crop
  k=self.key
  if i in self.exposures:
   f=cv.cvtColor(cv.imread(str(self.exposures[i])),cv.COLOR_BGR2RGB)
  # Native clock ticks occasionally share the same illustration pose.
  # Add a short, localized double exposure on the exact frame at issue.
  if k=='pm_noforwards' and i in (30,340,401,406,459,475,579,607,614,621):
   f=f.copy()
   roi=np.s_[493:852,382:735]
   f[roi]=mix(f[roi],self.still(i+1)[roi],.46)
  if k=='more_upload' and i in (156,181):
   f=f.copy()
   roi=np.s_[:192,:]
   f[roi]=mix(f[roi],self.still(i+1)[roi],.4)
  if k=='translations' and i==155:
   f=f.copy()
   roi=np.s_[731:1060,92:481]
   f[roi]=mix(f[roi],self.still(i+1)[roi],.45)
  if k=='translations':
   if i==122:f=mix(self.still(121),self.still(123),.5)
   return translate7.fix(self,i,f)
  if k=='pm_noforwards' and i>=638:
   return finish_chat(self,i,f)
  if k=='pm_noforwards' and i==565:return mix(self.still(564),self.still(566),.5)
  if k=='wallpapers':return walls7.fix(self,i,f)
  if k=='todo':return todo7.fix(self,i,f)
  if k=='effects':
   if i in (464,465):
    f=f.copy()
    r=np.s_[776:917,:]
    f[r]=mix(self.still(463)[r],self.still(466)[r],(i-463)/3)
   return effects(self,i,f.copy())
  if k=='rich_formatting':return scroll7.fix(self,i,f.copy())
  if k=='more_upload':return upload(self,i,f)
  if k=='message_privacy_legacy':return Old.legacy(self,i+270,f)
  if k=='quick_replies':
   if i==329:return self.still(419).copy()
   if i>=228:return self.next(i,90,101)
   f=f.copy()
   for a,b in [(36,42),(93,97),(98,102)]:
    self.text(f,i,a,b,75,1074,296,1155)
   if i>=194:f[:]=self.still(220)
  elif k=='business_intro':
   if i==359:return self.still(360).copy()
   if i>=336:return mix(f,self.next(i,1,23),min(1,(i-336)/18))
   f=intro(self,i,f.copy())
  elif k=='profile_badge' and i==278:
   f=mix(self.still(277),self.still(279),.5)
  return f

# For a tap over a still page the stock approach ends one tick early.
# Use the preceding radius as the midpoint into the landing, keeping
# the action on its native frame and the release completely intact.
_stock_schedule=engine.tap_schedule
def soft_landing(tap,*args,**kwargs):
 sched=_stock_schedule(tap,*args,**kwargs)
 t=tap.frame
 if tap.kind=='tap' and t in (52,496,187,119,182,239,264) and t in sched:
  sched[t-1]=tuple((a+b)*.5 for a,b in zip(sched[t-2],sched[t]))
 return sched
def render(batch,k):
 if k in ('last_seen','message_privacy','profile_badge','rich_formatting'):
  engine.tap_schedule=soft_landing
 folder=Path(os.environ['ANDROID7_MEDIA'])/'bench'/batch
 out=folder/'clips'/k/'out'
 r=json.loads((folder/'recipes.json').read_text())[k]
 n={'translations':360,'quick_replies':330,'profile_badge':299}.get(k,r['and_frames'])
 path=out/('composed.mkv' if 'takes' in r else 'scene.mkv' if r.get('scene') else f'{k}.android.en.cut.mov')
 taps=out/'touches.json'
 dest=base/f'{k}.mp4'
 extra=['--dissolve-to-start',str(r['dissolve'])] if k=='no_ads' else []
 args=engine.build_parser().parse_args(['finish','--in',str(path),'--out',str(dest),'--region','top','--taps',str(taps),'--frames',str(n),'--seam','force','--allow-seam','--preset','fast','--crf','12',*extra])
 args.edit_frame=Edit(k)
 args.edit_frame.n=n
 args.edit_frame.exposures={int(x.stem.split('-')[1]):x for x in out.glob('exposure-*.png')}
 if k=='more_upload':args.edit_frame.rewind=np.memmap(folder/'lead.rgb',mode='r',dtype=np.uint8,shape=(32,1170,780,3))
 engine.cmd_finish(args)
 status=['--status-bar','android']if r['region']=='top' else []
 subprocess.run([sys.executable,tools/'finish_clip.py','verify','--in',dest,'--loop','--taps',taps,*status,'--sheet',base/'.logs'/f'{k}.png'],check=True)
 print('verified',k,batch)
if __name__=='__main__':render(*sys.argv[1:])
