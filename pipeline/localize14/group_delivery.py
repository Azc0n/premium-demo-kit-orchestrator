"""Publish independent four-language batches from the verified playlist of the current edition."""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import shutil
import tempfile

from scene_spec import DIRS, EDITION, SCENES

GROUPS = (('ar', 'be', 'nl', 'en'), ('fa', 'de', 'es', 'it'),
          ('pt-br', 'ko', 'ms', 'ru'), ('fr', 'id', 'uk', 'uz'), ('pl', 'tr', 'he', 'kk'))
PLATFORMS = {'iOS': 'iOS', 'Android': 'android'}


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def clone(source, dest):
    # A Finder move or replacement of a review clip must never change a batch.
    clonefile = getattr(ctypes.CDLL(None), 'clonefile', None)
    if clonefile is None or clonefile(bytes(source), bytes(dest), 0) != 0:
        shutil.copyfile(source, dest)


def distribute(review, output, verify=False):
    review = review.resolve()
    if output.is_symlink() or (output.exists() and not verify):
        raise FileExistsError(output)
    inventory = review / 'clips.json'
    sha = digest(inventory)
    manifest = json.loads(inventory.read_bytes())
    seal = json.loads((review / 'verification.json').read_bytes())
    groups = {lang: '-'.join(batch) for batch in GROUPS for lang in batch}
    per_lang = len(PLATFORMS) * len(SCENES)
    if len(groups) != sum(map(len, GROUPS)) or groups.keys() != DIRS.keys():
        raise ValueError('Language groups must cover the catalog exactly once')
    if (manifest['edition'] != EDITION or not manifest['complete'] or seal['playlistSHA256'] != sha
            or manifest['counts'] != dict.fromkeys(groups, per_lang)
            or len(manifest['clips']) != len(groups) * per_lang):
        raise ValueError(f'Full verified Review {EDITION} required')
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        root = output if verify else Path(temp) / 'batches'
        paths = set()
        for code, group in groups.items():
            for platform, folder in PLATFORMS.items():
                for scene in SCENES:
                    entry = manifest['clips'][f'{code}/{platform}/{scene}']
                    rel = Path(DIRS[code], folder, scene + '.mp4')
                    src = review / 'premium' / rel
                    if entry['file'] != 'premium/' + rel.as_posix() or src.resolve() != src:
                        raise ValueError(src)
                    dest = root / group / rel
                    if not verify:
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        clone(src, dest)
                    if dest.is_symlink() or src.samefile(dest) or digest(dest) != entry['sha256']:
                        raise ValueError(dest)
                    paths.add(dest)
        if (digest(inventory) != sha or paths != set(root.rglob('*.mp4'))
                or set(groups.values()) != {p.name for p in root.iterdir() if p.is_dir()}):
            raise ValueError('Unexpected batch contents or playlist change')
        if not verify:
            root.rename(output)
    return {'playlistSHA256': sha, 'verified': len(paths),
            'groups': {'-'.join(batch): len(batch) * per_lang for batch in GROUPS}}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('review', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    print(json.dumps(distribute(args.review, args.output, args.verify), indent=2))
