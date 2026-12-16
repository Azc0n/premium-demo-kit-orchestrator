import numpy as np

def fix(self,i,f):
    if not 561<=i<=591:
        return f
    # Device-pixel positions measured at each frame of the 3x recording.
    lift=(3,9,29,36,52,65,76,80,84,91,93,96,97,99,99,100,101)[i-561] if i<578 else 102
    key=(903,903,649,585,442,332,228,200,156,97,82,51,43,26,22,17,11,8,5,4,3,2,1)[i-561] if i<584 else 0
    w=f.shape[1]
    s=w/1206
    settled=self.still(596)
    old=self.still(560)
    # The outgoing tab bar follows the composer's lower edge while the
    # incoming system keyboard covers it. Both come from this same take.
    start=round((781+lift-28)*s)
    lower=round((806+lift)*s)
    plate=round((883-28)*s)
    n=lower-start
    yy=np.arange(n,dtype='f')[:,None,None]
    alpha=np.clip(yy/(20*s),0.,1.)
    base=f[start:lower]
    base[:]=np.uint8(base+(settled[plate:plate+n].astype('f')-base)*alpha+.5)
    if i>=584:
        return f
    # Keep the keyboard's curved top and its motion on this frame.
    top=(906+key)*s
    radius=76*s
    end=min(len(f),round(top+radius))
    if end>lower:
        n=end-lower
        source=round(806*s)
        rows=old[source:source+n].copy()
        join=round(174*s)
        if n>join:
            rows[join:]=f[source+join:source+n]
        x=np.arange(w,dtype='f')+.5
        edge=np.maximum(0.,radius-np.minimum(x,w-x))
        border=top+radius-np.sqrt(np.maximum(0.,radius**2-edge**2))
        zone=f[lower:end]
        a=np.clip(border[None,:]-np.arange(lower,end,dtype='f')[:,None],0.,1.)[...,None]
        zone[:]=np.uint8(zone+(rows.astype('f')-zone)*a+.5)
    return f
