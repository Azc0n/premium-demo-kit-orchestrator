"""Per-region changes in original AVD frames, unrelated to movie metadata."""
from stage import *
import cv2 as cv,numpy as np,sys
cv.setNumThreads(1)
REGIONS={
'profile_badge': {'duck':(350,523,775,953,[(0,84),(252,300)]),'exit':(0,0,780,1170,[(86,130),(186,249)])},
'ai_compose':{'frog':(387,150,778,345,[(0,180),(207,426),(668,860)]),'typing':(52,900,753,1160,[(54,126),(520,585)]),'menu':(0,376,776,1168,[(182,213),(230,293),(373,402),(430,465),(628,669),(698,803),(848,908)])},
'effects':{'picker':(0,0,778,1166,[(150,225),(298,354),(374,452),(612,699)])}}
def scan(code,name,root=None):
    movie=Path(root) if root else WORK.parent/'english/Android'/(name+'.mp4') if code=='en' else WORK/'takes'/code/name/'out'/(name+'.android.en.cut.mov')
    if not movie.is_file():return
    rec=cv.VideoCapture(str(movie),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    prior=None
    table=REGIONS[name]
    diff={k:[0] for k in table}
    while True:
        good,img=rec.read()
        if not good:break
        gray=cv.cvtColor(img,cv.COLOR_BGR2GRAY)
        if prior is not None:
            delta=cv.absdiff(gray,prior)
            for k,(x,y,X,Y,w) in table.items():
                diff[k].append(np.count_nonzero(delta[y:Y,x:X]>10))
        prior=gray
    rec.release()
    rows=[]
    for k,(_,_,_,_,w) in table.items():
        for a,b in w:
            d=np.array(diff[k][a:b])
            active=np.flatnonzero(d>45)
            if not len(active):rows.append((k,a,0,len(d),len(d)));continue
            longest=np.diff(active).max()-1 if len(active)>1 else 0
            rows.append((k,a,len(active),len(d),int(longest)))
    print(code,name,len(diff[k]),' '.join(f'{k}{a}:{n}/{m}/{l}' for k,a,n,m,l in rows),flush=True)
    return rows
if __name__=='__main__':
    for arg in sys.argv[1:]:
        scan(*arg.split('/',1))
