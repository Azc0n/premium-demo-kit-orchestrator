"""Track the badge title, status strip, composer hand-off and card pull."""
from pathlib import Path
import sys
import cv2 as cv
import numpy as np

folder=Path(sys.argv[1])
cv.setNumThreads(1)
def sequence(scene,platform,n):
    cap=cv.VideoCapture(str(folder/platform/(scene+'.mp4')),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,2])
    assert cap.get(5)==60
    for i in range(n):
        ok,f=cap.read()
        assert ok,i
        yield i,f
    cap.release()

def locate(tile,ref):
    _,q,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(tile,ref,cv.TM_CCOEFF_NORMED))
    return x,y,q

def titles():
    motion=[[],[]]
    for i,f in sequence('profile_badge','iOS',300):
        top=cv.cvtColor(f[:220],cv.COLOR_BGR2GRAY)
        if i==0:
            name=top[141:163,258:391]
            avatar=top[133:200,687:726]
            sensor=top[:108,288:491]
        u,v,score=locate(top,sensor)
        assert (u,v)==(288,0) and score>.87,(i,u,v,score)
        if i<40 or i>=165:
            x,y,q=locate(top[115:192],name)
            assert y==26 and q>.9,(i,x,y,q)
            motion[int(i>=165)].append(x)
            if i<=31 or i>=178:
                a,b,s=locate(top[111:],avatar)
                assert abs(a-x-429)<=1 and b==22 and s>.93,(i,a-x,b,s)
            if i>=195:assert top[0,-1]<224,i
    for j,positions in enumerate(motion):
        v=np.diff(positions)*(1-2*j)
        print('Chat title',j,positions[0],positions[-1],'maximum speed change',abs(np.diff(v)).max())
        assert min(v)>=0 and abs(np.diff(v)).max()<10

def smile(p):
    ios=p=='iOS'
    x,y=(636,532) if ios else (62,543)
    event=[]
    for i,f in sequence('animated_emoji',p,133):
        if i in (67,68,69,121,122,123,124,125,126,127,128,129):
            icon=f[y-23:y+23,x-23:x+23]
            assert np.count_nonzero(icon.min(2)<195)>155,(p,i)
        if 81<=i<=107:
            roi=f[y-215:y-34,408:676] if ios else f[y-215:y-34,:280]
            b,g,r=cv.split(roi.astype('f'))
            event.append(int(((b-g>44)&(b>130)&(b-r>24)).sum()))
        if ios and 77<=i<=111:
            # The tip of Send cannot be cloned to the left of the plane.
            assert f[528:535,689:693,1].max()<180,i
    print('Smile',p,'metallic pixels at peak',max(event))
    assert max(event)>6800

def card(p):
    # The trailing corner is still over the wallpaper before it is pulled
    # into the bill. Measure outside both the starburst and Share button.
    tail=[]
    for i,f in sequence('no_ads',p,177):
        if 141<=i<=149:
            y,x=np.nonzero(f[850:922,313:640].min(2)>209)
            tail.append(int(np.percentile(x,99))+313 if len(x) else 313)
        if 161<=i<=176:
            assert (f[738:916,439:620].min(2)>224).sum()<30,(p,i)
    print('Card tail',p,tail)
    assert max(np.diff(tail))<=1 and tail[0]-tail[-1]>161

def list_accent():
    """Both stars match the wordmark, including partial reveals at the page edge."""
    def ink(tile):
        b,g,r=tile.astype('f').transpose(2,0,1)
        k=np.uint8((b-r>75)&(b-g>30)&(b>156))
        inside=cv.erode(k,np.ones((3,3),'u1')).astype(bool)
        assert inside.any(), 'Missing badge ink'
        return np.median(tile[inside].astype('f'),axis=0)

    count=0
    for i,f in sequence('profile_badge','Android',300):
        if i in (15,253):
            blue,green,red=ink(f[122:152,435:472])
            assert blue>190 and red>green+30, ('Chat accent',i)
        if 96<=i<=203:
            title=ink(f[129:185,39:221])
            assert title[1]>title[2]+65
            marks=[f[133:179,226:269]]
            if 134<=i<=187:
                marks.append(f[689:724,352:385])
            for tile in marks:
                assert np.max(abs(ink(tile)-title))<16, ('List accent',i)
                count+=1
    print('Android list star samples',count)

if __name__=='__main__':
    titles()
    list_accent()
    for p in ['Android','iOS']:
        smile(p)
        card(p)
