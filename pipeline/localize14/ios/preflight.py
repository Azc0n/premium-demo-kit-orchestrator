"""Check native simulator targets against complete localized profiles before recording."""
from native import *
from batch import langs,jobs
import traceback
from functools import lru_cache

def validate(profile,script):
    people=(profile,*profile.get('contacts',[]))
    identities={'me','self','account','Saved Messages','',None}
    code=script.get('language')
    if code:
        labels=for_targets(g.parse_ios_strings(str(locate('ios/'+code+'.strings'))))
        # These are real navigation targets, not contacts.
        if script.get('feature')=='saved_tags':
            identities.update(labels.get(ch+'.SavedMessages') for ch in ('DialogList','Settings','Conversation'))
        if script.get('feature')=='advanced_chat_management':
            identities.add(labels.get('ChatList.Tabs.All'))
        if script.get('feature')=='message_privacy':
            identities.add('settings.slider')
    for c in people:
        if not isinstance(c,dict):continue
        first=c.get('firstName','');last=c.get('lastName','')
        identities.update((first,(first+' '+last).strip(),c.get('username'),c.get('phone')))
    for item in profile.get('groups',[])+profile.get('channels',[]):
        if isinstance(item,dict):identities.update((item.get('title'),item.get('username')))
    seen=[]
    def walk(node,where='',key=None):
        if isinstance(node,list):
            for i,w in enumerate(node):walk(w,where+'/'+str(i),key)
        elif isinstance(node,dict):
            for k,w in node.items():
                if k in ('note','notes','_notes') or k.startswith('_'):continue
                walk(w,where+'/'+k,k)
        elif isinstance(node,str):
            if key in ('peer','from','reactor','by','forwardedFrom','managedByBot','viaBusinessBot','members','removeFeeExceptions','chats','storyOrder','rows'):
                if node not in identities:seen.append((where,node))
            if key in ('target','burst') and node.startswith(('chatList.row:','videoChat.participant:')):
                if node.split(':',1)[-1] not in identities:seen.append((where,node))
    walk(profile,'profile');walk(script,'script')
    return seen

if __name__=='__main__':
    g.parse_ios_strings=lru_cache(None)(g.parse_ios_strings)
    out=I/'dry';log={}
    for lang in ['en',*langs]:
        for key in jobs:
            name=lang+'/'+key
            try:
                d,_,_=prepare(lang,key,out)
                issues=validate(read(d/'profile.json'),read(d/'script.json'))
                if issues:log[name]=issues
            except Exception:
                log[name]=traceback.format_exc()
    write(I/'preflight.json',log)
    print((1+len(langs))*len(jobs),'staged',len(log),'require review')
