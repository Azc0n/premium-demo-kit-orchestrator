"""Queue corrective captures without overwriting any previous take."""
from native import *
def schedule(lang,name,priority=1):
    assert name in read(BASE/'takes.json')
    raw=I/'raw'/lang/name
    if raw.exists() and not (raw/'ok.json').exists():raise RuntimeError('In progress '+str(raw))
    backup=I/'rejected'/lang/name/('retake-'+str(time.time_ns()))
    backup.mkdir(exist_ok=False,parents=True)
    if raw.exists():raw.rename(backup/'raw')
    for folder,suffix in [('finished','.json'),('finished','.mp4'),('masters','.mp4')]:
        src=I/folder/lang/(name+suffix)
        if src.exists():src.rename(backup/(folder+suffix))
    request=I/'priority'/(str(priority)+'-'+lang+'-'+name.replace('/','-')+'.json')
    tmp=request.with_suffix('.tmp')
    write(tmp,[lang,name])
    tmp.replace(request)
if __name__=='__main__':
    for lang in sys.argv[2:]:schedule(lang,sys.argv[1])
