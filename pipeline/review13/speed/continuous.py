"""Render three download counters on independent, continuous type wheels."""
from pathlib import Path
import sys
import math
import numpy as np
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'pipeline/review12/speed'))
import render12,plate
from motion import Counter,CURVES
from wheel import phase,ease

class Rolling(Counter):
    def __init__(self,font,kind):
        super().__init__(font,kind)
        self.times,self.sizes=map(np.array,zip(*CURVES[self.ios,kind]))
        self.total='347.1 MB' if kind=='pdf' else ('3.2 GB' if self.ios else '3.20 GB') if kind=='vid' else ('3.9 GB' if self.ios else '3.90 GB')
        self.first=self.keys[1]
        # Re-layout at a change of magnitude. Boundaries are fractional
        # exposures on the same byte curve as the native progress indicators.
        self.sections=[float(self.first)]
        for boundary in (10,100,1024):
            if self.sizes[-1]>boundary:
                at=float(np.interp(boundary,self.sizes,self.times))
                if at>self.first+4:self.sections.append(at)
        self.sections.append(float(self.stop))
        self.rows=[]
        for low,high in zip(self.sections,self.sections[1:]):
            mid=np.interp((low+high)*.5,self.times,self.sizes)
            gb=mid>=1024
            precision=2 if gb else 0 if self.ios and kind=='zip' else 1
            scale=10**precision/(1024 if gb else 1)
            text=f'{mid/(1024 if gb else 1):.{precision}f}'
            template=font.label(text,'GB' if gb else 'MB',self.total)
            slots=['v'+str(j) for j,c in enumerate(text) if c.isdigit()]
            self.rows.append((low,high,template,scale,slots))
        self.labels.extend(r[2] for r in self.rows)

    def exposure(self,row,t):
        lo,hi,label,scale,slots=row
        t=np.clip(t,lo,hi)
        layers={}
        for rank,key in enumerate(reversed(slots)):
            # Each decimal position samples its own value clock. A slow
            # carry rolls around its actual crossing. For the fast wheels
            # limit the temporal frequency, skipping intermediate digits
            # instead of aliasing several complete turns into one frame.
            period=(4.63,6.13,8.47,10.8)[rank]
            count=max(1,round((hi-lo)/period))
            step=(hi-lo)/count
            tick=min(count-1,max(0,int((t-lo)/step)))
            left=lo+tick*step
            def reading(time):
                a=np.interp(time,self.times,self.sizes)*scale
                # Match the device's rounded reading at the exact entry
                # and exit poses (e.g. 12.89 MB enters on 13, not 12).
                return min(10**len(slots)-1.,a+.5)/10**rank
            a,b=reading(left),reading(left+step)
            pos=reading(t)
            if rank>0 and (reading(hi)-reading(lo))/count<1.6:
                # Bound the carry window by the actual preceding value.
                # In particular the painted digit must be identical on
                # either side of a unit boundary, even at peak throughput.
                old=int(pos)
                target=old+1
                center=np.interp((target*10**rank-.5)/scale,self.sizes,self.times)
                prev=np.interp((old*10**rank-.5)/scale,self.sizes,self.times)
                w=min(period,max(.001,center-prev))
                p=phase(t,center-w,center) if target<=reading(hi) else 0.
            else:
                old,target=int(a),int(b)
                if target%10==old%10 and tick<count-1:
                    target+=1
                if tick and int(reading(left-step))%10==old%10:old+=1
                frac=(t-left)/step
                # Non-zero velocity across the slot seam keeps the units
                # moving on every refresh without pulsing the baseline.
                p=frac-.048*math.sin(frac*2.*math.pi)
            layers[key]=(str(old%10),str(target%10),p)
        return layers

    def put(self,layer,t,x,y,z,opacity=1.):
        if t<self.first or t>=self.stop:
            return super().put(layer,t,x,y,z,opacity)
        row=self.rows[np.searchsorted(self.sections,t,side='right')-1]
        start,end,template,scale,slots=row
        cap=z*self.font.cap
        gate=ease((.8*cap-np.abs(np.arange(layer.shape[0])+.5-y))/(.30*cap))
        # Snapshot the first/last rolling frame for the native cell's
        # entrance and collapse. The two layouts share a single baseline.
        active=[(row,1.,0.)]
        for idx,k in enumerate(self.sections[1:-1]):
            if abs(t-k)<3.:
                u=phase(t,k-3.,k+3.)
                active=[(self.rows[idx],1.-u,-u),(self.rows[idx+1],u,1.-u)]
        # Keep one copy of the fixed total during a carry. New and
        # outgoing values use disjoint vertical slots, never two superposed
        # strings. The baseline is stationary across the change of unit.
        def layout(unit):
            label=unit[2]
            return label[0]
        if len(active)==2:
            # Keep the fastest transition off the clock's baseline.
            gate*=ease((.73*cap-np.abs(np.arange(layer.shape[0])+.5-y))/(.18*cap))
            before,after=[layout(entry[0]) for entry in active]
            q=active[1][1]
            for key in before:
                if not (key.startswith('s') or key=='vunit'):continue
                g,x0=before[key]
                h,x1=after[key]
                xx=x+z*(x0+(x1-x0)*q)
                if g==h:self.font.place(layer,g,xx,y,z,opacity)
                else:
                    for char,v in ((g,q),(h,q-1.)):
                        self.font.place(layer,char,xx,y-v*cap*1.22,z,opacity*(1.-abs(v)**3),gate)
        w=0.
        for unit,gain,dy in active:
            if gain<=.00001:continue
            label=unit[2]
            phases=self.exposure(unit,t)
            cells,width=label
            w+=width*gain
            plane=layer
            travel=1.13*dy
            gain=1.-abs(dy)**2.7
            for key,(glyph,dx) in cells.items():
                if len(active)>1 and (key.startswith('s') or key=='vunit'):continue
                if key in phases and len(active)>1:
                    # One consistent slot per position while the separator
                    # moves. Preserve a sharp width at the unit crossover.
                    a,b,p=phases[key]
                    v=abs(dy)
                    p=p+(round(p)-p)*phase(v,.02,.34)
                    phases[key]=(a,b,p)
                if key in phases:
                    a,b,p=phases[key]
                    for digit,v in ((a,p),(b,p-1)):
                        self.font.place(plane,digit,x+dx*z,y+cap*(travel-v*1.19),z,gain*opacity*(1.-abs(v)**3),gate)
                else:
                    self.font.place(plane,glyph,x+dx*z,y+cap*travel,z,opacity*gain,gate)
        return w*z

if __name__=='__main__':
    render12.Counter=plate.Counter=Rolling
    render12.FINAL=ROOT/'.local/create13/edits'
    for platform in sys.argv[1:] or ('Android','iOS'):render12.master(platform)
