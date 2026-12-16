from badger import *
a=readraw();X=np.load(W/'badgeX.npy').astype(float);F=xs(get(B,'ref')).astype(float);orig=np.array(json.loads((d/'trimmed.map.json').read_text()))
idx=orig.copy()
def choose(i,j):
 data={(orig[i-1],orig[i]):(0,[int(orig[i])])}
 for t in range(i+1,j+1):
  nxt={};kmax=5
  for r in (range(orig[t]-kmax,orig[t]+kmax+1) if t<j else [orig[t]]):
   for (p,q),(cost,v) in data.items():
    if r<=q or r>q+4: continue
    vel=X[r]-X[q];prev=X[q]-X[p];speed=F[t]-F[t-1];init=F[t-1]-F[t-2]
    err=(vel-speed)**2*.47+(vel-prev)**2*2.0+max(0,abs(vel-prev)-8)**2*1.0+(X[r]-F[t])**2*.1
    err+=.46*(orig[t]-r)**2
    err+=2.2*(r-q-2 if (t<48 or t>155) else r-q-1)**2
    err+=6*(r-q-(q-p))**2 if t>157 or t<45 else (r-q-(q-p))**2
    if (q,r)not in nxt or nxt[q,r][0]>cost+err:nxt[q,r]=cost+err,v+[r]
  data=nxt
 _,r=min(data.values());idx[i:j+1]=r
 print(i,j,'changed',np.where(idx[i:j]!=orig[i:j])[0]+i)
 for pos in (F[i:j+1],X[orig[i:j+1]],X[idx[i:j+1]]):
  print('xy',pos.astype(int).tolist());print('velocity',np.diff(pos).astype(int).tolist(),'peak jerk',np.abs(np.diff(pos,n=2)).max(),'rms',np.sqrt(np.mean(np.diff(pos,n=2)**2)))
 print('map',r)
choose(30,58);choose(151,186)
(tmp/'trimmed.map.json').write_text(json.dumps(idx.tolist()))
if '--encode' in sys.argv:
 src=d/'take.raw.mp4';dest=tmp/'trimmed.mp4'
 assert nm.encode(str(src),nm.probe(str(src)),idx.tolist(),str(dest))==300
 (tmp/'finished').touch()
if '--apply' in sys.argv:
 assert (tmp/'finished').exists() and len(idx)==300
 for name in ['trimmed.map.json','trimmed.mp4']:
  src=d/name
  if not (tmp/('prior-'+name)).exists():copy2(src,tmp/('prior-'+name))
  o=d/('retime-'+name);copy2(tmp/name,o);o.replace(src)
