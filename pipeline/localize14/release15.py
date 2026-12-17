"""Build the current review edition from verified, current English or translated simulator masters.

A file enters the viewing set after both the delivery receipt and the actual
motion fingerprint match. No copies of a different locale can fill in for a take.
"""
from deliver import *
from scene_spec import EDITION,REVIEW,STATE_DIR,CHANNEL_REGISTRATION,valid_flights,current_effects,current_link_date
import continuity
import provenance
from names import names
from approved import master
import fcntl,shutil,collections
from datetime import datetime
PACK=HOME/REVIEW
MEDIA=PACK/'premium'
STATE=WORK/STATE_DIR
STATE.mkdir(parents=True,exist_ok=True)
TEMPLATE=HERE/'review.html'
CLIPS=json.loads(CATALOG.read_text())['shows']
TITLES=[(s['id'],s['title'],s['tracks']['iOS']['new']['frames']) for s in CLIPS]
JOBS=[(c,p,k) for c in DIRS for k in SCENES for p in PLAT]
def read(p,default=None):
    try:return json.loads(p.read_text())
    except (json.JSONDecodeError,FileNotFoundError):
        if default is not None:return default
        raise
def stamp(p):
    st=p.stat()
    return st.st_ino,st.st_size,st.st_mtime_ns
def write(p,t):
    tmp=STATE/(p.name+'.tmp')
    if not isinstance(t,str):t=json.dumps(t,ensure_ascii=False,indent=1)+'\n'
    tmp.write_text(t)
    tmp.replace(p)
def final(job):
    return MEDIA/target(*job).relative_to(DEST)
def pathkey(job):return '/'.join(job)
def motion_flags(stats):
    reasons=[]
    for m,limit in [('single',15.),('jump',27.),('luma',32.),('image',44.),('still',.18)]:
        value=stats[m][0] if isinstance(stats[m],list) else stats[m]
        if value>limit:reasons.append(m)
    if stats['motion']<.48:reasons.append('motion')
    return reasons
def check(job,rec,base):
    lang,platform,name=job
    src=source(*job)
    if not src.exists() or rec['input']!=digest(src):return 'take changed'
    if rec.get('layout')!=revision(platform,name,lang):return 'layout'
    if rec.get('alpha')!=digest(mask(platform,name)):return 'bezel'
    if not rec.get('loop') or rec['frames']!=SCENES[name][platform]['new']['frames']:return 'duration'
    if not continuity.timeline(target(*job),rec['frames']):return 'uneven timebase'
    if platform=='Android' and name=='profile_badge':
        v=cv.VideoCapture(str(target(*job)),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
        try:
            reason=continuity.tap_pixels(v)
            if reason:return reason
        finally:v.release()
    if platform=='Android' and name=='saved_tags':
        v=cv.VideoCapture(str(target(*job)),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
        try:
            for frame in (305,355,440,530):
                v.set(1,frame)
                ok,f=v.read()
                if not ok:return 'missing tags'
                # The spaces above and below each chip should reveal the
                # wallpaper at the sides, even over a wide white bubble.
                sample=np.vstack([f[y:y+5,:92,:] for y in [206,270]])
                if (sample.min(axis=2)>221).mean()>.80:return 'opaque tag background'
        finally:v.release()
    meta=read(src.with_suffix('.json'))
    if meta.get('review')!=13 or meta['output']!=rec['input'] or meta['source']!=digest(master(*job)):
        return 'provenance'
    if name=='business_links' and not current_link_date(meta,platform):
        return 'waiting for localized service date'
    if name=='wallpapers' and 'Two native wallpaper previews.' not in str(meta['notes']):
        return 'waiting for two native wallpaper previews'
    if platform=='iOS' and name=='wallpapers' and 'closing card' not in str(meta['notes']):
        return 'waiting for restored gallery'
    if platform=='Android' and name=='folder_tags':
        root=WORK/'android/takes'/lang/name
        logs=list((root/'out').glob('*.en.log'))
        if not logs or any('avatar missing:' in t.read_text(errors='replace') for t in logs):
            return 'missing folder avatars'
    if platform=='iOS' and name=='pm_noforwards':
        log=WORK/'ios/raw'/lang/name/'autopilot.log'
        if 'removeRestrictedItems: 4 rows to the dust' not in log.read_text(errors='replace'):
            return 'menu did not collapse'
        if log.stat().st_mtime_ns>master(*job).stat().st_mtime_ns:return 'previous menu capture'
    if name=='emoji_status':
        timer={'Android':'Clean timer surface.', 'iOS':'Seamless native timer.'}
        if not str(meta['notes']).startswith(timer[platform]):
            return 'unconfirmed timer material'
    if platform=='Android' and name=='ai_compose' and not str(meta['notes']).startswith('Six native tones.'):
        return 'unconfirmed editor geometry'
    if name=='gifts' and platform=='Android' and not str(meta['notes']).startswith('Ruby before upgrade.'):
        return 'unconfirmed gift inventory'
    if name=='effects' and not current_effects(meta,platform):return 'effects artwork'
    if name=='saved_tags' and platform=='Android' and 'TGS checkmark synchronized' not in str(meta.get('notes')):
        return 'checkmark timing'
    if name=='animated_emoji' and platform=='Android':
        if not valid_flights(meta, WORK/'android/takes'/lang/name/'assets'):
            return 'picker registration'
    if name=='animated_emoji' and platform=='iOS':
        from art.ios_keyboard import current_keyboard
        if not current_keyboard(meta):return 'keyboard registration'
    if name in ('voice_to_text','no_ads'):
        registration=meta['notes'].get('registration',{}) if isinstance(meta['notes'],dict) else {}
        if name=='voice_to_text' and (not registration.get('finger')
                or registration.get('clock')!='mic-and-bubble-4'
                or registration.get('reaction')!='thumb-mask-v1'):
            return 'check voice anchor'
        if name=='no_ads' and registration.get('underGlass')!=CHANNEL_REGISTRATION[platform]:
            return 'check channel registration'
        if name=='no_ads' and registration.get('background',{}).get('status')!='ok':
            return 'check channel background'
        if name=='no_ads' and platform=='Android' and not registration.get('counter'):
            return 'check localized poll return'
    if lang!='en' and (rec['sha256']==base['sha256'] or rec['input']==base['input']):return 'duplicate English'
    if platform=='Android' and name=='profile_badge':
        if meta['notes']['registration'].get('touchLayer')!='raw-cut-single-v1':
            return 'single contact overlay pending'
        v=cv.VideoCapture(str(target(*job)),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
        try:
            x,y,k=meta['notes']['registration']['row']
            v.set(1,144)
            chips=[]
            for i in range(14):
                ok,f=v.read()
                if not ok:return 'short badge'
                x,y=round(x),round(y)
                a=f[y-16:y+16,x-16:x+16].astype('i2')
                chips.append(int(((a[:,:,0]-a[:,:,1])>55).sum()))
            if min(chips)<85 or min(chips)<max(chips)*.82:return 'badge discontinuity'
        finally:v.release()
    return None

def player(entries,complete):
    live={c:[sum(1<<j for j,p in enumerate(PLAT) if pathkey((c,p,key)) in entries) for key in SCENES] for c in DIRS}
    versions={c+'/'+PLAT[p]+'/'+k:e['sha256'][:12] for q,e in entries.items() for c,p,k in [q.split('/')]}
    counts=dict(collections.Counter(k.split('/')[0] for k in entries))
    reference_available=all((PREV/p/(n+'.mp4')).is_file() for n in SCENES for p in PLAT)
    # A standalone checkout only needs the new takes. Enable before/after
    # comparison when the complete, adjacent previous edition is available.
    prior=HOME/f'Review-{EDITION-1}'
    old=read(prior/'clips.json',{})
    previous={}
    if old.get('edition')==EDITION-1 and old.get('complete') and set(old['clips'])==set(map(pathkey,JOBS)):
        for q,v in old['clips'].items():
            c,p,k=q.split('/')
            if not (prior/'premium'/DIRS[c]/PLAT[p]/(k+'.mp4')).is_file():
                previous.clear()
                break
            previous[c+'/'+PLAT[p]+'/'+k]=v['sha256'][:12]
    data=dict(names=names,dirs=DIRS,features=TITLES,live=live,versions=versions,count=len(entries),
              referenceAvailable=reference_available,previous=previous,
              complete=complete,edition=EDITION,stamp=datetime.now().strftime('%d.%m · %H:%M'))
    jsondata=json.dumps(data,ensure_ascii=False)
    write(PACK/'.premium-review-live.js','window.premiumUpdate('+jsondata+');')
    import review_changes
    write(PACK/'changes.html',review_changes.generate(data))
    page=TEMPLATE.read_text().replace('__EDITION__',str(EDITION)).replace('__PREVIOUS__',str(EDITION-1))
    write(PACK/'index.html',page.replace('__STATE__',jsondata))
    write(PACK/'clips.json',dict(edition=EDITION,baseline=13,counts=counts,complete=complete,
          frames=sum(v['frames'] for v in entries.values()),clips=entries))
    proof=PACK/'verification.json'
    if proof.exists() and read(proof,{}).get('playlistSHA256')!=digest(PACK/'clips.json'):
        proof.unlink()
    return len(entries)
def copyfile(src,p):
    tmp=STATE/'import.mp4'
    shutil.copyfile(src,tmp)
    tmp.replace(p)
def archive(job,dest,old):
    if not dest.exists() or not old:return
    if digest(dest)!=old['sha256']:return
    folder=STATE/'prior'/str(time.time_ns())/Path(*job[:2])
    folder.mkdir(parents=True,exist_ok=True)
    dest.replace(folder/dest.name)
def approved_cast(job,receipt,registry):
    code,platform,scene=job
    if code=='en' or platform!='iOS':return True
    # A native master can remain available for rollback after a cast change.
    # Re-evaluate the identity registry even if the delivery did not change.
    row=registry.get(pathkey(job))
    if not row or row['output']!=receipt['input']:return False
    return row['source']==read(source(*job).with_suffix('.json'))['source']

def checkall(once=False):
    lock=(STATE/'gate.lock').open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    cache={}
    measurements={}
    traces={}
    def sample(job,uid):
        if job not in traces or traces[job][0]!=uid:
            traces[job]=continuity.measure(WORK/'qc'/('-'.join(job)+'.npz'))
        if traces[job][0]!=uid:raise FileNotFoundError
        return traces[job][1]
    last=None
    PACK.mkdir(parents=True,exist_ok=True)
    for c in DIRS:
        for p in PLAT:(MEDIA/DIRS[c]/PLAT[p]).mkdir(exist_ok=True,parents=True)
    old=read(PACK/'clips.json',{}).get('clips',{})
    while not (WORK/'pause-export').exists():
        if (STATE/'reload').exists():
            (STATE/'reload').replace(STATE/'previous-reload')
            os.execv(sys.executable,[sys.executable,'-u',*sys.argv])
        accepted={};pending={};held={};unique={};motion={}
        audit=read(WORK/'qc/all.json',{})
        allow=read(STATE/'inspected.json',{})
        hold=read(STATE/'hold.json',{})
        roster=read(WORK/'ios/cast.json')
        registry=provenance.load()
        for job in JOBS:
            code,p,name=job
            k=pathkey(job)
            out=final(job)
            src=target(*job)
            try:
                r=read(receipt(*job))
                base=read(receipt('en',p,name))
                uid=r['sha256']
                stats=audit.get(k,{})
                if not src.exists() or not source(*job).exists():raise FileNotFoundError
                sig=(stamp(src),stamp(source(*job)),stamp(mask(p,name)),uid,base['sha256'],revision(p,name,code))
                sig+=(stamp(master(*job)),stamp(source(*job).with_suffix('.json')))
                if job not in cache or sig!=cache[job][0]:
                    err=check(job,r,base)
                    if not err and digest(src)!=uid:err='stale file'
                    cache[job]=(sig,err)
                reason=cache[job][1]
                if not reason:
                    try:provenance.validate(job,read(source(*job).with_suffix('.json')),registry)
                    except (KeyError,ValueError) as problem:reason=str(problem)
                if not reason and code!='en':
                    reference=accepted.get(pathkey(('en',p,name)))
                    if not reference or reference['sha256']!=base['sha256']:
                        reason='waiting for verified English pair'
                if not reason and not approved_cast(job,r,roster):
                    reason='waiting for localized names'
                if p+'/'+name in hold or k in hold:
                    reason=hold.get(p+'/'+name) or hold.get(k)
                issues=[]
                if code!='en' and not reason and stats.get('key')==[uid,base['sha256']]:
                    if k not in measurements or measurements[k]['key']!=stats['key']:
                        a=sample(job,uid)
                        b=sample(('en',p,name),base['sha256'])
                        measurements[k]=dict(key=stats['key'],**continuity.stops(a,b))
                    motion[k]=measurements[k]
                    issues=continuity.flags(motion[k])
                    motion[k]['flags']=issues
                if reason:
                    pending[k]=reason
                elif stats.get('key')!=[uid,base['sha256']]:
                    pending[k]='motion scan'
                elif issues and allow.get(k)!=uid:
                    held[k]=dict(reasons=issues,stats=stats,continuity=motion[k])
                elif (code!='en' and motion_flags(stats) and allow.get(k)!=uid
                      and not (name=='profile_badge' and p=='Android' and motion_flags(stats)==['still'])):
                    held[k]=dict(reasons=motion_flags(stats),stats=stats)
                elif uid in unique:
                    held[k]=dict(duplicate=unique[uid])
                elif out.exists() and (k not in old or old[k]['sha256']!=uid) and digest(out) not in {uid,old.get(k,{}).get('sha256')}:
                    held[k]=dict(reason='file modified locally')
                else:
                    # Copy only after the entire take has passed, preserving
                    # the previous review when the capture gets replaced.
                    if not out.exists() or old.get(k,{}).get('sha256')!=uid:
                        if digest(src)!=uid:raise FileNotFoundError
                        copyfile(src,out)
                        if digest(out)!=uid:raise RuntimeError('copy changed')
                    unique[uid]=k
                    accepted[k]=dict(file=str(out.relative_to(PACK)),sha256=uid,frames=r['frames'],fps=60,
                        size=[780,1170],bezel=r['mask'],loop=r['loop'],master=r['input'],
                        reference=base['sha256'],recipe=recipe(name,p),layout=r.get('layout'),
                        capture=provenance.capture_id(job,registry))
                    continue
            except (FileNotFoundError,KeyError,json.JSONDecodeError):pending[k]='awaiting take'
            except (ValueError,OSError) as exc:pending[k]='inspection: '+str(exc)[:80]
            archive(job,out,old.get(k))
        complete=len(accepted)==1280
        signature=(tuple((k,v['sha256'],v['reference'],v['capture'],v['recipe']) for k,v in accepted.items()),stamp(TEMPLATE))
        if last!=signature:
            print(time.strftime('%T'),player(accepted,complete),'published,',len(held),'held',flush=True)
            last=signature
        old=accepted
        write(STATE/'continuity.json',motion)
        write(STATE/'report.json',dict(count=len(accepted),pending=pending,held=held))
        if complete or once:return
        time.sleep(19)
if __name__=='__main__':checkall('--once' in sys.argv)
