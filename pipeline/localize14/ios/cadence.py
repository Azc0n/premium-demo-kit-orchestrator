"""Measure real refreshes of the image, ignoring stream fps metadata."""
from native import *
import numpy as np,cv2 as cv,itertools
cv.setNumThreads(1)
def sample(p):
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-threads','1','-i',str(p),'-an','-filter_threads','1','-vf','scale=260:390:flags=area,format=gray','-threads','1','-fps_mode','passthrough','-pixel_format','gray','-f','rawvideo','-']
    frames=np.frombuffer(subprocess.check_output(cmd),'u1').reshape((-1,390,260))
    return frames

def measure(frames):
    residual=np.abs(np.diff(frames.astype(np.int16),axis=0))
    mae=residual.mean(axis=(1,2))
    changed=np.mean(residual>=7,axis=(1,2))
    active=(mae>.105)|(changed>.0035)
    holds=[]
    cursor=1
    for moving,members in itertools.groupby(active):
        count=sum(1 for _ in members)
        lo=cursor-1
        hi=lo+count
        cursor+=count
        if moving or hi==len(active) or not lo:continue
        before=float(np.max(mae[max(0,lo-3):lo]))
        after=float(np.max(mae[hi:hi+3]))
        if before>.4 and after>.4:
            holds.append([int(lo+1),int(hi),int(count),round(before,2),round(after,2)])
    burst=sorted(range(len(mae)),key=lambda i:mae[i],reverse=True)
    return {'frames':len(mae)+1,'moving':int(sum(active)),'activeHz':round(60*float(active.mean()),2),'peak':[[int(i+1),round(float(mae[i]),2)] for i in burst[:7]],'holds':sorted(holds,key=lambda k:k[2]*min(k[3],k[4]),reverse=True)[:25],'mae':mae.round(3).tolist()}

def examine(lang,name,source='masters'):
    en=lang=='en'
    path=(I.parent/'unified/english/iOS'/(name+'.mp4')) if en else ((I/source/lang/(name+'.mp4')) if source in ('masters','finished') else I.parent/'graded/ios'/lang/(name+'.mp4'))
    if not path.exists():return
    cache=I/'cadence'/('english' if en else source)/lang/(name+'.json')
    if cache.exists() and cache.stat().st_mtime>path.stat().st_mtime:data=read(cache)
    else:
        frames=sample(path)
        data={'full':measure(frames)}
        if name=='ai_compose':
            for section,a,b in [('field1',32,121),('field2',519,609),('modal1',174,215),('modal2',636,671),('send1',441,474),('send2',894,930)]:
                crop=frames[a:b,300:385,39:237] if 'field' in section else frames[a:b,55:385]
                data[section]=measure(crop)
        cache.parent.mkdir(parents=True,exist_ok=True);write(cache,data)
    for section,row in data.items():
        print(lang,name,source,section,row['moving'],row['frames'],row['activeHz'],row['peak'][:2],row['holds'][:4],flush=True)
if __name__=='__main__':
    for name in sys.argv[1:]:
        for lang in os.getenv('LANGS','en de ru').split():
            examine(lang,name)
            if lang!='en' and os.getenv('GRADED'):examine(lang,name,'graded')
