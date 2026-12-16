"""Track the two native zooms and run tabular counters on the download curves."""
from bisect import bisect_right
import numpy as np
from wheel import phase
from counters8 import ZIP_IN, ZIP_OUT, PDF_IN, PDF_OUT, origin

# Values sampled on the original download curves. For the iOS documents
# skip the network's hold records and interpolate the actual progress marks.
CURVES={
 (True,'zip'): [(41,0),(50,29),(62,109),(73,275),(85,448),(96,609),(108,781),
                (119,954),(130,1132),(142,1339),(153,1644),(164,1851),(175,2062),
                (187,2365),(198,2575),(210,2878),(221,3089),(233,3396),(244,3699),(255,3993.6)],
 (False,'zip'):[(32,0),(39,79),(44,146),(49,213),(54,280),(59,349),(64,422),
                (69,487),(74,552),(79,622),(84,692),(89,762),(94,831),(99,897),
                (104,943),(109,988),(114,1126),(119,1249),(124,1362),(139,1618),
                (154,1946),(169,2284),(184,2591),(199,2847),(214,3174),(229,3553),
                (234,3717),(239,3881),(242,3993.6)],
 (True,'pdf'): [(164,0),(174,8.5),(184,49.8),(194,93),(205,141.5),(218,194),
                (230,245),(242,296),(254,347.1)],
 (False,'pdf'):[(152,0),(160,20.6),(168,63.6),(174,84),(180,104.9),(191,147.3),
                (210,232.1),(227,295),(236,338.5),(239,347.1)],
 (True,'vid'): [(308,0),(313,111),(319,205),(325,299),(331,410),(337,507),(343,604),
                (349,706),(355,805),(361,900),(367,998),(370,1048),(390,1331),(410,1670),
                (430,2040),(450,2426),(464,2765),(475,2969),(479,3130),(482,3276.8)],
 (False,'vid'):[(306,0),(313,121.6),(319,205.7),(323,289),(331,371),(338,534),
                 (342,616),(348,697.5),(354,779.4),(357,860.8),(366,942),(370,1044),
                 (380,1229),(400,1607),(420,1966),(440,2325),(464,2847),(475,3103),(479,3276.8)]
}

class Counter:
    def __init__(self, wheel, kind):
        self.font=wheel
        ios=wheel.ios
        self.ios=ios
        self.kind=kind
        pdf=kind=='pdf'
        video=kind=='vid'
        total='347.1 MB' if pdf else ('3.2 GB' if ios else '3.20 GB') if video else ('3.9 GB' if ios else '3.90 GB')
        ext='' if ios or video else ('PDF' if pdf else 'ZIP')
        static=wheel.label(*total.split(),ext=ext)
        ticks,data=map(np.array,zip(*CURVES[ios,kind]))
        self.start=int(ticks[0])
        self.stop=int(ticks[-1])
        self.keys=[self.start-1 if video else self.start-3]
        self.labels=[static]
        # Keep readings sharp for 1-2 frames between successive rolling
        # changes. Smaller fractions keep moving after switching to GB.
        initial=self.start+(7 if video else 4)
        active=np.rint(np.linspace(initial,self.stop,1+round((self.stop-initial)/7.))).astype(int).tolist()[:-1]
        for i in active+[self.stop]:
            value=np.interp(i,ticks,data)
            assert value>0
            if 993<value<1024:
                value=1024.
            if value<1024:
                amount=f'{value:.0f}' if ios and kind=='zip' else f'{value:.1f}'
                label=wheel.label(amount, 'MB', total)
            else:
                label=wheel.label(f'{value/1024.:.2f}', 'GB', total)
            self.keys.append(i)
            self.labels.append(label)
        if not video:
            self.keys.append(self.stop+5)
            self.labels.append(static)

    def put(self, layer, frame, x, cy, zoom, opacity=1.):
        idx=max(1,min(len(self.keys)-1,bisect_right(self.keys,frame)))
        first,last=self.keys[idx-1:idx+1]
        t=np.clip((frame-first)/float(last-first),0.,1.)
        return self.font.paint(layer,x,cy,zoom,*self.labels[idx-1:idx+1],t,opacity)

    def layout(self, i):
        pdf=self.kind=='pdf'
        if self.ios:
            if pdf:
                x=origin(i,PDF_IN,PDF_OUT,165,242)
                z=(x-316.)/56.
                return x-3,1551+5.5*z,1.+.185*z
            x=origin(i,ZIP_IN,ZIP_OUT,39,120)
            z=(x-222.)/34.
            return x-3,503+2.5*z,1.+.16*z
        if pdf:
            z=phase(i,164,182)*(1.-phase(i,244,259))
            return 211.+19.5*z,1042.-1.*z,1.+.102*z
        z=phase(i,40,56)*(1.-phase(i,117,129))
        return 147.+13.*z,306.+2.15*z,1.+.10*z

    def document(self, frame, i):
        begin,end=self.keys[0],self.keys[-1]
        if not begin<i<end+3:return
        if self.ios:
            # Stop before the recorded list starts moving at frame 261.
            if i>=261:return
            back,ink=254,np.array([152.,152.,152.])
        else:
            back,ink=255,np.array([151.,160.,169.])
        x,cy,zoom=self.layout(i)
        reach=(max(w for _,w in self.labels)+8.)*zoom
        half=self.font.cap*zoom*.87
        t,l=int(cy-half)-1,int(x)-5
        row=frame[t:int(cy+half)+2, l:int(x+reach)+5]
        mask=np.zeros(row.shape[:2],'f')
        self.put(mask,i,x-l,cy-t,zoom)
        # Width is independent of the order of the digits. The native
        # cell, progress ring, and file name are never re-rendered.
        amount=np.clip(mask,0,1)
        filled=back+amount[...,None]*(ink-back)
        # Return to the captured static label before the list starts moving.
        if i>end:
            p=1.-phase(i,end,min(end+3,261))
            filled=filled*p+row*(1.-p)
        row[:]=np.rint(filled).clip(0,255)
