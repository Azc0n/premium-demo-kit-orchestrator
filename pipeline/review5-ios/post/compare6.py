"""Per-frame visual audit at matched 60 Hz. Frame numbers in TSV start at 1."""
from phase import *
from peaks import rank
import csv
models=('ref','base','new')
def spec(pl,k,model):
 data=np.load(V/'track'/pl/model/(k+'.npz'))
 lum=data['levels']
 diff=data['energy'];next2=data['across'];ink=data['ink'];stats=data['stats']
 assert len(ink)==size[pl+'/'+k][0] and len(ink)==len(stats)+1
 # A-B-A reversal is flagged only if local contrast and the shape return
 # simultaneously and the neighbouring 36 x 36 sample has little residual.
 e=np.minimum(diff[1:],diff[:-1])
 bounce=np.where(next2<np.minimum(4.,.29*e),e,0.)
 jump=np.minimum(np.diff(ink,axis=0)[:-1],-np.diff(ink,axis=0)[1:])
 local=(bounce*np.clip(np.abs(jump)/22,0.,1.)).max((1,2))
 dip=np.maximum(0.,np.minimum(stats[2:,0],stats[:-2,0])-.2)*np.clip(1-5*stats[1:-1,0]/np.maximum(.01,np.minimum(stats[2:,0],stats[:-2,0])),0,1)
 peak=np.hypot(stats[:,4],stats[:,5])
 corner=np.maximum(.75*stats[:,6],peak)
 timed=np.vstack([lum.mean((1,2)),ink.mean((1,2)),np.r_[0,stats[:,0]],np.r_[0,corner],np.r_[0,stats[:,4]],np.r_[0,stats[:,5]],np.r_[0,local,0],np.r_[0,0,dip,0]]).T
 return timed
size=json.load(open('refs.json'))
folder=V/'comparisons';folder.mkdir(exist_ok=True)
def run():
 total=0;pairs=0;results=[];possible=[];beats=[]
 for pl in ('Android','iOS'):
  for k in keys:
   if not (V/'track'/pl/'new'/(k+'.npz')).exists():continue
   data=[spec(pl,k,m) for m in models];n=len(data[0]);total+=n;pairs+=1
   with open(folder/(pl+'_'+k+'.tsv'),'w') as f:
    w=csv.writer(f,delimiter='\t')
    w.writerow(['frame','seconds']+[m+'_'+v for m in models for v in ['luma','contrast','motion','speed','dx','dy','return','hold']]+['error_v4','error_v5'])
    D=np.hstack(data)
    for i,row in enumerate(D):
     w.writerow([i+1,'%.6f'%(i/60.)]+['%.3f'%v for v in row]+['%.3f'%abs(row[3]-row[j]) for j in [11,19]])
   tracks=np.stack(data)
   speeds=tracks[:,:,3]
   env=np.stack([np.convolve(x,np.ones(5)/5,'same') for x in speeds])
   gap=np.abs(env[1:]-env[0])
   for t in [6,7]:
    for i in np.argsort(-tracks[2,:,t])[:6]:
     x=tracks[2,i,t]
     if x>(12 if t==6 else 1.5):possible.append([round(float(x),2),pl,k,int(i),'pulse' if t==6 else 'hold'])
   results.append([pl,k,n,*[round(float(v),3) for v in [*gap.mean(1),*env.max(1),*tracks[:,:,6].max(1),*tracks[:,:,7].max(1)]]])
   peaks=[rank(k,pl,m)[-1] for m in models]
   beats.append([pl,k,*peaks])
 with open(folder/'summary.tsv','w') as f:
  w=csv.writer(f,delimiter='\t')
  w.writerow(['platform','feature','frames','v4_motion_distance','v5_motion_distance']+[item+'_'+name for name in ['fastest5','reverse','hold'] for item in models])
  w.writerows(results)
 (folder/'triage.json').write_text(json.dumps(sorted(possible,reverse=True)))
 (folder/'events.json').write_text(json.dumps(beats))
 print(pairs,total,'frame pairs')
 for r in sorted(possible,reverse=True)[:12]:print(*r)
if __name__=='__main__':run()
