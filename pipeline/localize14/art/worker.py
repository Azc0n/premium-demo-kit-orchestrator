"""Retry only genuinely new localized footage or a revised compositing program."""
from run import *
import fcntl
def signature(scene):
    if scene=='no_ads':return [sha(HERE/(q+'.py')) for q in ('duck','scroll','gameplay','poll_loop','channel_edge')]+[sha(ROOT/'pipeline/review12/duck/bite.py')]
    parts=(HERE/'icons.py').read_text().split('class Star:')
    star,tail=parts[1].split('class Face:')
    face,voice=tail.split('class Voice:')
    picked={'animated_emoji':face,'voice_to_text':voice,'profile_badge':star}
    return hashlib.sha256((parts[0]+picked[scene]).encode()).hexdigest()
def watch():
    lock=(WORK/'lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    log=WORK/'status.json'
    state=json.loads(log.read_text()) if log.exists() else {}
    while not (BASE/'pause-export').exists():
        count=0
        activated=(WORK/'enabled').read_text().split()
        todo=[]
        for code in ['en','ru','de','ar','he']+[c for c in DIRS if c not in ('en','ru','de','ar','he')]:
            for scene in activated:
                layer=signature(scene)
                for platform in PLAT:
                    if scene=='no_ads' and not master('en',platform,scene).exists():continue
                    p=master(code,platform,scene)
                    if not p.exists():continue
                    from approved import english
                    dest=english(platform,scene) if code=='en' else result(code,platform,scene)
                    key='/'.join((code,platform,scene))
                    sig=[p.stat().st_size,p.stat().st_mtime_ns,layer]
                    if platform=='iOS' and scene=='animated_emoji':sig.append(sha(HERE/'ios_keyboard.py'))
                    if scene=='no_ads':sig.append(master('en',platform,scene).stat().st_mtime_ns)
                    if platform=='Android' and scene=='voice_to_text':sig.extend(sha(HERE/x) for x in ('synchronise.py','plates.py','voice-glyphs.npz'))
                    record=state.get(key,{})
                    if not dest.with_suffix('.json').exists() or not json.loads(dest.with_suffix('.json').read_text()).get('recipe'):
                        record={} if record.get('ok') else record
                    if record.get('sig')==sig:
                        if record.get('ok') and dest.exists():
                            count+=1;continue
                        if record.get('tries',0)>=2:continue
                    todo.append((code,platform,scene,key,sig))
        if not todo:
            if count==len(DIRS)*len(activated)*len(PLAT):break
            time.sleep(12);continue
        code,platform,scene,key,sig=todo[0]
        c=state.get(key,{})
        tries=c.get('tries',0) if sig==c.get('sig') else 0
        p=WORK/(key.replace('/','-')+'.log')
        print(time.strftime('%T'),count,key,'starting',flush=True)
        with p.open('a') as file:
            try:rc=subprocess.run([sys.executable,'-u',HERE/'run.py',platform,code,scene],stdout=file,stderr=file,timeout=380).returncode
            except Exception:traceback.print_exc(file=file);rc=99
        print(time.strftime('%T'),key,'rc',rc,flush=True)
        state[key]=dict(sig=sig,ok=rc==0,tries=tries+1)
        tmp=log.with_suffix('.tmp')
        tmp.write_text(json.dumps(state,indent=1)+'\n');tmp.replace(log)
if __name__=='__main__':watch()
