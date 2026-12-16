#!/usr/bin/env python3
"""Record a fresh take with the selected Review 5 scenario."""
import argparse, datetime, json, os, pathlib, subprocess
here=pathlib.Path(__file__).resolve().parent
root=here.parents[1]
takes=json.loads((here/'takes.json').read_text())
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('shot',choices=list(takes)+['all'])
p.add_argument('--check',action='store_true')
p.add_argument('--no-install',action='store_true')
p.add_argument('--udid')
p.add_argument('--out',type=pathlib.Path)
args=p.parse_args()
batch=datetime.datetime.now().strftime('%Y-%m-%d-%H%M%S')
if args.shot=='all' and not args.check:p.error('all is for --check only')
for name,value in takes.items():
    if name!=args.shot and args.shot!='all':continue
    folder=here/value['dir']
    profile=folder/'profile.json'
    for file in (profile,folder/'script.json'):json.loads(file.read_text())
    dst=args.out or here/'recordings'/batch/name
    cmd=['zsh',here/'record.sh',folder,'--profile',profile,'--release','--language','en','--out',dst.resolve()]
    for flag,path in value['options'].items():
        if not (root/path).exists():raise FileNotFoundError(path)
        cmd+=['--'+flag,root/path]
    if args.udid:cmd+=['--udid',args.udid]
    if args.no_install:cmd+=['--no-install']
    if args.check:
        print(name, 'OK')
        continue
    dst.mkdir(exist_ok=False,parents=True)
    subprocess.run(cmd,cwd=root,env={**os.environ,'T':str(root/'telegram-ios-master')},check=True)
    print(dst.resolve()/'take.raw.mp4')
