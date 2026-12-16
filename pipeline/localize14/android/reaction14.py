"""Registered native reaction pickers and chips on the supplied wallpaper."""
import numpy as np
import cv2 as cv
from edits import lead,ease
import anchor8
import reaction_grid as grid
import reaction_lift

def axis(pages,picker):
    values=[0.];prev=None
    lo,hi,gap=(105,406,99) if picker else (406,958,151)
    cols=slice(22,550,3) if picker else slice(47,668,3)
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

def prepare(e,start,end,picker):
    pages=[]
    for a in e.src.frames(e.geo.crop,start,end-start+1):
        pages.append(a[133:644,40:620].copy() if picker else a.copy())
    try:
        if picker and e.cold_picker:
            # Until the frog stop the recycler can move the recents and
            # the grid on different ticks. This section uses whole rows.
            cut=227-start
            track=np.r_[np.zeros(cut),axis(pages[cut:],True)]
        else:
            track=axis(pages,picker)
    except ValueError as exc:
        print('REACT VERIFY',start,exc,flush=True)
        e.loop=None
        return
    at=np.arange(len(track))
    if start==145:
        # Two successive native short swipes with a rest on the frog pack.
        goal=cv.GaussianBlur(track[None,:],(15,1),2.28)[0]
        grid.prepare_second(e,pages)
    elif start==441:
        goal=track[-1]*(.5-.5*np.cos(at*np.pi/(len(track)-1.)))
        e.first_travel=float(track[-1])
    else:
        # The inserted reaction increases the chat height. Join the original
        # 59-frame ease-out to this language's own final list position.
        distance=float(track[-1]+getattr(e,'first_travel',-784.))
        distance=max(0.,min(95.,distance))
        goal=distance+(track[-1]-distance)*np.array([lead(t/(len(track)-1.)) for t in at])
    print('REACT',start,len(pages),round(float(track[-1]),2),round(float(np.max(np.abs(goal-track))),2),flush=True)
    e.loop=pages,track,goal
    if not hasattr(e,'beach'):
        wall=cv.cvtColor(cv.imread(str(e.path/'assets/review-bg/Beach.png')),cv.COLOR_BGR2RGB)
        e.beach=cv.resize(wall,(782,1695))[:1170,1:781].copy()
    if picker:
        y,x=np.ogrid[:511,:580]
        corners=np.hypot(np.maximum(abs(x-289.5)-276.,0.),np.maximum(y-496.,0.))
        e.mask=ease((14.-corners)/2.).astype('f')[:,:,None]

def header_at(pages,positions,position):
    slot=np.clip(np.searchsorted(positions,position),1,len(pages)-1)
    x0,x1=positions[slot-1:slot+1]
    phase=np.clip((position-x0)/max(.001,x1-x0),0.,1.)
    return cv.addWeighted(pages[slot-1][:201],1.-phase,pages[slot][:201],phase,0.)

def live_sticker(header,native):
    # Only the reaction chip and the avatar underneath Back are anchored.
    # Preserve the live sticker and time in the exposed part of the chat.
    y,x=np.ogrid[:128,:780]
    alpha=(ease((x-127.)/20.)*ease((127.-y)/18.)).astype('f')[...,None]
    band=header[:128]
    band[:]=np.uint8(.5+band+(native[:128].astype('f')-band)*alpha)

def registered(e,i,f,start,end,picker):
    if i==start:
        e.loop=None
        prepare(e,start,end,picker)
    if i==end:
        e.loop=None
        return f
    if e.loop is None:return f
    pages,track,goal=e.loop
    tick=i-start
    desired=goal[tick]
    # Each visible pose is a true AVD frame, registered to the content
    # coordinates. No temporal blending of two frames or optical-flow morph.
    choice=tick
    dy=float(desired-track[choice])
    if abs(dy)<.035 and choice==tick:return f
    if picker:
        target=f[133:644,40:620]
        def slide(k):
            return cv.warpAffine(pages[k],np.float32([[1.,0.,0.],[0.,1.,desired-track[k]]]),
                (580,511),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        view=slide(choice)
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
    page=pages[choice]
    result=anchor8.move(anchor8.on_wall(e,page,dy),dy)
    # The list is eased relative to the original native ticks. Its glass
    # must show the same scroll position. Copying page[:201] on the
    # return duplicates the same avatar above and below the toolbar.
    order=1. if track[-1]>track[0] else -1.
    positions=np.maximum.accumulate(track*order)
    result[:201]=header_at(pages,positions,desired*order)
    if start==960 and tick<7:
        # Release the sticker at the same exposure that closed the hold.
        top=desired-goal[0]*(1.-ease(tick/7.))
        live_sticker(result,header_at(pages,positions,top))
    if dy>0.5:
        idx=np.flatnonzero(track>desired+2.)
        if idx.size:
            q=idx[np.argmin(track[idx]-desired)]
            delta=float(desired-track[q])
            strips=anchor8.move(anchor8.on_wall(e,pages[q],delta),delta)
            bottom=203+round(dy)
            result[201:bottom]=strips[201:bottom]
    if dy<-.5:
        idx=np.flatnonzero(track<desired-1.)
        if idx.size:
            q=idx[np.argmin(desired-track[idx])]
            delta=float(desired-track[q])
            strips=anchor8.move(anchor8.on_wall(e,pages[q],delta),delta)
            n=2-round(dy)
            result[-n:]=strips[-n:]
    # RecyclerView pins the last avatar against the bottom of its visible
    # region. A later pose can have the same portrait twice across the join
    # even though both message bodies match. Sample the lower avatar lane
    # from one earlier, fully visible exposure at the registered list Y.
    # Keep at least one portrait's height clear of the pinned region.
    if abs(dy)>.5:
        q=int(np.argmin(abs(track-(desired-126.))))
        delta=float(desired-track[q])
        y=max(240,1030+min(0,round(dy)))
        band=pages[q][:,:100]
        base=e.beach[:,:100]
        matte=cv.absdiff(band,base).max(axis=2)
        matte=ease((cv.dilate(matte,np.ones((3,3),'u1')).astype('f')-3.)/10.)
        warp=np.float32([[1.,0.,0.],[0.,1.,delta-y]])
        size=(100,1170-y)
        # Keep the wallpaper still, including the spaces around a portrait.
        foreground=cv.warpAffine(band,warp,size,flags=cv.INTER_CUBIC)
        weight=cv.warpAffine(matte,warp,size,flags=cv.INTER_LINEAR)[...,None]
        area=base[y:]
        result[y:,:100]=np.rint(area+(foreground.astype('f')-area)*weight).astype('u1')
    return result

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
        if 145<=i<=328:f=registered(e,i,f,145,328,True)
        f=grid.first(e,i,f)
        if i<309:return f
    if 309<=i<=387:return reaction_lift.duck(e,i,f)
    if 596<=i<=651:
        import reaction_recent
        f=reaction_recent.draw(e,i,f)
    if 651<=i<710:f=grid.second(e,i,f)
    if 693<=i<=828:return reaction_lift.draw(e,i,f)
    for a,b in ((441,480),(960,1018)):
        if a<=i<=b:return registered(e,i,f,a,b,False)
    if 829<=i<960:
        # Keep the original placed chip still during the next two insertions.
        if not hasattr(e,'head'):e.head=f[:277].copy()
        amount=float(anchor8.EXPAND[0]-anchor8.EXPAND[min(i-829,len(anchor8.EXPAND)-1)])
        if amount>.1 and hasattr(e,'beach'):
            result=anchor8.move(anchor8.on_wall(e,f,amount),amount)
            result[:277]=e.head
            live_sticker(result,f)
            f=result
        if i<e.reaction_lift.arrival:return reaction_lift.draw(e,i,f)
    return f
