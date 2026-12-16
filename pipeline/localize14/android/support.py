"""Auxiliary Pixel passes for the gift selector and collection tabs.

Each support shot is scripted and recorded with the same APK and Session as
the final scene. Only the resulting AVD takes are read by the grade.
"""
import os
import time
import fcntl

from stage import WORK,ROOT,P13,clone,read,save,stage

ROOT_SUPPORT=WORK/'support'
VARIANTS={'cap':150,'pepe':150,'aligned':300,'pages':360,'ruby':194}

def path(key):
    if key not in VARIANTS:raise KeyError(key)
    return ROOT_SUPPORT/key/'gifts/out/gifts.android.en.cut.mov'

def pre_upgrade(folder,count):
    # Use the same native profile and scroll as the main pass, with the
    # Ruby first and Papakha still wrapped. The main pass must contain the
    # winning Papakha so it can be worn as the new status after upgrading.
    stage(folder,'en','gifts',5.8)
    path=folder/'assets/gifts.android.json'
    inventory=read(path)
    ruby=read(ROOT/'.local/review11/Android/gifts/assets/gifts.android.json')['gifts'][0]
    inventory['gifts']=[ruby]+[g for g in inventory['gifts'][1:] if g['slug']!=ruby['slug']]
    inventory['statusGift']=ruby['slug']
    save(path,inventory)
    script=folder/'script.android.json'
    scene=read(script)
    scene.update(duration=count/60.,beats=scene['beats'][:2])
    save(script,scene)

def capture(device):
    ROOT_SUPPORT.mkdir(exist_ok=True,parents=True)
    with (ROOT_SUPPORT/'gifts.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        for variant,count in VARIANTS.items():
            dest=path(variant)
            out=dest.parent
            done=out/'verified.json'
            if dest.is_file() and done.is_file():continue
            if variant=='pages':src=ROOT/'.local/review8/droid13/fresh-20261215-000402-5588/gifts-pages'
            else:src=P13/'gifts'/variant/'gifts'
            folder=out.parent
            if folder.exists():
                archive=WORK/'rejected/support'/str(time.time_ns())/variant
                archive.mkdir(parents=True)
                folder.rename(archive/'gifts')
            folder.mkdir(parents=True)
            if variant=='ruby':
                pre_upgrade(folder,count)
            else:
                clone(src/'assets',folder/'assets')
                profile=read(src/'profile.android.json')
                profile['clock'].update(hourFormat='12',timezone='Asia/Dubai')
                save(folder/'profile.android.json',profile)
                clone(src/'script.android.json',folder/'script.android.json')
            device.transfer(folder,'gifts')
            out.mkdir()
            device.one(folder,'en','gifts','','profile.android.json',out)
            record=read(out/'gifts.android.en.picks.json')
            if len(record['picks'])<count or not dest.is_file():
                raise RuntimeError(f'{variant} auxiliary gift recording incomplete')
            save(done,dict(variant=variant,frames=count,time=time.time()))
