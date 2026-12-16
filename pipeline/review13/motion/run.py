"""Rebuild the Review 13 motion edits from the archived English simulator passes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PIPE = ROOT / 'pipeline'
WORK = ROOT / '.local/create13/motion'
DEST = WORK.parent / 'edits'
JOBS = ('animated_userpics', 'more_upload', 'rich_formatting', 'wallpapers', 'android_wallpapers')


def build(job):
    # Each historical renderer sets its source crop and encoder globals once.
    # Run in separate processes and publish only completed, verified files.
    sys.path.insert(0, str(PIPE / 'review10/material'))
    if job == 'animated_userpics':
        from flights import portrait
        portrait(PIPE, WORK)
    elif job == 'more_upload':
        from flights import upload
        upload(PIPE, WORK)
    elif job == 'rich_formatting':
        from table import article
        article(PIPE, WORK)
    elif job == 'wallpapers':
        from gallery import photos
        photos(PIPE, WORK)
    elif job == 'android_wallpapers':
        from gallery import gallery
        gallery(PIPE, WORK)


def publish(job):
    platform = 'Android' if job.startswith('android_') else 'iOS'
    name = job.removeprefix('android_') + '.mp4'
    asset = WORK / platform / name
    subprocess.run([sys.executable, ROOT / '.local/current/pipeline/tools/finish_clip.py',
                    'verify', '--in', asset, '--loop'], check=True)
    target = DEST / platform / name
    target.parent.mkdir(parents=True, exist_ok=True)
    asset.replace(target)
    if name == 'wallpapers.mp4':
        from gallery import contacts
        key = f'{platform}/{name}'
        path = WORK / 'taps.json'
        data = json.loads(path.read_text()) if path.exists() else {}
        data[key] = dict(sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                         taps=contacts(PIPE, platform))
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
        tmp.replace(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scenes', nargs='*', help=', '.join(JOBS))
    parser.add_argument('--single', choices=JOBS, help=argparse.SUPPRESS)
    args = parser.parse_args()
    for platform in ('iOS', 'Android'):
        (WORK / platform).mkdir(parents=True, exist_ok=True)
    if args.single:
        build(args.single)
        return
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    env['PATH'] = os.pathsep.join([str(ROOT / '.local/current/pipeline/bin'),
                                  str(Path(sys.executable).parent), env['PATH']])
    for job in args.scenes or JOBS:
        if job not in JOBS:
            parser.error('Unknown scene ' + job)
        subprocess.run([sys.executable, __file__, '--single', job], cwd=WORK, env=env, check=True)
        publish(job)


if __name__ == '__main__':
    main()
