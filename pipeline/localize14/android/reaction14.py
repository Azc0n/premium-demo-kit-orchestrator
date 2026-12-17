"""Registered native reaction pickers.

The chat itself is never registered. Its scrolls hold one position per clip
frame in the client, and the wallpaper stays where the device drew it.
"""
import numpy as np
import cv2 as cv
from edits import ease
import reaction_grid as grid
import reaction_lift

def axis(pages):
    values=[0.];prev=None
    lo,hi,gap=105,406,99
    cols=slice(22,550,3)
    for plane in pages:
        cur=cv.cvtColor(plane,cv.COLOR_RGB2GRAY)[:,cols]
        if prev is not None:
            match=cv.matchTemplate(cur[lo-gap:hi+gap],prev[lo:hi],cv.TM_CCOEFF_NORMED).ravel()
            k=int(np.argmax(match))
            if not 0<k<len(match)-1 or match[k]<.53:raise ValueError(('unregistered',round(float(match[k]),2),k))
            a,b,c=match[k-1:k+2]
            residual=float(.5*(a-c)/(a-2*b+c)) if a-2*b+c<-.0001 else 0.
            values.append(values[-1]+k+residual-gap)
        prev=cur
    return np.asarray(values)

def prepare(e,start,end):
    pages=[a[133:644,40:620].copy() for a in e.src.frames(e.geo.crop,start,end-start+1)]
    try:
        if e.cold_picker:
            # Until the frog stop the recycler can move the recents and
            # the grid on different ticks. This section uses whole rows.
            cut=227-start
            track=np.r_[np.zeros(cut),axis(pages[cut:])]
        else:
            track=axis(pages)
    except ValueError as exc:
        print('REACT VERIFY',start,exc,flush=True)
        e.loop=None
        return
    # Two successive native short swipes with a rest on the frog pack.
    goal=cv.GaussianBlur(track[None,:],(15,1),2.28)[0]
    grid.prepare_second(e,pages)
    print('REACT',start,len(pages),round(float(track[-1]),2),round(float(np.max(np.abs(goal-track))),2),flush=True)
    e.loop=pages,track,goal
    y,x=np.ogrid[:511,:580]
    corners=np.hypot(np.maximum(abs(x-289.5)-276.,0.),np.maximum(y-496.,0.))
    e.mask=ease((14.-corners)/2.).astype('f')[:,:,None]

def registered(e,i,f,start,end):
    if i==start:
        e.loop=None
        prepare(e,start,end)
    if i==end:
        e.loop=None
        return f
    if e.loop is None:return f
    pages,track,goal=e.loop
    tick=i-start
    desired=goal[tick]
    # Each visible pose is a true AVD frame, registered to the content
    # coordinates. No temporal blending of two frames or optical-flow morph.
    dy=float(desired-track[tick])
    if abs(dy)<.035:return f
    target=f[133:644,40:620]
    def slide(k):
        return cv.warpAffine(pages[k],np.float32([[1.,0.,0.],[0.,1.,desired-track[k]]]),
            (580,511),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    view=slide(tick)
    # Rows clipped by the edge of this same picker remain visible on
    # its neighboring native presentation. Use only the exposed sliver.
    if dy<-0.5:
        more=np.flatnonzero(track<=desired-1.)
        if more.size:
            n=min(510,round(-dy)+2)
            view[-n:]=slide(more[0])[-n:]
    if dy>.5:
        earlier=np.flatnonzero(track>=desired+1.)
        if earlier.size:
            n=min(510,round(dy)+2)
            view[:n]=slide(earlier[-1])[:n]
    target[:]=np.uint8(.5+target+(view.astype('f')-target)*e.mask)
    return f

def draw(e,i,f):
    if 36 <= i <= 52 or 496 <= i <= 595:
        import reaction_recent
        return reaction_recent.enter(e, i, f)
    if i<123 or i>=1019:return f
    # For matched retakes use only the lost sticker phases, never the
    # surrounding UI. Both boundary frames are identical in the AVD cuts.
    if not hasattr(e,'poses'):
        e.prefetch([116,*range(128,162),*range(355,387),482,*range(175,189),*range(554,582),625,*range(631,652),660,*range(661,674),698,*range(704,729),*range(801,866)])
        e.poses={}
        for lane in e.out.glob('poses-*.npz'):
            with np.load(lane,allow_pickle=False) as data:
                start=int(lane.stem.split('-')[-1])
                y=int(data['top'])
                frames=data['frames']
            for j,tile in enumerate(frames[1:-1],1):
                e.poses[start+j]=y,tile
        if e.poses:print('MATCHED STICKERS',e.code,sorted(e.poses),flush=True)
    if i in e.poses:
        y,tile=e.poses[i]
        f[y:y+len(tile),106:106+tile.shape[1]]=tile
    if 123<=i<=335:
        if 145<=i<=328:f=registered(e,i,f,145,328)
        live=f.copy() if i<155 else None
        f=grid.first(e,i,f)
        if live is not None:
            # The loaded packs are laid out for the finished pane. While it
            # grows, its own edge and everything beyond stay native.
            from reaction_pane import opening, outside
            shape=opening(live)
            if shape:
                inner=np.clip(-.5-outside(shape,700),0.,1.)[...,None]
                f[:700]=np.uint8(.5+live[:700]+(f[:700].astype('f')-live[:700])*inner)
        if i<309:return f
    if 309<=i<=387:return reaction_lift.duck(e,i,f)
    if 596<=i<=651:
        import reaction_recent
        f=reaction_recent.draw(e,i,f)
    if 651<=i<710:f=grid.second(e,i,f)
    if 693<=i<=828:return reaction_lift.draw(e,i,f)
    if 829<=i<e.reaction_lift.arrival:return reaction_lift.draw(e,i,f)
    return f
