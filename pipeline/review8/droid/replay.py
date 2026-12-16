"""Finish, audit or reproduce the native Android recordings in this collection."""
from pathlib import Path
import argparse,functools,hashlib,json,os,subprocess,sys
import cv2 as cv,numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
cv.setNumThreads(1)
def read(p):return json.loads(p.read_text())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for data in iter(lambda:f.read(4194304),b''):h.update(data)
 return h.hexdigest()

def configure(project):
 global engine,grade
 os.environ.update(PW=str(project),PATH=str(project/'pipeline/bin')+os.pathsep+os.environ['PATH'])
 sys.path[:0]=[str(project/'pipeline/tools'),str(project/'pipeline/review5-android/post'),str(project/'pipeline/review5-ios/post')]
 import finish_clip as engine,grade
 original=engine.tap_schedule
 def schedule(tap,*args,**opts):
  schedule=original(tap,*args,**opts)
  t=tap.frame
  # Let the ring settle through the final two frames before finger-down.
  if tap.kind=='tap' and {t,t-1,t-2}.issubset(schedule):
   schedule[t-1]=tuple(a*.43+b*.57 for a,b in zip(schedule[t-2],schedule[t]))
  return schedule
 engine.tap_schedule=schedule

class Edit:
 r=26
 pl='Android'
 ios=False
 def __init__(self,batch,key,n):
  self.batch=batch;self.key=key;self.n=n
  self.out=batch/'clips'/key/'out'
  self.exposures={int(x.stem.split('-')[1]):x for x in self.out.glob('exposure-*.png')}
  if key=='more_upload':self.rewind=np.memmap(batch/'lead.rgb',mode='r',dtype=np.uint8,shape=(32,1170,780,3))
 def prefetch(self,ids):
  if hasattr(self,'samples'):return
  import r8cadence
  ids=sorted(set(list(ids)+r8cadence.extra(self.key)))
  expr='+'.join('eq(n,%d)'%idx for idx in ids)
  vf=f"select='{expr}',"+self.src._vf(self.geo.crop)
  cmd=['ffmpeg','-v','error','-threads','2','-filter_threads','1','-i',self.src.path,'-an','-vf',vf,'-fps_mode','passthrough','-f','rawvideo','-pix_fmt','rgb24','-']
  data=subprocess.run(cmd,check=True,capture_output=True).stdout
  self.samples=dict(zip(ids,np.frombuffer(data,np.uint8).reshape(len(ids),1170,780,3)))
 @functools.lru_cache(maxsize=19)
 def still(self,index):
  if index in getattr(self,'samples',{}):return self.samples[index]
  return self.src.frame(self.geo.crop,index)
 def legacy_source(self,idx):return cv.copyMakeBorder(self.still([379,436,436,0][idx]),0,570,0,0,cv.BORDER_REPLICATE)
 def __call__(self,src,geo,i,f):
  self.src=src;self.geo=geo;self.crop=geo.crop
  if i in self.exposures:f=cv.cvtColor(cv.imread(str(self.exposures[i])),cv.COLOR_BGR2RGB)
  from r8cadence import repair
  return grade.adjust(self,i,repair(self,i,f.copy()))
def render(batch,key,output,logs,project):
 recipe=read(batch/'recipes.json')[key]
 n=recipe['and_frames']
 edit=Edit(batch,key,n)
 folder=edit.out
 src=folder/('composed.mkv' if 'takes'in recipe else 'scene8.mkv' if recipe.get('scene') else f'{key}.android.en.cut.mov')
 if key=='folder_tags':
  from r8folders import animate
  src=animate(project,logs,folder)
 taps=read(folder/'touches.json')
 grade.retarget(key,taps)
 sidecar=logs/(key+'.touches.json')
 sidecar.write_text(json.dumps(taps,indent=2,ensure_ascii=False)+'\n')
 cross=grade.dissolve.get(key,0)
 args=engine.build_parser().parse_args(['finish','--in',str(src),'--out',str(output),'--region','top','--taps',str(sidecar),'--frames',str(n),'--seam','force','--allow-seam','--preset','fast','--crf','12','--dissolve-to-start',str(cross)])
 args.edit_frame=edit
 engine.cmd_finish(args)
 status=['--status-bar','android'] if recipe['region']=='top' else []
 subprocess.run([sys.executable,project/'pipeline/tools/finish_clip.py','verify','--in',output,'--loop',*status,'--sheet',logs/(key+'.png')],check=True)
 print('verified',key,batch.name,n,sha(output),flush=True)
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('clips',nargs='*')
 p.add_argument('--batch')
 p.add_argument('--project',type=Path,default=ROOT/'.local/current')
 p.add_argument('--bench',type=Path,default=ROOT/'.local/review8/droid/bench')
 p.add_argument('--out',type=Path,default=ROOT/'.local/render-review8/droid')
 p.add_argument('--logs',type=Path)
 p.add_argument('--sources',action='store_true')
 p.add_argument('--check',action='store_true')
 a=p.parse_args()
 launch=a.project.resolve();dest=a.out.resolve();logs=(a.logs or dest/'.logs').resolve()
 jobs=read(HERE/'jobs.json')if (HERE/'jobs.json').is_file() else {}
 if not a.sources and not a.check:
  configure(launch)
  logs.mkdir(parents=True,exist_ok=True);dest.mkdir(parents=True,exist_ok=True)
 if a.sources:
  from capture_project import verify_assets
  active=a.clips or list(jobs)
  verify_assets(launch,active)
  clients=read(HERE/'clients.json')
  for name in {jobs[clip]['apk'] for clip in active}:
   apk=a.bench.resolve().parent/'pre'/(name+'.apk')
   if sha(apk)!=clients[name]:raise ValueError('Unexpected client hash for '+name)
   print('Verified client',name,flush=True)
 for k in a.clips or list(jobs):
  job=jobs.get(k,{})
  batch=a.bench.resolve()/(a.batch or job['batch'])
  file=dest/(k+'.mp4')
  if a.sources:
   for name,digest in job['source_files'].items():
    if sha(batch/name)!=digest:raise ValueError(name)
   print('Verified recording',k,flush=True)
   continue
  if not a.check:
   render(batch,k,file,logs,launch)
  if not a.batch:
   if sha(file)!=job['sha256']:raise ValueError('Unexpected rendered hash for '+k)
   print('Verified output',k,flush=True)
if __name__=='__main__':main()
