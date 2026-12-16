"""Determine which simulator scenes contain visible personal names."""
from native import *
from personas import rename_people
import copy
def diff(a,b,p=''):
    if a==b:return
    if isinstance(a,dict):
        for k,q in a.items():yield from diff(q,b.get(k),p+'/'+k)
    elif isinstance(a,list):
        for i,q in enumerate(a):yield from diff(q,b[i],p+'/'+str(i))
    else:yield [p,a,b]
def inspect(code):
    rows={}
    for path in (I/'prep'/code).glob('**/profile.json'):
        shot=path.with_name('script.json')
        if not shot.is_file() or path.is_symlink() or shot.is_symlink():continue
        key=str(path.parent.relative_to(I/'prep'/code)).replace('/ios/','/').removesuffix('/ios')
        root=I/'raw'/code/key
        if not (root/'ok.json').exists():continue
        obj={'profile':read(path),'script':read(shot)}
        alt=copy.deepcopy(obj)
        rename_people(code,key.split('/')[0],alt['profile'],alt['script'])
        changes=list(diff(obj,alt))
        if changes:rows[key]=changes
    return rows
if __name__=='__main__':
    for code in sys.argv[1:]:
        result=inspect(code)
        write(I/('persona-'+code+'.json'),result)
        print(code,len(result))
        for key,changes in sorted(result.items()):
            samples=[z[0].replace('/profile/','').replace('/script/','')+'='+str(z[1]) for z in changes if 'lastName' not in z[0]]
            print(key,len(changes),' '.join(samples[:4])[:155])
