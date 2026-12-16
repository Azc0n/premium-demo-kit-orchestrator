from paths import *
def inspect_targets(override=True):
 manifest={}
 for pl in ('Android','iOS'):
  for k in keys:
   v=V/'render'/pl/(k+'.mp4'); meta=V/'edits'/pl/k/'done.json'
   if not v.exists() and video(k,pl,'test').exists() and override:v=video(k,pl,'test')
   if not v.exists():print('unfinished',pl,k);continue
   if 'render' not in v.parts:
    source=(V/'ios'/k if pl=='iOS' else AND/'raw/clips'/k/'out')
   elif k=='folder_tags':source=V/'folds'/pl
   elif meta.exists():source=W/json.load(open(meta))['src']
   else:source=W/json.load(open(W/'four/catalog.json'))[pl+'/'+k]['src']
   assert source.exists(),source
   dest=V/'stage'/pl/v.name
   def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
   sig=sha(v)
   if not dest.exists() or sha(dest)!=sig:
    tmp=dest.with_suffix('.moving')
    sp.run(['cp','-c',v,tmp],check=True);os.replace(tmp,dest)
   manifest[pl+'/'+k]=dict(media=str(v.relative_to(W)),source=str(source.relative_to(W)),sha=sig,v4=sha(video(k,pl)),newTake=source.is_relative_to(V/'ios') or source.is_relative_to(AND))
 (V/'selected.json').write_text(json.dumps(manifest,indent=1))
 print('master',len(manifest),'new sessions',sum(t['newTake'] for t in manifest.values()),'copied',sum(t['sha']==t['v4'] for t in manifest.values()))
if __name__=='__main__':inspect_targets('--draft' in sys.argv)
