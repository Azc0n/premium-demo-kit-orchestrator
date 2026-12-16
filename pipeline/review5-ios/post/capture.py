import os,sys,subprocess,time,json,shutil,datetime
from pathlib import Path
W=Path(os.environ['W']); P=Path(os.environ['PW']); T=P/'telegram-ios-master'; C=P/'pipeline/clips'
sys.path.insert(0,str(P/'pipeline/tools'));from build_l10n import IOS_RECIPES as recipes
def cap(key,install=False):
 name,_,sel=key.partition(':')
 c=C/name; out=W/'ios'/name
 out.mkdir(parents=True,exist_ok=True)
 r=recipes[name]
 for tag,prof,ss,_ in r.get('takes',[('','profile.ios.json','ios','')]):
  if sel and sel!=tag: continue
  d=out/tag
  d.mkdir(parents=True,exist_ok=True)
  if (d/'take.raw.mp4').exists():
   arch=d.parent/(d.name+'.backup-'+str(int(time.time())))
   d.rename(arch);d.mkdir()
  scr=c/ss; pro=c/prof.format(plat='ios')
  if (W/"scripts"/name/ss/"script.json").exists():scr=W/"scripts"/name/ss
  if not pro.exists(): pro=c/'profile.ios.json'
  pro=W/'profiles'/name/pro.name
  cmd=[W/'record.sh',scr,'--profile',pro,'--language','en','--out',d,'--release']
  if not install:cmd+=['--no-install']
  if name in ['animated_emoji','emoji_status','infinite_reactions','gifts']:
   qr=c/'assets'
   if name=='gifts':qr=W/'profiles'/name/'qr5'
   if name=='animated_emoji':qr=c/'ios'
   if name=='infinite_reactions':qr=qr/'s3qr'
   if name in ["animated_emoji","infinite_reactions","emoji_status"]:qr=c/"assets"/"qr-review3"
   if name=='infinite_reactions':qr=W/'profiles'/name/'qr5'
   cmd+=['--qr-assets',qr]
  if name=='wallpapers':cmd+=['--qr-assets',T/'tools/promo-demo/qr-studio/assets']
  strings=c/'ios/en-fixes.strings'
  if strings.exists():cmd+=['--strings',strings]
  print(time.strftime('%H:%M:%S'),name,tag,pro.name,flush=True)
  shutil.copy2(scr/'script.json',d/'script.json');shutil.copy2(pro,d/'profile.json')
  with (d/'capture.log').open('w') as log:
   print(datetime.datetime.now().isoformat(), os.environ['DEMO_UDID'],cmd,file=log,flush=True)
   run=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
  if run.returncode:
   print('ERROR',name,tag,(d/'capture.log').read_text()[-700:],flush=True);return
  (d/'recorded').touch()
  install=False
 (out/'ready').touch()
if __name__=='__main__':
 for i,key in enumerate(sys.argv[1:]):
  try:cap(key, i==0 and os.getenv('INSTALL')=='1')
  except Exception as e:print('ERROR',key,e,flush=True)
