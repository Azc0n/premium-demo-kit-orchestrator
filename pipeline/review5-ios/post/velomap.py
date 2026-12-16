from rawtravel import *
from more import track
from shutil import copy2
sys.path.insert(0,str(V))
import normalize as nm
nm.FFMPEG=str(P/'pipeline/bin/ffmpeg');nm.FFPROBE=str(P/'pipeline/bin/ffprobe')
def optimize(p,v,target,idx0,idx1,orig):
 xp=np.arange(len(p));dy=np.maximum(.4,np.diff(target,prepend=0))
 prev=np.full(len(p),np.inf);prev[idx0]=0
 back=[]
 for i,y in enumerate(target):
  if not i:continue
  absolute=((p-y)/(.24*dy[i]+.42))**2
  phase=.04*np.minimum(6,abs(xp-orig[i]))**2
  dv=((p[None,:]-p[:,None]-dy[i])/(.1*dy[i]+.3))**2
  dc=prev[:,None]+dv+absolute+phase
  dc[xp[:,None]>=xp[None,:]]=np.inf
  dc[p[:,None]>=p[None,:]-.001]=np.inf
  prev=dc.min(0);back.append(dc.argmin(0))
 pos=int(np.argmin(prev));q=[pos]
 assert np.isfinite(prev[pos]),'too few distinct display phases'
 for step in back[::-1]:pos=int(step[pos]);q.append(pos)
 q=np.array(q[::-1])
 assert int(q[0])==idx0
 return q
def maptravel(d,tag,first=359):
 tmp=W/'retime'/f'run{tag}'/'ios'/M;tmp.mkdir(parents=True,exist_ok=True)
 if not (W/f'raw-{tag}-more.csv').exists():track18(d,tag)
 ar=np.loadtxt(W/f'raw-{tag}-more.csv',delimiter=',');ids=ar[:,0].astype(int);p=ar[:,2];v=ar[:,1]
 mapping=json.loads((d/'trimmed.map.json').read_text())
 assert len(mapping)==390
 idx=np.array(mapping[first:first+30])-ids[0]
 ref=np.loadtxt(W/'ref-more.csv',delimiter=',')[-30:,2]
 start=np.flatnonzero(p>0.9)[0]-1
 assert start>0 and abs(p[-1]-503)<4,(p[-1],start)
 start=min(start,max(idx[0],mapping[first-1]-ids[0]+1))
 target=(p.max()-p[start])*ref/ref[-1]+p[start]
 q=optimize(p,v,target,start,len(p)-1,idx)
 print('raw jumps',int(sum(v>.45)), 'raw median error, max',round(float(np.median(np.abs(p[q]-target))),3),round(float(np.abs(p[q]-target).max()),3))
 print('old speed',np.diff(p[idx]).round(2).tolist());print('new speed',np.diff(p[q]).round(2).tolist())
 print('new speed RMSE', np.sqrt(np.mean(np.diff(p[q]-target)**2)), 'vs',np.sqrt(np.mean(np.diff(p[idx]-target)**2)))
 assert np.sqrt(np.mean(np.diff(p[q]-target)**2))<2.25
 mapping[first:first+30]=ids[q].tolist()
 if first==359:mapping[389]=int(max(mapping[389],min(ids[-1],mapping[388]+1)))
 assert np.min(np.diff(np.array(mapping)[first-1:]))>=0
 print('orig f355-389:',json.loads((d/'trimmed.map.json').read_text())[355:]);print('new f355-389:',mapping[355:]);print('bounds',ids[0],ids[-1])
 (tmp/'trimmed.map.json').write_text(json.dumps(mapping))
 if '--encode' in sys.argv:
  print('encoding',flush=True)
  src=d/'take.raw.mp4';dst=tmp/'trimmed.mp4';(tmp/'finished').unlink(missing_ok=True)
  assert nm.encode(str(src),nm.probe(str(src)),mapping,str(dst))==390
  (tmp/'finished').touch();vid=raw(M,f'motion5/retime/run{tag}')
  print('decoded',track(vid)[-31:].round(1).tolist(),flush=True)
 if '--apply' in sys.argv:
  assert d==(V/'ios'/M) and tag=='19' and (tmp/'finished').exists() and (d/'finished').exists() and (tmp/'trimmed.mp4').stat().st_size>10000000
  for name in ['trimmed.map.json','trimmed.mp4']:
   src=d/name
   if not (tmp/('prior-'+name)).exists():copy2(src,tmp/('prior-'+name))
   out=d/('retime-'+name);copy2(tmp/name,out);out.replace(src)
if __name__=='__main__':
 tag=sys.argv[1]
 d=V/'ios'/M if not (V/'retired'/f'run{tag}'/'ios'/M).exists()else V/'retired'/f'run{tag}'/'ios'/M
 maptravel(d,tag,360 if tag=='18' else 359)
