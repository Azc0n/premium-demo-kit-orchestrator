"""Build the offline demo for arm64 CoreSimulator in a credentials-free workspace."""
import argparse
import json
import os
import plistlib
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[3]
CLIENT=ROOT/'clients/ios'
sys.path.insert(0,str(CLIENT/'build-system/Make'))
import Make

# These intentionally invalid credentials only select the existing offline
# demo branch. No profile, keychain export or App Store configuration is read.
CONFIG=dict(bundle_id='ph.telegra.Telegraph',api_id='1',api_hash='0'*32,
            team_id='DEMO000000',is_internal_build='true',is_appstore_build='false',
            appstore_id='0',app_specific_url_scheme='tg',premium_iap_product_id='',
            enable_siri=False,enable_icloud=False)

def configuration(folder):
    cfg=folder/'offline-simulator.json'
    cfg.write_text(json.dumps(CONFIG,indent=2)+'\n')
    return SimpleNamespace(configurationPath=str(cfg),gitCodesigningRepository=None,
                           codesigningInformationPath=None,xcodeManagedCodesigning=True)

def check():
    # Exercise the client's own form and configuration repository generator
    # without touching the user's build-input or reading personal signing data.
    with tempfile.TemporaryDirectory() as work:
        tmp=Path(work)
        Make.resolve_configuration(str(tmp),SimpleNamespace(bazel='bazel'),configuration(tmp),None)
        generated=tmp/'build-input/configuration-repository'
        settings=(generated/'variables.bzl').read_text()
        if 'telegram_bundle_id = "ph.telegra.Telegraph"' not in settings:
            raise ValueError('Bundle configuration failed')
        if list(generated.rglob('*.mobileprovision')):raise ValueError('Unexpected provisioning profile')
    for validator in (Make.PostboxImportCheck,Make.ClaimCallersCheck,Make.QuickJSImportCheck):
        if validator.run(str(CLIENT)):raise SystemExit(1)
    for name in ('Telegram/BUILD','versions.json','build-system/Make/Make.py',
                 'submodules/TelegramUI/Sources/OfflineDemoScriptRunner.swift',
                 'third-party/recaptcha/RecaptchaEnterprise.xcframework/ios-arm64_x86_64-simulator/RecaptchaEnterprise.framework/RecaptchaEnterprise'):
        if not (CLIENT/name).is_file():raise FileNotFoundError(CLIENT/name)
    print('Checked simulator configuration, client import rules and native dependencies',flush=True)

def build():
    # Make.py provides this flag in BazelCommandLine but exposes the CLI
    # switch only on its generateProject command. Call the native build API.
    compiler=Make.locate_bazel(base_path=str(CLIENT),cache_host_or_path=None,cache_dir=str(cache))
    command=Make.BazelCommandLine(compiler,False,True,str(user_root))
    command.add_cache_dir(str(cache))
    if args.jobs:
        command.common_build_args.append('--jobs='+str(args.jobs))
    with tempfile.TemporaryDirectory() as work:
        Make.resolve_configuration(str(CLIENT),command,configuration(Path(work)),None)
    command.set_configuration('release_sim_arm64')
    command.set_build_number('1')
    command.set_disable_provisioning_profiles()
    command.invoke_build()
    ipa=CLIENT/'bazel-bin/Telegram/Telegram.ipa'
    if not ipa.is_file():raise FileNotFoundError(ipa)
    if Make.ICUImportCheck.run([str(ipa)]) or Make.JSCImportCheck.run('release_sim_arm64',[str(ipa)]):
        raise SystemExit(1)
    with tempfile.TemporaryDirectory() as stage:
        subprocess.run(['unzip','-q',ipa,'-d',stage],check=True)
        bundle=Path(stage)/'Payload/Telegram.app'
        if not (bundle/'Telegram').is_file():raise FileNotFoundError(bundle)
        info=plistlib.loads((bundle/'Info.plist').read_bytes())
        if info['CFBundleIdentifier']!=CONFIG['bundle_id'] or info['DTPlatformName']!='iphonesimulator':
            raise ValueError('Expected a simulator build')
    print('Validated',ipa,'(Payload/Telegram.app)',flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check',action='store_true',help='validate inputs without invoking the macOS SDK')
    cli.add_argument('--jobs',type=int,help='Maximum parallel Bazel actions')
    args=cli.parse_args()
    os.chdir(CLIENT)
    check()
    if args.check:sys.exit(0)
    # Unrelated uninstalled Xcode components can still be pending when
    # the simulator SDK works. Check the specific SDK the build uses.
    subprocess.run(['xcrun','--sdk','iphonesimulator','--show-sdk-path'],check=True)
    cache=Path(os.environ.get('BAZEL_CACHE',Path.home()/'telegram-bazel-cache')).resolve()
    user_root=Path(os.environ.get('BAZEL_USER_ROOT',Path.home()/'telegram-bazel-root')).resolve()
    for path in (cache,user_root):
        if ' ' in str(path):raise ValueError('Bazel paths must not contain spaces: '+str(path))
        path.mkdir(parents=True,exist_ok=True)
    build()
