"""Register the Ukrainian post by its actual native displacement."""
import numpy as np
import cv2 as cv
from accelerate import decode

def select(raw,selected):
    # Native cell reuse can deliver a 120 Hz hold and both 60 Hz phases
    # between two clock slots. Match the post before selecting exposures.
    start,end=161,216
    a,b=selected[start],selected[end]
    if b-a<=end-start+1:return selected
    indices=np.arange(a,b+1)
    previous=None
    position=[]
    total=0
    for frame in decode(raw,indices,'top'):
        tile=cv.cvtColor(frame[330:1090,120:621],cv.COLOR_RGB2GRAY)
        if previous is not None:
            match=cv.matchTemplate(tile,previous[230:-230],cv.TM_CCOEFF_NORMED)
            if match.max()<.57:return selected
            total+=int(match.argmax()-230)
        position.append(total)
        previous=tile
    if min(np.diff(position))<-4 or total<1400:return selected
    ideal=np.clip((np.arange(start,end+1)-167)/45.,0.,1.)
    ideal=total*np.where(ideal<.5,4*ideal**3,1.-4*(1-ideal)**3)
    current=np.array(selected[start:end+1])
    travel=np.asarray(position)
    jump=np.max(np.abs(np.diff(travel[current-a])-np.diff(ideal)))
    if jump<7:return selected
    scores=abs(travel[None]-ideal[:,None])+.05*abs(current[:,None]-indices[None])
    picked=scores.argmin(1)
    picked[0]=0
    picked[-1]=len(indices)-1
    if np.any(np.diff(picked)<0):return selected
    corrected=np.max(np.abs(np.diff(travel[picked])-np.diff(ideal)))
    if corrected>=min(7,jump):return selected
    selected[start:end+1]=indices[picked].tolist()
    print('Restored native translation scroll, peak step error',round(jump,1),'to',round(corrected,1),flush=True)
    return selected
