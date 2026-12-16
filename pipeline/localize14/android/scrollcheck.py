"""Audit content movement independently of animated badges and system chrome.

Follow a distributed grid of features in each real decoded frame. A single
sticker changing in the corner cannot supply the spatial support needed for
a content-scroll witness. Save candidates and local displacements for review.
"""
from stage import *
import numpy as np
import cv2 as cv
import hashlib,time
cv.setNumThreads(1)

SCENES='last_seen rich_formatting gifts translations todo saved_tags advanced_chat_management wallpapers infinite_reactions peer_colors message_privacy_legacy message_privacy faster_download business_bots business_links emoji_status animated_emoji'.split()

def frame_tracks(prev,cur):
    # One feature per patch, including a few static controls so a solitary
    # scrolling list row cannot be mistaken for a whole-screen swipe.
    mask=cv.cornerMinEigenVal(prev,3)
    patches=mask.reshape(12,26,8,26).transpose(0,2,1,3).reshape(96,-1)
    val=patches.max(1)
    pos=patches.argmax(1)
    ii=np.arange(96)
    pts=np.stack([(ii%8)*26+pos%26,(ii//8)*26+pos//26],1).astype('f')
    pts=pts[val>.0014]
    if len(pts)<10:return 0.,0
    q,status,err=cv.calcOpticalFlowPyrLK(prev,cur,pts,None,winSize=(13,13),maxLevel=3,
        criteria=(cv.TERM_CRITERIA_COUNT|cv.TERM_CRITERIA_EPS,12,.014))
    d=(q-pts)*3.75
    ok=(status.ravel()>0)&(err.ravel()<12.)&(np.abs(d[:,0])<2.)&(np.abs(d[:,1])>1.3)
    if ok.sum()<7:return 0.,0
    y=d[ok,1]
    delta=np.abs(y[:,None]-y[None,:])
    matches=delta<np.maximum(1.6,.075*np.abs(y[:,None]))
    best=matches[matches.sum(1).argmax()]
    loc=pts[ok][best]
    if len(loc)<7 or np.ptp(loc[:,0])<68 or np.ptp(loc[:,1])<45:return 0.,0
    return round(float(np.median(y[best])),2),len(loc)

def read_motion(file):
    s=cv.VideoCapture(str(file),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    prev=None;motion=[];support=[]
    while True:
        ok,f=s.read()
        if not ok:break
        cur=cv.cvtColor(cv.resize(f,(208,312),interpolation=cv.INTER_AREA),cv.COLOR_BGR2GRAY)
        dy,size=frame_tracks(prev,cur) if prev is not None else (0.,0)
        prev=cur
        motion.append(dy)
        support.append(size)
    s.release()
    return motion,support

def assess(motion,support):
    speed=np.array(motion)
    events=[]
    hot=np.flatnonzero(np.abs(speed)>=2.5)
    for i,j in zip(hot,hot[1:]):
        if i==j-1 or j-i>7 or speed[i]*speed[j]<=0:continue
        if i<2 or j+1>=len(speed) or speed[i-1]*speed[j+1]<=0:continue
        if min(support[i-1],support[j+1])<9 or min(support[i],support[j])<10:continue
        if np.max(np.abs(speed[i+1:j]))>1.1:continue
        a,b=abs(speed[i-1]),abs(speed[j+1])
        if min(a,b)<3. or max(a,b)>min(a,b)*2.2:continue
        events.append([int(i+1),int(j-i-1),'stop',motion[i-1:j+2]])
    for i in hot:
        if i<2 or i+2>=len(speed):continue
        a=speed[i-2:i+3]
        if np.any(a*speed[i]<=0) or min(support[i-2:i+3])<9:continue
        ref=(a[1]+a[3])/2.
        if abs(ref)<4. or not .67<a[1]/a[3]<1.5:continue
        if a[2]/ref>1.65 or a[2]/ref<.50:
            events.append([int(i),1,'step',motion[i-2:i+3]])
    return sorted(events)

def inspect(code,name,src='graded'):
    f=WORK.parent/'graded/android'/code/(name+'.mp4') if src=='graded' else WORK/'masters'/code/(name+'.mp4')
    if code=='en' and not f.exists():f=WORK.parent/'english/Android'/(name+'.mp4')
    if not f.is_file():return
    stamp=(WORK/'scroll'/src/code/(name+'.json'))
    st=f.stat()
    if stamp.exists() and stamp.stat().st_mtime>=st.st_mtime:return
    if code!='en':
        master=WORK/'masters'/code/(name+'.mp4')
        if not master.is_file():return
        if src=='graded' and (not f.with_suffix('.json').exists() or f.stat().st_mtime<master.stat().st_mtime):return
    m,n=read_motion(f)
    if not f.exists() or st.st_mtime_ns!=f.stat().st_mtime_ns:return
    events=assess(m,n)
    save(stamp,dict(code=code,scene=name,path=str(f),mtime=st.st_mtime,frames=len(m),motion=m,support=n,events=events))
    print(code,name,sum(x>0 for x in n),events[:5],flush=True)

if __name__=='__main__':
    if not sys.argv[1:]:
        while not (WORK/'stop').exists() and not (WORK/'stop-scroll').exists():
            for name in SCENES:
                for code in ['en']+LANGS:
                    if (WORK/'stop').exists() or (WORK/'stop-scroll').exists():sys.exit(0)
                    try:inspect(code,name)
                    except Exception as ex:print(code,name,str(ex),flush=True)
            time.sleep(30)
    else:
        for pair in sys.argv[1:]:inspect(*pair.split('/'))
