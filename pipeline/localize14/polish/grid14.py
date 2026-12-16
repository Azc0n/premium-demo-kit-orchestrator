"""Recover absent emoji cells from the original Android Review 13 recording.
No labels, drops, or surfaces move between language versions. The source layer
ends immediately above the localized sticker heading. The current recording
retains the glass, the gesture, particles and sticker effects in front of it.
"""
from pathlib import Path
import cv2 as cv
import numpy as np
from overlay import soft

def samples():
    # Text-free original emoji cells and the selection poses of the bottle.
    with np.load(Path(__file__).with_name('assets')/'emoji-grid.npz',allow_pickle=False) as z:
        return dict(z)

def fit_thumb(f,tpl):
    corr=cv.matchTemplate(f[149:369,93:313],tpl,cv.TM_CCOEFF_NORMED)
    y,x=np.unravel_index(np.argmax(corr),corr.shape)
    return x+116,y+172,float(corr[y,x])

def bounds(f):
    block=f[130:690,231:572]
    white=(block.min(axis=2)>232)&(np.ptp(block,axis=2)<16)
    rows=np.sum(white,axis=1)>72
    a=np.flatnonzero(rows[:100])
    # Stop at a sustained gap. Other white rectangles lower in the frame
    # belong to the message context menu, never to this picker.
    lost=np.flatnonzero(np.convolve((~rows[180:]).astype('i'),np.ones(19,'i'),mode='valid')>16)
    bottom=310+int(lost[0])+2 if len(lost) else 652
    return (130+int(a[0]) if len(a) else 190,bottom)

def label(f):
    # A horizontal band of neutral grey letters on the white sticker sheet.
    rgb=f[254:635,240:645].astype('f')
    r,g,b=cv.split(rgb)
    mask=(r>78)&(r<170)&(np.abs(b-r)<21)&(np.abs(g-r)<13)
    q=mask.sum(1)
    mass=np.convolve(q,np.ones(26),'same')
    k=int(mass.argmax())
    return k+254,mass[k]

class Picker:
    def __init__(self,t,offset):
        self.center=279+offset
        data=samples()
        self.strip=data.pop('strip')
        self.poses={int(i):p for i,p in data.items() if i!='pill'}
        self.tpl=t.frame(157)[self.center-23:self.center+23,116:162].copy()
        if np.ptp(self.tpl)<108 or (self.tpl[:,:,2]<175).sum()<400:
            # A tiny loading glyph can already have full contrast.
            # Require a substantial gold area before using it as a template.
            # Preview uses the fully loaded native thumbs at frame 169.
            self.tpl=t.frame(169)[self.center-23:self.center+23,116:162].copy()
        if np.ptp(self.tpl)<108:raise ValueError('No first thumb in localized capsule')
        # Establish which cells were fetched on this particular AVD. Never
        # superimpose a second copy on a cell that is already available.
        live=np.zeros((7,8),'f')
        live[0,:7]=1.
        for i in (316,324,330,340,349,363,370):
            f=t.frame(i)
            for r,c in zip(*np.where(live<.64)):
                y,x=199+70*r,198+70*c
                u,v=y-150,x-145
                cell=self.strip[u-24:u+24,v-24:v+24]
                corr=cv.matchTemplate(f[y-42:y+42,x-42:x+42],cell,cv.TM_CCOEFF_NORMED)
                live[r,c]=max(live[r,c],corr.max())
        self.live=live>.59
        self.live[6,:]=live[6,:]>.48
        self.has_row=False
        self.motion={}
        self.opening={}
        self.selection=None
        times=[]
        positions=[]
        contact=[]
        capsule=[]
        # Prepass over the short intervals where the sheet actually moves.
        for i,f in enumerate(t.stream(266,423),266):
            if i<=351:
                _,b=bounds(f)
                k=np.clip((b-330.-offset)/(322.-offset),0.,1.)
                self.opening[i]=(k,min(b,652))
                if i>=318 and self.selection is None:
                    square=f[312:366,523:577]
                    n=((square[:,:,1]<243)&(square[:,:,1]>218)&(np.ptp(square,axis=2)<9)).sum()
                    if n>1150:self.selection=i
            if i>=387:
                x,y,score=fit_thumb(f,self.tpl)
                if score>.71 and 193<=x<=201 and y>=168 and y<212:
                    contact.append((i,0 if y>=197 else 200-y))
                if i<392:continue
                cy,n=label(f)
                if n>215 and 268<cy<618:times.append(i);positions.append(cy)
                corr=cv.matchTemplate(f[157:647,173:225],data['pill'],cv.TM_CCOEFF_NORMED)
                if corr.max()>.83:
                    self.has_row=True
                    capsule.append((i,578-int(corr.argmax())))
        # Once the sheet rests against its upper stop, the bottle and
        # particles can cover whole bands of the white paper. They must
        # never collapse the fallback grid a second time. A three-tick
        # hold distinguishes the full opening from a bright popup below.
        self.opened=next((i for i in range(274,350)
                          if all(self.opening[j][0]==1. for j in range(i,i+3))),352)
        stationary=[(i,y) for i,y in contact if y==0]
        start=stationary[-1][0] if stationary else 391
        # Ignore sticker artwork that happens to satisfy the grey test.
        anchors=[(i,max(0,823-y)) for i,y in zip(times,positions) if i>start and y<567]
        anchor=[]
        for i,dist in anchors:
            if dist>490 and not any(0<j-i<=3 and p>470 for j,p in anchors):continue
            if anchor and dist+12<anchor[-1][1]:continue
            anchor.append((i,dist))
        if len(capsule)>4:anchor=[(i,d) for i,d in capsule if i>start]
        if not anchor:raise ValueError(('Cannot locate localized sticker heading',t.code,start,anchors))
        anchors=anchor
        finish=next((i for i,d in anchors if d>522),anchors[-1][0])
        points=[(start,0)]+[(i,v) for i,v in contact if start<i<anchors[0][0]]
        points.extend((i,d) for i,d in anchors if i<finish)
        points.extend(((finish,541),(max(419,finish+1),541)))
        xp,yp=zip(*points)
        self.motion={i:int(round(np.interp(i,xp,yp))) for i in range(start,423)}
        self.start=start
        self.finish=finish
        self.selection=self.selection or 335
        self.native_eight=self.live[6].all() and self.has_row
        if self.native_eight:self.strip[504:]=251
        self.report='Restored %d unloaded emoji cells from Review 13. Native sticker heading tracked from %d to %d.'%(56-int(self.live.sum())+8*int(not self.native_eight)+7*int(not self.has_row),start,finish)
        for r,c in zip(*np.where(self.live)):
            y=14+r*70;x=18+c*70
            self.strip[y:y+70,x:x+70]=251
        if self.has_row:self.strip[574:]=251
        self.strip=self.strip.astype('f')-251.
        self.strip[np.abs(self.strip)<6.]=0.
    def thumb(self,i,f):
        if i<64 or i>625 or self.start+5<i<550:return
        x,y,score=fit_thumb(f,self.tpl)
        if score<.62 or not (109<x<224 and 158<=y<=327):return
        if i>=self.start and i<550 and (score<.70 or x<193 or x>201):return
        if i<=266 or i>=550:
            if abs(x-139)<=2 and abs(y-self.center)<=2:x,y=139,self.center
        elif i<352:
            p,_=self.opening[i]
            ex,ey=139.+59.*p,self.center-(self.center-199)*p
            if abs(x-ex)<4 and abs(y-ey)<4:x,y=ex,ey
        elif i<=self.start and abs(y-199)<4:x,y=198,199
        p=np.clip((x-139.)/59.,0.,1.)
        return x,y,77.-7.*p,soft((score-.62)/.17),160 if y<190 else 0
    def __call__(self,i,f):
        if self.live.all() and self.native_eight:return f
        if not 267<=i<=572:return f
        dy=0 if i<self.start else self.motion.get(i,541)
        if i<self.opened:
            p,b=self.opening[i]
            if b<=370:return f
            gain=soft((p-.13)/.73)
        else:p,b,gain=1.,652,1.
        if i>=548:
            if self.has_row:return f
            _,bottom=bounds(f)
            gain=soft((bottom-504.)/140.)*soft((572.-i)/10.)
            if gain<.01:return f
        offset=round((1.-p)*(self.center-199))-dy
        a=max(160,164+offset)
        b=min(b,790+offset if not self.has_row else 724+offset)
        if b<=a:return f
        rgb=f[a:b,163:723]
        raw=rgb.astype('f')
        r,g,blue=cv.split(raw)
        # Protect native overlaid effects, outlines and balloons. Reapply ink
        # behind the blue touch ring, matching the ring's recorded opacity.
        matte=soft((g-214.)/20.)*soft((16.-np.ptp(raw,axis=2))/10.)
        ring=(blue>g+5)&(g>r+5)&(blue>236)&(r>151)
        matte=np.maximum(matte,ring*(r/251.))
        # Stars and sparkles have opaque white interiors. Keep only whites
        # connected to the actual sheet, so art cannot show through the burst.
        if 324<i<463 and b-a>100:
            count,ids,stats,_=cv.connectedComponentsWithStats((matte>.26).astype('u1'))
            exposed=stats[:,4]>9400
            exposed[0]=False
            matte*=cv.GaussianBlur(exposed[ids].astype('f'),(3,3),.62)
        source=self.strip[a-offset-150:b-offset-150,18:578]
        if i>=self.selection and not self.live[2,5] and 305+offset>=a and 373+offset<=b:
            source=source.copy()
            d=i-self.selection
            pose=326 if d<18 else 326+min(28,d) if d<30 else 372
            source[305+offset-a:373+offset-a,353:421]=self.poses[pose].astype('f')-251.
        y=np.arange(a,b,dtype='f')[:,None]
        matte*=gain*soft((y-161.)/14.)
        if b>410 and i<405:matte*=soft((b-y)/55.)
        rgb[:]=np.rint(np.clip(raw+source*matte[...,None],0,255))
        return f
