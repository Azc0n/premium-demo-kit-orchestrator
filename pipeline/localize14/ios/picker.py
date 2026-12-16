"""Restore the two real iOS emoji-pack scrolls with native localized labels."""
from native import *
from locale_polish import sm
import numpy as np,cv2 as cv

# Active ranges of the three native picker gestures, in output frames.
SCROLLS=((171,226),(248,295),(645,707))

def row_holds(frames,start):
    # An animated emoji can keep moving while its row misses a refresh.
    # Track the rows as a group inside the scrolling area. A hold flanked
    # by moving rows and a catch-up step is distinct from a natural stop.
    shift=0 if start<500 else -136
    previous=None
    steps=[]
    for frame in frames:
        region=frame[396+shift:919+shift,85:665:2,1].copy()
        if previous is not None:
            search=cv.matchTemplate(previous,region[5:355],cv.TM_CCOEFF_NORMED)
            steps.append(int(search.argmax())-5)
        previous=region
    return [start+i for i in range(2,len(steps)-2) if steps[i]==0
            and min(steps[i-2:i]+steps[i+1:i+3])>=2
            and max(steps[i-1],steps[i+1])>=5]

def apply_labels(tile,local,delta):
    # The real native title is translucent. Lift only the glyphs from the
    # localized rendering, including its antialiasing over the live gradient.
    for top,bottom,left,right in ((391,459,60,697),(587,631,110,648)):
        y=top-delta-372
        if y+bottom-top<=0:continue
        b=bottom-top
        trim=max(0,-y)
        src=local[top:bottom,left:right]
        out=tile[y+trim:y+b,left-34:right-34]
        if bottom==459:
            out[:]=src[trim:]
            continue
        # Interpolate between adjacent empty rows, preserving the live
        # wallpaper colour. Cover the English label before placing the
        # localized one, even if it is narrower than the source.
        a=src[:3].mean(0).astype('f')
        z=src[-3:].mean(0).astype('f')
        u=np.linspace(0.,1.,b,dtype='f')[:,None,None]
        matte=(1.-u)*a+u*z
        effect=np.clip((matte-src).mean(2)/np.maximum(20.,matte.mean(2)),0.,1.)[trim:]
        if trim:
            blank=out[-3:].mean(0)[None].astype('f')
        else:
            blank=(1.-u)*out[:3].mean(0)+u*out[-3:].mean(0)
        out[:]=np.clip(.5+blank*(1.-effect[:,:,None]),0,255).astype('uint8')

def replace(block,first,second,localized):
    # The underlying live recording has exactly the same pack positions
    # as the finished reference. Source this layer before tap overlays.
    from sources import pack_frames
    donor,motion=pack_frames(first,len(block))
    adjust=-136 if second else 0
    try:
        for i,(ref,f) in enumerate(zip(donor,block),first):
            if i==first:
                template=cv.cvtColor(ref[300+adjust:369+adjust,48:718],cv.COLOR_RGB2GRAY)
                area=cv.cvtColor(f[180+adjust:480+adjust],cv.COLOR_RGB2GRAY)
                _,score,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(area,template,cv.TM_CCOEFF_NORMED))
                dx,dy=x-48,y-120+adjust
                print('Pack tray registration',first,dx,dy,round(score,3),flush=True)
                if score<.62 or abs(dx)>25 or dy < -300 or dy>113:
                    raise ValueError('Unregistered localized emoji panel '+str((score,dx,dy)))
                # Keep a copy. A translated caption must not be read from
                # the destination after the first blend changes it.
                local=np.zeros((974,780,3),np.uint8)
                local[290:,34:722]=f[290+dy:974+dy,34+dx:722+dx]
                rows,cols=np.ogrid[372:972,34:722]
                dist=49.-np.hypot(np.maximum(0.,np.abs(cols-378)-296),np.maximum(0.,rows-925))
                alpha=np.float32(sm((dist-2.)/3.)*sm((972.-rows)/7.)*sm((344.-abs(cols-378))/5.))
            out=f[372+dy:972+dy,34+dx:722+dx]
            tile=ref[372+adjust:972+adjust,34:722]
            if localized and motion[i-first]<259:
                # Both native text labels move with the physical picker.
                # Match the underlying English title before replacing it,
                # including the partially visible row below the sticky rail.
                if i==first:tag=tile[218:253,260:424].copy()
                delta=motion[i-first]
                if delta<204:
                    top=max(0,218-delta-12)
                    area=tile[top:218-delta+47,260:424]
                    _,score,_,(_,y)=cv.minMaxLoc(cv.matchTemplate(area,tag,cv.TM_CCOEFF_NORMED))
                    if score>.8:delta=218-top-y
                apply_labels(tile,local,delta)
            t=np.float32(sm((i-first)/4.)*sm((first+len(block)-1-i)/5.))
            mask=alpha*t
            out[:]=cv.blendLinear(tile,out,mask,1.-mask)
            yield f
    finally:donor.close()

def restore(stream,localized=True):
    src=iter(stream)
    cursor=0
    for j,(start,end) in enumerate(((157,304),(630,713))):
        for _ in range(cursor,start):yield next(src)
        block=[next(src) for _ in range(start,end)]
        shift=-136 if j else 0
        def activity(f):
            crop=f[381+shift:931+shift:3,42:716:3]
            return cv.resize(cv.cvtColor(crop,cv.COLOR_RGB2GRAY),(70,56),interpolation=cv.INTER_AREA)
        preview=np.stack([activity(f) for f in block])
        dif=cv.absdiff(preview[1:],preview[:-1]).mean((1,2))
        ranges=[(647,699)] if j else [(175,219),(250,289)]
        missing=sum(int(np.sum(dif[x-start-1:y-start-1]<.14)) for x,y in ranges)
        if not missing:
            missing=sum(len(row_holds(block[x-start-1:y-start],x))
                        for x,y in SCROLLS if start<x<end)
        print('Pack scroll coalesced frames',start,missing,flush=True)
        if missing:yield from replace(block,start,bool(j),localized)
        else:yield from block
        cursor=end
    yield from src
