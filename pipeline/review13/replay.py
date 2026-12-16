"""Re-export Review 13 from local device takes and publish to an empty folder.

Requires the capture archive for both clients, the local TGS library, Review 12
and the pipeline Python environment. No network, client builds or captures are
started by this command. Use --package-only for previously exported edits.
"""
import argparse,os,sys,subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
WORK=ROOT/'.local/create13'

def run(script,*args):
    subprocess.run([sys.executable,HERE/script,*args],cwd=ROOT,check=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    p.add_argument('--package-only',action='store_true')
    args=p.parse_args()
    out=args.output.resolve()
    if out.exists() and any(out.iterdir()):
        p.error('Choose an empty directory for the new edition')
    path=[ROOT/'.local/current/pipeline/bin',Path(sys.executable).parent]
    os.environ.update(PATH=os.pathsep.join([*(str(v) for v in path),os.environ['PATH']]),
                      PYTHONDONTWRITEBYTECODE='1')
    if not args.package_only:
        for sub in ('edits/iOS','edits/Android','motion','ads','colors'):
            (WORK/sub).mkdir(exist_ok=True,parents=True)
        run('motion/run.py')
        run('motion/emoji.py')
        run('glass/android.py')
        run('glass/voice.py')
        run('glass/emoji.py')
        for platform in ('Android','iOS'):
            run('sharing/pass13.py',platform)
            run('ads/native.py',platform)
            run('ads/bite13.py',platform)
            run('colors/clean.py',platform)
            for scene in ('gifts','status'):
                run(scene+'/'+platform.lower()+'.py',WORK/'edits'/platform)
        run('gifts/taps.py')
        run('colors/sweep.py')
        run('effects/hands.py')
        run('speed/continuous.py')
    run('review/release.py',out)

if __name__=='__main__':main()
