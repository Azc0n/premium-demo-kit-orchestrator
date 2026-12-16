from fresh import *
M='more_upload'
def track(arr):
 y=np.stack([cv.cvtColor(p,cv.COLOR_RGB2GRAY) for p in arr])
 disp=[]
 for t in range(339,390):
  q=y[t-1,5:430,44:330]
  b=y[t,5:430,44:330]
  pts=cv.goodFeaturesToTrack(q,300,.04,6)
  if pts is None:disp.append(0);continue
  ends,ok,err=cv.calcOpticalFlowPyrLK(q,b,pts,None,winSize=(23,23),maxLevel=5,criteria=(cv.TERM_CRITERIA_EPS |cv.TERM_CRITERIA_COUNT,24,.01))
  vector=(ends-pts).reshape(-1,2)
  candidates=vector[(np.abs(vector[:,0])<5)&(ok[:,0]>0)&(err[:,0]<16)]
  v=np.median(candidates[:,1]) if len(candidates) else 0.
  disp.append(round(float(v),2))
 return np.array(disp)
def edge(arr,lo,hi):
 y=np.stack([cv.cvtColor(p,cv.COLOR_RGB2GRAY) for p in arr[lo:hi]])
 z=[]
 for t,f in enumerate(y):
  isSheet=(f[:,27:363]>199).mean(1)>.82
  runs=[int(k[0])for k in np.split(np.flatnonzero(isSheet),np.where(np.diff(np.flatnonzero(isSheet))>1)[0]+1)if len(k)>10]
  z.append(runs[0] if runs else 585)
 return z
if __name__=='__main__':
 for k in (['ref','v3']+sys.argv[1:]):
  a=get(M,k)if k in ('ref','v3','new')else raw(M,k)
  spd=track(a);y=spd.cumsum()
  print(k,'opening:',edge(a,122,155))
  print(k,'dismiss:',edge(a,269,292))
  print(k, [(t,round(float(v),1),int(s))for t,v,s in zip(range(339,390),spd,y) if abs(v)>.5 or t>=379])
  np.savetxt(W/f'{k}-more.csv',np.stack([np.arange(339,390),spd,y],axis=1),delimiter=',',fmt='%.2f')
