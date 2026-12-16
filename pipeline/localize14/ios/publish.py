"""Publish a complete native pass. Keep delegated effects separate from Review 13 receipts."""
from native import *
import hashlib,uuid
sys.path.insert(0,str(P.parent))
from approved import master, result, publish,sha,english
from scene_spec import recipe
def plan():
    return read(P/'passes.json')
def ready(f):
    name=f.stem;lang=f.parent.name;data=read(f)
    flags=plan().get(name)
    if not flags or data['seam']>1.75 or data.get('v',0)<flags['v']:return False
    out=master(lang,'ios',name);out.parent.mkdir(exist_ok=True,parents=True)
    src=f.with_suffix('.mp4')
    if not src.is_file() or src.stat().st_mtime>f.stat().st_mtime or (data['lang'],data['name'])!=(lang,name):return False
    if not out.exists() or not os.path.samefile(src,out):
        if sha(src)!=data['sha256']:return False
        tmp=out.with_suffix('.'+uuid.uuid4().hex+'.tmp')
        os.link(src,tmp)
        tmp.replace(out)
    if flags.get('notes'):
        graded=english('ios',name) if lang=='en' else result(lang,'ios',name)
        receipt=graded.with_suffix('.json')
        if not graded.exists() or not receipt.exists() or receipt.stat().st_mtime_ns<out.stat().st_mtime_ns or read(receipt)['source']!=data['sha256'] or read(receipt).get('recipe')!=recipe(name,'iOS'):
            publish(lang,'iOS',name,out,flags['notes'],expected=data['sha256'])
            print(time.strftime('%T'),'Review 13',lang,name,flush=True)
    return True
if __name__=='__main__':
    for f in (I/'finished').glob('*/*.json'):
        if f.parent.name!='en':ready(f)
