"""Prepare an isolated Android client and the original inputs for Pixel captures."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
WORK=ROOT/'.local/locale14/android'
BOOT=HERE/'bootstrap'
VENDOR_SHA='c8220151fba48ec5f4c03aff9c2c6caaa28003cdd6a8b10886ffaf35e8db645e'
IMAGE='system-images;android-36;google_apis;arm64-v8a'

def sha(file):
    h=hashlib.sha256()
    with file.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):
            h.update(chunk)
    return h.hexdigest()

def checked(p,digest):
    if not p.is_file() or sha(p)!=digest:
        raise ValueError(f'Missing or changed input {p}, expected SHA-256 {digest}')
    return p

def save_once(src,dst,digest):
    if not dst.exists():
        dst.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=dst.parent) as td:
            tmp=Path(td)/dst.name
            shutil.copyfile(src,tmp)
            checked(tmp,digest)
            try:
                os.link(tmp,dst)
            except FileExistsError:
                pass
    checked(dst,digest)

def restore_inputs():
    """Restore JSON, TGS, photos and source attachment paths, never a delivery."""
    WORK.mkdir(parents=True,exist_ok=True)
    index=json.loads((BOOT/'inputs.json').read_text())
    for digest,spec in index.items():
        if spec['source']=='@portrait':
            # This is a user's square in-chat clip, generated from its source
            # before the animated_userpics session. It contains no phone UI.
            source=WORK/'assets/skye-8.mp4'
            source.parent.mkdir(parents=True,exist_ok=True)
            if not source.is_file():
                script=ROOT/'pipeline/review9/studio/reel.py'
                movie=ROOT/'pipeline/review5-ios/clips/animated_userpics/ios/skye-r5.mp4'
                with tempfile.TemporaryDirectory(dir=source.parent) as td:
                    temp=Path(td)/source.name
                    # The tracked hash includes the exact h264 bitstream. Use
                    # the encoder pinned in studio/requirements.txt even if the
                    # shell already has another FFmpeg installation.
                    import imageio_ffmpeg
                    checked(movie,'f72e0dbb467e949a2dfb46dfd49a54a30efb8036f806650c205ac3bbf89d6b76')
                    (Path(td)/'ffmpeg').symlink_to(Path(imageio_ffmpeg.get_ffmpeg_exe()).resolve())
                    env=dict(os.environ,PATH=td+os.pathsep+os.environ['PATH'])
                    subprocess.run([sys.executable,script,movie,temp],env=env,check=True)
                    checked(temp,digest)
                    os.replace(temp,source)
        else:
            source=(ROOT/spec['source']).resolve()
            if not source.is_relative_to(ROOT/'pipeline'):raise ValueError(source)
        checked(source,digest)
        for name in spec['targets']:
            dst=ROOT/name
            if not dst.resolve().is_relative_to(ROOT/'.local'):raise ValueError(dst)
            save_once(source,dst,digest)
    save_once(BOOT/'gate.json',WORK/'gate.json',sha(BOOT/'gate.json'))
    (WORK/'personal-names').touch(exist_ok=True)
    print(f"Android inputs verified: {len(index)} unique sources, {sum(len(x['targets']) for x in index.values())} paths")

def vendor():
    # The SDK-independent dependency snapshot travels with this checkout.
    return checked(ROOT/'dependencies/android-vendor.zip', VENDOR_SHA)

def patch(client):
    paths=json.loads((BOOT/'review13.json').read_text())
    old=all(sha(client/path)==pair[0] for path,pair in paths.items())
    if old:
        subprocess.run(['patch','-p1','-t','-i',str(BOOT/'review13.patch')],cwd=client,check=True)
    for path,pair in paths.items():
        if sha(client/path) not in pair[1:]:raise ValueError(f'Incompatible client file: {path}')
    subprocess.run([sys.executable,HERE/'patch_client.py'],cwd=ROOT,check=True,
                   env=dict(os.environ,PROMO_ANDROID_CLIENT=str(client)))

def install_client():
    archive=vendor()
    client=WORK/'client'
    if not client.exists():
        WORK.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=WORK) as td:
            private=Path(td)/'client'
            shutil.copytree(ROOT/'clients/android',private,symlinks=True,ignore=shutil.ignore_patterns(
                '.git','.idea','.gradle','.cxx','build','local.properties','gradle.properties','*.jks','*.keystore'))
            subprocess.run([sys.executable,archive],cwd=private,check=True)
            subprocess.run([sys.executable,archive,'--check'],cwd=private,check=True)
            patch(private)
            private.rename(client)
    else:
        subprocess.run([sys.executable,archive],cwd=client,check=True)
        subprocess.run([sys.executable,archive,'--check'],cwd=client,check=True)
        patch(client)
    print('Android client ready in',client)

def bindings(sdk):
    proto=sdk/'emulator/lib/emulator_controller.proto'
    if not proto.is_file():raise FileNotFoundError(proto)
    lib=WORK/'lib'
    lib.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,PYTHONPATH=str(lib)+os.pathsep+os.environ.get('PYTHONPATH',''))
    def run(args,check=True):
        return subprocess.run([sys.executable,*args],cwd=WORK,env=env,check=check)
    test='import grpc_tools, grpc, google.protobuf'
    if subprocess.run([sys.executable,'-c',test],env=env,stderr=subprocess.DEVNULL).returncode:
        run(['-m','pip','install','--target',str(lib),'-r',str(BOOT/'requirements.txt')])
    run(['-m','grpc_tools.protoc','-I'+str(proto.parent),'--python_out='+str(lib),
         '--grpc_python_out='+str(lib),str(proto)])
    run(['-c','from emulator_controller_pb2_grpc import EmulatorControllerStub'])

def sdk_tool(sdk,name):
    # Some macOS SDK launchers expand APP_HOME via eval, dropping quotes.
    base=sdk/'cmdline-tools/latest'
    jar=base/'lib'/(name+'-classpath.jar')
    if ' ' not in str(base.resolve()) or not jar.is_file():
        return [base/'bin'/name]
    java=Path(os.environ['JAVA_HOME'])/'bin/java' if os.getenv('JAVA_HOME') else 'java'
    prop,main={'sdkmanager':('sdklib','sdkmanager.SdkManagerCli'),
               'avdmanager':('sdkmanager','AvdManagerCli')}[name]
    return [java,f'-Dcom.android.{prop}.toolsdir={base}','-classpath',jar,
            'com.android.sdklib.tool.'+main]


def pixel_preset(listing):
    # Older command-line tools ship the previous device catalog. The preset
    # only supplies hardware defaults. Set geometry and refresh rate below.
    for name in ('pixel_10_pro','pixel_9_pro','pixel_8_pro'):
        if f'"{name}"' in listing:return name
    raise ValueError('Install recent Android SDK command-line tools with a Pixel Pro profile')


def ensure_avd(sdk):
    avd=Path(os.environ.get('ANDROID_AVD_HOME',Path.home()/'.android/avd'))
    avd.mkdir(parents=True,exist_ok=True)
    config=avd/'pixel-paywall.avd/config.ini'
    required=['platform-tools','emulator','platforms;android-36','build-tools;36.0.0',
              'ndk;27.2.12479018','cmake;3.22.1',IMAGE]
    missing=[s for s in required if not (sdk/s.replace(';','/')).is_dir()]
    if missing:
        subprocess.run([*sdk_tool(sdk,'sdkmanager'),'--sdk_root='+str(sdk),*missing],check=True)
    if not config.exists():
        manager=sdk_tool(sdk,'avdmanager')
        preset=pixel_preset(subprocess.check_output([*manager,'list','device'],text=True))
        print('Pixel hardware profile',preset,'with capture geometry 1206x2622 at 480 dpi')
        subprocess.run([*manager,'create','avd','--name','pixel-paywall','--package',IMAGE,
                        '--device',preset],input='no\n',text=True,check=True)
        overrides={'hw.lcd.width':'1206','hw.lcd.height':'2622','hw.lcd.density':'480','hw.lcd.vsync':'60',
                   'hw.ramSize':'4096','hw.cpu.ncore':'4','hw.gpu.enabled':'yes','hw.gpu.mode':'host',
                   'hw.keyboard':'yes','disk.dataPartition.size':'8G'}
        lines=[s for s in config.read_text().splitlines() if s.split('=')[0].strip() not in overrides]
        config.write_text('\n'.join(lines+[f'{k}={v}' for k,v in overrides.items()])+'\n')
    rows=dict(tuple(part.strip() for part in line.split('=',1)) for line in config.read_text().splitlines() if '=' in line)
    for field,value in [('hw.lcd.width','1206'),('hw.lcd.height','2622'),('hw.lcd.density','480'),
                        ('image.sysdir.1',IMAGE.replace(';','/'))]:
        if rows.get(field,'').rstrip('/')!=value:
            raise ValueError(f'Existing Pixel AVD uses incompatible {field}. Set a separate ANDROID_AVD_HOME.')

def verify_profiles():
    """Check implicit attachment references as well as the staged manifest."""
    from stage import NAMES,RECIPE,profiles,stage
    import re
    sys.path.insert(0,str(HERE.parent))
    from scene_spec import frames,DIRS,android_scale
    checked=0
    for code in DIRS:
        with tempfile.TemporaryDirectory(dir=WORK) as tmp:
            for name in NAMES:
                if frames(name,'Android')!=RECIPE[name]['and_frames']:
                    raise ValueError(f'Unexpected duration for {name}')
                folder=Path(tmp)/name
                stage(folder,code,name,android_scale(name,code))
                for profile in profiles(name).values():
                    file=folder/profile
                    script=folder/json.loads(file.read_text())['script']
                    for document in [file,script]:
                        for path in re.findall(r'"((?:assets|avatars|website|reactions|collections|markdown)/[^"]+)"',document.read_text()):
                            if not (folder/path).is_file() and not (folder/path).is_dir():
                                raise FileNotFoundError(f'{name}: missing attachment {path}')
                    checked+=1
    print(f'Validated {checked} Pixel profiles across {len(NAMES)} scenes and {len(DIRS)} languages')

def prepare(offline=False):
    if not (ROOT/'.local/current/pipeline/tools/env.sh').exists():
        subprocess.run([sys.executable,ROOT/'tools/prepare.py','--dest',ROOT/'.local/current'],check=True)
    if not (WORK.parent/'ui/languages.json').exists():
        subprocess.run([sys.executable,HERE.parent/'ui/bootstrap.py'],check=True)
    restore_inputs()
    verify_profiles()
    install_client()
    if offline:return
    sdk=Path(os.environ['ANDROID_HOME'])
    ensure_avd(sdk)
    bindings(sdk)
