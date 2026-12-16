"""Audit time sampling in active motion ranges rather than in intentional holds."""
from pathlib import Path
import sys
import json
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from wall_clock import at
BASE=Path(__file__).resolve().parents[3]/'.local/locale14'
WORK=BASE/'polish'
WINDOWS={
 'wallpapers':[(56,80),(157,178),(180,194),(206,222),(238,258),(598,626),(654,674),(677,705),(705,829),(839,857)],
 'faster_download':[(50,242),(260,281),(308,475),(480,498)],
 'peer_colors':[(28,54),(60,182),(204,243),(240,376),(378,414)],
 'effects':[(63,107),(274,357),(386,412),(415,565),(582,625)],
 'pm_noforwards':[(175,207),(305,346),(609,649)]}
DROID={
 'wallpapers':[(96,123),(140,154),(178,192),(218,235),(603,625),(667,681),(691,708),(708,810),(833,861)],
 'faster_download':[(44,243),(261,288),(307,475),(478,499)]}
def spans(mask,start):
    runs=np.flatnonzero(np.diff(np.r_[False,mask,False])).reshape((-1,2))
    return sorted([(int(b-a),int(a+start),int(b-1+start)) for a,b in runs],reverse=True)
def raw(code,platform,name):
    root=BASE/platform.lower()
    if platform=='iOS':
        f=root/'raw'/code/name/'slots.json'
        if not f.exists():return None
        samples=json.loads(f.read_text())['mapping']
    else:
        f=next((root/'takes'/code/name/'out').glob('*.picks.json'),None)
        if f is None:return None
        samples=[s[0] for s in json.loads(f.read_text())['samples']]
    return np.diff(samples)==0
def delivery(code,platform,name):
    f=BASE/'qc'/(code+'-'+platform+'-'+name+'.npz')
    if not f.exists():return None
    with np.load(f) as cache:
        return np.abs(np.diff(cache['frames'].astype('f'),axis=0)).mean((1,2))
def run():
    scenes={}
    for platform in ('iOS','Android'):
        for scene,ios_points in WINDOWS.items():
            points=DROID.get(scene,ios_points) if platform=='Android' else ios_points
            en=delivery('en',platform,scene)
            if en is None:continue
            for code in ['en']+[p.name for p in (BASE/platform.lower()/'masters').iterdir() if p.is_dir()]:
                d=delivery(code,platform,scene)
                sam=raw(code,platform,scene)
                if d is None and sam is None:continue
                report=[]
                for start,stop in points:
                    reg=slice(start-1,stop)
                    z={'range':[start,stop],'frames':stop-start+1}
                    if sam is not None:
                        a=sam[reg]
                        z['repeats']=int(np.sum(a))
                        z['holds']=spans(a,start)[:3]
                    if d is not None:
                        # Raw selections remain on the native clock. Only
                        # the delivery motion windows follow the new cut.
                        if scene == 'wallpapers':
                            start,stop=at(platform,start),at(platform,stop)
                            reg=slice(start-1,stop)
                            z['delivery_range']=[start,stop]
                        q=d[reg]
                        if not len(q):continue
                        z['weak']=int(np.sum(q<.03))
                        z['peak']=[round(float(q.max()),2),int(q.argmax()+start)]
                        z['low_motion_runs']=spans(q<.03,start)[:3]
                    report.append(z)
                key=f'{code}/{platform}/{scene}'
                scenes[key]=report
    (WORK/'motion15.json').write_text(json.dumps(scenes,indent=1)+'\n')
    for key,profile in scenes.items():
        strong=[(k['range'][0],k['repeats'],k['holds'][0][:2]) for k in profile if k.get('holds') and (k['holds'][0][0]>=3 or k['repeats']>.15*k['frames'])]
        if strong:print(key,strong)
if __name__=='__main__':run()
