from pathlib import Path
import os,sys,subprocess,numpy as np,json,cv2 as cv
from functools import lru_cache
p=Path(os.environ['P'])/'pipeline'
sys.path.insert(0,str(p/'review5-ios/post'))
import normalize as norm
cv.setNumThreads(1)
def trim(k,save=False):
 d=Path(os.environ['U'])/'takes'/('second' if k=='profile_badge' else 'first')/k
 src=d/'source/take.raw.mp4'
 read=lambda fn:json.loads((d/fn).read_text())
 n=read('source/take.json')['frames']
 top=read('script.json')['region']=='top'
 old=np.array(read('source/mapping.json'))
 start=read('source/take.json')['frame0_take_seconds']
 cache=Path(k+'-preview.npz')
 if cache.exists():
  r=np.load(cache);t=r['t'];x=r['x']
 else:
  t=(np.array(norm.frame_times(str(src)))-start)*60
  raw=subprocess.check_output([norm.FFMPEG,'-hide_banner','-v','error','-threads','3','-filter_threads','1','-fflags','+igndts','-i',str(src),'-vf','crop=1206:1808:0:'+('0' if top else '814')+',scale=164:246:flags=area,format=gray,setpts=N/(60*TB)','-fps_mode','passthrough','-enc_time_base','1/6000','-f','rawvideo','-'])
  x=np.frombuffer(raw,np.uint8).reshape(-1,246,164)
  assert len(t)==len(x),(len(t),len(x))
  np.savez(cache,t=t,x=x)
 @lru_cache(None)
 def delta(a,b):return cv.mean(cv.absdiff(x[a],x[b]))[0]
 def values(mm):return np.array([0]+[delta(a,b)for a,b in zip(mm,mm[1:])])
 vals=values(old)
 def dips(a):return np.where(np.minimum(a[:-2],a[2:])>np.maximum(.6,a[1:-1]*4))[0]+1
 def test(mm):
  w=values(mm);print(k,'seam',round(delta(mm[0],mm[-1]),2),'dips',dips(w),'tail',np.round(w[-8:],1),'max',round(w.max(),1))
 test(old)
 refs=np.array([np.percentile(vals[max(0,i-4):i+5],62)for i in range(n)])
 shift=np.zeros(n)
 if k=='more_upload':
  shift[210:]=.75
  shift[252:]=1.6
 if k=='no_ads':shift[95:]=1
 if k=='profile_badge':shift[102:]=.5
 # From each simulator refresh keep the adjacent samples around its 60 Hz timestamp.
 ids=[]
 for i in range(n):
  reach=2.8 if k in ('more_upload','no_ads') else 2.2
  if k=='more_upload' and i>328:reach=4.0
  if k=='no_ads' and 42<i<83:reach=4.0
  g=np.flatnonzero(abs(t-i-shift[i])<=reach)
  ids.append(g if len(g)else np.array([old[i]]))
 choices=sorted((delta(a,b)+.022*(t[a]**2+(t[b]-n)**2),a,b) for a in ids[0]for b in ids[-1])
 _,first,last=choices[0];ids[0]=[first];ids[-1]=[last]
 print('chosen',first,last,round(t[first],2),round(t[last],2),'n',len(x),flush=True)
 state={first:(0.,first)};trace=[]
 for i in range(1,n):
  nexts={}
  typical=max(.04,refs[i])
  act=min(1,typical/.5)
  for j in ids[i]:
   if not any(a<=j for a in state):continue
   opts=[]
   for a,(cost,b) in state.items():
    if a>j:continue
    v=delta(a,j);prior=delta(b,a)
    u=(v+.04)/(typical+.04)
    ratio=(v+.09)/(prior+.09)
    uneven=min(3,abs(np.log(u)))**2*.72+min(2.,abs(np.log(ratio)))**2*.46
    penalty=min(1,(typical/.8)**2)*(45 if j==a else 8)*max(0.,1.-3.1*u)**2
    if min(v,prior)>1 and delta(j,b)<min(v,prior)*.33:penalty+=20
    opts.append((cost+act*uneven+penalty+.15*(t[j]-t[a]-1)**2,a))
   loss,father=min(opts)
   nexts[j]=(loss+.19*(t[j]-i-shift[i])**2,father)
  assert nexts,i
  trace.append({j:y for j,(_,y)in nexts.items()});state=nexts
 seq=[last]
 for ancestors in trace[::-1]:seq.append(ancestors[seq[-1]])
 seq=seq[::-1];test(seq)
 for lo,hi in {'no_ads':[(35,87),(118,150),(230,279)],'more_upload':[(0,45),(115,151),(259,291),(355,389)],'faster_download':[(260,295),(500,539)],'profile_badge':[(30,63),(142,175)]}[k]:
  print(lo,' '.join(str(round(v,1))for v in values(seq)[lo:hi]))
 seq=list(map(int,seq));Path(k+'-map.json').write_text(json.dumps(seq)+'\n')
 if save:norm.encode(str(src),norm.probe(str(src)),seq,str(Path(k+'-sample.mp4')))
if __name__=='__main__':
 for name in sys.argv[1:]:trim(name,True)
