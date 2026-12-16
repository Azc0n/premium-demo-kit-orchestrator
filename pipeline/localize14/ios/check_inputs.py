"""Tie actual simulator profiles, scripts and frame indexes to final receipts."""
import argparse,hashlib,json,os,re,sys,time
from pathlib import Path
from functools import lru_cache
from batch import langs,jobs
from native import I,P,R,g,read,write,prepare
from track import media_sha,atomic
from publish import ready,english,result
from scene_spec import recipe,frames
from preflight import validate

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

def content(value):
    if isinstance(value,list):return [content(x) for x in value]
    if isinstance(value,dict):
        # Free-form authoring notes do not enter OfflineDemoScriptRunner.
        return {k:content(v) for k,v in value.items() if not k.startswith('_') and k not in ('notes','note','staggerNote')}
    if isinstance(value,str) and value.startswith(str(R)) and len(value)<1024:
        path=Path(value)
        if path.is_file():return 'sha256:'+media_sha(path)
        if path.is_dir():return path.name
    return value

def delta(a,b,where=''):
    if a==b:return
    if isinstance(a,dict) and isinstance(b,dict):
        for key in sorted(set(a)|set(b)):yield from delta(a.get(key),b.get(key),where+'/'+key)
    elif isinstance(a,list) and isinstance(b,list) and len(a)==len(b):
        for j,(v,w) in enumerate(zip(a,b)):yield from delta(v,w,where+'/'+str(j))
    else:yield where

def hidden(name,path):
    path=path.lstrip('/')
    # Only owner and contact names outside the actual crop. The animated
    # emoji shot shows the bottom of a private chat, never its header.
    if path in ('profile/firstName','profile/lastName'):
        return name in {'animated_emoji','away_message','business_hours','business_links',
                        'business_location','greeting_message','no_ads','rich_formatting'}
    if name=='animated_emoji':
        return path=='script/start/peer' or bool(re.fullmatch('profile/contacts/0/(firstName|lastName)',path))
    return False

def inputs(p):
    record={k:content(read(p/(k+'.json'))) for k in ('profile','script')}
    pack=p/'reaction-packs/qr-studio.json'
    if pack.is_file():record['reaction_pack']=content(read(pack))
    article=p/'article-review.md'
    if article.is_file():record['article']=media_sha(article)
    for localized in (p/'ui').glob('*.strings'):
        record['localized_ui']=media_sha(localized)
    return record

def load_plan():
    """Use an isolated staging area. Never touch a live device's files."""
    if hasattr(g.parse_ios_strings,'cache_clear'):g.parse_ios_strings.cache_clear()
    else:g.parse_ios_strings=lru_cache(None)(g.parse_ios_strings)
    staged={}
    for code in ['en',*langs]:
        for key in jobs:
            expected,_,_=prepare(code,key,I/'verified-inputs')
            issues=validate(read(expected/'profile.json'),read(expected/'script.json'))
            if issues:raise ValueError((code,key,issues))
            staged[code,key]=inputs(expected)
    return staged

def inspect(code,key,expected):
    name,_,part=key.partition('/')
    raw=I/'raw'/code/key
    stamp=raw/'ok.json'
    if not stamp.is_file():raise FileNotFoundError(str(stamp))
    folder=I/'prep'/code/name/'ios'/part
    # The first flat profile folders were written immediately below
    # business_hours. Validate those files against today's same inputs.
    if not (folder/'profile.json').is_file() and name=='business_hours':
        folder=folder.parent
    live=inputs(folder)
    diff=list(delta(live,expected))
    ignored=[d for d in diff if hidden(name,d)]
    wrong=[d for d in diff if d not in ignored]
    log=raw/'autopilot.log'
    if 'done {"aborted":false' not in log.read_text(errors='replace'):wrong.append('autopilot')
    row=dict(actual=digest(live),expected=digest(expected),offscreen=ignored,changed=wrong,
             input_time=max((folder/f).stat().st_mtime_ns for f in ('script.json','profile.json')),
             source_time=(raw/'take.raw.mp4').stat().st_mtime_ns,
             raw=media_sha(raw/'take.raw.mp4'),log=media_sha(log))
    if row['input_time']>row['source_time']:row['changed'].append('profile-modified-after-capture')
    if (raw/'ui.sha256').is_file():
        row['ui']=(raw/'ui.sha256').read_text().strip()
    if 'localized_ui' in expected and row.get('ui')!=expected['localized_ui']:
        row['changed'].append('localized-ui-hash')
    for item in ('slots','samples','taps'):
        f=raw/(item+'.json')
        if f.is_file():row[item]=media_sha(f)
    if not stamp.is_file():raise FileNotFoundError(str(stamp))
    return row

def plan_revision():
    dirs=[P.parent/'ui',I.parent/'extra',I.parent/'ui/ios',I.parent/'ui/translations']
    files=[P/key for key in ('catalog.json','drafts.py','native.py','take_strings.py')]
    files.extend(p for folder in dirs for p in sorted(folder.glob('*')) if p.is_file())
    return tuple((p,p.stat().st_mtime_ns) for p in files)

def run(plan,republish):
    recipes=read(P/'passes.json')
    records={}
    incomplete={}
    warnings={}
    total=0
    for code in ['en',*langs]:
        for name,flags in recipes.items():
            label=code+'/iOS/'+name
            takes={}
            try:
                for key in jobs:
                    if key.split('/')[0]!=name:continue
                    info=inspect(code,key,plan[code,key])
                    if info['changed']:warnings[code+'/'+key]=info['changed']
                    takes[key]=info
                if not takes or any(t['changed'] for t in takes.values()):continue
                receipt=I/'finished'/code/(name+'.json')
                final=read(receipt)
                master=I/'masters'/code/(name+'.mp4')
                if not (final.get('v',0)==flags['v'] and final['frames']==frames(name,'iOS')
                        and final['sha256']==media_sha(master)
                        and receipt.stat().st_mtime_ns>=max(t['source_time'] for t in takes.values())):
                    incomplete[label]='render';continue
                if flags.get('notes') and republish:
                    if not ready(receipt):
                        incomplete[label]='render';continue
                output=english('iOS',name) if code=='en' else result(code,'iOS',name)
                proof=read(output.with_suffix('.json'))
                if proof.get('recipe')!=recipe(name,'iOS'):
                    incomplete[label]='recipe';continue
                if proof['source']!=final['sha256'] or proof['output']!=media_sha(output):
                    incomplete[label]='approval';continue
                records[label]=dict(source=proof['source'],output=proof['output'],recipe=proof['recipe'],
                                   version=flags['v'],takes=takes)
                total+=len(takes)
            except (FileNotFoundError,json.JSONDecodeError):incomplete[label]='waiting'
    atomic(I/'inputs.json',records)
    atomic(I/'input-report.json',dict(approved=len(records),takes=total,expected=len(plan),updated=time.strftime('%F %T'),
                                    catalog=media_sha(P/'catalog.json'),warnings=warnings,pending=incomplete))
    print(time.strftime('%T'),len(records),'approved',total,'takes',len(warnings),'differences',flush=True)
    return len(records)==len(recipes)*(1+len(langs))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--republish',action='store_true')
    parser.add_argument('--stage-en',action='store_true')
    parser.add_argument('--watch',action='store_true')
    args=parser.parse_args()
    if args.stage_en:os.environ['PREMIUM_STAGE_EN']='1'
    revision=None
    while not (I/'pause').exists():
        current=plan_revision()
        if revision is not None and revision!=current:
            # A changed script may import updated locale or cast helpers.
            # A fresh interpreter sees the same modules as the next take.
            os.execv(sys.executable,[sys.executable,*sys.argv])
        if revision is None:
            plan=load_plan()
            revision=current
        if run(plan,args.republish) or not args.watch:break
        time.sleep(55)
