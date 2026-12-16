"""Generate the tall iOS profile and the two extra native Android gift tabs."""
from pathlib import Path
import json,shutil
root=Path(__file__).resolve().parents[3]/'.local'
base=root/'create12/gifts'
out=root/'create13/gifts'
def read(path):return json.loads(path.read_text())
def write(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':
    old=base/'Android/gifts'
    for index,name in ((1,'pepe'),(2,'cap')):
        dst=out/name/'gifts'
        spec=read(old/'assets/gifts.android.json')
        item=spec['gifts'][index]
        spec['resale']['title']=item['title']
        spec['resale']['items'][0]=dict(item,stars=4288)
        shutil.copytree(old/'assets',dst/'assets',dirs_exist_ok=True)
        write(dst/'assets/gifts.android.json',spec)
        profile=read(old/'profile.android.json')
        profile['capture']['timeScale']=3.
        write(dst/'profile.android.json',profile)
        shot=read(old/'script.android.json')
        shot.update(beats=shot['beats'][:2],duration=2.5,frames=150)
        write(dst/'script.android.json',shot)
    old=base/'ios'
    ios=out/'ios'
    shutil.copytree(old/'qr',ios/'qr',dirs_exist_ok=True)
    shutil.copyfile(old/'profile.json',ios/'profile.json')
    take=read(root/'review10/iOS/gifts/ios/script.json')
    take['windowHeight']=824
    take['beats'][7]["by"]=280
    take["beats"][9]["target"]="any.item:Plush Pepe #831"
    write(ios/'script.json',take)
    dst=out/'aligned/gifts'
    shutil.copytree(base/'Android/gifts/assets',dst/'assets',dirs_exist_ok=True)
    shutil.copyfile(base/'Android/gifts/profile.android.json',dst/'profile.android.json')
    take=read(base/'Android/gifts/script.android.json')
    take['beats'][1]['by']=187
    write(dst/'script.android.json',take)
    take=read(ios/'script.json')
    take.update(frames=330,duration=5.5,beats=[dict(b,t=b['t']-7.) for b in take['beats'][6:12]])
    write(ios/'clean.json',take)
    # The gift roller gets five symbols, with the same reveal duration.
    src=root/'review10/Android/gifts'
    dst=out/'roller/gifts'
    shutil.copytree(src/'assets',dst/'assets',dirs_exist_ok=True)
    shutil.copyfile(src/'profile.android.json',dst/'profile.android.json')
    take=read(src/'script.android.json')
    take.update(beats=take['beats'][:5],duration=7.6,frames=456)
    write(dst/'script.android.json',take)
