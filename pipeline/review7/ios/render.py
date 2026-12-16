"""Replay the 15 iOS edits from selected simulator takes and compare their release hashes."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
JOBS = json.loads((HERE/'jobs.json').read_text())
OTHER = {'faster_download', 'more_upload', 'no_ads', 'profile_badge'}
EDITS = [name for name in JOBS if name not in OTHER]


def digest(file):
    with file.open('rb') as stream:
        value = hashlib.sha256()
        for block in iter(lambda: stream.read(4 << 20), b''):
            value.update(block)
        return value.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('clips', nargs='*', help='Default all 15 edits')
    parser.add_argument('--project', type=Path, default=ROOT/'.local/current')
    parser.add_argument('--takes', type=Path, default=ROOT/'.local/review7/ios')
    parser.add_argument('--out', type=Path, default=ROOT/'.local/render-review7/ios')
    parser.add_argument('--check', action='store_true', help='Compare existing output to the approved SHA-256 only')
    parser.add_argument('--sources', action='store_true', help='Verify all chosen raw video checksums, including the other four edits')
    args = parser.parse_args()
    project, takes, out = (v.expanduser().resolve() for v in (args.project, args.takes, args.out))
    keys = args.clips or (list(JOBS) if args.sources else EDITS)
    if not args.check and not args.sources:
        out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, P=str(project), U=str(takes), F=str(out), PYTHONDONTWRITEBYTECODE='1')
    env['PATH'] = os.pathsep.join([str(project/'pipeline/bin'), str(Path(sys.executable).parent), env['PATH']])
    env['PYTHONPATH'] = str(HERE.parent/'four')
    for key in keys:
        if key not in JOBS:
            parser.error('Unknown clip '+key)
        job = JOBS[key]
        if args.sources:
            for rel, sha in job['inputs'].items():
                if digest(takes/rel) != sha:
                    raise SystemExit('Source mismatch '+rel)
            print(key, len(job['inputs']), 'source files verified', flush=True)
            continue
        if not args.check:
            if key in OTHER:
                parser.error('Use the four renderer for '+key)
            subprocess.run([sys.executable, HERE/'export.py', key, job['source'], job['version']],
                           cwd=HERE, env=env, check=True)
        got = digest(out/(key+'.mp4'))
        if got != job['sha256']:
            raise SystemExit('Output mismatch '+key+' '+got+' expected '+job['sha256'])
        print(key, job['frames'], 'frames match approved hash', flush=True)


if __name__ == '__main__':
    main()
