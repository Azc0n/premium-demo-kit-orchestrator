"""Replay the Review 8 takes, check the exact exports or assemble a portable comparison."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BIN = ROOT / '.local/current/pipeline/bin'
GROUPS = {
    'studio': ('takes.json', 'render.py', None),
    'ios17': ('jobs.json', 'replay.py', 'iOS'),
    'droid': ('jobs.json', 'replay.py', 'Android'),
    'droid13': ('manifest.json', 'render.py', 'Android'),
}


def digest(path):
    m = hashlib.sha256()
    with path.open('rb') as stream:
        for piece in iter(lambda: stream.read(4 << 20), b''):
            m.update(piece)
    return m.hexdigest()


def inventory():
    index = {}
    for group, (name, _, platform) in GROUPS.items():
        data = json.loads((HERE / group / name).read_text())
        for scene, row in data.get('scenes', data).items():
            key = f'{platform}/{scene}' if platform else scene
            if key in index:
                raise ValueError('Duplicate ' + key)
            index[key] = (group, row['frames'], row['sha256'])
    if len(index) != 64 or len({row[2] for row in index.values()}) != 64:
        raise ValueError('Expected 64 unique exports')
    for key, (_, frames, _) in index.items():
        platform, scene = key.split('/')
        other = {'iOS': 'Android', 'Android': 'iOS'}[platform]
        if index[other + '/' + scene][1] != frames:
            raise ValueError('Inconsistent pair length for ' + scene)
    return index


def verify(base, keys, index):
    for key in keys:
        path = base / (key + '.mp4')
        if digest(path) != index[key][2]:
            raise ValueError(f'Unexpected export {path}')


def run(script, *args):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    env['PATH'] = os.pathsep.join((str(BIN), str(Path(sys.executable).parent), env['PATH']))
    subprocess.run([sys.executable, script, *args], cwd=script.parent, check=True, env=env)


def render(base, group, keys, index):
    _, name, platform = GROUPS[group]
    with tempfile.TemporaryDirectory(prefix='review8-', dir=base) as tmp:
        folder = Path(tmp)
        target = folder / platform if platform else folder
        target.mkdir(exist_ok=True)
        names = [Path(key).name if platform else key for key in keys]
        flags = ['--verify'] if group == 'studio' else []
        run(HERE / group / name, '--out', target, *flags, *names)
        verify(folder, keys, index)
        for key in keys:
            movie = key + '.mp4'
            (base / movie).parent.mkdir(exist_ok=True)
            (folder / movie).replace(base / movie)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('clips', nargs='*', help='Feature or Platform/feature, default all')
    parser.add_argument('--out', type=Path, required=True, help='Movie directory with iOS and Android')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='Check existing exports without rendering')
    mode.add_argument('--resume', action='store_true', help='Render missing or changed exports only')
    parser.add_argument('--previous', type=Path, help='Review-7 folder with archived versions')
    parser.add_argument('--review', type=Path, help='Build the review after checking every export')
    args = parser.parse_args()
    if bool(args.review) != bool(args.previous):
        parser.error('--review and --previous are used together')
    index = inventory()
    filters = set(args.clips)
    missing = filters.difference(index).difference(Path(k).name for k in index)
    if missing:
        parser.error('Unexpected clips ' + ', '.join(sorted(missing)))
    keys = [k for k in index if not filters or filters.intersection((k, Path(k).name))]
    base = args.out.expanduser().resolve()
    if not args.check:
        base.mkdir(exist_ok=True, parents=True)
        for group in GROUPS:
            batch = []
            for key in keys:
                if index[key][0] != group:
                    continue
                path = base / (key + '.mp4')
                if args.resume and path.is_file() and digest(path) == index[key][2]:
                    continue
                batch.append(key)
            if batch:
                print('Rendering', group, len(batch), flush=True)
                render(base, group, batch, index)
    if args.review:
        keys = list(index)
    verify(base, keys, index)
    print('Checked', len(keys), 'exports,', sum(index[k][1] for k in keys), 'frames', flush=True)
    if args.review:
        run(HERE / 'review/build.py', base, args.previous.expanduser().resolve(),
            HERE / 'review/touches.json', args.review.expanduser().resolve())


if __name__ == '__main__':
    main()
