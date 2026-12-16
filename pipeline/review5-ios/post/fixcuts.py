from paths import *
import capture,normalize
os.environ['W']=str(V)
def fix(key):
 d=V/'ios'/key
 if not (d/'finished').exists():return
 (d/'manual').touch()
 archive=V/'archive/firstfix/ios'/key
 if not archive.exists():
  archive.parent.mkdir(parents=True,exist_ok=True)
  sp.run(['cp','-cR',d,archive],check=True)
  sp.run(['cp','-c',V/'candidates'/(key+'.mp4'),archive/'first.mp4'],check=True)
 if key=='last_seen':
  for tag in ['A','B']:
   b=d/tag
   m=json.load(open(archive/tag/'mapping.json'))
   if tag=='A':
    assert m[335]==354
    m[330:336]=m[329:335]
   if tag=='B':
    assert m[918]==1183
    m[918]=1184
   f=b/'take.raw.mp4';e=b/'revised.mp4'
   assert len(m)==normalize.encode(str(f),normalize.probe(str(f)),m,str(e))
   e.replace(b/'take.mp4')
   (b/'mapping.json').write_text(json.dumps(m))
 elif key=='infinite_reactions':
  m=json.load(open(archive/'trimmed.map.json'))
  assert m[365]==m[366]==638
  m[358:367]=m[357:366]
  m[357]=629
  f=d/'take.raw.mp4';e=d/'revised.mp4'
  assert len(m)==normalize.encode(str(f),normalize.probe(str(f)),m,str(e))
  e.replace(d/'trimmed.mp4')
  (d/'trimmed.map.json').write_text(json.dumps(m))
 else:raise ValueError(key)
 os.environ['REASSEMBLE']='1'
 sp.run(['zsh','finish.zsh',key],check=True)
for key in sys.argv[1:]:fix(key)
