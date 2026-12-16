"""Prepare the two Review 8 badge/download scenes, plus the other 13 iOS takes."""
import argparse
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
import prepare
from reel import build as portrait_movie


def read(f):
    return json.loads(f.read_text())


def apply_changes(obj, changes):
    for keys, value in changes:
        if not keys:
            obj.clear()
            obj.update(value)
            continue
        node = obj
        for key in keys[:-1]:
            node = node[key]
        node[keys[-1]] = value


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n')


def install(project, variant='ap3', originals=None):
    pipeline = project / 'pipeline'
    specs = json.loads((HERE / 'edits.json').read_text().replace('@PROJECT@', str(project)))
    art = read(HERE / 'art.json')
    pool = pipeline / 'art8'
    pool.mkdir(exist_ok=True)
    for sha, data in art.items():
        if originals:
            f = originals / data['original']
            prepare.require(prepare.sha(f) == sha, f)
        if 'copy' in data:
            src = pipeline / data['copy']
            prepare.require(prepare.sha(src) == sha, src)
            shutil.copyfile(src, pool / (sha[:16] + '.tgs'))
    for digest, source in specs['collectibles'].items():
        prepare.require(prepare.sha(project / source) == digest, source)

    for rel, changes in specs['changes'].items():
        path = project / rel
        obj = read(path)
        if rel in specs['packOrder']:
            packs = {p['shortName']: p for p in obj['packs']}
            obj['packs'] = [packs[name] for name in specs['packOrder'][rel]]
        apply_changes(obj, changes)
        if rel.endswith('/animated_userpics/ios/script.json'):
            apply_changes(obj, specs['portraitPasses'][variant])
        save(path, obj)

    assets = pipeline / 'review5-android/clips/faster_download/assets'
    for target in [assets / 'review-bg', pipeline / 'clips/faster_download/assets/bg4']:
        target.mkdir(exist_ok=True)
        shutil.copyfile(pipeline / 'assets/wallpapers/Gaming.png', target / 'Gaming.png')
    shutil.copyfile(pool / '04b75e0d3e336e69.tgs', assets / 'ducks/duck-turbo.tgs')

    face = pipeline / 'review5-ios/clips/animated_userpics/ios'
    film = face / 'skye-8.mp4'
    if not film.exists() or prepare.sha(film) != specs['portraitSHA256']:
        portrait_movie(face / 'skye-r5.mp4', film)
    if prepare.sha(film) != specs['portraitSHA256']:
        print('Portrait encoding differs from the archived version', file=sys.stderr)
    return read(HERE / 'takes.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dest', type=Path, default=ROOT / '.local/capture-review8-studio')
    parser.add_argument('--portrait-pass', default='ap3', choices=('ap2', 'ap3', 'ap7', 'ap9'))
    parser.add_argument('--originals', type=Path, help='Cross-check emoji and sticker files against Downloads')
    args = parser.parse_args()
    project = prepare.expand(args.dest.expanduser().resolve(), current=True)
    shots = install(project, args.portrait_pass, args.originals)
    prepare.verify(project)
    print(len(shots), 'take scripts ready at', project)


if __name__ == '__main__':
    main()
