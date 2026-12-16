from capture import *
from concurrent.futures import ThreadPoolExecutor
import numpy as np, hashlib, re
from fractions import Fraction
out=W.parent.parent/'outputs/Review-5'
def probe(p):
 return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,pix_fmt,width,height,nb_read_frames,r_frame_rate,avg_frame_rate','-of','json',p]))['streams']
def refs():
 a={}
 for plat in ('iOS','Android'):
  target=out/'.originals'/plat; target.mkdir(parents=True,exist_ok=True)
  for k in sorted(recipes):
   p=P/'premium_promo_videos'/plat.lower()/(k+'.mp4')
   g=target/(k+'.m4v')
   if not g.exists():shutil.copyfile(p,g)
   info=probe(p)[0]
   a[plat+'/'+k]=[int(info['nb_read_frames']),info.get('avg_frame_rate'),info['width'],info['height']]
   if a[plat+'/'+k][0]!=recipes[k]['frames'] or info.get('avg_frame_rate')!='60/1':print(plat,k,recipes[k]['frames'],a[plat+'/'+k],flush=True)
 (W/'refs.json').write_text(json.dumps(a))
def inspect(p):
 id=p.parent.name+'/'+p.stem
 g=W/'qa'/(id.replace('/','-')+'.json')
 if g.exists() and json.loads(g.read_text()).get('sha256')==hashlib.sha256(p.read_bytes()).hexdigest() and not os.getenv('FORCE'):return json.loads(g.read_text())
 a=probe(p)
 v=a[0]
 n=int(v['nb_read_frames']); err=[]
 if len(a)!=1 or any(v.get(key)!=want for key,want in [('color_space','bt709'),('color_transfer','bt709'),('color_primaries','bt709'),('codec_name','h264'),('pix_fmt','yuv420p'),('width',780),('height',1170),('avg_frame_rate','60/1')]):err.append(str(a))
 if n!=json.load(open(W/'refs.json'))[id][0]:err.append('len='+str(n))
 h=subprocess.run(['ffmpeg','-v','error','-xerror','-threads','3','-nostdin','-i',p,'-map','0:v:0','-fps_mode','passthrough','-f','framemd5','-'],capture_output=True,text=True,check=True)
 if h.stderr:err.append(h.stderr[:80])
 lines=[l.split(',') for l in h.stdout.splitlines() if not l.startswith('#')]
 if len(lines)!=n or any(i!=int(l[2]) or 1!=int(l[3]) for i,l in enumerate(lines)):err.append('timestamps')
 if lines[0][-1]!=lines[-1][-1]:err.append('endpoints')
 m=subprocess.check_output(['ffmpeg','-v','error','-xerror','-nostdin','-threads','3','-i',p,'-vf','scale=200:300:flags=area,format=gray','-fps_mode','passthrough','-f','rawvideo','-'])
 a=np.frombuffer(m,'u1').reshape(n,300,200)
 f=np.abs(np.diff(a.astype('i2'),axis=0)).mean((1,2))
 z=np.where(f>.1)[0]
 gaps=np.diff(z)
 ix=np.argsort(-gaps)[:3]
 checks={'clip':id,'frames':n,'flags':err,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'loop':round(float(f[-1]),2),'peaks':{str(i+1):round(float(f[i]),1) for i in np.argsort(-f)[:5]},'rests':{str(z[i]+1):int(gaps[i]-1) for i in ix},'seam':[round(float(x),2) for x in [*f[-6:],*f[:4]]]}
 g.write_text(json.dumps(checks))
 print(id,n,err or 'ok',checks['loop'],list(checks['peaks'].items())[:1],flush=True)
 return checks
if __name__=='__main__':
 if 'refs' in sys.argv:refs()
 else:
  files=[p for folder in ['iOS','Android'] for p in sorted((out/folder).glob('*.mp4'))]
  with ThreadPoolExecutor(int(os.getenv('JOBS','2'))) as pool:r=list(pool.map(inspect,files))
  (W/'audit.json').write_text(json.dumps(r,indent=2))
  print('total',len(r),'errors',[(s['clip'],s['flags']) for s in r if s['flags']])
