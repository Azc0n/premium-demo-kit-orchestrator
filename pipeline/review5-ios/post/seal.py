from phase import *
out=P/'pipeline/review5-ios'/'audit'
check={x['clip']:x for x in json.load(open('audit.json'))}
report=json.load(open('selected.json'))
media=json.load(open('refs.json'))
moments=json.load(open('moments.json'))
assert len(moments)==130 and len(check)==len(report)==len(media)==64
assert not any(t['flags'] for t in check.values())
assert sum(t['frames'] for t in check.values())==39654
for k,n in [('finalref',64),('finalprev',64),('finalcuts',len(moments))]:
 assert (V/'logs'/(k+'.log')).read_text().strip().endswith(f'completed {n} errors []')
assert (V/'logs/bg-final.log').read_text().count(' 26\n')>=2
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def vidsha(p):return sp.check_output(['ffmpeg','-v','error','-nostdin','-i',p,'-map','0:v:0','-c','copy','-f','streamhash','-hash','sha256','-'])
rows=[]
for pl in ('iOS','Android'):
 for k in keys:
  ident=pl+'/'+k
  selected=report[ident]
  val=check[ident]
  new=video(k,pl,'new')
  assert sha(new)==val['sha256']==selected['sha']!=selected['v4']
  assert (W/selected['source']).exists()
  assert val['frames']==media[ident][0]
  assert any(z[:2]==[pl,k] for z in moments)
  for model in ('ref','base','new'):
   p=video(k,pl,model)
   z=np.load(V/'track'/pl/model/(k+'.npz'))
   assert sha(p)==str(z['sha']) and len(z['ink'])==val['frames'],(model,k)
   if model!='new':
    copy=O/('.originals' if model=='ref' else '.previous')/pl/(k+'.m4v')
    if sha(copy)!=sha(p):assert vidsha(copy)==vidsha(p)
   rows.append(dict(platform=pl,feature=k,version=model,frames=int(len(z['ink'])),sha256=str(z['sha']),metrics=str(V/'track'/pl/model/(k+'.npz'))))
print('trusted matches',len(rows),'frames',sum(x['frames']for x in rows))
(out/'frame-pass.json').write_text(json.dumps(rows,indent=2))
for f in ['linkkit.py','kittest.py','seal.py','sparkle.py','altbadge.py','phase.py','checkplayer.swift','jump.swift','notes.py','tryplayer.zsh']:
 shutil.copyfile(V/f,out.parent/'post'/f)
for pl in ('iOS','Android'):
 for k in keys:
  if pl=='Android':
   post=P/'pipeline/review5-android/audit/exports'
   post.mkdir(exist_ok=True,parents=True)
   (post/(k+'.json')).write_text(json.dumps(check[pl+'/'+k],indent=1))
print('total bytes',sum(f.stat().st_size for f in O.glob('*/*.mp4')))
