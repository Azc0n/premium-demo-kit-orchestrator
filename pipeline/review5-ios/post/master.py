from paths import *
from concurrent.futures import ThreadPoolExecutor
cat=json.load(open(V/'baseline.json'))
def source(pl,k):
 p=W/cat[pl+'/'+k]['source']
 return p if p.is_dir() else p.parent
def tapskin(s):
 a=s.index('    """Alpha-blend',s.index('def composite_ring('))
 b=s.index('class AvatarPopOverlay',a)
 return s[:a]+Path('ringfn').read_text()+s[b:]
def setup():
 s=(P/'pipeline/tools/finish_clip.py').read_text()
 anchor='    def finished(i: int, frame: np.ndarray) -> np.ndarray:\n'
 assert s.count(anchor)==1
 s=s.replace(anchor,'''    from cuts import Edit
    edit=Edit(src,geo,os.environ['FEATURE'],os.environ['PLATFORM'])
'''+anchor+'''        frame=edit(i,frame)
''')
 s=s.replace('"-preset", preset,','"-threads","4","-preset", preset,')
 Path('export.py').write_text(tapskin(s))
def deliver(q):
 pl,k=q;d=source(pl,k)
 dir=V/'render'/pl;dir.mkdir(exist_ok=True,parents=True)
 f=d/('assembly.mkv' if pl=='iOS' else 'composed.mkv')
 taps=d/('final_taps.json' if pl=='iOS' else 'touches.json')
 g=dir/(k+'.mp4')
 total=json.load(open('refs.json'))[pl+'/'+k][0]
 with open(V/'logs'/('export-'+pl+'-'+k+'.log'),'w') as out:
  sp.run([sys.executable,'export.py','finish','--in',f,'--region','top','--out',g,'--taps',taps,'--frames',str(total),'--seam','force','--allow-seam','--preset','fast'],env=dict(os.environ,FEATURE=k,PLATFORM=pl),check=True,stdout=out,stderr=-2)
 print(pl,k,'ok',flush=True)
if __name__=='__main__':
 setup()
 with ThreadPoolExecutor(int(os.getenv('COUNT','1'))) as ex:list(ex.map(deliver,[(pl,k) for k in sys.argv[1:] for pl in ['Android','iOS']]))
