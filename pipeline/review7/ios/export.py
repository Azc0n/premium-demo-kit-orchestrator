"""Finish recorded iOS 13.5.1 crops and touches from a normalized take."""
import hashlib, json,os,sys,subprocess,time
from pathlib import Path
from functools import lru_cache
import numpy as np,cv2 as cv
cv.setNumThreads(1)
P=Path(os.environ['P'])/'pipeline'
U=Path(os.environ['U'])
F=Path(os.environ['F'])
sys.path.insert(0,str(P/'tools'))
import finish_clip as engine
def read(p):return json.loads(Path(p).read_text())
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb')as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def smooth(t):t=max(0.,min(1.,t));return t*t*(3.-2.*t)
def mix(a,b,t):return cv.addWeighted(a,1.-t,b,t,0.)
class Edit:
 def __init__(self,key,take,revision='base'):
  self.key=key
  self.d=U/'takes'/take/key
  self.root=F/'.logs'/key/revision
  self.root.mkdir(parents=True,exist_ok=True)
  self.extra=[]
  self.timeline=None
  self.take=take
  self.revision=revision
  self.metadata={}
  self.offsets={'quick_replies':[2],'business_links':[1,5,5,4],'wallpapers':[2,5,6,6,7,1,2,2,1],'todo':[0,5,1],'effects':[0,0,2,0,0,5],'more_upload':[0,5,4],'voice_to_text':[2,2,1,4],'rich_formatting':[1,2,1,1,1,1,2],'no_ads':[3],'profile_badge':[2,6],'faster_download':[3,3,1]}
 def setup(self):
  k=self.key
  if k in ('last_seen','message_privacy','message_privacy_legacy'):
   from joined import join
   return join(self)
  self.path=self.d/'source/take.mp4'
  self.taps=read(self.d/'source/taps.json')
  self.region=read(self.d/'script.json')['region']
  self.n=read(self.d/'source/take.json')['frames']
  for t,offset in zip(self.taps['taps'],self.offsets.get(k,[])):
   t['t']=(round(t['t']*60)+offset)/60
  if k=='folder_tags':
   self.path=U/'folder/folds/iOS/pulse.mov'
  import updates
  updates.plan(self)
 @lru_cache(maxsize=20)
 def still(self,n):
  return self.src.frame(self.crop,n)
 def hook(self,src,geo,i,f):
  self.src=src
  self.crop=geo.crop
  import updates
  return updates.correct(self,i,f)
 def finish(self):
  k=self.key
  self.setup()
  stable=self.root/'taps.json'
  write(stable,self.taps)
  refs=read(P/'review5-ios/audit/refs.json')
  assert self.n<=refs['iOS/'+k][0],(self.n,refs['iOS/'+k])
  path=self.root/(k+'.mp4')
  a=engine.build_parser().parse_args(['finish','--in',str(self.path),'--out',str(path),'--region',self.region,'--frames',str(self.n),'--taps',str(stable),'--preset','fast','--crf','12','--seam','force','--allow-seam',*self.extra])
  a.edit_frame=self.hook
  old_cmd=engine.encoder_cmd
  def encoder(*args):
   cmd=old_cmd(*args)
   cmd[cmd.index('-preset'):cmd.index('-preset')]=['-threads','3']
   cmd[1:1]=['-filter_threads','1']
   return cmd
  engine.encoder_cmd=encoder
  oldopen=engine.open_source
  try:
   if self.timeline:engine.open_source=lambda _:self.timeline
   code=engine.cmd_finish(a)
   if code:raise SystemExit(code)
  finally:
   engine.open_source=oldopen;engine.encoder_cmd=old_cmd
  with (self.root/'verify.log').open('w') as out:
   status=subprocess.run([sys.executable,P/'tools/finish_clip.py','verify','--in',path,'--loop'],stdout=out,stderr=subprocess.STDOUT).returncode
  files=sorted(self.d.rglob('take.raw.mp4'))
  meta=dict(key=k,source=self.take,version=self.revision,frames=self.n,sha256=sha(path),verify=status,device=(files[0].parents[1]/'udid').read_text().strip(),inputs={str(p.relative_to(U)):sha(p)for p in files},**self.metadata)
  write(self.root/'metadata.json',meta)
  if status:raise SystemExit('Verification failed. See '+str(self.root/'verify.log'))
  self.publish()
  print(self.key,'verify',status,flush=True)
 def publish(self):
  import shutil
  target=F/(self.key+'.mp4')
  shutil.copyfile(self.root/target.name,target.with_suffix('.building'))
  target.with_suffix('.building').replace(target)
  shutil.copyfile(self.root/'metadata.json',self.root.parent/'chosen.json')
if __name__=='__main__':
 Edit(*sys.argv[1:]).finish()
