from phase import *
from concurrent.futures import ThreadPoolExecutor
def output(k,pl,m):return V/'track'/pl/m/(k+'.npz')
def track(f):
 # Sparse feature velocities and high frequency energy, only for analysing cadence and focus.
 frames_n=len(f);n=frames_n-1; l,h,w=f.shape
 fp=np.zeros((n,8,6,5),'f');s=np.zeros((n,10),'f')
 def tile(a):return a.reshape(-1,12,h//12,8,w//8).mean(axis=(2,4),dtype='f')
 def absorb(a):return np.asarray([tile(a[i])[0] for i in range(len(a))])
 energy=tile(np.abs(np.diff(f.astype('i2'),axis=0)))
 across=tile(np.abs(f[2:].astype('i2')-f[:-2]))
 ink=absorb([cv.Laplacian(z,cv.CV_16S).__abs__() for z in f])
 levels=tile(f)
 mask=np.zeros((h,w),'u1')
 for i in range(n):
  x,y=f[i],f[i+1]
  d=cv.absdiff(x,y)
  s[i,0]=d.mean()
  if s[i,0]<.10:continue
  mask[:]=cv.dilate((d>7).astype('u1'),np.ones((7,7),'u1'))
  p=cv.goodFeaturesToTrack(x,220,.009,5,mask=mask,blockSize=5)
  if p is None or len(p)<3:continue
  q,t,err=cv.calcOpticalFlowPyrLK(x,y,p,None,winSize=(13,13),maxLevel=3,criteria=(3,16,.035))
  use=(t[:,0]>0)&(err[:,0]<25)&(q[:,0,0]>=1)&(q[:,0,1]>=1)&(q[:,0,0]<w-1)&(q[:,0,1]<h-1)
  a=p[use,0];delta=(q[use,0]-a)*(402./w)
  if len(a)<3:continue
  speeds=np.linalg.norm(delta,axis=1)
  idx=(np.minimum((a[:,1]*8/h).astype('i'),7)*6+np.minimum((a[:,0]*6/w).astype('i'),5))
  weight=lambda vals=None:np.bincount(idx,weights=vals,minlength=48).reshape(8,6)
  cnt=weight();den=np.maximum(1,cnt)
  fp[i]=np.stack((cnt,weight(delta[:,0])/den,weight(delta[:,1])/den,weight(speeds)/den,weight(np.abs(delta[:,1]))/den),axis=-1)
  sm=np.sort(speeds)
  s[i,1:]=[len(p),len(a),np.mean(speeds),np.mean(delta[:,0]),np.mean(delta[:,1]),sm[int(len(sm)*.75)],sm[int(len(sm)*.9)],sm[int(len(sm)*.98)],np.mean(speeds>1.3)]
 return dict(motion=fp,stats=s,ink=ink,levels=levels,energy=energy,across=across)
def measure(x):
 k,pl,m=x;p=video(k,pl,m)
 dest=output(k,pl,m)
 sha=hashlib.sha256(p.read_bytes()).hexdigest()
 if dest.exists() and np.load(dest)['sha']==sha:return
 start=time.time()
 f=frames(p,288,True)
 assert len(f)==json.load(open('refs.json'))[pl+'/'+k][0],(k,len(f))
 dat=track(f)
 dest.parent.mkdir(exist_ok=True,parents=True)
 np.savez(dest,**dat,sha=sha)
 print(time.strftime('%T'),k,pl,m,len(f),round(time.time()-start,1),flush=True)
if __name__=='__main__':
 order=list(dict.fromkeys(['ai_compose','quick_replies','business_links','animated_emoji','message_privacy','infinite_reactions','last_seen','business_bots','more_upload','rich_formatting','gifts','effects','advanced_chat_management','greeting_message','away_message','profile_badge','wallpapers',*keys]))
 with ThreadPoolExecutor(int(os.getenv('J','3'))) as pool:list(pool.map(measure,[(k,p,m) for k in order for p in ('iOS','Android') for m in sys.argv[1:] if video(k,p,m).exists()]))
