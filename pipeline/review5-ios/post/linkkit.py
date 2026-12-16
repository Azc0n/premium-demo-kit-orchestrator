from phase import *
out=P/'pipeline/review5-ios'
root=P/'telegram-ios-master/tools/promo-demo/appstore'
src=P/'pipeline/clips'
data=json.load(open(out/'takes.json'))
for tag,value in data.items():
 k=tag.split('/')[0];group=out/'clips'/k
 d=out/value['dir']
 for name in ('profile.json','script.json'):
  path=d/name
  s=json.load(open(path))
  def rebase(o):
   if type(o) is dict:return {n:rebase(v) for n,v in o.items()}
   if type(o) is list:return [rebase(x) for x in o]
   if type(o)!=str or not o.endswith(('.mp4','.webp','.png','.tgs','.jpg','.json','.jpeg','.ogg','.gif','.m4a','.heic','.mov','.webm','.wav')) or len(o)>350 or (d/o).is_file() or '://' in o:return o
   for u in [src/k,V/'scripts'/k/'ios',root,src/k/'ios',V/'profiles'/k]:
    if not (u/o).is_file():continue
    target=(u/o).resolve()
    if not target.is_relative_to(P):
     cp=group/'extra'/target.name;cp.parent.mkdir(exist_ok=True)
     if not cp.exists():sp.run(['cp','-c',target,cp],check=True)
     assert cp.read_bytes()==target.read_bytes()
     target=cp
    return str(target)
   return o
  result=rebase(s)
  if result!=s:path.write_text(json.dumps(result,ensure_ascii=False,indent=2))
folder=out/'audit'
for f in ('verify.log','bg-final.log','finalref.log','finalprev.log','finalcuts.log'):
 shutil.copy2(V/'logs'/f,folder/f)
for f in ('audit.json','refs.json','selected.json'):shutil.copy2(V/f,folder/f)
for f in ['backgrounds.txt','review3.json']:
 saved=folder/f
 if saved.exists():saved.rename(folder/('previous-'+f))
