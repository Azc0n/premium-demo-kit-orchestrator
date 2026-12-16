"""Replay the 15 iOS and 2 Android finishing timelines from the local take archive."""
import argparse
import gc
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def validate(path, spec):
    for rel, expected in spec['sources'].items():
        if digest(path / rel) != expected:
            raise ValueError(f'Changed source {path / rel}')


def artwork(project, archive):
    import flight8
    star = archive / 'star'
    voice = archive / 'voice'
    flight8.render(project / 'pipeline/clips/profile_badge/assets/star/star2.scn', star)
    voice.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp) / 'draw'
        subprocess.run(['swiftc', '-suppress-warnings', '-O', HERE / 'transcribe.swift',
                        '-o', binary], check=True)
        subprocess.run([binary, voice], check=True)


def ios(path, archive, spec, destination):
    from grade import Grade
    # Both the main sample and the avatar's exit sample are temporary. Replay
    # must neither change the archive nor pick up a stale intermediate movie.
    with tempfile.TemporaryDirectory() as scratch:
        scene = Path(scratch) / path.name
        for rel in spec['sources']:
            f = scene / rel
            f.parent.mkdir(exist_ok=True, parents=True)
            f.symlink_to(path / rel)
        grade = Grade(scene, destination, archive)
        if grade.taps['taps'] != spec['contacts']:
            raise ValueError(f'Unexpected tap schedule for {path.name}')
        grade.finish()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, help='Create iOS and Android subdirectories here')
    parser.add_argument('--artwork', action='store_true', help='Rebuild local SceneKit artwork before export')
    parser.add_argument('--check', action='store_true', help='Validate the raw take archive without rendering')
    parser.add_argument('--verify', action='store_true', help='Require bit-identical x264 output on this host')
    parser.add_argument('clips', nargs='*', help='Platform/scene or scene, default all')
    args = parser.parse_args()
    if not (args.check or args.out or args.artwork):
        parser.error('Specify --check, --artwork or --out')
    jobs = json.loads((HERE / 'takes.json').read_text())
    filters = set(args.clips)
    unknown = filters.difference(jobs).difference(Path(key).name for key in jobs)
    if unknown:
        parser.error('Unexpected clips ' + ', '.join(sorted(unknown)))
    from common import RAW, PROJ
    archive = RAW.resolve()
    if args.artwork:
        artwork(PROJ.resolve(), archive)
    if not args.out and not args.check:
        return
    failures = []
    for key, spec in jobs.items():
        platform, scene = key.split('/')
        if filters and not filters.intersection((key, scene)):
            continue
        path = archive / key
        validate(path, spec)
        if args.check:
            print('Checked', key, flush=True)
            continue
        dest = args.out.resolve() / platform
        dest.mkdir(exist_ok=True, parents=True)
        if platform == 'iOS':
            ios(path, archive, spec, dest)
        else:
            from android8 import export
            export(scene, archive, dest)
        actual = digest(dest / (scene + '.mp4'))
        matches = actual == spec['sha256']
        print('Identical' if matches else 'Different', key, actual, flush=True)
        if not matches:
            failures.append(key)
        gc.collect()
    if failures and args.verify:
        raise SystemExit('Different renders ' + ', '.join(failures))


if __name__ == '__main__':
    main()
