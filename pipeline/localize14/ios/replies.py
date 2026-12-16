"""Polish the real Quick Replies drawer using its localized row registration."""
from native import *
from locale_polish import sm
from review import script
import numpy as np,cv2 as cv

KEYS=(966,902,843,789,742,698,659,625,595,568,545,526,509,495,484,475,468,463,459,457,455,454)
def track(seq):
    template=seq[153][455:522,127:319,1]
    data=[]
    for j in range(112,157):
        estimate=np.interp(j,np.arange(112,155,2),KEYS)
        lo=max(300,int(estimate)-105)
        hi=min(1063,int(estimate)+161)
        score=cv.matchTemplate(seq[j][lo:hi,127:319,1],template,cv.TM_CCOEFF_NORMED).ravel()
        pos=int(np.argmax(score))
        data.append((j,pos+lo,float(score[pos]),estimate))
    return data

def shift(seq,marks,i):
    frame=seq[i].copy()
    _,y,confidence,target=marks[i-112]
    if confidence<.91 or abs(y-target)<=1.15:return frame
    # Split on the exposed native row, which continues to scroll after the
    # glass panel itself reaches the navigation bar. Preserve both clipped
    # corners and the live bottom rail.
    p0=max(235,round(target)-452)
    yy,xx=np.ogrid[p0:1075,104:765]
    r=34.
    d=np.hypot(np.maximum(0.,r-(yy-p0)),np.maximum(0.,r-np.minimum(xx-104,764-xx)))
    coverage=np.float32(sm((r-.3-d)/2.)*sm((1075.-yy)/11.))
    options=[(j,m) for j,m,s,e in marks if s>.90 and abs(j-i)<=7]
    later=[pair for pair in options if pair[1]<=target]
    earlier=[pair for pair in options if pair[1]>target]
    if not later or not earlier:return frame
    j,m=min(later,key=lambda t:abs(t[1]-target))
    l,h=min(earlier,key=lambda t:abs(t[1]-target))
    def source(n,offset):
        y0=p0+int(round(offset-target))
        return seq[n][y0:y0+1075-p0,104:765]
    a=source(j,m);b=source(l,h)
    if a.shape!=b.shape or a.shape[0]!=len(yy):return frame
    bottom=1060.-(h-target)
    weight=np.float32(np.broadcast_to(sm((bottom-yy)/34.),coverage.shape))
    box=cv.blendLinear(b,a,weight,1.-weight)
    tile=frame[p0:1075,104:765]
    tile[:]=cv.blendLinear(box,tile,coverage,1.-coverage)
    return frame

def drawer(stream):
    from walls import Edit,original,down
    original()
    seq=list(stream)
    edit=Edit(seq,'quick_replies')
    exit_chat=script('review10/material/chat.py').exit_chat
    trajectory=track(seq)
    print('Drawer registration repairs',[(j,round(float(y-p))) for j,y,q,p in trajectory if q>.91 and abs(y-p)>1.15],flush=True)
    for i,f in enumerate(seq):
        if 112<=i<=153:f=shift(seq,trajectory,i)
        elif 552<=i<=561:
            img=down(exit_chat(edit.still,i,edit.still(i).copy()))
            f=f.copy();f[491:]=img[491:]
        yield f
