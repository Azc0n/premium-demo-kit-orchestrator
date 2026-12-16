"""Apply the approved Android profiles to an independent prepared project."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def catalog(name):
    return json.loads((HERE / name).read_text())


def validate(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError('Unexpected SHA256 for ' + str(path))


def verify_assets(project, clips):
    active = catalog('tgs.json')
    for key in clips:
        for name, data in active[key].items():
            path = HERE / 'clips' / key / name
            if not path.is_file():
                path = project / 'pipeline/review5-android/clips' / key / name
            validate(path, data['sha256'])
    for name, data in catalog('overlays.json').items():
        validate(HERE / name, data['sha256'])


def apply(project, apk):
    dest = project / 'pipeline/review5-android'
    if dest.resolve() == (ROOT / '.local/current/pipeline/review5-android').resolve():
        raise ValueError('Supply an independent prepared project to preserve the original.')
    recipes = json.loads((dest / 'recipes.json').read_text())
    additions = catalog('recipes.json')
    verify_assets(project, additions)
    if apk:
        src = ROOT / '.local/review8/droid/pre' / (apk + '.apk')
        validate(src, catalog('clients.json')[apk])
        (dest / 'pre').mkdir(exist_ok=True)
        shutil.copy2(src, dest / 'pre/local.apk')
    recipes.update(additions)
    for key in additions:
        shutil.copytree(HERE / 'clips' / key, dest / 'clips' / key, dirs_exist_ok=True)
    # Retain the exact parameters alongside archived AVD takes. For a new
    # recording, omit profile patterns already removed from the finished cut.
    profile = dest / 'clips/pm_noforwards/profile.android.json'
    settings = json.loads(profile.read_text())
    for contact in settings.get('contacts', []):
        contact.pop('profileBackgroundEmoji', None)
    profile.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + '\n')
    for name, origin in catalog('wallpapers.json').items():
        path = dest / 'clips' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dest / 'clips' / origin, path)
    (dest / 'recipes.json').write_text(json.dumps(recipes, indent=2, ensure_ascii=False) + '\n')
    for script in (HERE / 'capture').iterdir():
        if script.is_file():
            (dest / script.name).write_text(script.read_text().replace('@PROJECT@', str(project)))
    print(dest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('--apk', choices=sorted(catalog('clients.json')))
    args = parser.parse_args()
    apply(args.project.resolve(), args.apk)
