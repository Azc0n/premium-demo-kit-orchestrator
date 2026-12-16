"""Render or verify the selected 13.4.7 emulator takes. No network access."""
import argparse, hashlib, json, os, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(2**20), b''):
            h.update(block)
    return h.hexdigest()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('clips',nargs='*')
    parser.add_argument('--sources',action='store_true')
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--project',type=Path,default=ROOT/'.local/current')
    parser.add_argument('--takes',type=Path,default=ROOT/'.local/review7/android')
    parser.add_argument('--out',type=Path,default=ROOT/'.local/render-review7/android')
    a=parser.parse_args()
    jobs=json.loads((HERE/'jobs.json').read_text())
    media=a.takes.resolve()
    target=a.out.resolve()
    logs=target/'.logs'
    if not (a.sources or a.check):logs.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,ANDROID7_MEDIA=str(media),ANDROID7_OUT=str(target),
             ANDROID7_PROJECT=str(a.project.resolve()),PYTHONDONTWRITEBYTECODE='1')
    findings=[]
    for key in a.clips or sorted(jobs):
        spec=jobs[key]
        if a.sources:
            for p,sha in spec['source_files'].items():
                if digest(media/p)!=sha:
                    findings.append('Changed recording or input '+p)
            print('Checked source files for '+key,flush=True)
            continue
        if not a.check:
            script=['foldrender.py'] if key=='folder_tags' else ['fix7.py',spec['batch'],key]
            log=logs/(key+'.log')
            with log.open('wb') as f:
                job=subprocess.run([sys.executable,HERE/script[0],*script[1:]],env=env,stdout=f,stderr=subprocess.STDOUT)
            if job.returncode:
                findings.append(f'{key} render failed. See {log}')
                continue
        video=target/(key+'.mp4')
        if not video.is_file() or digest(video)!=spec['sha256']:
            findings.append('Check rendered file '+str(video))
        else:
            print('Verified '+key,flush=True)
    if findings:
        raise SystemExit('\n'.join(findings))
if __name__=='__main__':
    main()
