"""Verify release hashes, all comparison sources and chapter positions in both reels."""
import cv2 as cv
import sys,json,hashlib,subprocess
from pathlib import Path
from edition import verify,NAMES,UPDATED,SHORT
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def frame(v,i):
    v.set(1,i)
    ok,pic=v.read()
    assert ok,i
    return pic
def video(p):
    return cv.VideoCapture(str(p),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
out=Path(sys.argv[1])
data=json.loads((out/'clips.json').read_text())
shots=data['shows']
assert data['edition']==13 and [s['id'] for s in shots]==list(NAMES)
changed=[]
for s in shots:
    for p in ('iOS','Android'):
        tracks=s['tracks'][p]
        for t in tracks.values():assert digest(out/t['file'])==t['sha256'],t['file']
        if tracks['new']['sha256']!=tracks['twelfth']['sha256']:changed.append(s['id'])
        assert (out/'.posters'/p/(s['id']+'.jpg')).exists()
assert len(changed)==43 and len(set(changed))==32
for short,name in [(True,'Changes'),(False,'English')]:
    items=[s for s in shots if not short or s['id'] in UPDATED]
    path=out/('Review-13-'+name+'.mp4')
    ffmeta=subprocess.check_output(['ffmpeg','-v','error','-i',path,'-f','ffmetadata','-']).decode()
    chapters=[dict(line.split('=',1) for line in entry.splitlines() if '=' in line)
              for entry in ffmeta.split('[CHAPTER]')[1:]]
    assert len(chapters)==len(items)
    cap=video(path)
    minimum=100.
    count=0
    for j,s in enumerate(items):
        length=s['tracks']['iOS']['new']['frames']
        c=chapters[j]
        num,den=map(int,c['TIMEBASE'].split('/'))
        assert c['title']==NAMES[s['id']]
        for field,tick in (('START',count),('END',count+length)):
            assert abs(float(c[field])*60*num/den-tick)<.1,(path,c,field)
        # Sample each side at both the start and the middle of the chapter.
        clips=[video(out/s['tracks'][key]['new']['file'])for key in ('iOS','Android')]
        for n in [0,length//2]:
            pair=frame(cap,count+n)
            for x,v in zip([36,840],clips):
                a=pair[134:1304,x:x+780]
                b=frame(v,n)
                score=cv.PSNR(a,b)
                minimum=min(score,minimum)
                assert score>29,(s['id'],x,n,score)
        for v in clips:v.release()
        count+=length
    cap.release()
    verify(path,count)
    assert count==(SHORT if short else 19437)
    print(name,len(items),'chapters,',count,'frames. Minimum sample PSNR',round(minimum,2),flush=True)
    subprocess.run(['ffmpeg','-v','error','-xerror','-threads','5','-i',path,'-map','0:v:0','-f','null','-'],check=True)
