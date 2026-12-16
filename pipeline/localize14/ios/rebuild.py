"""Create a fresh iOS capture tree from repository assets and recorded scripts."""
import argparse
import importlib.util
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from native import I,P,R,BASE,C,read,write

CATALOG=read(P/'catalog.json')
RECIPES=R/'pipeline/review5-ios'
LENGTHS={s['id']:s['tracks']['iOS']['new']['frames'] for s in read(P.parent/'bootstrap/scenes.json')['shows']}
SIMCTL=Path('/Library/Developer/PrivateFrameworks/CoreSimulator.framework/Versions/A/Resources/bin/simctl')
SIM=[str(SIMCTL)] if SIMCTL.is_file() else ['xcrun','simctl']
BUNDLE=os.environ.get('DEMO_BUNDLE_ID','ph.telegra.Telegraph')
INPUTS=I/'inputs'

def sim(*args):
    return subprocess.check_output([*SIM,*args],text=True).strip()

def source_module(name,relative):
    spec=importlib.util.spec_from_file_location(name,R/relative)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def generate():
    """Three crops, the keyboard matte and the article are derived locally."""
    INPUTS.mkdir(parents=True,exist_ok=True)
    geometry=source_module('geometry','pipeline/review9/ios17/capture_project.py')
    derived=('skye-8.mp4','article-review.md','drone-crop.mp4','drone-crop.jpg','keyboard.png')
    with tempfile.TemporaryDirectory(dir=INPUTS) as work:
        w=Path(work)
        if not (INPUTS/'skye-8.mp4').exists():
            reel=source_module('reel','pipeline/review9/studio/reel.py')
            reel.build(RECIPES/'clips/animated_userpics/ios/skye-r5.mp4',w/'skye-8.mp4')
        if not all((INPUTS/f).is_file() for f in derived[2:4]):
            geometry.movie(R/'pipeline/clips/more_upload/assets/review/drone.mp4',w)
        article=(R/'pipeline/clips/rich_formatting/article.md').read_text()
        (w/'article-review.md').write_text(article.replace('assets/photos/dubai-skyline.jpg','assets/review/dubai.jpg'))
        shutil.copyfile(RECIPES/'clips/effects/ios/keyboard.png',w/'keyboard.png')
        geometry.keyboard(w)
        for name in derived:
            if (w/name).exists():(w/name).replace(INPUTS/name)

def link(dest,src):
    if not src.exists():raise FileNotFoundError(src)
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists() or dest.is_symlink():
        if dest.resolve()==src.resolve():return
        raise FileExistsError(dest)
    dest.symlink_to(src.resolve())

def resolve(text):
    if text.startswith('@inputs/'):path=INPUTS/text[8:]
    elif text.startswith('@root/'):path=R/text[6:]
    else:return text
    if not path.exists():raise FileNotFoundError(path)
    return str(path)

def expand(node):
    if isinstance(node,str):return resolve(node)
    if isinstance(node,list):return [expand(item) for item in node]
    if isinstance(node,dict):return {key:expand(v) for key,v in node.items()}
    return node

def bootstrap():
    if (BASE/'takes.json').exists() and not all(e.get('portable') for e in read(BASE/'takes.json').values()):
        raise RuntimeError('Existing capture tree detected. Keep it intact. Choose a fresh IOS_DEMO_ROOT.')
    generate()
    link(C/'telegram-ios-master',R/'clients/ios')
    link(C/'pipeline/tools',R/'pipeline/tools')
    link(BASE/'post',RECIPES/'post')
    link(BASE/'record.sh',RECIPES/'record.sh')
    takes={}
    for key,spec in CATALOG.items():
        scene,_,suffix=key.partition('/')
        folder=BASE/'clips'/scene/'ios'/suffix
        folder.mkdir(exist_ok=True,parents=True)
        entry={'dir':str(folder.relative_to(BASE)),'options':{},'portable':True}
        for name in ('profile','script'):
            write(folder/(name+'.json'),expand(spec[name]))
        if 'qr' in spec:
            qr=folder/'qr'
            qr.mkdir(exist_ok=True)
            write(qr/'qr-studio.json',expand(spec['qr']))
            entry['options']['qr-assets']=str(qr.relative_to(C))
        if 'strings' in spec:entry['options']['strings']=str(R/spec['strings'])
        for rel,path in spec['links'].items():
            src=Path(resolve(path))
            link(folder/rel,src if src.is_absolute() else R/src)
        takes[key]=entry
    write(BASE/'takes.json',takes)
    for name in ('dev','priority','feedback','waiting','locks','raw','work','prep','rejected'):
        (I/name).mkdir(parents=True,exist_ok=True)
    print(f'Prepared {len(takes)} native takes for {len(LENGTHS)} scenes in {I}')

def device_id(device):
    return (I/'dev'/str(device)).read_text().strip()

def install_verified(udid,bundle):
    # Reproducible Bazel archives have fixed timestamps. CoreSimulator
    # sometimes reuses the installed framework if the new binary also
    # has the same byte length. Both UI and Core determine event order.
    def fingerprints(app):
        return {name:hashlib.sha256((app/'Frameworks'/(name+'.framework')/name).read_bytes()).hexdigest()
                for name in ('TelegramUIFramework','TelegramCoreFramework')}
    expected=fingerprints(Path(bundle))
    def install(path):
        sim('install',udid,path)
        app=Path(sim('get_app_container',udid,BUNDLE,'app'))
        return fingerprints(app)==expected
    if not install(bundle):
        # Give the staged files fresh modification times. Never modify
        # an app bundle provided by the caller or erase simulator data.
        with tempfile.TemporaryDirectory() as temp:
            copy=Path(temp)/'Telegram.app'
            shutil.copytree(bundle,copy,symlinks=True,copy_function=shutil.copy)
            if not install(copy):
                raise RuntimeError('Installed UI or Core framework differs from '+str(bundle))
    print('Verified TelegramUIFramework and TelegramCoreFramework',udid,expected,flush=True)

def device(args):
    path=I/'dev'/str(args.device)
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():udid=device_id(args.device)
    else:
        udid=args.udid or sim('create','Premium-Rebuild-'+str(args.device),
                               'com.apple.CoreSimulator.SimDeviceType.iPhone-18-Pro',args.runtime)
        path.write_text(udid+'\n')
    sim('bootstatus',udid,'-b')
    if args.ipa:
        with tempfile.TemporaryDirectory() as w:
            subprocess.run(['unzip','-q',args.ipa,'-d',w],check=True)
            install_verified(udid,Path(w)/'Payload/Telegram.app')
    elif args.app:install_verified(udid,args.app)
    app=sim('get_app_container',udid,BUNDLE,'app')
    sim('privacy',udid,'grant','photos',BUNDLE)
    sim('privacy',udid,'grant','microphone',BUNDLE)
    print('Device',args.device,udid,app,flush=True)

def choices(names):
    for name in (names or LENGTHS):
        if name in ('plate/effects','plate/infinite_reactions','plate/wallpapers'):
            yield name
            continue
        matches=[k for k in CATALOG if k==name or k.startswith(name+'/')]
        if not matches:raise ValueError('Unknown scene '+name)
        yield from matches

def record(lang,keys,device,*,factor=2):
    for key in keys:
        if key=='wallpapers':record(lang,['plate/wallpapers'],device)
        folder=I/'raw'/lang/key
        if (folder/'ok.json').exists():continue
        if (folder/'capture.log').exists():
            import time
            rejected=I/'rejected'/lang/key/str(time.time_ns())
            rejected.parent.mkdir(parents=True,exist_ok=True)
            folder.rename(rejected)
        env=dict(os.environ,PREMIUM_DRAWER_FACTOR=str(factor))
        subprocess.run([sys.executable,P/'native.py',lang,key,str(device)],env=env,check=True)
        if not (folder/'take.raw.mp4').stat().st_size:raise ValueError('Empty capture '+key)
        write(folder/'ok.json',dict(lang=lang,key=key,device=device))

def render(lang,names):
    if lang=='en':os.environ['PREMIUM_REBUILD']='1'
    from finish import render as finish
    from publish import ready
    for name in names or LENGTHS:
        try:
            finish(lang,name)
        except ValueError as error:
            retry={'more_upload':('Attachment tabs covered by system gesture indicator',),
                   'emoji_status':('Missed native status hold','Unregistered status preview',
                                   'Unexpected timer menu onset','Native picker missed its menu'),
                   'animated_userpics':('No native profile transition','Incomplete native avatar push')}
            if any(reason in str(error) for reason in retry.get(name,())):
                print('Native transition needs a fresh take',lang,name,error,flush=True)
                raise SystemExit(75) from error
            raise
        receipt=I/'finished'/lang/(name+'.json')
        if not ready(receipt):raise RuntimeError('Master needs review '+str(receipt))

def references(device):
    record('en',['emoji_status','gifts','infinite_reactions','plate/infinite_reactions','wallpapers'],device)
    from sources import setup, DrawerCadenceError
    import time
    plate='plate/infinite_reactions'
    for attempt in range(3):
        try:
            setup()
            break
        except DrawerCadenceError as error:
            if attempt==2:raise
            raw=I/'raw/en'/plate
            dst=I/'rejected/en'/plate/str(time.time_ns())
            dst.parent.mkdir(parents=True,exist_ok=True)
            raw.rename(dst)
            print(error,'Recording additional drawer positions',flush=True)
            record('en',[plate],device,factor=3+attempt)
    # The older postprocessing library prepends its own scripts directory.
    # Keep the portable simulator helpers first during reference extraction.
    sys.path.insert(0,str(P))
    import timer,upgrade
    timer.build(device_id(device))
    timer.take(device_id(device))
    upgrade.build(str(device))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest='command',required=True)
    for name in ('bootstrap','device','capture','references','render'):
        cmd=commands.add_parser(name)
        if name in ('device','capture','references'):cmd.add_argument('--device',type=int,default=1)
        if name=='device':
            cmd.add_argument('--udid')
            cmd.add_argument('--runtime',default='com.apple.CoreSimulator.SimRuntime.iOS-27-2')
            source=cmd.add_mutually_exclusive_group()
            source.add_argument('--ipa',type=Path)
            source.add_argument('--app',type=Path)
        if name in ('capture','render'):
            cmd.add_argument('lang')
            cmd.add_argument('scenes',nargs='*')
    args=parser.parse_args()
    if args.command=='bootstrap':bootstrap()
    elif args.command=='device':device(args)
    elif args.command=='capture':record(args.lang,choices(args.scenes),args.device)
    elif args.command=='references':references(args.device)
    elif args.command=='render':render(args.lang,args.scenes)

if __name__=='__main__':main()
