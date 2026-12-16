"""Measure scroll distance between real SDK callbacks in the sticker grid."""
import cv2 as cv
import numpy as np

# Median native travel per tick in the stable takes, expressed at output
# resolution. This only disambiguates nearby SDK buffers during the fling.
STEPS = (67,70,57,58,50,45,41,33,32,28,23,22,19)


def strip(buf,top):
    frame=np.frombuffer(buf,'u1').reshape(1748,804,3)
    return cv.cvtColor(frame[top+162:top+650,170:747:4],cv.COLOR_RGB2GRAY)


def delta(a,b):
    # Ignore the animated gift and tap crossing any one of these regions.
    votes=[]
    for x in (0,29,58,87,116):
        m=cv.matchTemplate(b[:,x:x+28],a[130:,x:x+28],cv.TM_CCOEFF_NORMED)
        if m.max()>.49: votes.append(130-int(m.argmax()))
    if len(votes)<2:return None
    med=float(np.median(votes))
    if sum(abs(v-med)<3 for v in votes)<2:return None
    return med*780./804.


def nearest(picker,slot,default):
    if slot==391:
        picker.grid_last=strip(default[2][2],picker.top)
        picker.grid_error=0.
        return default
    if not hasattr(picker,'grid_last'):return default
    prev=picker.grid_last
    goal=STEPS[slot-392]
    desired=goal-np.clip(picker.grid_error,-.19*goal,.19*goal)
    choices=[]
    for sample in picker.samples:
        t,group,record=sample
        late=abs(t-slot-.27)
        if record[0]<=picker.position or late>.64: continue
        block=strip(record[2],picker.top)
        step=delta(prev,block)
        if step is None or step<1.:continue
        cost=abs(step-desired)+9.*late*late
        choices.append((cost,sample,block,step))
    if not choices:
        picker.grid_last=strip(default[2][2],picker.top)
        picker.grid_error=0.
        return default
    _,sample,picker.grid_last,measured=min(choices,key=lambda i:i[0])
    picker.grid_error=np.clip(.85*picker.grid_error+measured-goal,-11.,11.)
    return sample
