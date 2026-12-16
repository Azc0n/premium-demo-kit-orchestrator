"""Overlay the approved 19 Android profiles on a private prepared copy."""
from pathlib import Path
import argparse, json, shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def apply(project):
    if project.resolve()==(ROOT/'.local/current').resolve():
        raise SystemExit('Provide a private copy to avoid changing the active project.')
    dest=project/'pipeline/review5-android'
    recipes=json.loads((dest/'recipes.json').read_text())
    for clip,recipe in json.loads((HERE/'recipes.json').read_text()).items():
        recipes[clip]=recipe
        shutil.copytree(HERE/'clips'/clip,dest/'clips'/clip,dirs_exist_ok=True)
    for name,src in json.loads((HERE/'assets.json').read_text()).items():
        path=dest/'clips'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(dest/'clips'/src,path)
    (dest/'recipes.json').write_text(json.dumps(recipes,indent=2,ensure_ascii=False)+'\n')
    for src in (HERE/'capture').iterdir():
        if src.is_file():
            (dest/src.name).write_text(src.read_text().replace('@PROJECT@',str(project.resolve())))
    print(dest)
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',type=Path)
    parser.add_argument('--apk',choices=['local','effects2','gallery'])
    args=parser.parse_args()
    apply(args.project)
    if args.apk:
        apk=ROOT/'.local/review7/android/pre'/(args.apk+'.apk')
        out=args.project/'pipeline/review5-android/pre/local.apk'
        out.parent.mkdir(exist_ok=True)
        import hashlib
        expected=json.loads((HERE/'clients.json').read_text())[args.apk]
        if hashlib.sha256(apk.read_bytes()).hexdigest()!=expected:
            raise SystemExit('Unexpected APK '+str(apk))
        shutil.copy2(apk,out)
