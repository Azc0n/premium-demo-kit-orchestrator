"""Use the plain Papakha before the upgrade. Keep the same collectibles and profile."""
from pathlib import Path
import json,shutil,hashlib,sys
home=Path(__file__).resolve().parents[3]/'.local'
old=home/'review10'
new=home/'review11'
def read(f):return json.loads(f.read_text())
def write(f,d):
    f.parent.mkdir(parents=True,exist_ok=True)
    f.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
file=Path(sys.argv[1])/'018.tgs'
assert hashlib.sha256(file.read_bytes()).hexdigest()=='afb5b0de263f4622e928942300dd0781cc7bb02944c2a7133405f9fcc28ee0c0'
tgs=new/'tgs/Papakha.tgs'
tgs.parent.mkdir(parents=True,exist_ok=True)
shutil.copyfile(file,tgs)
for p in ('iOS','Android'):
    original=old/p/'gifts'
    target=new/p/'gifts'
    name='qr/qr-studio.json' if p=='iOS' else 'assets/gifts.android.json'
    profile=read(original/name)
    plain=profile['plainGifts'][0]
    assert plain['title']=='Papakha'
    if p=='iOS':
        plain['file']=str(tgs)
        for rel in ('ios','iosfull'):
            scene=read(original/rel/'script.json')
            scene.update(duration=4.5,frames=270,beats=scene['beats'][:5])
            write(target/rel/'script.json',scene)
        shutil.copyfile(original/'ios/profile.json',target/'ios/profile.json')
    else:
        shutil.copytree(original/'assets',target/'assets',dirs_exist_ok=True)
        plain['file']='assets/tgs/Papakha.tgs'
        shutil.copyfile(tgs,target/plain['file'])
        scene=read(original/'script.android.json')
        scene.update(duration=4.6,beats=scene['beats'][:5])
        write(target/'script.android.json',scene)
        shutil.copyfile(original/'profile.android.json',target/'profile.android.json')
    write(target/name,profile)

# Capture the same seated screen after the sheet closes. In offline mode
# the gift list does not refresh on dismissal. Place the new collectible at
# the slot where OfflineDemoQrStudio inserts the original plain gift.
ios=new/'iOS/gifts'
after=read(ios/'qr/qr-studio.json')
after['plainGifts']=[]
after.pop('upgradablePlain',None)
after['gifts'].insert(7,after['upgradeResult'])
write(ios/'result-grid/qr-studio.json',after)
take=read(ios/'iosfull/script.json')
take.update(duration=3,frames=180,beats=take['beats'][:2])
write(ios/'result-take/script.json',take)
