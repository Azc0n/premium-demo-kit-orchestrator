from paths import *
import capture,normalize,iosstep,traceback
os.environ['W']=str(V)
catalog=json.load(open(W/'third/catalog.json'))
def prepare(k):
 d=V/'ios'/k
 prior=W/catalog['iOS/'+k]['src']
 r=capture.recipes[k]
 if (prior/'timeline.txt').exists():shutil.copyfile(prior/'timeline.txt',d/'timeline.txt')
 if 'composite' not in r and (prior/'custom.json').exists() and (d/'taps.json').exists():
  tt=json.load(open(d/'taps.json'));t=tt['taps']; old=json.load(open(prior/'taps.json'))['taps']
  new=json.load(open(prior/'custom.json'))['taps']
  if k=='infinite_reactions' and len(new)>len(t):t.insert(4,new[4]);old.insert(4,new[4])
  if len(t)==len(old)==len(new):
   for j,(a,b) in enumerate(zip(old,new)):
    if t[j]['kind']!=b['kind']:continue
    for attr in ['t','x','y']:
     t[j][attr]=round(t[j][attr]+b[attr]-a[attr],5)
    if b['kind']=='drag' and b.get('to'):t[j]['to']=b['to']
   (d/'custom.json').write_text(json.dumps(tt,indent=2))
def process(k):
 d=V/'ios'/k
 prepare(k)
 r=capture.recipes[k]
 rendered=False
 if 'composite' not in r and not r.get('scene') and k!='folder_tags':
  iosstep.sample(k,True)
  if (d/'better.map.json').exists():
   iosstep.render(k)
   rendered=True
 if not rendered:sp.run(['zsh','finish.zsh',k],check=True)
 print('ready',k,time.strftime('%T'),flush=True)
if __name__=='__main__':
 if len(sys.argv)>1:
  for k in sys.argv[1:]:process(k)
 else:
  while True:
   for k in keys:
    d=V/'ios'/k
    if not (d/'normready').exists() or any((d/x).exists() for x in ('finished','processfail','manual')):continue
    print('process',k,time.strftime('%T'),flush=True)
    try:process(k)
    except Exception:
     traceback.print_exc(); (d/'processfail').touch()
   if (V/'stopfinish').exists():break
   time.sleep(1.8)
