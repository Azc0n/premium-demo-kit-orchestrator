"""Resolve one-refresh steps during simultaneous checklist row insertions."""
from pathlib import Path

import cv2 as cv
import numpy as np

def select(source,mapping):
    from accelerate import decode
    # Match the settings title while it remains completely on screen.
    # The list's native spring is nonlinear. Only change a presentation
    # if two actual neighbours show a hold followed by a double step.
    first=mapping[142];last=mapping[174]
    if last-first<=32:return mapping
    crops=[cv.cvtColor(f[:,49:272],cv.COLOR_RGB2GRAY)
           for f in decode(source,list(range(first,last+1)),'top')]
    title=crops[mapping[144]-first][789:824]
    if title.std()<6.:return mapping
    pos={}
    for index,frame in enumerate(crops,first):
        _,score,_,(_,y)=cv.minMaxLoc(cv.matchTemplate(frame[708:1051],title,cv.TM_CCOEFF_NORMED))
        if score>.54:pos[index]=708+y
    chosen=mapping.copy()
    for j in range(153,174):
        left,current,right=chosen[j-1:j+2]
        if any(k not in pos for k in (left,current,right)):continue
        before=pos[current]-pos[left]
        after=pos[right]-pos[current]
        if min(before,after)>2 or max(before,after)<10:continue
        wish=(pos[left]+pos[right])/2.
        options=[k for k in range(left+1,right) if k in pos] or [current]
        alt=min(options,key=lambda k:abs(pos[k]-wish))
        if alt!=current and abs(pos[alt]-wish)<2.2:
            chosen[j]=alt
            print('Checklist native exposure',j,current,alt,'steps',before,after,'to',pos[alt]-pos[left],pos[right]-pos[alt],flush=True)
    # The Polish list can ease through one extra native position on the
    # second insertion. At native resolution the title can move 9 pixels,
    # then only 3. Recover the intermediate position from this very take.
    if Path(source).parent.parent.name == 'pl':
        left,current,right=chosen[158:161]
        alt=current-1
        if left<alt<current<right and all(t in pos for t in (left,alt,current,right)):
            lead=pos[current]-pos[left]
            trail=pos[right]-pos[current]
            first_step=pos[alt]-pos[left]
            second_step=pos[right]-pos[alt]
            if (lead>=8 and 0<=trail<=3 and min(first_step,second_step)>=4
                    and abs(first_step-second_step)<=2):
                chosen[159]=alt
                print('Checklist insertion',current,alt,'steps',lead,trail,
                      'to',first_step,second_step,flush=True)
    return chosen
