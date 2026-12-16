"""Export the same two native takes before any palette contacts."""
from pathlib import Path
import sys,json
R=Path(__file__).resolve().parents[3]
D=R/'.local/create13/colors'
D.mkdir(parents=True,exist_ok=True)
key='peer_colors'
if 'Android' in sys.argv:
    place=R/'pipeline/review9/droid13'
    sys.path.insert(0,str(place))
    from render import finish
    job=json.loads((place/'manifest.json').read_text())['scenes'][key]
    job.pop('sha256')
    job['taps']=[job['taps'][n] for n in [0,4,8]]
    finish(R,key,R/job['input'],job,D/'Android.mp4')
else:
    sys.path.insert(0,str(R/'pipeline/review11/colors'))
    from ios import Finish,RAW
    p=D/key
    p.mkdir(exist_ok=True)
    for file in ['source','script.json','current-taps.json','slots.json']:
        if not (p/file).exists():(p/file).symlink_to(RAW/'iOS'/key/file)
    take=Finish(p,D)
    take.taps['taps']=[]
    take.finish()
    take.output.replace(D/'iOS.mp4')
