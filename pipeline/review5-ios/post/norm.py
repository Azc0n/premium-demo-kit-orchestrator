from capture import *
import traceback
def norm(name):
 r=recipes[name]
 for tag,*_ in r.get('takes',[('',)]):
  d=W/'ios'/name/tag
  if (d/'normalized').exists(): continue
  if not (d/'recorded').exists():raise RuntimeError('no recording')
  scr=json.loads((d/'script.json').read_text())
  assert 'done {"aborted":false' in (d/'autopilot.log').read_text() or '"aborted":false' in (d/'autopilot.log').read_text()
  cmd=[sys.executable,W/'normalize.py',d,'--no-retime','--allow-bad','--anchor-beat','0']
  dur=max(scr['duration'],r['frames']/60 if not tag else 0)
  if name=='message_privacy' and tag=='S':dur=7.1
  if name=='message_privacy_legacy' and tag=='B':dur=4
  cmd+=['--duration',str(dur)]
  print(time.strftime('%H:%M:%S'),'normalizing',name,tag,flush=True)
  with open(d/'norm.log','w') as lf:subprocess.run(cmd,stdout=lf,stderr=subprocess.STDOUT,check=True)
  log=(d/'norm.log').read_text()
  if 'sync bar (' not in log:raise RuntimeError('Missing sync bar')
  j=json.loads((d/'take.json').read_text())
  print('Done',name,tag,j['frame0_take_seconds'],j['drops'],j['repeats'],flush=True)
  (d/'normalized').touch()
 (W/'ios'/name/'normready').touch()
if __name__=='__main__':
 if len(sys.argv)>1:
  for k in sys.argv[1:]:norm(k)
 else:
  while True:
   for key in recipes:
    path=W/'ios'/key
    if not (path/'ready').exists() or (path/'normready').exists() or (path/'normerror').exists():continue
    try:norm(key)
    except Exception:traceback.print_exc();(path/'normerror').touch()
   if (W/'stopnorm').exists():break
   time.sleep(2)
