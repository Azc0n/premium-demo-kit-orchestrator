from master import *
from capture import recipes
fine=W/'four/fine'
ad=json.load(open(fine/'recipes.json'))
def plan(pl,k):
 ios=pl=='iOS';d=source(pl,k)
 latest=video(k,pl,'test').exists()
 if ios:
  if latest:d=V/'ios'/k
  taps=d/'final_taps.json'
  r=recipes[k]
  f=next(d/i for i in ('trimmed.mp4','assembly.mkv','scene.mkv','tags.mp4','take.mp4') if (d/i).exists())
  processor={'wallpapers':V/'wall-finish.py','pm_noforwards':V/'pm-finish.py','more_upload':V/'inline.py','emoji_status':P/'pipeline/tools/finish_clip.py'}.get(k,P/'pipeline/tools/finish_clip.py')
  region=r['region'];blend=0
 else:
  if latest:
   test=[p.parent for p in (AND/'raw').rglob('touches.json') if p.parent.parent.name==k]
   if test:d=max(test,key=lambda u:(u/'touches.json').stat().st_mtime)
  f=next(d/i for i in ('composed.mkv','scene.mkv','dismissed.mkv',k+'.android.en.cut.mov') if (d/i).exists())
  taps=d/'touches.json'
  region='top'
  processor=(W/'four/richpass' if k=='rich_formatting' else fine)/'finish.py'
  blend=ad[k]['dissolve'] if k in ('animated_emoji','peer_colors','no_ads','pm_noforwards','translations') else 0
 assert f.exists() and taps.exists(),(f,taps)
 return f,taps,processor,region,blend
def job(q):
 pl,k=q
 dest=V/'render'/pl;dest.mkdir(parents=True,exist_ok=True)
 target=dest/(k+'.mp4')
 work=V/'edits'/pl/k;work.mkdir(exist_ok=True,parents=True)
 if target.exists() and 'REDO' not in os.environ:return
 f,taps,processor,region,blend=plan(pl,k)
 s=processor.read_text()
 a=s.index(' -> None:',s.index('def composite_ring('))+len(' -> None:')
 b=s.index('class AvatarPopOverlay',a)
 s=s[:a]+'\n'+Path('ringfn').read_text()+s[b:]
 anchor='    def finished(i: int, frame: np.ndarray) -> np.ndarray:\n'
 assert s.count(anchor)==1
 s=s.replace(anchor,'''    from cuts import Edit
    edit=Edit(src,geo,os.environ["FEATURE"],os.environ["PLATFORM"])
    from cadence import prepare
    prepare(edit,total)
'''+anchor+'''        from polish import polish
        frame=polish(edit,i,edit(i,frame))
''')
 s=s.replace('"-preset", preset,','"-threads","4","-preset", preset,').replace('"error", "-nostdin", "-i", self.path','"error", "-nostdin", "-threads","3","-filter_threads","1","-i", self.path')
 s=s.replace("rc-lookahead=0:", "rc-lookahead=24:aq-mode=2:aq-strength=0.85:scenecut=0:").replace('"-g", str(FPS)', '"-g", str(4*FPS)')
 temp=work/(k+'.mp4')
 script=work/'grade.py';script.write_text(s)
 c=work/'custom.json'
 if c.exists():taps=c
 n=json.load(open('refs.json'))[pl+'/'+k][0]
 with open(work/'grade.log','w') as out:
  args=[sys.executable,script,'finish','--in',f,'--region',region,'--out',temp,'--taps',taps,'--frames',str(n),'--seam','force','--allow-seam','--preset','fast','--crf','12']
  if blend:args+=['--dissolve-to-start',str(blend)]
  print(time.strftime('%T'),pl,k,f.relative_to(W),flush=True)
  r=sp.run(args,env=dict(os.environ,FEATURE=k,PLATFORM=pl,FRESH=str(int(video(k,pl,"test").exists())),W=str(fine),PYTHONPATH=str(V)),stdout=out,stderr=-2)
  if r.returncode:print('FAILED',pl,k,flush=True);return
 os.replace(temp,target)
 (work/'done.json').write_text(json.dumps(dict(src=str(f.relative_to(W)),taps=str(taps.relative_to(W)),tool=str(processor)),indent=2))
 print(time.strftime('%T'),pl,k,'ok',flush=True)
def run(task):
 try:job(task)
 except Exception as err:
  import traceback
  print('ERROR',task,err,flush=True)
  traceback.print_exc()
if __name__=='__main__':
 pl=sys.argv[1]; jobs=sys.argv[2:]
 if pl=='both': queue=[(p,k) for k in jobs for p in ('iOS','Android')]
 else:queue=[(pl,k)for k in jobs]
 with ThreadPoolExecutor(int(os.getenv('COUNT','1'))) as ex:list(ex.map(run,queue))
