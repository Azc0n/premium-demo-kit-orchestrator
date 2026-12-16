"""Create the locale14 UI, copy, and additional iOS/Android demo bundles offline.

Run with --check to compare an isolated rebuild to an existing output directory.
The only dependencies of this command are Python 3.9+ and the repository.
"""
import argparse
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(HERE.parent)]
import packs
import post
import bundles
import extra
from personas import names

DESTINATION = ROOT / '.local/locale14'
TRANSLATED = tuple(code for code in packs.CODES if code != 'en')


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def prepare(folder):
    # Keep metadata paths relative to the project, even when testing in /tmp.
    staging = folder / '.local/locale14'
    ui = staging / 'ui'
    packs.OUT = post.OUT = bundles.UI = ui
    bundles.WORK = extra.D = staging
    bundles.gen.PW = str(folder / '@PROJECT@')
    packs.build()
    bundles.build()
    for code in TRANSLATED:
        extra.make(code)
    post.main()
    return staging


def verify(staging):
    ui = staging / 'ui'
    catalog = set(read(ui / 'catalog.en.json')['entries'])
    languages = [lang['code'] for lang in read(ui / 'languages.json')['languages']]
    if languages != packs.CODES or len(languages) != 20:
        raise ValueError('Expected the 20 delivery locales')
    for platform, ext in [('ios', '.strings'), ('android', '.xml')]:
        for code in languages:
            data = (ui / platform / (code + ext)).read_bytes()
            info = read(ui / 'report.json')[platform + '/' + code]
            if sha256(data).hexdigest() != info['sha256']:
                raise ValueError('UI pack hash mismatch for ' + code)
            labels = read(ui / 'post' / platform / (code + '.json'))
            if not all(labels.get(key) for key in ['Screenshot Blocked', 'Set for 1 hour', 'GB', 'MB']):
                raise ValueError('Missing overlays for ' + code)
    all_scenes = set(bundles.gen.ACTIVE_FEATURES)
    if len(all_scenes) != 32:
        raise ValueError('Expected 32 demo scenes')
    for code in TRANSLATED:
        copy = read(ui / 'translations' / (code + '.json'))
        if catalog - copy.keys() or not all(copy[k] for k in catalog):
            raise ValueError('Incomplete translation catalog for ' + code)
        if not names(code) or not read(staging / 'extra' / (code + '.json')):
            raise ValueError('Missing demo text or cast for ' + code)
        # Baseline profiles for the 17 bundled languages are already in Git.
        root = staging if code in ('be', 'he') else ROOT / 'pipeline'
        base = root / 'l10n' / code
        for scene in all_scenes:
            profiles = list((base / scene).glob('profile*.json'))
            if not profiles or not all(read(p) for p in profiles):
                raise ValueError(f'Invalid profile files for {code}/{scene}')


def transfer(staging, output, check=False):
    changed = []
    files = sorted(p for p in staging.rglob('*') if p.is_file())
    for file in files:
        rel = file.relative_to(staging)
        dest = output / rel
        if dest.is_file() and file.read_bytes() == dest.read_bytes():
            continue
        changed.append(str(rel))
        if not check:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
                tmp.write(file.read_bytes())
            Path(tmp.name).replace(dest)
    if check and changed:
        raise ValueError(f'{len(changed)} missing or different outputs\n' + '\n'.join(changed[:40]))
    print(f'{len(files)} files verified, {len(changed)} refreshed in {output}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=DESTINATION)
    parser.add_argument('--check', action='store_true', help='Do not change any existing files.')
    parser.add_argument('--verbose', action='store_true')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='premium-ui-') as folder:
        with redirect_stdout(sys.stdout if args.verbose else StringIO()):
            staging = prepare(Path(folder))
        verify(staging)
        transfer(staging, args.output.resolve(), args.check)
    print('Verified 20 UI packs per platform and 32 scenes in each of 19 translated locales.')


if __name__ == '__main__':
    main()
