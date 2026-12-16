import re
from stage import *
def walk(data,prefix=''):
    if isinstance(data,dict):
        for k,v in data.items():
            if str(k).startswith('_'):continue
            yield from walk(v,prefix+'/'+k)
    elif isinstance(data,list):
        for v in data:yield from walk(v,prefix)
    elif isinstance(data,str):yield prefix,data
missing={}
for name in NAMES:
    src,_=inputs(name)
    _,tr,pack,peers=language('ru')
    for file in profiles(name).values():
        pf=read(src/file)
        sc=read(src/pf['script'])
        for k,v in [*walk(pf),*walk(sc)]:
            if not re.search('[A-Za-z]',v) or v in tr: continue
            if k.rsplit('/',1)[-1] not in {'firstName','lastName','title','label','text','bio','caption','response','question','reply','message','company','sender','address','description','name','shortcut','botName','about','button','hint','statusText','prompt','topic','author','value','transcription','en','subtitle','placeholder','displayName'}: continue
            if v.startswith(('assets/','https://','tg://','@','[','/')) and ' ' not in v:continue
            if k.endswith('Name') and ' ' not in v: continue
            if k.endswith('/name') and ' ' not in v:continue
            if k.startswith('/emojiPacks'):continue
            missing.setdefault(v,set()).add(name+' '+k)
save(WORK/'missing.json',{k:sorted(v) for k,v in missing.items()})
for i,(k,v) in enumerate(missing.items()): print(i, str(k)[:95],list(v)[0])
