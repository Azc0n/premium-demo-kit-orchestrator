"""Identify missing presentations on motion intervals, with actual AVD evidence."""
from stage import *
import os,collections
import numpy as np
# These sections are regenerated later with registered native layers.
POST={'business_hours':[(0,210)],'business_location':[(0,210)],
'business_links':[(60,103),(220,230),(359,390)],'business_bots':[(103,130)],
'advanced_chat_management':[(102,163),(215,280)],
# One page of stills, the settled photo grid and the blurred timer stage.
'rich_formatting':[(119,138),(300,709)],'todo':[(31,81)],
'emoji_status':[(441,526),(607,634),(884,924)]}
def assess(folder,label,window):
    p=read(folder)
    ids=p['picks']
    key=label.split('.')[0]
    per=[];rejected=[]
    for start,end,target in window:
        if start>=len(ids):continue
        old=[]
        for i in range(start,min(len(ids),end)):
            if any(a<=i<b for a,b in POST.get(key,())):continue
            old.append(ids[i])
        # Ignore held stills and incoming/outgoing cuts that land slightly
        # differently with translated paragraphs and in RTL.
        groups=[]
        for img in old:
            if groups and groups[-1][0]==img:groups[-1][1]+=1
            else:groups.append([img,1])
        while groups and groups[0][1]>=3:groups.pop(0)
        while groups and groups[-1][1]>=3:groups.pop()
        if len(groups)<8:continue
        gaps=sum(1 for _,n in groups if n>1)
        denom=sum(n if n<8 else 1 for _,n in groups)
        value=len(groups)/denom
        misses=denom-len(groups)
        row=(start,end,round(value,3),target,misses)
        per.append(row)
        if (value<target-.04 and misses>1 and gaps>=2) or (value<target-.14 and misses>=3):
            rejected.append(row)
    return dict(windows=per,low=rejected,ratio=round(len(set(ids))/len(ids),3),timeScale=p.get('timeScale',2))
def report(out,name):
    expected=read(WORK/'gate.json')
    table={}
    for part in profiles(name):
        path=out/(name+'.android.en'+part+'.picks.json')
        label=name+('.'+part if part else '')
        if path.is_file() and label in expected:
            table[label]=assess(path,label,expected[label])
    low=[row for r in table.values() for row in r['low']]
    loss=sum(row[-1] for row in low)
    result=dict(byPart=table,drops=loss,weak=len(low),reject=bool(loss>=5 or low and min(q[2] for q in low)<.8))
    save(out/'native-cadence.json',result)
    return result
if __name__=='__main__':
    for name in NAMES:
        short=[]
        for code in LANGS:
            path=WORK/'takes'/code/name/'out'
            if not (path/'done.json').exists():continue
            j=report(path,name)
            if j['reject']:short.append(code+'='+str(j['drops']))
        if short:print(name,*short)
