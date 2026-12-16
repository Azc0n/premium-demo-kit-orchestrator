"""Register the native iOS indicator glyphs to the moving system surfaces."""
from functools import lru_cache
import numpy as np
from export import smooth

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
        group=1.-smooth((i-364.5)/2.)
        clock=1.-smooth((i-370.)/2.5)
    elif k=='last_seen' and 690<=i<=729:
        group=1.-smooth((i-692.)/2.6)
        clock=1.-smooth((i-698.)/2.6)
    elif k=='wallpapers' and (278<=i<=310 or 603<=i<=630):
        levels=np.median(f[69:126,321:391,1],axis=1)
        light=np.clip((115.-levels)/95.,0.,1.).astype('f')[:,None]
        group=clock=light*light*(3.-2.*light)
    elif k=='pm_noforwards' and 31<=i<=64:
        group=clock=smooth((i-33.15)/1.7)
    elif k=='pm_noforwards' and 309<=i<=345:
        group=clock=1.-smooth((i-314.35)/1.65)
    else:
        return f
    for start,stop,coverage in masks(edit):
        zone=f[69:126,start:stop]
        current=np.median(zone[coverage>.97])
        target=254.*(clock if start<500 else group)
        zone[:]=np.clip(zone+((target-current)*coverage)[:,:,None]+.5,0.,255.).astype('u1')
    return f
