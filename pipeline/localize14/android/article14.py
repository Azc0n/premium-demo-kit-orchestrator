"""Apply R13's curved glass reveal to the exact localized photo and table."""
import numpy as np,cv2 as cv
from functools import lru_cache
import r8article as lens
from android_ink import protect

# Scroll speed of the paired iOS take, sampled on its reel. Only its shape is used.
# The scale follows the document's own length, which depends on the translation.
PACE=((300,0.),(306,.1),(320,4.6),(340,10.3),(360,14.6),(380,17.9),(400,19.7),(420,20.6),(440,20.7),
      (470,19.4),(500,17.5),(530,14.9),(560,12.4),(590,10.),(620,7.4),(650,5.2),(680,3.1),(698,1.4),(709,0.))
START=300
END=709

@lru_cache(1)
def journey():
    """Share of the document already scrolled at each frame, without a stop for either insertion."""
    at,speed=np.array(PACE).T
    grid=np.arange(START,END+1)
    # A monotone cubic keeps the speed itself smooth at the knots.
    slope=np.diff(speed)/np.diff(at)
    tangent=np.r_[slope[0],[0. if a*b<=0 else 2.*a*b/(a+b) for a,b in zip(slope,slope[1:])],slope[-1]]
    k=np.clip(np.searchsorted(at,grid,'right')-1,0,len(slope)-1)
    h=at[k+1]-at[k]
    t=(grid-at[k])/h
    v=((1+2*t)*(1-t)**2*speed[k]+t*(1-t)**2*h*tangent[k]+t*t*(3-2*t)*speed[k+1]+t*t*(t-1)*h*tangent[k+1])
    path=np.r_[0.,np.cumsum((v[1:]+v[:-1])/2.)]
    return path/path[-1]

def blocks(f):
    gray=cv.cvtColor(f,cv.COLOR_RGB2GRAY)
    solid=cv.morphologyEx(np.uint8(gray<250),cv.MORPH_CLOSE,np.ones((3,3),'u1'))
    return [(int(x),int(y),int(w),int(h)) for x,y,w,h,n in cv.connectedComponentsWithStats(solid)[2][1:] if h>110 and w>580 and y>205]

def draw(e,i,f):
    if 32<=i<=97:
        if not hasattr(e,'composer_track'):e.composer_track=ComposerTrack(e)
        return e.composer_track.draw(i,protect(f, light=False))
    if 119<=i<138:return lens.enter(e,i)
    if START<=i<END:
        if not hasattr(e,'paper'):e.paper=LocalPaper(e)
        return e.paper.expose(i,f)
    if 719<=i<741:return lens.fix(e,i,f)
    if i<119 or i>=741:return protect(f, light=False)
    return f

class LocalPaper:
    """One page of the real native document, moved by a single scroll.

    The client lays out and inserts every block itself, but it scrolls three
    times: to the photograph, to the table and to the end. Photograph each
    paragraph once from this take and register it in document pixels. Row
    heights are measured, so the number of lines in a locale does not matter.
    """
    head=309                 # title and paragraph, before the photograph
    settled=360              # the photograph's section at rest, before the table
    start=405
    stop=685
    def __init__(self,e):
        self.top,self.bottom=lens.chrome()
        self.first=e.still(299).copy()
        self.end=e.still(self.stop).copy()
        lower,distance=self.film(e,self.start,self.stop)
        offset,photo=self.opening(e,lower)
        self.length=offset+distance
        # Press states belong to the two buttons which add the blocks.
        self.buttons=[next(t['x'] for t in e.taps if abs(t['t']-at)<.3)*780./402. for at in (5.04,6.117)]
        print('DOCUMENT',self.length,'photo',photo,'table',self.table,flush=True)

    @staticmethod
    def shift(prev,frame,rows,least=.80):
        """Upward travel of a strip of text between two exposures, clear of the bars and the caret."""
        g=cv.cvtColor(frame,cv.COLOR_RGB2GRAY)[241:964,39:733]
        strip=cv.cvtColor(prev,cv.COLOR_RGB2GRAY)[rows,39:733]
        _,score,_,(_,at)=cv.minMaxLoc(cv.matchTemplate(g,strip,cv.TM_CCOEFF_NORMED))
        step=rows.start-241-at
        # The client settles back by a few pixels after its first scroll.
        if score<least or step<-12:raise ValueError(('article registration',step,round(score,3)))
        return step

    def film(self,e,start,stop):
        """The document from the first table down, from one pass over the take."""
        full=[]
        y=0
        prev=None
        for j,f in enumerate(e.src.frames(e.geo.crop,start,stop-start+1)):
            if j%5:continue
            if prev is None:full.append((0,f.copy()))
            else:
                y+=self.shift(prev,f,slice(501,947))
                if y-full[-1][0]>=236 or j==stop-start:full.append((y,f.copy()))
            prev=f.copy()
        if len(full)<4 or y<575:raise ValueError(('article is too short',y))
        return self.join(full,1170+y),y

    @staticmethod
    def join(full,height):
        paper=np.empty((height,780,3),'u1')
        left=0
        # Cut each overlap at its least busy row. Never average text ink.
        # Width-wise colour distance also handles full-bleed photos.
        for i,(offset,frame) in enumerate(full):
            right=height
            if i+1<len(full):
                x,nxt=full[i+1]
                a=max(x+306,offset+452,left)
                b=min(offset+907,x+728)
                if a>=b:raise ValueError(('article overlap',offset,x))
                right=a+LocalPaper.quiet(frame[a-offset:b-offset],nxt[a-x:b-x])
            paper[left:right]=frame[left-offset:right-offset]
            left=right
        return paper

    @staticmethod
    def quiet(s,t):
        ink=255.-np.minimum(s,t).mean((1,2))
        mismatch=cv.absdiff(s,t).mean((1,2))
        cost=mismatch+ink*.028
        return int(np.argmin(cv.blur(np.float32(cost).reshape(-1,1),(1,9)).ravel()))

    def opening(self,e,lower):
        """Join title, photograph and its section above the filmed part. Returns its offset."""
        head=e.still(self.head)
        # The first scroll, then the insertion of the table.
        prev=None
        y=0
        shots={}
        for j,f in enumerate(e.src.frames(e.geo.crop,326,self.settled-326+1),326):
            if prev is not None and (j-326)%2:continue
            if prev is not None:y+=self.shift(prev,f,slice(501,947),.72)
            shots[j]=y
            if 'photo' not in shots and y>0:
                whole=[b for b in blocks(f) if b[2]>770 and 500<b[3]<575 and b[1]+b[3]<1020]
                if whole:shots['photo']=(y,f.copy(),whole[0])
            prev=f.copy()
        rest=prev
        settled=y
        if 'photo' not in shots:raise ValueError('No complete native photograph in the article')
        offset=settled+self.shift(rest,e.still(self.start),slice(640,947))
        at,shot,(x,row,w,h)=shots['photo']
        photo=(at+row,at+row+h)
        paper=np.full((offset+len(lower),780,3),255,'u1')
        paper[240:photo[0]]=head[240:photo[0]]
        paper[photo[0]:photo[1]]=shot[row:row+h]
        # Continue from the resting section, then from the filmed part, with
        # one cut in the widest blank row between the heading and the table.
        a=max(photo[1],settled+241)
        paper[photo[1]:settled+1000]=rest[photo[1]-settled:1000]
        self.table=self.find_table(lower,offset)
        b=self.table[0]
        lo=max(offset+262,a)
        hi=min(settled+985,b-4)
        if lo>=hi:raise ValueError(('article seam',lo,hi))
        cut=lo+self.quiet(rest[lo-settled:hi-settled],lower[lo-offset:hi-offset])
        paper[cut:]=lower[cut-offset:]
        self.photo=photo
        self.paper=paper
        return offset,photo

    @staticmethod
    def find_table(lower,offset):
        for x,y,w,h in blocks(lower[:1170]):
            if 689<w<720 and 200<h<620:return y+offset-1,y+offset+h+1,x-1,x+w+1
        raise ValueError('No complete native table in the article')

    def expose(self,i,f):
        where=float(self.length*journey()[i-START])
        left=int(where)
        frac=where-left
        frame=self.paper[left:left+1171]
        if len(frame)<1171:frame=np.concatenate((frame,frame[-1:]))
        # Content which the client has not inserted yet.
        hide=self.unborn(i,left)
        if hide:
            frame=frame.copy()
            for rows,shown in hide:frame[rows]=lens.blend(np.full_like(frame[rows],255),frame[rows],shown)
        if frac>.001:
            frame=cv.warpAffine(frame,np.float32([[1.,0.,0.],[0.,1.,-frac]]),(780,1171),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
        frame=frame[:1170].copy()
        self.reveal(i,frame,where)
        # The chrome is anchored to the real capture while the paper moves
        # beneath it. Preserve the original controls in the native coordinates.
        for band,weight in ((frame[:240],lens.smooth((226.-np.arange(240))/105.)),(frame[1002:],lens.smooth((np.arange(168)-5)/97.))):
            band[:]=lens.blend(band,lens.defocus(band,10.),np.float32(weight[:,None]))
        lens.panel(frame[:240],self.first[:240],self.top)
        lens.panel(frame[1028:],self.end[1028:],self.bottom)
        if i<self.start+15:
            # Press states of the opaque toolbar come from this very exposure.
            live=self.bottom*(1.-lens.curve((i-self.start)/15.))
            if i>=START+6:
                # The caret jumps through new headings and flashes the style
                # button, which nobody touches.
                near=np.abs(np.arange(780)-self.buttons[0 if i<352 else 1])
                live=live*np.clip((52.-near)/8.,0.,1.)
            frame[1028:]=lens.blend(frame[1028:],f[1028:],live)
        if i<START+6:
            # Only the caret differs. It blinks at the end of the paragraph.
            frame=lens.blend(f,frame,lens.curve((i-START)/6.))
        if i>701:
            v=lens.curve((END-i)/8.)
            # Only transition the stationary glass. Body glyphs remain a
            # single source throughout, including the first and last steps.
            for zone in (slice(None,224),slice(1024,None)):
                frame[zone]=lens.blend(f[zone],frame[zone],v)
        return frame

    def unborn(self,i,left):
        """White rows of the page, with the share already faded in."""
        def rows(top,bottom=1171):
            a,b=max(0,top-left),min(1171,bottom-left)
            return slice(a,b) if a<b else None
        marks=[]
        if i<330:marks.append((rows(*self.photo),0.))
        # The photograph's own section enters below it, under the toolbar.
        if i<336:marks.append((rows(self.photo[1],self.table[0]-2),lens.smooth((i-322.)/14.)))
        if i<400:marks.append((rows(self.table[0]-2,self.table[1]+2),0.))
        if i<415:marks.append((rows(self.table[1]+2),lens.smooth((i-401.)/14.)))
        return [(r,float(s)) for r,s in marks if r is not None and s<1.]

    def reveal(self,i,frame,where):
        """Both objects leave their own toolbar button through the approved lens and join the moving page."""
        if 302<=i<330:
            t=i-302
            a,b=self.photo
            z=lens.curve((t-9.)/19.)
            end=(a+b)/2.-where
            target=(1.-z)*np.interp(t,[0,6,12,19,28],[1112,1007,936,875,790])+z*end
            height=b-a
            lens.unfold(frame,t,[0,3,7,12,18,23,26,28],
                [45,111,213,383,587,714,765,780],[44,110,203,337,473,529,544,height],
                [585,566,498,439,402,393,390,390],[target]*8,[22,56,105,153,114,61,23,0],self.paper[a:b],(10,28,-24),28)
        elif 366<=i<400:
            t=i-366
            a,b,l,r=self.table
            z=lens.curve((t-10.)/24.)
            end=(a+b)/2.-where
            target=(1.-z)*np.interp(t,[0,9,16,25],[1110,930,872,830])+z*end
            height,width=b-a,r-l
            lens.unfold(frame,t,[0,3,7,12,18,24,29,34],
                [40,113,245,396,565,658,693,width],np.array([40,118,203,253,276,282,282,282])*height/282.,
                [428,427,424,417,405,397,391,(l+r)/2.],[target]*8,[20,54,94,110,72,34,24,19],self.paper[a:b,l:r],(14,135,-7),34)

class ComposerTrack:
    """A translated paragraph can require more lines than the reference.
    Register the moving lower edge on this take before applying its spring.
    """
    def __init__(self,e):
        raw=[]
        for frame in e.src.frames(e.geo.crop,32,66):
            # Native lower bubble has opaque white material. The translucent
            # editor at the bottom of the chat is several shades darker.
            # Incoming bubbles remain on the left on this Android build,
            # even in RTL. Sample the broad opaque area above their tail.
            xs=np.s_[98:143]
            ends=np.flatnonzero((frame[277:1090,xs].max(2)>251).sum(1)>33)
            raw.append(277+int(ends[-1]) if len(ends) else 0)
        raw=np.array(raw,dtype='f')
        # A clipped or unavailable witness must never move a different view.
        if min(raw)<401 or max(raw)-min(raw)<122 or max(np.abs(np.diff(raw)))>50.:
            print('COMPOSER NO WITNESS',raw[::5].tolist(),flush=True)
            self.delta=None
            return
        smoothed=np.convolve(np.pad(raw,(6,6),mode='edge'),cv.getGaussianKernel(13,1.69)[:,0],mode='valid')
        self.delta=smoothed-raw
        top,x=np.mgrid[:1170,:780]
        self.y=top.astype('f')
        self.x=x.astype('f')
        side=np.clip(np.minimum((x-85.)/18.,(690.-x)/20.),0,1)
        self.strength=(np.clip((top-205.)/24.,0,1)*np.clip((1150.-top)/45.,0,1)*(1.-np.clip((top-1023.)/32.,0,1)*(1-side))).astype('f')
        print('COMPOSER',raw[0],raw[-1],np.max(np.abs(self.delta)),flush=True)
    def draw(self,i,f):
        if self.delta is None:return f
        dy=float(self.delta[i-32])
        if abs(dy)<.015:return f
        return cv.remap(f,self.x,self.y-dy*self.strength,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
