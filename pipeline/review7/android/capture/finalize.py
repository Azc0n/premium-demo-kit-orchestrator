import os,json,subprocess,sys,time,datetime,re
from pathlib import Path
w=Path(os.environ['W']); p=Path(os.environ['P']); out=w/'mp4'; sys.path.insert(0,str(p/'pipeline/tools'))
recipes=json.loads((w/'recipes.json').read_text())
def ready(f):
 d=w/'clips'/f/'out'
 files=[d/f'{f}.android.en{tag}.cut.mov' for tag in ([t[0] for t in recipes[f]['takes']] if 'takes' in recipes[f] else [''])]
 return all(g.exists() for g in files) and max(g.stat().st_mtime for g in files)
def run(*args,check=True):
 return subprocess.run([sys.executable,str(w/'finish.py'),*map(str,args)],check=check)
def deliver(f):
 d=w/'clips'/f/'out'
 def src(tag='',suffix='cut.mov'):
  return d/f'{f}.android.en{tag}.{suffix}'
 r=dict(recipes[f])
 if f=='profile_badge':r['and_frames']=299
 if False and f=='last_seen':
  r['timeline']='A:0-448,swap:A@448>B:449-481:up,B:482-950,swap:B@950>A@0:951-981:down,A@0:982-989'
 if False and f=='message_privacy':
  r['timeline']='S:0-59,cube:S>B:60-90:left,B:91-179,cube:B>S:180-210:right,S:211-389,cube:S@389>C:390-419:left,C:420-959,cube:C@960>S@0:960-989:right'

 vid=src();taps=src('','taps.json')
 result=d/f'{f}.mp4'
 if 'takes' in r:
  inputs=[]
  for t in r['takes']:
   k=t[0]
   inputs+=['--take',f'{k}={src(k)}','--taps',f'{k}={src(k,"taps.json")}']
  if False and f=='message_privacy':
   inputs+=['--take',f'B={src("C")}']
  vid=d/'composed.mkv'; taps=d/'composed.taps.json'
  if not vid.exists() or not taps.exists() or vid.stat().st_mtime<ready(f):
   run('compose',*inputs,'--timeline',r['timeline'],'--region','top','--out',vid,'--taps-out',taps)
 elif f=='gifts':
  tmp=d/'dismissed.mkv'
  run('compose','--take',f'A={vid}','--taps',f'A={taps}','--timeline',r.get('dismiss', 'A:0-1077,dismiss:A>A@0:1078-1118:right,A@0:1119-1139'),'--out',tmp,'--region','top','--taps-out',d/'dismissed.taps.json')
  vid=tmp; taps=d/'dismissed.taps.json'
 elif r.get('scene'):
  scene=d/'scene.mkv'
  if not scene.exists() or scene.stat().st_mtime<ready(f):
   run('scene','--in',vid,'--out',scene,'--region','top','--label','Screenshot Blocked','--still',632,'--status-frame',198,'--status-height',39,'--frames',780)
  vid=scene
 doc=json.loads(taps.read_text())
 if f=='emoji_status':
  for t in doc['taps']:
   if t['kind']=='press':t['hold']=.19
   if t['kind']=='tap' and abs(t['x']-246)<2:t['x']=239
 if f=='infinite_reactions':
  for t in doc['taps']:
   if t['kind']=='press':t['hold']=1.11
 if f=='animated_userpics':
  # The enlarged moving avatar is centred at 71dp when the list row opens.
  doc['taps'][0]['x']=71
 if r['region']=='bottom':
  for t in doc['taps']:
   t['y']-=271
   if 'to' in t:t['to'][1]-=271
 if f in ('message_privacy','infinite_reactions','quick_replies'):
  for t in doc['taps']:
   if t['kind']=='drag':t['easing']='easeInOutQuad'
 adj=d/'touches.json'; adj.write_text(json.dumps(doc,indent=1))
 options=[]
 if f in ('animated_emoji','peer_colors','no_ads','pm_noforwards','translations'):
  options=['--dissolve-to-start',r['dissolve']]
 run('finish','--in',vid,'--out',result,'--region','top','--taps',adj,'--frames',r['and_frames'],'--seam','force','--allow-seam','--preset','fast',*options)
 v=run('verify','--in',result,'--sheet',d/'contact.png','--taps',adj,'--loop',*(['--status-bar','android'] if r['region']=='top' else []),check=False)
 print('verify',v.returncode)
 import shutil
 shutil.copy2(result,out/(f+'.mp4'))
if __name__=='__main__':
 out.mkdir(exist_ok=True)
 deliver(sys.argv[1])
