"""Re-export selected iOS edits from the original 3x simulator recordings."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
JOBS=json.loads((HERE/'jobs.json').read_text())

def check(path,expected):
    with path.open('rb') as stream:
        value=hashlib.sha256()
        for packet in iter(lambda:stream.read(4<<20),b''):
            value.update(packet)
    if value.hexdigest()!=expected:
        raise SystemExit(f'Unexpected SHA-256 for {path}\nExpected {expected}\nReceived {value.hexdigest()}')
    print('OK',path.name,expected[:12],flush=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('clips',nargs='*',help='Scene names, default all 17')
    ap.add_argument('--project',type=Path,default=ROOT/'.local/current')
    ap.add_argument('--takes',type=Path,default=ROOT/'.local/review9/ios17')
    ap.add_argument('--out',type=Path,default=ROOT/'.local/render-review9/ios17')
    group=ap.add_mutually_exclusive_group()
    group.add_argument('--sources',action='store_true',help='Only check raw and normalized take hashes')
    group.add_argument('--check',action='store_true',help='Only check exports under --out')
    group.add_argument('--resume',action='store_true',help='Skip existing exports only if SHA-256 matches the selected cut')
    args=ap.parse_args()
    project,takes,out=(v.expanduser().resolve() for v in (args.project,args.takes,args.out))
    clips=args.clips or list(JOBS)
    unknown=set(clips)-JOBS.keys()
    if unknown:ap.error('Unknown clips '+', '.join(sorted(unknown)))
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
    env['PATH']=os.pathsep.join([str(project/'pipeline/bin'),str(Path(sys.executable).parent),env['PATH']])
    for name in clips:
        print(name,flush=True)
        job=JOBS[name]
        if not args.check:
            for path,expected in job['inputs'].items():
                check(takes/path,expected)
            if args.sources:continue
            target=out/(name+'.mp4')
            if args.resume and target.is_file() and hashlib.sha256(target.read_bytes()).hexdigest()==job['sha256']:
                print('OK',target.name,job['sha256'][:12],'(already exported)',flush=True)
                continue
            out.mkdir(parents=True,exist_ok=True)
            subprocess.run([sys.executable,HERE/'render.py',name,job['batch'],job['cut'],
                            '--project',project,'--takes-root',takes,'--output',out],
                           env=env,cwd=HERE,check=True)
        check(out/(name+'.mp4'),job['sha256'])

if __name__=='__main__':main()
