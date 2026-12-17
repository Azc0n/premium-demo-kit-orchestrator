"""Choose actual AVD presentations with two slots of lookahead.

SDK damage callbacks are irregular. Keep each callback over the whole period
it really occupied the display. A repeated, unchanged buffer can be passed
over only where another real one fits this time window. Preserve source order.
"""
import numpy as np

class Picker:
    def __init__(self,y,height,name=None,grid=()):
        self.name=name
        # Slots of scripted scrolls that keep one position per clip frame.
        self.grid={slot for start,end in grid for slot in range(start,end+1)}
        self.top=y
        self.view=slice(y+12,y+height-5,6)
        self.samples=[]
        self.last=None
        self.position=-1
        self.group=-1
        self.previous=-1
        self.log=[]

    def push(self,t,record):
        a=np.frombuffer(record[2],'u1').reshape(1748,804,3)[self.view,3::6,:].astype('i2')
        if self.last is None:
            moved=True
        elif self.name=='ai_compose' and (21<t<192 or 497<t<655):
            # During typing a numeral, caret or letter can change while
            # the rest of the viewport holds. Prefer real display phases
            # where the chat, including its moving frog, has progressed.
            moved=np.abs(a[23:170]-self.last[23:170]).mean()>.20
        else:
            moved=np.count_nonzero(np.abs(a-self.last)>8)>=7
        if moved:
            self.group+=1
            self.last=a
        self.samples.append((t,self.group,record))

    def choose(self,slot,remain):
        # Compare distances from sample centres to actual display spans.
        # No extrapolated source, blended pose, or ordering reversal.
        # A newly opened sheet can briefly occupy the same frame twice.
        # Admit the next actual image only during continuous motion, using a
        # maximum 22 ms timing allowance. Stationary areas keep their length.
        active=len(self.log)>2 and self.log[-3][-1]!=self.log[-1][-1]
        tolerance=1.32 if active else .68
        repeat=2.35 if active else .40
        left=slot-(.99 if active else .37)
        while len(self.samples)>1 and self.samples[1][0]<left:self.samples.pop(0)
        prev={self.position:(0.,self.previous,None)}
        for index in range(slot,slot+min(3,remain)):
            centre=index+.31
            cand={}
            for j,(t,group,record) in enumerate(self.samples):
                until=self.samples[j+1][0] if j<len(self.samples)-1 else float('inf')
                late=max(t-centre,centre-until,0.)
                if late>tolerance:continue
                best=None
                for seq,(cost,old,first) in prev.items():
                    if record[0]<seq:continue
                    loss=cost+late*late+.012*min(1.,abs(t-centre))+repeat*(group==old)+.05*(record[0]==seq)
                    if best is None or loss<best[0]:best=(loss,group,first or (t,group,record))
                if best:cand[record[0]]=best
            if not cand:break
            prev=cand
        first=min(prev.values(),key=lambda x:x[0])[2]
        if first is None:first=self.samples[-1]
        if slot in self.grid:
            # The list moves on just past the middle of a slot. Whatever is
            # displayed at its centre shows exactly this slot's position.
            shown=[s for s in self.samples if s[0]<=slot+.31 and s[2][0]>=self.position]
            first=shown[-1] if shown else first
        if self.name=="effects" and 391<=slot<=404:
            from effect_sampling import nearest
            first=nearest(self,slot,first)
        t,group,record=first
        assert record[0]>=self.position
        self.previous=group
        self.position=record[0]
        self.log.append([slot,record[0],round(t-slot,4),group])
        return record
