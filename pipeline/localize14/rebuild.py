#!/usr/bin/env python3
"""Build the review matrix in a standalone checkout. Each job starts with a simulator take."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from scene_spec import SCENES,ART,POLISH,android_scale,DIRS,REVIEW,STATE_DIR

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WORK=ROOT/'.local/locale14'
PROJECT=Path(os.environ.get('PREMIUM_PROJECT',ROOT/'.local/output')).expanduser().resolve()
LANGS=list(DIRS)
PLATFORMS={'ios':'iOS','android':'Android'}
IOS='ios/rebuild.py'
ANDROID='android/rebuild.py'
ENV=dict(os.environ,PREMIUM_PROJECT=str(PROJECT),PREMIUM_REBUILD='1',PYTHONDONTWRITEBYTECODE='1')
ENV['PATH']=str(ROOT/'.local/current/pipeline/bin')+os.pathsep+ENV['PATH']
def read(p):
    return json.loads(p.read_text())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def run(script,*args):
    subprocess.run([sys.executable,'-u',HERE/script,*map(str,args)],cwd=ROOT,env=ENV,check=True)
def plan(platforms,langs,scenes,reference=True):
    codes=list(dict.fromkeys((['en'] if reference else [])+langs))
    for code in codes:
        for p in platforms:
            for name in scenes:yield code,p,name

def prepare(platforms,offline):
    # --current is the historical avatar recipe. Current captures generate
    # the 8-second avatar from the source reel in each platform bootstrap.
    work=ROOT/'.local/current'
    if not work.exists():
        run(ROOT/'tools/prepare.py','--dest',work)
    if not (work/'pipeline/tools/finish_clip.py').is_file():
        raise RuntimeError(f'Incomplete runtime in {work}')
    run('ui/bootstrap.py')
    run('ui/bootstrap.py','--check')
    run('art/bootstrap.py')
    if 'ios' in platforms:
        run(IOS,'bootstrap')
        run('ios/preflight.py')
        if read(WORK/'ios/preflight.json'):raise RuntimeError(WORK/'ios/preflight.json')
        run('ios/build_simulator.py','--check')
    if 'android' in platforms:run(ANDROID,'prepare',*(['--offline'] if offline else []))

def ready(code,p,name):
    src=WORK/p/'masters'/code/(name+'.mp4')
    dest=WORK/'english'/PLATFORMS[p]/src.name if code=='en' else WORK/'graded'/p/code/src.name
    if not src.is_file() or not dest.is_file() or not dest.with_suffix('.json').is_file():return False
    data=read(dest.with_suffix('.json'))
    from scene_spec import recipe,CHANNEL_REGISTRATION,valid_flights,current_effects,current_link_date
    if name=='effects' and not current_effects(data,PLATFORMS[p]):return False
    if name=='business_links' and not current_link_date(data,PLATFORMS[p]):return False
    if name=='wallpapers' and 'Two native wallpaper previews.' not in str(data.get('notes')):return False
    if name=='animated_emoji' and p=='android' and not valid_flights(data, WORK/'android/takes'/code/name/'assets'):return False
    if name=='animated_emoji' and p=='ios':
        from art.ios_keyboard import current_keyboard
        if not current_keyboard(data):return False
    if name=='saved_tags' and p=='android' and 'TGS checkmark synchronized' not in str(data.get('notes')):return False
    if name in ('no_ads','voice_to_text'):
        field, revision = ('underGlass',CHANNEL_REGISTRATION[PLATFORMS[p]]) if name=='no_ads' else ('reaction','thumb-mask-v1')
        notes=data.get('notes')
        if not isinstance(notes,dict) or notes.get('registration',{}).get(field)!=revision:
            return False
    if p=='ios':
        current=read(HERE/'ios/passes.json')[name]['v']
        meta=WORK/'ios/finished'/code/(name+'.json')
        if current and (not meta.is_file() or read(meta).get('v')!=current):return False
    return (data.get('output')==sha(dest) and data.get('source')==sha(src)
            and data.get('recipe')==recipe(name,PLATFORMS[p]))

def finish(code,p,name):
    platform=PLATFORMS[p]
    if name in ART:
        run('art/run.py',platform,code,name)
    elif name in POLISH:
        run('polish/polish14.py','--one',code,p,name)
    elif p=='android':
        run(ANDROID,'finish','--lang',code,'--scene',name)
    elif not ready(code,p,name):
        run(IOS,'render',code,name)
    if not ready(code,p,name):raise RuntimeError(f'No verified native grade for {code}/{p}/{name}')

def reject_capture(code,p,name):
    # Quarantine the failed input and its receipt together before retrying.
    # A paused run must not consider the old pass a completed capture.
    from time import time_ns
    dst=WORK/p/'rejected'/code/name/str(time_ns())
    dst.mkdir(parents=True)
    if p=='ios':
        for key in ('raw','prep'):
            src=WORK/p/key/code/name
            if src.exists():src.rename(dst/key)
    grade=(WORK/'english'/PLATFORMS[p] if code=='en' else WORK/'graded'/p/code)/(name+'.json')
    if grade.exists():grade.rename(dst/'prior-grade.json')

def capture(job,args):
    tracked=job[1]=='ios' and job[2] in ('emoji_status','animated_userpics','more_upload')
    attempts=6 if tracked else 3
    for attempt in range(attempts):
        try:return take(job,args,attempt)
        except subprocess.CalledProcessError as exc:
            if exc.returncode!=75:raise
            if not ((tracked and IOS in str(exc.cmd) and 'render' in exc.cmd)
                    or (job[2]=='no_ads' and 'art/run.py' in str(exc.cmd))):raise
            reject_capture(*job)
            if attempt+1==attempts:raise
            print('Missed native presentations, recording again',*job,flush=True)

def take(job,args,attempt):
    code,p,name=job
    if p=='ios':
        exclusive=WORK/'ios/serial'/code/name
        reserve=attempt and not exclusive.exists()
        if reserve:
            exclusive.parent.mkdir(parents=True,exist_ok=True)
            exclusive.touch()
        try:run(IOS,'capture',code,name,'--device',args.device)
        finally:
            if reserve:exclusive.unlink(missing_ok=True)
        run(IOS,'render',code,name)
    else:
        run(ANDROID,'record','--port',args.port,'--lang',code,'--scene',name,
            '--scale',max(args.scale,android_scale(name,code))+attempt,'--retries',2,*(['--retake'] if attempt else []))
    finish(*job)

def export(ops):
    # Import only after preparation. The capture commands also work when
    # run from a different working directory.
    os.environ.update(ENV)
    import deliver
    for code,p,name in ops:
        if not ready(code,p,name):raise RuntimeError(f'Rebuild stale grade: {code}/{p}/{name}')
        status=deliver.produce((code,PLATFORMS[p],name))
        if status not in ('passed','cached'):raise RuntimeError((code,p,name,status))
        print(code,p,name,status,flush=True)

def check(strict,decode):
    import verification
    if (WORK/'ios/project/pipeline/review5-ios/takes.json').is_file():
        run('ios/track.py')
        run('ios/check_inputs.py')
    elif not (WORK/'ios/cast.json').exists():
        (WORK/'ios').mkdir(exist_ok=True)
        (WORK/'ios/cast.json').write_text('{}\n')
    if (WORK/'android/takes').exists():run('android/inputcheck.py')
    run('audit.py','--once')
    run('release15.py','--once')
    run('panel_motion.py','--once')
    run('layout_parity.py')
    run('review_batch.py',*([] if strict else ['--partial']),*(['--decode'] if decode else []))
    if strict:
        reports=WORK/STATE_DIR/'review'
        media=PROJECT/REVIEW/'premium'
        run('polish/check_ai.py','--root',media,'--json',reports/'editor.json')
        run('ios/checkpoints.py','--pack',media,'--report',reports/'ios.json')
        run('text_checks.py','--review',media.parent,'--report',reports/'labels.json')
        run('android/gallery_check.py','--review',media.parent,'--report',reports/'android-labels.json')
        for script, (report, _) in verification.CONTROL_REPORTS.items():
            run(script,'--review',media.parent,'--report',reports/report)
        for script, report in {**verification.EDGE_REPORTS, **verification.REVISION_REPORTS}.items():
            run(script,'--review',media.parent,'--report',reports/report)
    result=read(WORK/STATE_DIR/'review/summary.json')
    unverified={k:v for k,v in result['flagged'].items() if not v['reviewed']}
    if result['errors'] or unverified:raise RuntimeError(WORK/STATE_DIR/'review/summary.json')
    if strict and decode:
        verification.write(PROJECT/REVIEW,reports)
    return set(read(PROJECT/REVIEW/'clips.json')['clips'])

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('command',choices=['plan','prepare','capture','finish','export','check','run'])
    cli.add_argument('--platform',choices=PLATFORMS,nargs='+',default=list(PLATFORMS))
    cli.add_argument('--lang',choices=LANGS,nargs='+',default=LANGS)
    cli.add_argument('--scene',choices=SCENES,nargs='+',default=list(SCENES))
    cli.add_argument('--device',type=int,default=1)
    cli.add_argument('--port',type=int,default=5582)
    cli.add_argument('--scale',type=float,default=0)
    cli.add_argument('--offline',action='store_true',help='Validate both clients without configuring Android SDK or AVD')
    cli.add_argument('--decode',action='store_true',help='Re-decode all full-resolution frames')
    cli.add_argument('--partial',action='store_true',help='Check the subset already delivered')
    a=cli.parse_args()
    ENV["PREMIUM_DEVICE"]=str(a.device)
    ops=list(dict.fromkeys(plan(a.platform,a.lang,a.scene)))
    if a.command=='plan':
        for code,p,name in ops:print(code,p,name,SCENES[name][PLATFORMS[p]]['new']['frames'])
        print(len(ops),'jobs',sum(SCENES[n][PLATFORMS[p]]['new']['frames'] for _,p,n in ops),'frames')
        return
    if sys.flags.optimize:cli.error('Run without -O, release checks use assertions')
    WORK.mkdir(parents=True,exist_ok=True)
    if a.command=='prepare':return prepare(a.platform,a.offline)
    if a.command=='check':return check(not a.partial,a.decode)
    if a.command in ('capture','finish','run'):
        for i,job in enumerate(ops,1):
            if (WORK/'pause-export').exists():raise SystemExit('Capture paused')
            print(i,'/',len(ops),*job,flush=True)
            if a.command=='finish':finish(*job)
            elif not ready(*job):capture(job,a)
            if a.command=='run':export([job])
    if a.command=='export':export(ops)
    if a.command in ('export','run'):
        published=check(len(ops)==1280,a.decode)
        missing={f'{c}/{PLATFORMS[p]}/{n}' for c,p,n in ops}-published
        if missing:raise RuntimeError(f'Withheld for review: {sorted(missing)}')
        print(PROJECT/REVIEW/'index.html')

if __name__=='__main__':main()
