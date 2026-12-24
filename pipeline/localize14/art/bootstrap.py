"""Generate the three 3D elements from the checked-in Swift sources."""
from pathlib import Path
import hashlib, json, os, runpy, subprocess, sys, tempfile

ROOT=Path(__file__).resolve().parents[3]
PIPE=ROOT/'pipeline'
STUDIO=PIPE/'review9/studio'
ART=ROOT/'.local/review9/studio'
SMILE=ROOT/'.local/create12/smile'
SCENE=PIPE/'clips/profile_badge/assets/star/star2.scn'
MODEL=PIPE/'review12/smile/model.swift'

def build():
    sys.path.insert(0,str(STUDIO))
    inputs=[SCENE,MODEL,STUDIO/'flight8.py',STUDIO/'star.swift',STUDIO/'transcribe.swift']
    version=hashlib.sha256(b''.join(p.read_bytes() for p in inputs)).hexdigest()
    stamp=ART/'version.txt'
    from flight8 import N, SAMPLES
    expected=[ART/f'star/{way}_{i}_{j}.png' for way,last in enumerate(N)
              for i in range(last+1) for j in range(len(SAMPLES))]
    expected.extend(ART/f'voice/{i:03}.png' for i in range(63))
    expected.extend(SMILE/f'{i:03}-{j}.png' for i in range(55) for j in (0,1,2))
    assets=expected+[ART/'star/box.json',ART/'star/poses.json']
    if stamp.exists() and stamp.read_text()==version and all(p.is_file() and p.stat().st_size for p in assets):
        return
    ART.mkdir(parents=True,exist_ok=True)
    SMILE.mkdir(parents=True,exist_ok=True)
    runpy.run_path(str(STUDIO/'render.py'))['artwork'](ROOT,ART)
    with tempfile.TemporaryDirectory() as tmp:
        app=Path(tmp)/'smile'
        subprocess.run(['swiftc','-O','-suppress-warnings',MODEL,'-o',app],check=True)
        subprocess.run([app,SMILE],check=True)
    for entry in assets:
        if not entry.is_file() or not entry.stat().st_size:
            raise FileNotFoundError(entry)
    stamp.write_text(version)
    print(len(expected),'3D exposures verified')

if __name__=='__main__':
    build()
