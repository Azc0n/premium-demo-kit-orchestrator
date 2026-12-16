from phase import *
srcs={hashlib.sha256(p.read_bytes()).hexdigest():p.name for p in (Path.home()/'Downloads/Backgrounds').glob('*.png')}
assert len(srcs)==9
for p in (V/'bg').glob('*.png'):assert p.stem in srcs[hashlib.sha256(p.read_bytes()).hexdigest()]
F=V
exec((W/'assets4/bgcheck.py').read_text().split('targets=',1)[1].split('def read_bg')[0].split('targets.update(')[1].rsplit(')',1)[0].join(['targets=', '']))
exec('def read_bg'+(W/'assets4/bgcheck.py').read_text().split('def read_bg')[1].split('def check')[0])
bgs=read_bg()
targets.update({'business_links':[111,399],'business_bots':[283],'emoji_status':[830,904],'message_privacy':[482],'effects':[0],'no_ads':[0]})
bg=json.load(open('bg/map.json'))
def check(pl,k,t):
 p=video(k,pl,'new')
 file=V/'qa'/('wall-'+pl+'-'+k+'-'+str(t)+'.json')
 a=hashlib.sha256(p.read_bytes()).hexdigest()
 if file.exists():
  last=json.load(open(file))
  if last[0]==a:return last[1:]
 im=frames(p,201,sel=[t])[0]
 scores=sorted([(round(geom(im,c)[0],2),g) for g,c in bgs.items()],reverse=True)
 file.write_text(json.dumps([a,*scores[0],*scores[1]]))
 return [*scores[0],*scores[1]]
for pl in ('iOS','Android'):
 verified=0
 for k,typ in bg.items():
  if k=='away_message':continue
  scores=[check(pl,k,t) for t in targets.get(k,[0])]
  print(pl,k,typ,' '.join(f'{label} {v}% vs {g} {z}%' for v,label,z,g in scores),flush=True)
  if max(v if label==typ else 0 for v,label,z,g in scores)>4: verified+=1
 print('verified',pl,verified)
