"""Capture a single side of an already approved native two-part shot."""
from stage import *
import retry

def ticket(code,name):
    return WORK/'partial'/code/(name+'.json')

def reset(code,name,target,reason,scale):
    if len(profiles(name))<2 or target not in profiles(name):
        raise ValueError((code,name,target))
    archive=retry.reset(code,name,reason)
    save(ticket(code,name),dict(archive=str(archive/'take'),part=target,scale=scale))

def duplicate(folder,code,name,variant,file):
    task=ticket(code,name)
    if not task.exists():return False
    info=read(task)
    if info['part']==variant:return False
    old=Path(info['archive'])
    if not (old/file).exists():return False
    if not old.resolve().is_relative_to((WORK/'rejected').resolve()):return False
    current=read(folder/file)
    prior=read(old/file)
    for value in (current,prior):value['capture'].pop('timeScale',None)
    script=current['script']
    if current!=prior or read(folder/script)!=read(old/script):return False
    if (folder/'lang.xml').read_bytes()!=(old/'lang.xml').read_bytes():return False
    stem=name+'.android.en'+variant+'.'
    files=[old/'out'/(stem+suffix)for suffix in ('picks.json','take.json','taps.json','cut.mov','log')]
    if not all(f.exists() for f in files):return False
    if read(files[1])['language']!=code:return False
    for source in files:clone(source,folder/'out'/source.name)
    save(folder/'out'/('prior-'+variant+'.json'),dict(source=str(old),variant=variant))
    print('Retained native side',code,name,variant,flush=True)
    return True
