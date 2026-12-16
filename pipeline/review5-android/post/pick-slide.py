import sys,json,subprocess as sp
from pathlib import Path
if Path(__file__).resolve().parent.name=="post":
 sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
f='profile_badge';p=Path('bench/'+sys.argv[1]+'/clips/'+f)
s=json.loads((p/'script.json').read_text())
raw=next((p/'out').glob('*raw.webm'))
fn=next((p/'out').glob('*picks.json'));info=json.loads(fn.read_text())
ids=info['picks'];new=ids[:]
rr=[(89,'slideClose402'),(204,'slideOpen402')]
ranges=[]
for first,key in rr:
 n=len(s[key]);ranges.append((ids[first-4],ids[first+n+2]))
select="select='" + '+'.join('between(n,%d,%d)'%(a,b) for a,b in ranges)+"',crop=1206:1620:0:108,scale=402:240:flags=fast_bilinear,format=gray"
src=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-threads','1','-filter_threads','1','-i',raw,'-an','-vf',select,'-fps_mode','passthrough','-f','rawvideo','-']),np.uint8).reshape(-1,240,402)
pos=0
for (a,b),(first,key) in zip(ranges,rr):
 im=src[pos:pos+b-a+1].astype(np.int16);pos+=len(im)
 pp=np.mean(np.sort(np.abs(im[:,:,1:]-im[:,:,:-1]),axis=1)[:,30:169],axis=1)
 x=np.argmax(pp,axis=1)+1
 if key=='slideOpen402':x=402-x
 track=s[key];n=len(track)
 print('Before',x[np.array(ids[first:first+n])-a].tolist())
 if key=='slideClose402':print('All',x[ids[first]-a:ids[first+17]-a].tolist())
 else:print('All',x[ids[first]-a:ids[first+17]-a].tolist())
 print('Target',track)
 # Recover the original phase by selecting complete, unique emulator frames.
 # No pixel motion synthesis. Minimize position and velocity error jointly.
 from recorder_adapter import capture_check
 pts=np.asarray(capture_check.frame_pts(str(raw)))
 ts=json.load(open(next((p/'out').glob('*take.json'))))['timeScale']
 u=(pts-info['start'])*60/ts
 assert len(u)==info['raw_frames']
 state={}
 for i,val in enumerate(track):
  k=first+i
  opts={}
  for q in range(ids[k-3],ids[k+3]+1):
   if q<=ids[first-1] or q>=ids[first+n]:continue
   phase=u[q]-k
   if abs(phase)>1.6 and q!=ids[k]:continue
   d=int(x[q-a])
   if i<=1 and abs(d-val)>90:d=0
   if i>=n-3 and abs(d-val)>90:d=402
   fit=.53*(d-val)**2 + 5.1*phase**2 + .7*(q!=ids[k])
   if i==0: opts[q]=(fit,[q],[d]);continue
   for qq,(score,hist,dist) in state.items():
    if qq>=q:continue
    speed=d-dist[-1];ideal=val-track[i-1]
    cost=score+fit+(speed-ideal)**2 + 1.6*(max(0, -speed)**2+max(0,speed-29)**2)
    if i>=2:cost+=.26*(speed-dist[-1]+dist[-2]-ideal+track[i-1]-track[i-2])**2
    if q not in opts or cost<opts[q][0]:opts[q]=(cost,hist+[q],dist+[d])
  state=opts
 score,hist,dist=min(state.values())
 print('New',dist,'error',np.mean(np.abs(np.asarray(dist)-np.asarray(track))))
 new[first:first+n]=hist
assert np.all(np.diff(new)>0)
if '--write' in sys.argv:
 info['picks']=new
 shift=np.abs(u[new]-np.arange(len(new)))
 info['max_shift']=float(shift.max());info['overhalf']=int((shift>.5).sum())
 fn.write_text(json.dumps(info))
