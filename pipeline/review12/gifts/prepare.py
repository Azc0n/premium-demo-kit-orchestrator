"""Prepare the English status take with the exact server result of the upgrade."""
from pathlib import Path
import json
import shutil
ROOT=Path(__file__).resolve().parents[3]
def load(file):
    return json.loads(file.read_text())
def write(file,data):
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
if __name__=='__main__':
    profile=load(ROOT/'.local/review11/iOS/gifts/qr/qr-studio.json')
    result=profile['upgradeResult']
    assert result['number']==2893 and result['model']['name']=='Highland King'
    assert Path(result['model']['file']).name=='004.tgs'
    # Keep the same position in the appearance list as the original active gift.
    # Its symbol and colours belong to the collectible as well.
    profile['gifts'][0]=result
    profile['statusGift']=result['slug']
    dst=ROOT/'.local/create12/gifts/ios'
    write(dst/'qr/qr-studio.json',profile)
    scene=load(ROOT/'.local/review10/iOS/gifts/ios/script.json')
    scene.update(duration=12.5,frames=750,beats=scene['beats'][:12])
    write(dst/'script.json',scene)
    shutil.copyfile(ROOT/'.local/review10/iOS/gifts/ios/profile.json',dst/'profile.json')

    droid=ROOT/'.local/review11/Android/gifts'
    dst=dst.parent/'Android/gifts'
    shutil.copytree(droid/'assets',dst/'assets',dirs_exist_ok=True)
    shutil.copyfile(droid/'profile.android.json',dst/'profile.android.json')
    profile=load(droid/'assets/gifts.android.json')
    result=profile['upgradeResult']
    profile['plainGifts']=[]
    profile.pop('upgradablePlain',None)
    profile['gifts'].insert(7,profile['gifts'][0])
    profile['gifts'][0]=result
    profile['statusGift']=result['slug']
    write(dst/'assets/gifts.android.json',profile)
    scene=load(ROOT/'.local/review10/Android/gifts/script.android.json')
    scene.update(duration=5.,frames=300,beats=scene['beats'][5:9])
    for beat in scene['beats']:
        beat['t']=round(beat['t']-7.0,3)
    write(dst/'script.android.json',scene)
