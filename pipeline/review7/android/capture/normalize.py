import os,json,subprocess,sys,functools,collections,time
from pathlib import Path
import numpy as np
from recorder_adapter import takes, capture_check, find_flash
W=Path(os.environ['W']); p=Path(sys.argv[1])
stem=str(p)[:-len('take.json')]
take=json.loads(p.read_text()); raw=stem+'raw.webm'
f=p.parent.parent.name
tag=p.name.split('.android.en')[1].split('.')[0]
pf='profile.android.'+tag+'.json' if tag in ('A','B') else 'profile.owner.android.json' if tag=='S' else 'profile.android.json'
profile=json.loads((p.parent.parent/pf).read_text())
s=json.loads((p.parent.parent/profile['script']).read_text())
@functools.lru_cache(maxsize=1)
def small(video):
 r=subprocess.run(['ffmpeg','-v','error','-threads','3','-filter_threads','1','-i',video,'-vf','scale=224:488:flags=fast_bilinear,format=gray','-fps_mode','passthrough','-f','rawvideo','-'],check=True,capture_output=True)
 return np.frombuffer(r.stdout,np.uint8).reshape(-1,488,224)
capture_check.decoded_frames=small
capture_check.frame_pts=functools.lru_cache(maxsize=1)(capture_check.frame_pts)
ts=take['timeScale']
t=time.time()
pts=capture_check.frame_pts(raw)
flash=find_flash(raw,(take['go_offset']-1,take['go_offset']+6))
start=flash+ts*s['lead']
count=round((s['duration']+s.get('tail',.5))*60)
saved=Path(stem+'picks.json')
if saved.exists():
 prior=json.loads(saved.read_text())
 ids=prior['picks']
 assert prior['raw_frames']==len(pts) and abs(prior['start']-start)<0.002,'Saved frame selection belongs to a different recording'
 assert len(ids)==count and 0 <= ids[0] and ids[-1]<len(pts) and np.all(np.diff(ids)>0),'Invalid saved selection'
 c=dict(picks=ids,missed=prior['missed'],shift=prior['max_shift'])
 print('Restoring saved frame indices from', saved.name)
else:
 from fresh import _choose
 for span in (1.5,2.0,3.5,6.0,10.0):
  try:
   c=_choose(raw,ts,max_shift_slots=span,start=start,count=count,repeat_cost=4,jitter_slots=.25)
   break
  except ValueError:
   continue
 else:
  raise ValueError("No strictly increasing sequence in the captured frames")
picks=c['picks']
dt=np.diff(pts)*1000
print('Raw',len(pts),'fps',round(1e3/dt.mean(),1),'gap p99/max',float(np.percentile(dt,99)),float(dt.max()),'repeated IDs',int(np.sum(np.diff(picks)==0)), 'missed',c['missed'],'peak slot shift',c['shift'],'elapsed',time.time()-t,flush=True)
Path(stem+'picks.json').write_text(json.dumps({'picks':picks,'count':count,'missed':int(c['missed']),'max_shift':float(c['shift']),'start':start,'fps':round(1e3/dt.mean(),2),'raw_frames':len(pts)}))
small.cache_clear()
def group(vals):
 if len(vals)<64:return '+'.join('eq(n,%d)'%i for i in vals)
 m=len(vals)//2
 return 'if(lt(n,%d),%s,%s)'%(vals[m],group(vals[:m]),group(vals[m:]))
select=group(sorted(set(picks)))
# Keep the full 402dp width and sample once at the final width. Preserve a full screen for phone transitions.
h=1696 if f=='pm_noforwards' else 1170
crop='crop=1206:1809:0:%d:exact=1,'%(813 if s.get('region')=='bottom' else (406 if f in ('todo','wallpapers') else 180 if f=='effects' and s.get('usefulHeight')==467 else 0)) if h==1170 else ''
vf="select='%s',%sscale=780:%d:in_color_matrix=bt601:in_range=tv:flags=lanczos+accurate_rnd+full_chroma_int+full_chroma_inp,format=rgb24,settb=1/60,setpts=N"%(select,crop,h)
dec=['ffmpeg','-y','-v','error','-threads','3','-filter_threads','2','-i',raw,'-an','-vf',vf,'-fps_mode','passthrough']
enc=['-c:v','libx264rgb','-crf','0','-threads','4','-preset','ultrafast','-g','30','-enc_time_base','1:60','-video_track_timescale','60000',stem+'cut.tmp.mov']
if len(set(picks))==len(picks):
 subprocess.run(dec+enc,check=True)
else:
 d=subprocess.Popen(dec+['-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
 e=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','780x%d'%h,'-r','60','-i','-']+enc,stdin=subprocess.PIPE)
 for i,n in collections.Counter(picks).items():
  b=d.stdout.read(780*h*3)
  assert len(b)==780*h*3
  for _ in range(n):e.stdin.write(b)
 d.stdout.close();e.stdin.close();assert d.wait()==0 and e.wait()==0
os.replace(stem+'cut.tmp.mov',stem+'cut.mov')
print('normalized',f,tag,'elapsed',time.time()-t)
