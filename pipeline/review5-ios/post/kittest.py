from phase import *
out=P/'pipeline/review5-ios'
src=P/'pipeline/clips'
data=json.load(open(out/'takes.json'))
allpaths=set();lost=set()
for tag,v in data.items():
 d=out/v['dir']
 k=tag.split('/')[0]
 if (src/k/'assets').is_dir() and not (d.parent/'assets').exists() and not (d.parent/'assets').is_symlink():
  (d.parent/'assets').symlink_to(os.path.relpath(src/k/'assets',d.parent))
 assert Path(v['original']).exists(),(tag,v['original'])
 assert v['finalHash']==hashlib.sha256(video(k,'iOS','new').read_bytes()).hexdigest()
 def walk(o,y):
  if type(o) is dict:
   for key,val in o.items():
    if key not in ['seeds','_needs','_placeholders','_stage2','_comment']:walk(val,y)
  if type(o) is list:
   for val in o:walk(val,y)
  if type(o)==str and len(o)<300 and o.endswith(('.mp4','.webp','.png','.tgs','.jpg','.json','.jpeg','.ogg','.gif','.m4a','.heic','.mov','.webm','.wav')) and not ('://' in o):
   if not (y/o).is_file():lost.add((tag,o))
   else:allpaths.add((y/o).resolve())
 for file in [d/'profile.json',d/'script.json']:walk(json.load(open(file)),d)
 if 'qr-assets' in v['options']:
  a=P/v['options']['qr-assets']
  if (a/'qr-studio.json').exists(): walk(json.load(open(a/'qr-studio.json')),a)
print('verified local asset paths',len(allpaths),'exceptions',len(lost))
for combo in sorted(lost)[:12]:print(*combo)
