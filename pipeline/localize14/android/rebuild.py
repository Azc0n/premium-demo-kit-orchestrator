#!/usr/bin/env python3
"""Re-record one localized scene on a disposable Pixel. No delivery archive required."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import bootstrap as setup

HERE=setup.HERE
ROOT=setup.ROOT
WORK=setup.WORK
sys.path.insert(1,str(HERE.parent))
from scene_spec import ART,POLISH
EXTERNAL=ART|POLISH

def environment():
    # Run the SDK shell fragment once without parsing or evaluating its values
    # in Python. Keep the calling virtual environment first.
    shell=ROOT/'clients/android/Tools/promo-demo/android-env.sh'
    if not os.environ.get('PROMO_PIXEL_ENV'):
        # Prefer the ffmpeg/ffprobe pair and prepared assets of this checkout
        # even when called from another project's Android environment.
        os.environ.update(PAYWALL_PIPELINE=str(ROOT/'.local/current/pipeline'),
                          PROMO_PIXEL_ENV='1',PROMO_PYTHON=sys.executable,PIXEL_STREAM='1',
                          PYTHONDONTWRITEBYTECODE='1',JOBS=os.environ.get('JOBS','2'))
        os.execv('/bin/bash',['bash','-c','source "$1"; shift; exec "$@"','pixel',
                              str(shell),sys.executable,*sys.argv])

def device(port):
    from capture import Session
    return Session(port) # verifies the named read-only AVD, process owner and serial

def start(port):
    log=WORK/'logs'/f'boot-{port}.log'
    workers=WORK/'workers'
    for d in [workers,log.parent]:d.mkdir(exist_ok=True,parents=True)
    ready=workers/f'{port}.ready'
    if ready.exists():
        try:
            device(port)
        except (OSError,ValueError,RuntimeError,subprocess.CalledProcessError,AssertionError):
            ready.unlink()
        else:
            print(f'Pixel {port} already ready')
            return
    if not (WORK/'upgraded.apk').exists():raise FileNotFoundError('Run the Android build step first')
    with log.open('ab') as out:
        owner=subprocess.Popen(['bash',HERE/'boot.sh',str(port)],stdin=subprocess.DEVNULL,
                               stdout=out,stderr=subprocess.STDOUT,start_new_session=True,cwd=ROOT)
    for _ in range(240):
        if owner.poll() is not None:raise RuntimeError(f'Pixel boot failed, see {log}')
        if ready.exists():
            device(port)
            for key in ('stream','mmap'):(workers/f'{port}.{key}').touch()
            print(f'Pixel {port} ready')
            return
        time.sleep(1)
    raise TimeoutError(log)

def stop(port):
    # Never act on another emulator using just a guessed port number.
    live=device(port)
    live.d.adb('emu','kill',capture=True)
    (WORK/'workers'/f'{port}.ready').unlink(missing_ok=True)

def archive(*paths):
    root=WORK/'rejected'/'manual'/str(time.time_ns())
    for source in paths:
        if not source.exists():continue
        dest=root/source.relative_to(WORK)
        dest.parent.mkdir(parents=True,exist_ok=True)
        source.rename(dest)

def record(port,code,key,scale,retry,force):
    # Load the Pixel recorder before the legacy finish helpers prepend
    # their own search paths (one includes an unrelated capture.py).
    dev=device(port)
    sys.path.insert(0,str(HERE))
    import process
    dev.prepare()
    def once(lang,name,force=False):
        folder=WORK/'takes'/lang/name
        target=WORK/'masters'/lang/(name+'.mp4')
        done=folder/'out/done.json'
        if force:archive(folder,target)
        if target.exists() and done.is_file():
            if name=='wallpapers':
                # The master keeps its length between versions. An old take is
                # reusable even when its previous master has that length.
                from wallpaper_motion import current
                info=folder/'out/master.json'
                if not current(json.loads(info.read_bytes()) if info.is_file() else {}):
                    subprocess.run([sys.executable,HERE/'process.py',lang,name],check=True)
            process.verify(target,process.RECIPE[name]['and_frames'])
            return target
        for attempt in range(retry+1):
            if not done.exists():
                archive(folder)
                try:
                    retry_scale=scale if not attempt or name=='gifts' else max(scale,8.5)+attempt
                    dev.capture(folder,lang,name,retry_scale)
                except (RuntimeError,TimeoutError,subprocess.CalledProcessError) as exc:
                    if attempt==retry:raise
                    print('RETRY',lang,name,exc,flush=True)
                    continue
            quality=folder/'out/native-cadence.json'
            if quality.is_file() and json.loads(quality.read_text()).get('reject'):
                if attempt<retry:
                    archive(folder)
                    continue
                raise RuntimeError(f'Check native motion before publishing: {quality}')
            if name=='infinite_reactions':
                import reaction_timing
                try:
                    reaction_timing.check(dev,folder,lang,process.normalize)
                except (RuntimeError,TimeoutError,subprocess.CalledProcessError) as exc:
                    if attempt==retry:raise
                    print('RETRY',lang,name,exc,flush=True)
                    archive(folder)
                    continue
            subprocess.run([sys.executable,HERE/'process.py',lang,name],check=True)
            return target
    if key=='pm_noforwards':
        once('en','effects')
    if code!='en' and key in ('gifts','todo','business_links','infinite_reactions'):once('en',key)
    if key=='gifts':
        import support
        support.capture(dev)
    print(once(code,key,force))

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cmds=cli.add_subparsers(dest='action',required=True)
    for cmd in ('prepare','build','start','record','finish','stop'):
        sub=cmds.add_parser(cmd)
        if cmd in ('record','start','stop'):
            sub.add_argument('--port',type=int,default=5582,choices=range(5554,5599,2))
        if cmd in ('record','finish'):
            sub.add_argument('--lang',required=True)
            sub.add_argument('--scene',required=True)
        if cmd=='record':
            sub.add_argument('--scale',type=float,default=3.)
            sub.add_argument('--retries',type=int,choices=range(5),default=1)
            sub.add_argument('--retake',action='store_true',help='Archive and replace an existing take')
        if cmd=='prepare':
            sub.add_argument('--offline',action='store_true',help='Validate inputs and client without an SDK')
    args=cli.parse_args()
    if args.action=='prepare' and args.offline:
        return setup.prepare(offline=True)
    environment()
    if args.action=='prepare':return setup.prepare()
    if args.action=='build':return subprocess.run(['bash',HERE/'build.sh'],check=True)
    if args.action=='start':return start(args.port)
    if args.action=='stop':return stop(args.port)
    import stage
    if args.scene not in stage.NAMES:cli.error('unknown scene')
    if args.lang not in {x['code'] for x in stage.read(stage.UI/'languages.json')['languages']}:
        cli.error('unknown language')
    if args.action=='record':
        return record(args.port,args.lang,args.scene,args.scale,args.retries,args.retake)
    if args.scene in EXTERNAL:
        cli.error('Use the parent art or polish finish pass for this scene')
    import grade14
    grade14.Bake(args.lang,args.scene).finish()

if __name__=='__main__':
    main()
