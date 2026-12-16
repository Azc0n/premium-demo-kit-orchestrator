"""Dry-run all templates and verify named navigation targets survive renaming."""
from stage import *
import personas,copy,collections,traceback

def changes(source,output,path=()):
    if isinstance(source,dict):
        for k,v in source.items():yield from changes(v,output[k],path+(k,))
    elif isinstance(source,list):
        for n,t in enumerate(source):yield from changes(t,output[n],path+(str(n),))
    elif source!=output:yield path,source,output

def audit(code,key):
    src,_=inputs(key)
    result={}
    for variant,file in profiles(key).items():
        q=WORK/'takes'/code/key
        if not (q/file).exists():continue
        pf=read(q/file)
        sc=read(q/pf.get('script','script.json'))
        before=copy.deepcopy([pf,sc])
        personas.rename_people(code,key,pf,sc)
        changed=list(changes(before,[pf,sc]))
        names=[]
        for path,a,b in changed:
            if isinstance(a,str) and a.startswith('Guest '):continue
            if path[1]=='me' and key not in ('gifts','peer_colors','emoji_status'):continue
            if path[-1]=='lastName':continue
            if a not in names:names.append(a)
        result[variant]=names
    return {k:v for k,v in result.items() if v}

def verify():
    result={}
    for code in LANGS:
        table={}
        for key in NAMES:
            try:
                q=stage(WORK/'validation'/code/key,code,key,5.)
                for variant,file in profiles(key).items():
                    pf=read(q/file)
                    sc=read(q/pf.get('script','script.json'))
                    if key=='saved_tags':assert not pf['savedTags']['opaqueTagStrip']
                    paths=re.findall(r'"([^"]*?\.(?:jpe?g|png|tgs|webp|m4a|mp4|gif|webm))"',json.dumps(pf,ensure_ascii=False))
                    missing=[item for item in paths if len(item)<110 and not (q/item).is_file()]
                    assert not missing,missing
                    if key=='gifts':assert read(q/'assets/gifts.android.json')['promoArtist']==pf['contacts'][1]['firstName']
                    assert all(isinstance(b.get('t'),(float,int)) for b in sc['beats'])
            except Exception:
                table[key]=traceback.format_exc()
        result[code]=table
        print(code,len(NAMES)-len(table),*table.keys(),flush=True)
        save(WORK/'validation/template-errors.json',result)

if __name__=='__main__':
    if len(sys.argv)>1:verify()
    else:
        table={k:{n:audit(k,n)for n in NAMES if (WORK/'takes'/k/n).exists()}for k in LANGS}
        save(WORK/'name-change.json',table)
        for code,jobs in table.items():
            if jobs:print(code,*[k for k,v in jobs.items()if v])
