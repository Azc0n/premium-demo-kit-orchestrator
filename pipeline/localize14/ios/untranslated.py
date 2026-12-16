"""Scan user-visible nested fixture text missed by script localization."""
from native import *
from batch import langs,jobs
from collections import defaultdict
def leaves(obj,stack=()):
    if isinstance(obj,dict):
        for k,v in obj.items():yield from leaves(v,stack+(k,))
    elif isinstance(obj,list):
        for v in obj:yield from leaves(v,stack)
    elif isinstance(obj,str):yield stack,obj
def audit():
    missed=defaultdict(set)
    english=defaultdict(set)
    for lang in langs:
        tr=read(locate('translations/'+lang+'.json'))
        tr.update(read(I.parent/'extra'/(lang+'.json')))
        for name in jobs:
            folder=I/'dry'/lang/name.split('/')[0]/'ios'
            if '/' in name:folder=folder/name.split('/')[1]
            for fi in ('profile','script'):
                p=folder/(fi+'.json')
                if not p.exists():continue
                for stack,x in leaves(read(p)):
                    if stack and (set(stack)&{'note','notes','loop','staggerNote','descriptionKey','__metadata','en','translations','alternatives','language'} or any(k.startswith('_') for k in stack)):continue
                    # This channel is the Ukrainian translation demo's
                    # deliberate foreign source. Its target is in Ukrainian.
                    if name=='translations' and lang=='uk' and stack==('channels','messages','text'):continue
                    loc=name+':'+fi+'.'+'.'.join(stack)
                    if x in tr and tr[x]!=x and len(x)>2:
                        missed[(loc,x)].add(lang)
                    if re.search(r'[A-Za-z]{2,} [A-Za-z]{2,}',x):
                        if x.startswith(('/','https://')) or 'tg://' in x and len(x)>240:continue
                        english[(loc,x)].add(lang)
    residual={loc+'/'+text:sorted(values) for (loc,text),values in missed.items()}
    write(I/'missing-items.json',residual)
    write(I/'english-items.json',{loc+'/'+text:sorted(values) for (loc,text),values in english.items() if len(values)>8})
    for text,locales in residual.items():print(len(locales),text[:140])
if __name__=='__main__':audit()
