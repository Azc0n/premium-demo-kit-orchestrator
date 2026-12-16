"""Assemble a fresh offline review and validate the actual files to be handed off."""
from pathlib import Path
import argparse,json,shutil,subprocess,sys
from edition import ROOT,HERE,D,TWELVE,EDITED
PY=sys.executable
def run(script,*args):
    subprocess.run([PY,script,*args],check=True)

def main():
    arg=argparse.ArgumentParser(description=__doc__)
    arg.add_argument('output',type=Path)
    arg.add_argument('--workers',type=int,default=2)
    options=arg.parse_args()
    out=options.output.resolve()
    if out==TWELVE or TWELVE in out.parents or (out.exists() and any(out.iterdir())):
        arg.error('Use a fresh output directory')
    for rel in sorted(EDITED):
        if not (D/'edits'/rel).is_file():raise FileNotFoundError(rel)
    for group in ('glass','motion','gifts','colors'):
        if not (D/group/'taps.json').exists():raise FileNotFoundError(group+'/taps.json')
    for sub in ('final/iOS','final/Android','qc','audit'):
        (D/sub).mkdir(parents=True,exist_ok=True)
    run(HERE.parent/'camera.py','--workers',str(options.workers))
    run(HERE/'edition.py',out)
    run(HERE/'frames.py')
    shutil.copyfile(D/'qc/masters.json',out/'checks.json')
    run(ROOT/'tools/check_current.py',out)
    flow=D/'qc/travel.json'
    run(ROOT/'pipeline/review9/review/velocity.py',out,'--cache',D/'qc/travel','--out',flow)
    details=json.loads(flow.read_text())
    if len(details)!=64:raise ValueError('Missing motion report')
    cues={k:v['cues'] for k,v in details.items() if v['cues']}
    if cues:print('Inspect these regions in the comparison player:',cues)
    run(HERE/'verify.py',out)

if __name__=='__main__':main()
