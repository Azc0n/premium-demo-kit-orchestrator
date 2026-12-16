"""Rebuild four edited simulator captures, sampling original frames by recorded index."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
JOBS=json.loads((HERE.parent/'ios/jobs.json').read_text())
KEYS=('faster_download','more_upload','no_ads','profile_badge')

def render(key,job,takes,out,project):
    import normalize
    import updates
    sys.modules['updates']=updates
    from export import Edit
    if len(job['inputs'])!=1:
        raise ValueError('Expected a single simulator take')
    [(name,digest)]=job['inputs'].items()
    raw=takes/name
    if hashlib.sha256(raw.read_bytes()).hexdigest()!=digest:
        raise ValueError('Unexpected capture '+name)
    indices=json.loads((HERE/(key+'-map.json')).read_text())
    if len(indices)!=job['frames'] or sorted(indices)!=indices:
        raise ValueError('Bad frame selection for '+key)
    before=Path.cwd()
    with tempfile.TemporaryDirectory() as tmp:
        try:
            os.chdir(tmp)
            src=str(raw)
            n=normalize.encode(src,normalize.probe(src),indices,key+'-sample.mp4')
            if n!=len(indices):
                raise ValueError('Incomplete export of '+key)
            Edit(key,job['source'],job['version']).finish()
        finally:
            os.chdir(before)
    if hashlib.sha256((out/(key+'.mp4')).read_bytes()).hexdigest()!=job['sha256']:
        raise ValueError('Hash mismatch for '+key)
    print(key,'verified',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('clips',nargs='*')
    p.add_argument('--project',type=Path,default=ROOT/'.local/current')
    p.add_argument('--out',type=Path,default=ROOT/'.local/render-review7/ios')
    p.add_argument('--takes',type=Path,default=ROOT/'.local/review7/ios')
    args=p.parse_args()
    project,takes,out=[v.resolve() for v in (args.project,args.takes,args.out)]
    out.mkdir(exist_ok=True,parents=True)
    base=project/'pipeline'
    sys.path[:0]=[str(HERE),str(HERE.parent/'ios'),str(base/'review5-ios/post'),str(base/'tools')]
    os.environ.update(P=str(project),PW=str(project),U=str(takes),F=str(out),
                      PATH=str(base/'bin')+os.pathsep+os.environ['PATH'])
    for k in args.clips or KEYS:
        if k not in KEYS:
            p.error('Unsupported clip '+k)
        render(k,JOBS[k],takes,out,project)

if __name__=='__main__':
    main()
