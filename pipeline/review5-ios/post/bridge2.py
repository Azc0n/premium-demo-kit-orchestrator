from paths import *
import capture,iosstep,normalize,functools
from assess import analyze
def adjust(k):
 d=V/'ios'/k
 archive=V/'archive/bridge/ios'/k
 if not archive.exists():
  archive.parent.mkdir(exist_ok=True,parents=True)
  sp.run(['cp','-cR',d,archive],check=True)
  sp.run(['cp','-c',V/'candidates'/(k+'.mp4'),archive/'first_candidate.mp4'],check=True)
 m=np.array(json.load(open(archive/'trimmed.map.json')))
 raw=d/'take.raw.mp4'
 top=capture.recipes[k]['region']=='top'
 a=frames(raw,160,True,crop='crop=1206:1809:0:'+('0' if top else '813'))
 @functools.lru_cache(None)
 def delta(x,y):return float(cv.absdiff(a[x],a[y]).mean())
 def diff(u):return np.r_[0,[delta(x,y)for x,y in zip(u,u[1:])]]
 def valleys(e):
  neighbour=np.minimum(e[2:],e[:-2]);return np.where((neighbour>.34)&(e[1:-1]<.18*neighbour))[0]+1
 q=m.copy()
 for i in {'effects':[265,344,380,925],'more_upload':[38,316,320]}[k]:
  e=diff(q);glo=max(i-120,1);ghi=min(len(q)-2,i+119)
  if e[i]>.42 or min(e[i-1],e[i+1])<.35:continue
  cand=[]
  for j in range(glo,ghi+1):
   if abs(j-i)<2 or any(q[x]!=m[x] for x in range(min(i,j),max(i,j)+1)):continue
   phase=(q[j-1]+1,q[j])
   options=list(range(*phase))
   if max(e[j-1:j+2])<.60:options+=[q[j-1]]
   for b in options:
    left=delta(q[j-1],b);right=delta(b,q[j])
    typ=max(.1,np.median(e[max(1,j-3):j+4]))
    if typ>.56 and min(left,right)<max(.3,.42*typ):continue
    if max(left,right)>max(.8,1.45*e[j]) or max(left,right)>max(2,1.9*typ):continue
    if min(left,right)>.15 and delta(q[j-1],q[j])<.78*max(left,right):continue
    r=q.copy()
    if j<i:
     r[j+1:i+1]=q[j:i];r[j]=b
    else:
     r[i:j-1]=q[i+1:j];r[j-1]=b
    if np.any(np.diff(r)<0):continue
    cost=.007*abs(i-j)+.35*abs(left-right)/typ+.15*abs(left+right-2*typ)/typ
    cand.append((cost,j,b,left,right,r))
  for item in sorted(cand,key=lambda x:x[0]):
   cost,j,b,l,r,alt=item
   u=diff(alt)
   if len(valleys(u))<len(valleys(e)):
    q=alt;print('recovered',i,'at',j,b,round(l,2),round(r,2));break
  else:print('no bridge',i)
 print(k,'before',valleys(diff(m)),'after',valleys(diff(q)),flush=True)
 if np.array_equal(m,q) or not os.getenv('RENDER'):return
 (d/'better.map.json').write_text(json.dumps(q.tolist()))
 iosstep.render(k)
 print('check',analyze(V/'candidates'/(k+'.mp4'))['stalls'])
for k in sys.argv[1:]:adjust(k)
