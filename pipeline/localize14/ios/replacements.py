"""Apply locale corrections to completed, visibly affected simulator takes only."""
from native import *
from persona_review import diff
from batch import langs
from personas import NON_LATIN
from retake import schedule
from snapshot import snapshot

def affected(code):
    # Compare the complete prepared input, rather than trying to recognize
    # old transliterations after the fact. The client must be rerun only
    # when a localized identity appears inside the viewport.
    for key in read(BASE/'takes.json'):
        name=key.split('/')[0]
        if name in {'animated_emoji','away_message','greeting_message','business_hours','business_location','no_ads','rich_formatting'}:
            continue
        root=I/'raw'/code/key
        if not (root/'ok.json').exists():continue
        base=Path(code)/name/'ios'
        if key!=name:base/=key.split('/')[1]
        def get(spot):
            path=I/spot/base/'profile.json'
            if not path.exists():return {}
            return read(path)
        previous,new=get('prep'),get('dry')
        if not new:raise ValueError('Missing preflight '+code+' '+key)
        if name=='pm_noforwards' and 'removeRestrictedItems: 4 rows to the dust' not in (root/'autopilot.log').read_text():
            yield key;continue
        changes=list(diff(previous,new))
        def visible(path):
            if path.endswith('/username') and name in ('gifts','peer_colors'):return True
            if path in ('/firstName','/lastName'):
                return name in {'gifts','peer_colors','last_seen','message_privacy_legacy','message_privacy','emoji_status'}
            if path.startswith('/contacts/') and path.endswith(('/firstName','/lastName')):return True
            return any(path.endswith('/'+k) for k in ('forwardedFrom','from','peer','managedByBot','viaBusinessBot','reactor'))
        if any(visible(k) for k,a,b in changes):yield key

def plan():
    result=[]
    order=['ru','de','ar','fr','ko','es','it','id','uk','tr','nl','pt-br','pl','ms','uz','he','fa','be','kk']
    priority=['profile_badge','pm_noforwards','voice_to_text','effects','faster_download','peer_colors','animated_userpics','ai_compose']
    for code in order:
        work=sorted(affected(code),key=lambda key:priority.index(key) if key in priority else len(priority))
        for key in work:result.append((code,key))
    return result

def run():
    todo=I/'replacements.json'
    done=I/'launched.json'
    work=read(todo)
    launched=read(done) if done.exists() else []
    while work and not (I/'pause').exists():
        priority=I/'priority'
        if len(list(priority.glob('1-*.json')))>=2:
            time.sleep(2);continue
        code,key=work[0]
        if code not in ('ru','de') and any(priority.glob('4-*.json')):
            time.sleep(6);continue
        path=I/'raw'/code/key
        if (path/'ok.json').exists():
            # Keep the preceding finished file and master available for
            # rollback. The next pass is submitted only as a slot opens.
            name=key.split('/')[0]
            old=I/'masters'/code/(name+'.mp4')
            if old.is_file():
                import uuid
                dest=I/'retained/before-cast/masters'/code/old.name
                if not dest.exists():
                    dest.parent.mkdir(parents=True,exist_ok=True)
                    os.link(old,dest)
            schedule(code,key)
            print(time.strftime('%T'),'Correction',code,key,flush=True)
        launched.append(work.pop(0));write(done,launched)
        temp=todo.with_suffix('.next')
        write(temp,work);temp.replace(todo)
        time.sleep(.5)
if __name__=='__main__':
    import collections
    if len(sys.argv)>1 and sys.argv[1]=='run':run()
    else:
        queue=plan()
        print('Planned localized retakes',len(queue),collections.Counter(item[0] for item in queue))
        if 'save' in sys.argv:write(I/'replacements.json',queue)
