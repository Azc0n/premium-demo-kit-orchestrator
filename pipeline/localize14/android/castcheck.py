"""Check every destination against the names actually seeded in the take."""
from stage import *
import collections,traceback

def full(p):
    return (p.get('title') or ((p.get('firstName') or '')+' '+(p.get('lastName') or ''))).strip()

def records(pf):
    return list(pf.get('contacts',[]))+list(pf.get('groups',[]))+list(pf.get('channels',[]))

def audit(code,key):
    q=stage(WORK/'validation'/code/key,code,key,6.)
    issues=[];changes=set()
    for part,file in profiles(key).items():
        pf=read(q/file)
        sc=read(q/pf['script'])
        names=[full(v)for v in records(pf)]
        refs={'me','self',full(pf.get('me',{})),language(code)[2].get('SavedMessages'),'Saved Messages',*names}
        refs.update(v.get('firstName') for v in records(pf))
        for k,n in collections.Counter(names).items():
            if k and n>1:issues.append(f'duplicate {k}')
        def check(x,path):
            if isinstance(x,dict):
                for k,v in x.items():check(v,path+(k,))
            elif isinstance(x,list):
                for v in x:check(v,path)
            elif isinstance(x,str) and x:
                if path[-1] in ('peer','reactor','recipient','dialogOrder','members','sender') and x not in refs:
                    issues.append(path[-1]+' '+x[:48])
                if path[-1]=='target' and x.startswith('chatList.row:') and x[13:].removesuffix('.avatar') not in refs:issues.append(x)
        check(sc,('sc',));check(pf,('pf',))
        old=WORK/'takes'/code/key/file
        if not old.exists():continue
        orig=read(old)
        for o,n in zip(records(orig),records(pf)):
            if full(o)!=full(n):
                if any((full(o).endswith(' '+str(n).zfill(3)) for n in range(1,331))):continue
                changes.add(full(o)+' → '+full(n))
        if key in ('gifts','emoji_status','last_seen','message_privacy_legacy','peer_colors','message_privacy') and full(orig['me'])!=full(pf['me']):
            changes.add(full(orig['me'])+' → '+full(pf['me']))
    return {'issues':sorted(set(issues)),'names':sorted(changes)}

if __name__=='__main__':
    rows={}
    for code in LANGS:
        rows[code]={}
        for name in NAMES:
            try:item=audit(code,name)
            except Exception:item={'issues':[traceback.format_exc()],'names':[]}
            if any(item.values()):rows[code][name]=item
        save(WORK/'casting.json',rows)
        print(code,'links',sum(bool(x['issues']) for x in rows[code].values()),'reshoot',[k for k,x in rows[code].items() if x['names']],flush=True)
