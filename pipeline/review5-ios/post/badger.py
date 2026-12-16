from velomap import *
B='profile_badge';d=V/'ios'/B;tmp=W/'retime/run18/ios'/B;tmp.mkdir(exist_ok=True,parents=True)
def xs(f):
 b=f[:,264:427].astype(np.int16);pink=(b[:,:,:,0]-b[:,:,:,1]>15).mean(1)
 x=(390-np.argmin(pink[:,::-1]>.5,axis=1)); x[(x==390)&(pink[:,0]>.5)&(pink[:,-1]>.5)&(pink.min(1)>.5)]=0
 return x
def readraw():
 dst=W/'frames'/'badge.18.raw.npy';v=d/'take.raw.mp4'
 if dst.exists() and dst.stat().st_mtime>v.stat().st_mtime:return np.load(dst,mmap_mode='r')
 n=json.loads((d/'take.json').read_text())['raw_frames'];ar=np.lib.format.open_memmap(dst.with_suffix('.tmp'),mode='w+',dtype='u1',shape=(n,585,390,3))
 with sp.Popen(['pipeline/bin/ffmpeg','-v','error','-nostdin','-threads','2','-filter_threads','1','-i',str(v),'-an','-vf','crop=1206:1809:0:0,scale=390:585:flags=area,format=rgb24','-fps_mode','passthrough','-enc_time_base','1/6000','-f','rawvideo','-'],stdout=sp.PIPE)as proc:
  for i in range(n):
   b=proc.stdout.read(585*390*3);assert len(b)==585*390*3
   ar[i]=np.frombuffer(b,'u1').reshape((585,390,3))
 ar.flush();dst.with_suffix('.tmp').rename(dst);return ar
if __name__=='__main__':
 ar=readraw();idx=np.array(json.loads((d/'trimmed.map.json').read_text()));reference=get(B,'ref')
 target=xs(reference);X=np.concatenate([xs(ar[i:i+80])for i in range(0,len(ar),80)])
 np.save(W/'badgeX.npy',X)
 for i,j in [(29,65),(148,190)]:
  print('ref',target[i:j].tolist());print('new',X[idx[i:j]].tolist())
  print('all',[(f,X[f].item())for f in range(idx[i],idx[j])if X[f]!=X[f-1]])
  print('use',idx[i:j].tolist())
