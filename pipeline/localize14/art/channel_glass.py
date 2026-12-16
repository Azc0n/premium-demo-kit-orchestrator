"""Render the real iOS channel controls against each distinct chat exposure."""
from contextlib import contextmanager
from pathlib import Path
import fcntl
import json
import os
import plistlib
import re
import subprocess as sp
import tempfile
import time

import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
IDENTIFIER = 'org.premiumdemo.ChannelGlass'

def sim(*args):
    return sp.check_output(['xcrun','simctl',*args], text=True, timeout=45).strip()

def build(root):
    app = root/'ChannelGlass.app'
    app.mkdir()
    sdk = sp.check_output(['xcrun','--sdk','iphonesimulator','--show-sdk-path'],text=True).strip()
    (app/'Info.plist').write_bytes(plistlib.dumps(dict(CFBundleExecutable='ChannelGlass',
        CFBundleIdentifier=IDENTIFIER, CFBundleVersion='1', CFBundleShortVersionString='1.0',
        CFBundlePackageType='APPL', MinimumOSVersion='26.0', UIDeviceFamily=[1],
        UIApplicationSceneManifest=dict(UIApplicationSupportsMultipleScenes=False,UISceneConfigurations={}),
        UILaunchScreen={}, UISupportedInterfaceOrientations=['UIInterfaceOrientationPortrait'])))
    sp.run(['xcrun','--sdk','iphonesimulator','swiftc','-parse-as-library','-sdk',sdk,'-target',os.uname().machine+'-apple-ios26.0-simulator',
            str(Path(__file__).with_name('ChannelGlass.swift')),'-o',app/'ChannelGlass'],check=True)
    sp.run(['codesign','--force','--sign','-',app],check=True)
    return app

def title(lang):
    path = ROOT/'.local/locale14/ui/ios'/(lang+'.strings')
    return json.loads(re.search(r'^"Conversation.Mute"\s*=\s*(".*?")\s*;',path.read_text(),re.M)[1])

@contextmanager
def simulator():
    # rebuild.py passes a numeric recording slot. Standalone workers may
    # instead pass its UDID. Both must serialize against the same device,
    # even when the workers run from different checkouts.
    requested = os.environ.get('PREMIUM_DEVICE') or 'booted'
    if requested.isdecimal():
        ios = Path(os.environ.get('IOS_DEMO_ROOT', ROOT/'.local/locale14/ios'))
        requested = (ios/'dev'/requested).read_text().strip()
    devices = json.loads(sim('list','devices','booted','-j'))['devices']
    matches = [row for runtime, rows in devices.items() if '.iOS-' in runtime
               for row in rows if requested in ('booted', row['name'])
               or requested.upper() == row['udid'].upper()]
    if len(matches) != 1:
        raise RuntimeError(f'Expected one booted iOS simulator for {requested}, found {len(matches)}')
    device = matches[0]
    # The data directory remains stable across app reinstalls. Closing the
    # descriptor also releases the advisory lock if the worker is killed.
    data = Path(device['dataPath']).resolve(strict=True)
    fd = os.open(data, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield device['udid'], data
    finally:
        os.close(fd)

def clean_pages(folder):
    for file in folder.iterdir():
        if re.fullmatch(r'(?:source-[0-9]+\.png|(?:ready|next)-[0-9]+)', file.name) and file.is_file():
            file.unlink(missing_ok=True)

@contextmanager
def session(app):
    with simulator() as (device, data):
        sim('install',device,app)
        container = Path(sim('get_app_container',device,IDENTIFIER,'data')).resolve(strict=True)
        folder = container/'Documents'
        if data not in container.parents or folder.is_symlink():
            raise RuntimeError('Unexpected ChannelGlass simulator container')
        folder.mkdir(exist_ok=True)
        try:
            clean_pages(folder)
            yield device, folder
        finally:
            try:
                sp.run(['xcrun','simctl','terminate',device,IDENTIFIER],check=False,timeout=45)
            finally:
                clean_pages(folder)

def render(surfaces, lang, dest):
    if len(surfaces) == 0:
        return
    caption = title(lang)
    with tempfile.TemporaryDirectory() as work, session(build(Path(work))) as (device, folder):
        root = Path(work)
        pages = (len(surfaces)+4)//5
        for n in range(pages):
            rgb = np.vstack([surfaces[min(5*n+j,len(surfaces)-1)] for j in range(5)])
            if not cv.imwrite(str(folder/f'source-{n}.png'),rgb[:,:,::-1],[cv.IMWRITE_PNG_COMPRESSION,1]):
                raise OSError(f'Cannot write ChannelGlass page {n}')
        sim('launch','--terminate-running-process',device,IDENTIFIER,str(pages),caption)
        for n in range(pages):
            end = time.monotonic()+15.
            while not (folder/f'ready-{n}').exists():
                if time.monotonic()>end:
                    raise RuntimeError(f'No UIKit presentation for page {n} of {lang}')
                time.sleep(.02)
            file = root/'screen.png'
            sim('io',device,'screenshot','--type=png',file)
            (folder/f'next-{n}').touch()
            screen=cv.imread(str(file))
            scale=screen.shape[1]/402.
            for j in range(min(5,len(surfaces)-5*n)):
                y=round(scale*(80+132*j))
                tile=screen[y:y+round(218*scale*402/780)]
                dest.append(cv.cvtColor(cv.resize(tile,(780,218),interpolation=cv.INTER_AREA),cv.COLOR_BGR2RGB))
