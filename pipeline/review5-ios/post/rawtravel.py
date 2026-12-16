from fresh import *
M='more_upload'
def track18(d,tag=18):
 v=d/'take.raw.mp4'
 frames=json.loads((d/'trimmed.map.json').read_text());start=frames[352];end=frames[-1]+12
 out=sp.check_output(['pipeline/bin/ffmpeg','-v','error','-nostdin','-threads','2','-filter_threads','1','-i',str(v),'-an','-vf',f'trim=start_frame={start}:end_frame={end},crop=1206:1809:0:813,scale=390:585:flags=area,format=gray','-fps_mode','passthrough','-enc_time_base','1/6000','-f','rawvideo','-'])
 ar=np.frombuffer(out,dtype=np.uint8).reshape((-1,585,390))
 print('input',start,end,'got',len(ar))
 vel=[]
 for j,f in enumerate(ar):
  if not j:vel.append(0);continue
  z=ar[j-1,8:423,44:330];w=f[8:423,44:330]
  pts=cv.goodFeaturesToTrack(z,250,.035,6)
  ends,ok,err=cv.calcOpticalFlowPyrLK(z,w,pts,None,winSize=(23,23),maxLevel=5)
  vector=(ends-pts).reshape(-1,2)
  candidates=vector[(np.abs(vector[:,0])<5)&(ok[:,0]>0)&(err[:,0]<16)]
  v=np.median(candidates[:,1]) if len(candidates) else 0.
  vel.append(round(float(v),2))
 p=np.cumsum(vel)
 for j,v in enumerate(vel):
  if abs(v)>.25:print('raw %-4d'% (j+start),f'{v:6.1f}  sum {p[j]:6.1f}',f'used {frames.index(j+start)}'if j+start in frames else '')
 np.savetxt(W/f'raw-{tag}-more.csv',np.stack([np.arange(len(vel))+start,vel,p],axis=1),delimiter=',',fmt='%.2f')
if __name__=='__main__':
 d=V/'ios'/M;track18(d,sys.argv[1]if len(sys.argv)>1 else 18)
