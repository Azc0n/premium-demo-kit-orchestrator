"""Register the native iOS indicator glyphs to the moving system surfaces."""
from functools import lru_cache
import numpy as np

@lru_cache(1)
def masks(edit):
    frame=edit.still(0)
    result=[]
    for start,stop in ((180,305),(820,905),(907,989),(990,1090)):
        view=frame[69:126,start:stop].astype('f')
        # Recover the coverage of the dark original SF glyph, with its
        # exact antialiasing. No system graphic is redrawn here.
        bg=np.maximum(view[:5].mean(0),view[-5:].mean(0))
        coverage=np.clip(1.-(view/np.maximum(1.,bg)).mean(2)/.975,0.,1.)
        assert np.count_nonzero(coverage>.97)>16
        result.append((start,stop,coverage))
    return result

def harmonize(edit,i,f):
    k=edit.key
    # The simulator changes the Wi-Fi icon immediately. The other items
    # lag by up to 15 frames and turn invisible against the incoming page.
    if k=='business_links' and 63<=i<=98 or k=='rich_formatting' and (122<=i<=160 or 719<=i<=743):
        # The exposed top of the sheet is black, with light content below.
        # Keep a real split line if it crosses the glyphs.
        levels=np.median(f[69:126,321:391,1],axis=1)
        light=np.clip((144.-levels)/119.,0.,1.).astype('f')[:,None]
        group=clock=light*light*(3.-2.*light)
    elif k=='business_links' and 360<=i<=402:
        group=float(i<366)
        clock=float(i<372)
    elif k=='last_seen' and 690<=i<=729:
        group=float(i<694)
        clock=float(i<700)
    elif k=='wallpapers' and 60<=i<=162:
        # Incoming dark violet profile. The previous dark time and signal
        # were unreadable all the way through the overflow menu.
        group=clock=float(62<=i<=160)
    elif k=='wallpapers' and 251<=i<=310:
        # The photos sheet dims the chat before its black preview arrives.
        group=clock=float(i>=253)
    elif k=='todo' and 39<=i<=249:
        group=clock=float(42<=i<=245)
    elif k=='wallpapers' and 631<=i<=852:
        # The pink rose is dark at left. The unbroken bright sky remains
        # behind the signal and battery on the right.
        clock=float(662<=i<=846)
        group=0.
    elif k=='wallpapers' and 603<=i<=630:
        levels=np.median(f[69:126,321:391,1],axis=1)
        light=np.clip((115.-levels)/95.,0.,1.).astype('f')[:,None]
        group=clock=light*light*(3.-2.*light)
    elif k=='pm_noforwards' and 31<=i<=64:
        group=clock=float(i>=34)
    elif k=='pm_noforwards' and 309<=i<=345:
        group=clock=float(i<=314)
    else:
        return f
    for start,stop,coverage in masks(edit):
        zone=f[69:126,start:stop]
        current=np.median(zone[coverage>.97])
        weight=clock if start<500 else group
        # On horizontal pushes the leading edge of the incoming light
        # chat reaches the battery before it reaches the signal bars.
        if (k=='business_links' and i==365 or k=='last_seen' and i==693) and start>=990:
            weight=0.
        target=254.*weight
        zone[:]=np.clip(zone+((target-current)*coverage)[:,:,None]+.5,0.,255.).astype('u1')
    return f
