"""Decode each master, testing camera registration, frame count, loop and cadence."""
from pathlib import Path
import sys,hashlib,json
from concurrent.futures import ThreadPoolExecutor
import cv2 as cv
import numpy as np
from edition import D,ROOT,spec,camera
sys.path.insert(0,str(ROOT/'tools'))
from check_current import read_clip
cv.setNumThreads(1)

def inspect(path):
    key=path.parent.name+'/'+path.stem
    target=spec[key][1]
    md=hashlib.sha256(path.read_bytes()).hexdigest()
    mark=D/'qc'/(md+'.check')
    if mark.exists():return json.loads(mark.read_text())
    result=read_clip(path)
    assert result['sha256']==md and result['frames']==target
    if key.startswith('Android/') and path.stem in camera.TOP:
        y,x=np.ogrid[15:66,365:415]
        r=np.hypot(x+.5-camera.X,y+.5-camera.Y)
        interior=r<=camera.R-3.
        stream=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
        total=0
        # Examine every decoded frame. Allow for limited-range H.264
        # rounding and subsampled chroma at the outer two pixels.
        peak=0.
        while True:
            ok,frame=stream.read()
            if not ok:break
            p=frame[15:66,365:415]
            peak=max(peak,float(p[interior].mean()))
            total+=1
        stream.release()
        assert total==target and peak<4.,(key,total,peak)
        result['cameraFrames']=total
        result['cameraPeak']=round(peak,3)
    mark.write_text(json.dumps(result)+'\n')
    return result

if __name__=='__main__':
    root=D/'final'
    (D/'qc').mkdir(exist_ok=True,parents=True)
    files=sorted(root.glob('*/*.mp4'))
    checks={}
    with ThreadPoolExecutor(2) as workers:
        for file,item in zip(files,workers.map(inspect,files)):
            print(file.stem,item['frames'],item['possibleHolds'],flush=True)
            checks[str(file.relative_to(root))]=item
    if '--partial' not in sys.argv:
        assert len(checks)==64
        assert sum('cameraFrames' in v for v in checks.values())==29
        assert sum(v['frames'] for v in checks.values())==38874
        print('Camera frames',sum(v.get('cameraFrames',0) for v in checks.values()))
    (D/'qc/masters.json').write_text(json.dumps(dict(clips=checks),indent=2)+'\n')
