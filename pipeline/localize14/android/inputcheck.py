"""Check scene scripts, localized native messages and UI against the current inputs."""
import argparse
import json
import sys,os,time,hashlib,collections,fcntl,traceback
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET

from stage import LANGS,NAMES,WORK,PIPE,UI,RECIPE,profiles,read,save,stage
sys.path.insert(0,str(PIPE/'localize14'))
from scene_spec import recipe,frames,android_scale,ART,POLISH
from approved import sha

def differences(a,b,prefix=''):
    if a==b:return
    if isinstance(a,dict) and isinstance(b,dict):
        for key in sorted(set(a)|set(b)):
            yield from differences(a.get(key),b.get(key),prefix+'.'+key)
    elif isinstance(a,list) and isinstance(b,list) and len(a)==len(b):
        for i,(x,y) in enumerate(zip(a,b)):
            yield from differences(x,y,f'{prefix}[{i}]')
    else:
        yield dict(path=prefix,before=a,after=b)

def neutral(data):
    # VisualClock.option() falls back to the default for a missing object and
    # for a missing key alike, so an empty visualClock changes nothing.
    if isinstance(data,dict) and data.get('visualClock')=={}:
        data={k:v for k,v in data.items() if k!='visualClock'}
    return data

def strings(path):
    return {x.get('name'):x.text for x in ET.parse(path).getroot() if x.tag=='string'}

def inspect(code,name):
    take=WORK/'takes'/code/name
    if not (take/'out/done.json').is_file():return
    with tempfile.TemporaryDirectory(dir=WORK) as d:
        folder=Path(d)/name
        proof=next((take/'out').glob('*.take.json'))
        stage(folder,code,name,float(read(proof)['timeScale']))
        keys=[]
        for ref in sorted(folder.glob('*.json')):
            theirs=take/ref.name
            if not theirs.is_file():
                keys.append(dict(path=ref.name,missing=True))
                continue
            for entry in differences(neutral(read(theirs)),neutral(read(ref)),ref.name):
                if not entry['path'].endswith('.capture.timeScale'):keys.append(entry)
        for ref in [folder/'website/teleport-night.html',folder/'article.md',folder/'markdown/workout.md',folder/'assets/gifts.android.json',
                    folder/'assets/emoji/doneAnimatedSticker.tgs']:
            if not ref.is_file():continue
            theirs=take/ref.relative_to(folder)
            if not theirs.exists() or ref.read_bytes()!=theirs.read_bytes():keys.append(dict(path=str(ref.relative_to(folder))))
        labels=[]
        if (folder/'lang.xml').is_file() and (folder/'lang.xml').read_bytes()!=(take/'lang.xml').read_bytes():
            labels=list(differences(strings(take/'lang.xml'),strings(folder/'lang.xml')))
        return dict(scene=keys,ui=labels)

def stamp(path):
    try:
        st=path.stat()
    except FileNotFoundError:
        return None
    return st.st_ino,st.st_size,st.st_mtime_ns

def relevant(keys,name):
    # Language packs are global. Keep a separate record of new labels for
    # other screens so an unrelated marketplace label does not retake a chat.
    uses={'AIEditorEmojify':'ai_compose','WalletOnchainGiftTitle':'gifts','ActionSetWallpaperForThisChatSelfBoth':'wallpapers',
          'ApplyWallpaperForMeAndPeer':'wallpapers'}
    return [k for k in keys if uses.get(k,name)==name]

def report(code,name,cache):
    folder=WORK/'takes'/code/name
    out=folder/'out'
    movie=WORK/'masters'/code/(name+'.mp4')
    done=out/'done.json'
    proof=out/'master.json'
    entry=dict(state='pending',master=None,build=None,frames=frames(name,'Android'),
               delta=[],ui=[],take=None,recipe=recipe(name,'Android'),scale=android_scale(name,code))
    if not done.exists():
        job=WORK/'jobs/record'/(code+'-'+name+'.json')
        if job.is_file():
            status=read(job)
            if status.get('status')=='busy':entry['state']='recording'
            if status.get('status')=='failed':entry.update(state='error',error=status.get('error'))
        return entry
    entry['state']='recorded'
    tracked=[done,proof,movie,folder/'lang.xml',*sorted(folder.glob('*.json')),
             *sorted(out.glob('*.take.json')),UI/'android'/(code+'.xml'),
             UI/'translations'/(code+'.json'),WORK.parent/'extra'/(code+'.json'),
             Path(__file__).with_name('stage.py'),PIPE/'localize14/bootstrap/scenes.json',
             *(PIPE/'localize14/ui'/file for file in ('targets.py','scene_strings.py','scene_strings.json','personas.py'))]
    if name=='saved_tags':
        tracked.append(folder/'assets/emoji/doneAnimatedSticker.tgs')
    key=(code,name)
    version=tuple(stamp(value)for value in tracked)
    if key in cache and cache[key][0]==version:return cache[key][1]
    witness=read(done)
    entry.update(build=witness.get('build'),captured=witness.get('time'))
    data=inspect(code,name)
    if data is None:return entry
    if name=='ai_compose':
        import tonecheck
        entry['tone_layout']=tonecheck.witness(folder)
        if not tonecheck.valid(entry['tone_layout']):
            data['scene'].append(dict(path='native.tone_layout',before=entry['tone_layout'],after='six fixed columns'))
    if name=='gifts':
        import giftcheck
        entry['gift_layout']=giftcheck.witness(folder)
        if not giftcheck.valid(entry['gift_layout']):
            data['scene'].append(dict(path='native.gift_layout',before=entry['gift_layout'],after='Midnight, seeded reel and three 67dp rows'))
    if name=='translations':
        import bannercheck
        entry['short_now']=bannercheck.witness(folder)
        if not bannercheck.valid(entry['short_now']):
            data['scene'].append(dict(path='native.short_now',before=entry['short_now'],after='ShortNow'))
    labels=[item['path'].lstrip('.')for item in data['ui']]
    entry.update(delta=data['scene'],ui=labels,visible_ui=relevant(labels,name))
    dig=hashlib.sha256()
    for file in sorted(folder.glob('*.json')):
        dig.update(file.name.encode());dig.update(file.read_bytes())
    entry['take']=dig.hexdigest()
    entry['clock']={tag or 'main':read(out/(name+'.android.en'+tag+'.take.json'))['timeScale']
                    for tag in profiles(name)}
    if movie.is_file() and proof.is_file():
        receipts=read(proof)
        digest=sha(movie)
        if receipts['sha256']!=digest:
            raise ValueError('master receipt does not match current take')
        entry['master']=digest
        entry['state']='current'
        if receipts['frames']!=entry['frames']:
            entry['delta'].append(dict(path='frames',before=receipts['frames'],after=entry['frames']))
    if entry['delta'] or entry['visible_ui']:entry['state']='mismatch'
    cache[key]=version,entry
    return entry

def regrade(entries):
    # Admit at most two queued regrades, leaving bandwidth for live captures.
    pending=0
    for key,item in entries.items():
        code,_,name=key.split('/')
        if code=='en' or name in ART|POLISH or item['state']!='current':continue
        if name in ('gifts','todo','business_links') and not (WORK/'masters/en'/(name+'.mp4')).exists():continue
        src=WORK/'masters'/code/(name+'.mp4')
        dest=WORK.parent/'graded/android'/code/(name+'.mp4')
        note=dest.with_suffix('.json')
        if not note.exists() or not src.exists() or not dest.exists():continue
        original=read(note)
        recipe_changed=original.get('recipe')!=item['recipe']
        support_changed=name in ('gifts','todo','business_links') and dest.stat().st_mtime<(WORK/'masters/en'/(name+'.mp4')).stat().st_mtime
        if not recipe_changed and not support_changed:continue
        if pending>=2:return
        pending+=1
        if dest.stat().st_mtime<src.stat().st_mtime:continue
        if item['master']!=sha(src):continue
        # The grader compares both the master timestamp and SHA-256.
        os.utime(src,None)
        print('Queue grade',code,name,flush=True)

def sources():
    common=PIPE/'localize14'
    files=[Path(__file__),Path(__file__).with_name('stage.py'),common/'scene_spec.py',
           common/'bootstrap/scenes.json',PIPE/'tools/generate_l10n.py',
           Path(__file__).with_name('market.py'),Path(__file__).with_name('typing14.py'),
           *(Path(__file__).with_name(name) for name in ('gift_labels.py','giftcheck.py','tonecheck.py','bannercheck.py')),
           *(common/'ui'/name for name in ('targets.py','personas.py','casting.py','ai_labels.py','scene_strings.py','scene_strings.json'))]
    return [stamp(path) for path in files]

def run():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lang',choices=['en',*LANGS],nargs='*')
    parser.add_argument('--scene',choices=NAMES,nargs='*')
    parser.add_argument('--out',type=Path,default=WORK/'inputs.json')
    parser.add_argument('--watch',action='store_true')
    parser.add_argument('--period',type=int,default=35)
    parser.add_argument('--regrade',action='store_true',help='Notify the running grade worker of outdated passes')
    args=parser.parse_args()
    cache={}
    if args.watch:
        lock=(WORK/'inputs.lock').open('a')
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    cycle=0
    revision=sources()
    while True:
        if args.watch and any((WORK/s).exists()for s in ('stop','stop-observe')):break
        if args.watch and sources()!=revision:
            # Reload all imported helpers as one unit. Reuse the same PID and
            # CLI options. The old descriptor is closed on exec.
            os.execv(sys.executable,[sys.executable,'-u',*sys.argv])
        if cycle%48==0:cache.clear()
        shots={}
        for code in args.lang or ['en',*LANGS]:
            for name in args.scene or NAMES:
                key=code+'/Android/'+name
                try:shots[key]=report(code,name,cache)
                except (FileNotFoundError,json.JSONDecodeError) as exc:
                    shots[key]=dict(state='pending',error=str(exc))
                except Exception as exc:
                    traceback.print_exc()
                    shots[key]=dict(state='error',error=str(exc))
        counts=collections.Counter(x['state']for x in shots.values())
        save(args.out,dict(asof=time.time(),counts=counts,shots=shots))
        print(time.strftime('%T'),dict(counts),flush=True)
        if args.regrade:
            try:regrade(shots)
            except FileNotFoundError:pass
        if not args.watch:break
        cycle+=1
        time.sleep(args.period)

if __name__=='__main__':run()
