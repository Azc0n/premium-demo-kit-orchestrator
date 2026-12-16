"""Build a pair of offline demo profiles with the same Papakha collection."""
from pathlib import Path
import json,shutil,hashlib,sys

ROOT=Path(__file__).resolve().parents[3]
LOCAL=ROOT/'.local'
R9=ROOT/'pipeline/review9'
D=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else LOCAL/'review10'
TGS=LOCAL/'review10/tgs'
src=LOCAL/'current/pipeline/review5-ios/clips/gifts'
dsrc=R9/'droid13/profiles/gifts'
def load(p):
    return json.loads(p.read_text())
def write(p,j):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n')
def script(p):
    return json.loads(p.read_text().replace('Neko Helmet','Papakha'))

ios=D/'iOS/gifts'
apk=D/'Android/gifts'
raw=LOCAL/'review8/droid13'/load(R9/'droid13/manifest.json')['scenes']['gifts']['batch']/'gifts'
shutil.copytree(raw/'assets',apk/'assets',dirs_exist_ok=True)
a=load(src/'qr5/qr-studio.json')
b=load(raw/'assets/gifts.android.json')
sets=[(2,'Midnight'),(22,'Meadow'),(23,'Emerald'),(41,'Dagestan'),(10,'Golden'),(3,'Champion'),
      (44,'Sherpa'),(21,'Ruby'),(31,'Thunder'),(26,'Festival'),(32,'Sapphire'),(13,'Fighter'),
      (6,'Flame'),(33,'Summer'),(47,'Shades'),(39,'Bison'),(53,'Winter'),(56,'Crescent'),
      (24,'Frost'),(29,'Comet'),(35,'Keychain'),(48,'Ninja'),(34,'Autumn'),(16,'Volcano')]
ids=[i['number'] for i in b['resale']['items']]
assert len(sets)==len(ids)==24 and ids==[i['number'] for i in a['resale']['items']]
models=dict(zip(ids,sets))
models[29]=(21,'Ruby')
models[2893]=(4,'Highland King')
hashes={}
def gift(g,droid):
    index,name=models[g['number']]
    f=TGS/f'{index:03d}.tgs'
    hashes[f.name]=hashlib.sha256(f.read_bytes()).hexdigest()
    path='assets/tgs/pap-'+f.name
    if droid:shutil.copyfile(f,apk/path)
    g.update(title='Papakha',slug='Papakha-'+str(g['number']),model={'file':path if droid else str(f),'name':name})
for droid,m in ((False,a),(True,b)):
    m['statusGift']='Papakha-29'
    m['upgradablePlain']=m['plainGifts'][0]['title']=m['resale']['title']='Papakha'
    gift(m['upgradeResult'],droid)
    gift(m['gifts'][0],droid)
    if droid:
        # The automation locates the unopened gift by its exact title.
        m["gifts"][0]["title"]="Ruby Hat"
        m["gifts"][0]["slug"]=m["statusGift"]="WinterHat-29"
        for g in m['resale']['items']+m['upgradeSamples']:gift(g,True)
    else:
        for g in m['gifts'][1:]:
            if g['slug'].startswith('NekoHelmet-'):gift(g,False)
        for g in m['resale']['items']:g['gift']='Papakha-'+str(g['number'])
write(ios/'qr/qr-studio.json',a)
scene=script(LOCAL/'review9/studio/iOS/gifts/script.json')
write(ios/'ios/script.json',scene)
write(ios/'iosfull/script.json',dict(scene,windowHeight=824,duration=4,beats=scene['beats'][:3]))
write(ios/'ios/profile.json',load(src/'ios/profile.json'))
write(apk/'assets/gifts.android.json',b)
write(apk/'profile.android.json',load(dsrc/'profile.android.json'))
write(apk/'script.android.json',script(dsrc/'script.android.json'))
write(D/'tgs.json',dict(sorted(hashes.items())))
