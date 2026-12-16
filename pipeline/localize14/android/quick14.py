"""Align the recorded long-press drag of the business shortcut sheet."""
import cv2 as cv
import numpy as np

# y of the first mug, measured in the 13th review. The last three
# exposures roll the thumb to a stop just before the next tap.
TOP=(632,630,625,621,617,612,608,600,594,588,580,575,569,559,548,540,
     530,522,513,500,486,478,467,456,444,433,423,414,405,395,386,379,
     372,363,357,351,344,338,332,328,323,319,316,312,309,306,304,302,
     300,299,299,298)

def align(e,i,f):
    if not 99<=i<=154:return f
    x=661 if e.rtl else 36
    if not hasattr(e,'first_mug'):
        e.prefetch([97,154])
        e.first_mug=e.still(154)
        # A slow take may still be moving at 154. Register the first
        # thumbnail against its true resting position before typing.
        settled=e.still(166)
        check=cv.matchTemplate(e.first_mug[291:409,x:x+92],
                               settled[310:388,x:x+92],cv.TM_CCOEFF_NORMED)
        e.late_mug=check.max()>.96 and abs(int(check.argmax())-19)>1
        if e.late_mug:e.first_mug=settled
        e.shift_report=[]
    if i>=99+len(TOP) and not e.late_mug:return f
    ref=e.first_mug[310:388,x:x+92]
    score=cv.matchTemplate(f[271:748,x:x+92],ref,cv.TM_CCOEFF_NORMED)
    hits=np.flatnonzero(score[:,0]>.90)
    if not hits.size:return f
    actual=int(hits[0])+260
    target=TOP[min(i-99,len(TOP)-1)]
    delta=target-actual
    e.shift_report.append(delta)
    if i==150:print('MUG',e.code,len(e.shift_report),max(map(abs,e.shift_report)),flush=True)
    if not delta or abs(delta)>17:return f
    # Move the photographed list including the live material and native
    # rounded lip. Keep the composer and both bottom corners stationary.
    out=f.copy()
    y=max(276,min(actual,target)-3)
    if delta>0:out[y:y+delta,7:773]=e.still(97)[y:y+delta,7:773]
    low=max(y+delta,y)
    end=min(1055,1055+delta)
    out[low:end,7:773]=f[low-delta:end-delta,7:773]
    # The area at the bottom obscured by the rounded clipping boundary
    # is fully visible on the same translated list at its final height.
    yy,xx=np.ogrid[983:1055,7:773]
    dx=np.maximum(0.,np.abs(xx-389.5)-336.)
    inside=np.clip(45.5-np.hypot(dx,np.maximum(0.,yy-1010.)),0.,1.)[...,None]
    edge=out[983:1055,7:773]
    actual=f[983:1055,7:773]
    native=e.first_mug[983-target+298:1055-target+298,7:773]
    use=np.clip((yy-983.)/14.,0.,1.)[...,None]
    # Register the low-frequency live glass to the exposed final row;
    # the glossy field changes as message colors move underneath it.
    def light(region):
        row=np.partition(region[:64],-9,axis=0)[-9].astype('f')[None]
        return cv.GaussianBlur(cv.dilate(row,np.ones((1,67),'u1')),(101,1),18.)
    color=np.clip(light(actual)-light(native),-16.,16.)
    fixed=np.clip(native+color*np.clip((native.astype('f')-120.)/97.,0.,1.),0.,255.)
    content=edge+(fixed-edge)*use
    edge[:]=np.uint8(.5+actual+(content-actual)*inside)
    return out


def _lip(frame):
    # At the rounded corners only the menu can cover both strips of
    # wallpaper. Their first bright row is 36px below its actual top.
    hit=frame[600:1054,(10,769)].min(2)>222
    present=hit.any(0)
    if not present.any():return None
    return int(hit[:,present].argmax(0).min())+600-36


def _position(live,settled,edge):
    # Register the messages immediately above the sheet. A translated
    # line break may leave a blank window, so try adjacent rows as well.
    for bottom in range(edge-8,max(edge-211,390),-20):
        band=live[bottom-70:bottom,185:639:2,1]
        guide=settled[:bottom,185:639:2,1]
        corr=cv.matchTemplate(guide,band,cv.TM_CCOEFF_NORMED)[:,0]
        best=int(corr.argmax())
        if corr[best]>.87:return bottom-70-best
    return None


def finish(e,i,f):
    import r8quick
    f=align(e,i,f)
    if not 451<=i<=462:
        return r8quick.fix(e,i,f)
    edge=_lip(f)
    if edge is None:
        return r8quick.fix(e,i,f)
    # Keep the existing timings and easing of the send gesture, with
    # the reveal registered to this take's real menu and photo. A fixed
    # screen y would re-expose part of /menu on the moving photograph.
    top=min(620,edge-22)
    bottom=1067
    raw=f[top:bottom].copy()
    settled=e.still(479)
    dy=_position(f,settled,edge) if i>=453 else None
    # An unusually tall translated reply can put the source behind the
    # header in the settled view. Use an earlier clean exposure instead.
    if dy is not None and edge-22-dy<222:
        dy=None
        for tick in (458,457,459):
            ref=e.still(tick)
            delta=_position(f,ref,edge)
            limit=_lip(ref) or 1058
            if delta is not None and 222<=edge-22-delta and bottom-delta<limit-24:
                settled,dy=ref,delta
                break
    base=f[1154:].copy()
    out=r8quick.fix(e,i,f)
    coverage=np.clip((np.arange(top,bottom,dtype='f')-edge+22.)/12.,0.,1.)[:,None,None]
    amount=r8quick.ease((i-452.)/3.) if dy is not None else 0.
    if amount<1.:
        radius=1.1+2.9*(min(i,454)-451)**2
        faded=cv.GaussianBlur(raw,(0,0),radius) if radius<6. else cv.resize(
            cv.GaussianBlur(cv.resize(raw,(119,len(raw)//6),interpolation=cv.INTER_AREA),
                            (0,0),radius/6.),(780,len(raw)),interpolation=cv.INTER_CUBIC)
        source=raw+(faded.astype('f')-raw)*coverage
    else:
        source=raw.astype('f')
    if amount:
        import r8glide
        # Motion affects the messages only. Keep the wallpaper stationary.
        paper=r8glide.paper(e.key)
        start=max(0,edge-22-top)
        target=source[start:]
        a,b=top+start-dy,bottom-dy
        sample=settled[a:b]
        ink=cv.absdiff(sample,paper[a:b]).max(2)
        alpha=np.clip((cv.dilate(ink,np.ones((3,3),'u1')).astype('f')-11.)/20.,0.,1.)
        backing=paper[top+start:bottom].astype('f')
        restored=backing+(sample-backing)*alpha[:,:,None]
        if amount<1.:
            restored=cv.GaussianBlur(restored,(0,0),5.*(1.-amount))
        target+=(restored-target)*(amount*coverage[start:])
    out[top:bottom]=np.rint(source).clip(0,255).astype('u1')
    out[1154:]=base
    r8quick._glasslip(i,out)
    return out
