"""Replay Review 7 from archived simulator takes, or validate the finished set."""
import argparse
from pathlib import Path
import json
import os
import hashlib
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
INDEX=json.loads((HERE/'exports.json').read_text())
LOCAL=ROOT/'.local'
CURRENT=LOCAL/'current'
TAKES=LOCAL/'current-takes/iOS'
FOUR={'faster_download','more_upload','no_ads','profile_badge'}

def recipe(platform,key,folder,method):
    dst=folder/platform
    movie=dst/(key+'.mp4')
    if method=='retained':
        return [ROOT/'tools/render_current.py',key,'--out',folder,'--platform',platform]
    if platform=='Android':
        script='android_polish' if method=='refined' else 'android'
        return [HERE/script/'render.py',key,'--out',dst]
    if method=='new':
        return [HERE/('four' if key in FOUR else 'ios')/'render.py',key,'--out',dst]
    scripts={'saved_tags':'tags7.py','emoji_status':'status7.py','animated_userpics':'userpics.py'}
    if key in scripts:
        return [HERE/scripts[key],'--project',CURRENT,'--takes',TAKES,'--out',movie]
    if key=='ai_compose':
        return [HERE.parent/'current/ios_timing.py',CURRENT,TAKES/'ai1'/key,movie,'--mapping',HERE/'selection_ai.json']
    if key in ('animated_emoji','gifts'):
        return [HERE/'profile_polish.py',CURRENT,TAKES,key,movie]
    if key in ('business_hours','business_location'):
        return [HERE/'bakery.py',CURRENT,TAKES,key,movie]
    if key=='peer_colors':
        return [HERE/'colors7.py',CURRENT,TAKES,movie]
    raise ValueError('No renderer for '+key)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scenes',nargs='*',help='Feature names, e.g. saved_tags. Default all 32 pairs.')
    parser.add_argument('--platform',choices=['iOS','Android','both'],default='both')
    parser.add_argument('--out',type=Path,default=LOCAL/'render-review7/output')
    parser.add_argument('--check',action='store_true',help='Verify existing files without running a renderer')
    a=parser.parse_args()
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PATH=os.pathsep.join(
        (str(CURRENT/'pipeline/bin'),str(Path(sys.executable).parent),os.environ['PATH'])))
    if len(INDEX)!=64:
        raise ValueError('Expected a full 64-clip manifest')
    root=a.out.resolve()
    keys={Path(k).stem for k in INDEX}
    unknown=set(a.scenes)-keys
    if unknown:
        parser.error('Unknown scene '+str(unknown))
    count=0
    for rel,spec in INDEX.items():
        key=Path(rel).stem
        os_name=Path(rel).parent.name
        if (a.scenes and key not in a.scenes) or a.platform not in ('both',os_name):
            continue
        dst=root/rel
        if not a.check and not dst.exists():
            dst.parent.mkdir(parents=True,exist_ok=True)
            command=recipe(os_name,key,root,spec['origin'])
            subprocess.run([sys.executable,*command],env=env,check=True,cwd=ROOT)
        if not dst.is_file() or hashlib.sha256(dst.read_bytes()).hexdigest()!=spec['sha256']:
            raise SystemExit('Missing or changed movie '+str(dst))
        count+=1
        print('OK',rel,spec['frames'],flush=True)
    print(count,'movies match the approved SHA-256 manifest')

if __name__=='__main__':
    main()
