"""Register localized native profiles with the exact reviewed collection and status assets."""
from stage import *
import numpy as np,cv2 as cv
from functools import lru_cache
from importlib.util import spec_from_file_location,module_from_spec
import pattern,support
from edits import ease,lead,translate,mix

@lru_cache(1)
def assets():
    spec=spec_from_file_location('g13',PIPE/'review13/gifts/frames8.py')
    g=module_from_spec(spec)
    spec.loader.exec_module(g)
    g.CAPTURE=support.ROOT_SUPPORT
    g.r12.TAKE=support.ROOT_SUPPORT/'aligned/gifts'
    return g


def prepare_collections(e):
    # The selected All Gifts tab in the profile is the same label as the
    # collection rail. Keep its native glyphs and measure them before the
    # tap track is emitted so both passes use exactly the same centres.
    v=cv.VideoCapture(str(e.render),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    try:
        v.set(cv.CAP_PROP_POS_FRAMES,156)
        ok,grid=v.read()
    finally:
        v.release()
    if not ok:raise ValueError(('Gift collection anchor',e.code))
    field=grid[327:410,19:515].mean(2)
    regions=cv.connectedComponentsWithStats(np.uint8(field<233))[2][1:]
    tabs=[(x,y,w,h) for x,y,w,h,a in regions if w>94 and 20<h<62]
    if len(tabs)!=1:raise ValueError(('Gift collection title',e.code,tabs))
    x,y,w,h=tabs[0]
    tile=field[y+5:y+h-5,x+14:x+w-14]
    cols=np.flatnonzero((tile<177).any(axis=0))
    if not len(cols):raise ValueError(('Empty gift title',e.code))
    alpha=np.clip((219.-tile[:,cols[0]-2:cols[-1]+3])/192.,0.,1.)
    # Allow the native rail to use the gaps on either side of its
    # icons. Translate each icon and label as a single rigid unit.
    extra=max(0,alpha.shape[1]+34-174)
    if extra>78:raise ValueError(('Gift rail width',e.code,w))
    first,pepe,indigo=[round(extra*f) for f in (.8,.55,.3)]
    src=np.array([174,200,398,439,558,598,752])
    dst=src+[extra,first,first,pepe,pepe,indigo,indigo]
    xs=np.interp(np.arange(dst[0],dst[-1]),dst,src)
    xx,yy=np.meshgrid(xs.astype('f'),np.arange(54,dtype='f'))
    e.collection_rail=(alpha[...,None],dst[0],dst[-1],xx,yy)
    return 498+pepe,664+indigo

def rail_corners(row,rail,xx,yy):
    """Carry the moving AVD selection across the gaps at its original radius."""
    # Immediately inside the top edge, the 50px pill starts 16px from
    # its tangent. This scan line is clear of animated icons and text.
    samples=row[3,159:].mean(axis=1)
    active=np.flatnonzero(samples<232)
    if active.size<100 or active[-1]-active[0]+1!=active.size:return
    edges=np.array([active[0]-16,active[-1]+16])+159
    left,right=np.interp(edges,xx[0],np.arange(xx.shape[1]))
    x=np.arange(xx.shape[1],dtype='f')
    dx=np.maximum(0.,np.maximum(left+25.-x,x-right+25.))
    cover=np.clip(25.5-np.hypot(dx,yy-26.5),0.,1.)
    base=row[0,0].astype('f')
    fill=np.median(row[4,edges[0]+25:edges[1]-25],axis=0)
    # Preserve the actual native artwork, including the fade and scale
    # of each title. Only the neutral backing changes in the two caps.
    weight=np.clip((rail.min(axis=2).astype('f')-190.)/16.,0.,1.)
    weight*=np.clip((14.-np.ptp(rail,axis=2))/8.,0.,1.)
    weight*=((np.abs(x-left)<26.)|(np.abs(x-right)<26.))
    weight*=np.clip((252.-rail.max(axis=2))/8.,0.,1.)
    back=base+(fill-base)*cover[...,None]
    rail[:]=np.uint8(.5+rail+(back-rail)*weight[...,None])

class Gift:
    def __init__(self,e):
        self.e=e
        e.prefetch([0,156,190,321,477,500,503,541,645,740,915,921,1085])
        g=assets()
        self.models=g.r12.Models()
        # The original AVD pass has the pre-upgrade ruby and every model
        # decoded from the first visible row, even on a cold tile cache.
        self.source_grid=type(e.src)(str(support.path('ruby')))
        self.grid_index=-1
        self.initial_grid=None
        self.tabs=g.Tabs(type(e.src),e.geo.crop)
        self.pages=type(e.src)(str(support.path('pages')))
        self.old=self.pages.frames(e.geo.crop,94,220)
        self.first=next(self.old)
        self.clock=e.still(921)[:77].copy()
        self.initial=e.still(0).copy()
        self.personal=e.still(740).copy()
        self.face=e.still(645).copy()
        self.grid=e.still(156).copy()
        self.tip=e.still(541).copy()
        # Pepe and Indigo are still loading on the AVD's first
        # exposure. Hold the first complete thumbnail until playback.
        self.loaded=self.pages.frame(e.geo.crop,110)[449:503,426:].copy()
        self.intro_x=self.title_right(self.initial,409,'light')+38
        self.bar_x=self.title_right(self.grid,136,'dark')+34
        self.owner_x=self.owner_center(e.still(321),e.rtl)
        self.status_x=self.title_right(self.face,444,'light')+36
        self.tab_anchor=self.find_tabs(self.tip)
        print("GIFT", self.intro_x,self.bar_x,self.owner_x,self.status_x,self.tab_anchor,flush=True)

    @classmethod
    def owner_center(cls,frame,rtl):
        if not rtl:
            return cls.title_right(frame,632,'blue')+30
        # The left holder is measured from the table divider, independently
        # of the name width. It has a 12 dp offset and a 20 dp drawable.
        # Look for the single vertical rule, ignoring text and particles.
        shade=np.percentile(frame[602:653,110:239].mean(2),85,axis=0)
        divider=110+int(np.argmin(shade))
        center=divider+round(22*780/402)
        portrait=frame[599:665,165:501]
        stats=cv.connectedComponentsWithStats(np.uint8(portrait.mean(2)<168))[2][1:]
        avatars=[165+x for x,y,w,h,n in stats if 40<=w<=52 and 40<=h<=52 and n>1000]
        if shade.min()>237 or len(avatars)!=1:
            raise ValueError('Cannot locate RTL gift owner divider and portrait')
        text=frame[610:650,center+20:avatars[0]-4].astype('i2')
        ink=(text[:,:,2]-text[:,:,0]>105)&(text[:,:,2]>186)
        if np.count_nonzero(ink)<55 or ink.shape[1]<55:
            raise ValueError('Missing native RTL owner name beside the status')
        return center

    @staticmethod
    def title_right(f,y,tone):
        # The real drawable's holder emits particles. Read the text's
        # terminal stroke instead of mapping an English width to its name.
        region=f[y-19:y+19,285:699].astype('i2')
        if tone=='dark':mask=region.max(2)<113
        elif tone=='blue':mask=(region[:,:,2]-region[:,:,0]>99)&(region[:,:,2]>186)
        else:mask=region.min(2)>232
        if tone=='blue':
            ends=[x+w for x,y,w,h,n in cv.connectedComponentsWithStats(np.uint8(mask))[2][1:] if n>=25 and h>=10]
            if ends:return min(686.,285.+float(max(ends)))
        cols=np.flatnonzero(mask.sum(0)>=5)
        return min(686.,285.+float(cols[-1])) if len(cols) else 469.

    def intro(self,i,f):
        m=self.models
        y=assets().r12.Y[min(28,max(0,i-31))]
        if 31<=i<=61:
            # AVD captures can differ by a vsync at the start of scrolling.
            # Follow the native baseline, especially when the profile folds.
            top=int(y)-51
            patch=f[top:top+103,251:440]
            light=patch.min(2)>228
            dark=patch.max(2)<111
            areas=[]
            for mask in (light,dark):
                for x,t,w,h,n in cv.connectedComponentsWithStats(np.uint8(mask))[2][1:]:
                    if 18<=h<=37 and n>94 and 8<=w<=39 and abs(t+h/2.-51)<35:
                        areas.append(t+h/2.)
            if areas:y=float(top+np.median(areas))
        p=max(0.,min(1.,(409.-y)/273.))
        x=self.intro_x*(1.-p)+self.bar_x*p
        light=1.-.20*lead((i-163.)/27.)
        edge=None
        if i>=164:
            # Android positions the received sheet from the translated
            # table height. Clip Ruby at its actual moving top edge.
            band=np.median(f[:224,140:218],axis=1)
            delta=np.abs(np.diff(band,axis=0)).mean(axis=1)
            k=5+int(np.argmax(delta[5:215]))
            edge=k+1 if delta[k]>6. else 0
        m.sticker(f,'ruby',i,x,y,54.-8.*p,light=light,below=edge)

    def owner(self,i,f):
        # During dismissal the entire sheet already moves as one layer.
        self.models.swap(f,'ruby','king',(i-399.)/10.,self.owner_x,632.,42.,i,i-406,
                         opacity=ease((i-244.)/9.),particles=i>=406)

    @staticmethod
    def find_tabs(f):
        white=(f[537:1057,635:711].min(2)>247).mean(1)
        bands=np.flatnonzero(white>.901)
        blocks=[q for q in np.split(bands,np.flatnonzero(np.diff(bands)>1)+1) if 58<=len(q)<=75]
        if not blocks:return None
        top=537+round(float(blocks[-1].mean()))-18
        text=(f[top:top+37,43:650].mean(2)<195).sum(0)>3
        xs=np.flatnonzero(text)
        return (top,43+int(xs[-1])) if len(xs) else None

    @staticmethod
    def grid_y(frame):
        band=frame[406:1170,297:485].astype('i2')
        r,g,b=band.transpose(2,0,1)
        lines=np.flatnonzero(((r-g>25)&(b-g>29)&(r>60)).sum(1)>104)
        return 406+int(lines[0]) if len(lines) else None

    def tiles(self,i,f):
        if self.grid_index!=i:
            self.grid_pass=self.source_grid.frames(self.e.geo.crop,i,194-i)
        reference=next(self.grid_pass)
        self.grid_index=i+1
        if i==0:self.initial_grid=reference
        x=self.grid_y(f)
        y=self.grid_y(reference)
        if x is None or y is None or abs(x-y)>94:return
        a=max(0,x-5);b=max(0,y-5)
        h=min(1170-a,1170-b)
        if h<2:return
        # Keep the moving native sheet over the models once it opens.
        if i>163:
            exposed=np.flatnonzero((f[a:a+h,254:522].min(2)>226).sum(1)>244)
            if len(exposed):h=min(h,int(exposed[0]))
        if h<=0:return
        # Model fields carry no localized copy. Retain actual native captions
        # and date values. Only the graphics pass moves with the registered row.
        src=reference[b:b+h]
        dest=f[a:a+h]
        for lo,hi in ((20,261),(270,510),(519,760)):
            stop=min(h,474) if lo==270 and i>=119 else h
            dest[:stop,lo:hi]=src[:stop,lo:hi]

    def appearance(self,i,plate):
        # Add only the two remaining brand tabs. Their mark, text and
        # alignment are photographed from the native client, like Review 13.
        box=self.find_tabs(plate)
        if box and self.tab_anchor:
            top=box[0]
            x=self.tab_anchor[1]+23
            for glyph in (self.tabs.pepe,self.tabs.cap):
                if x>=748:break
                width=min(glyph.shape[1],748-x)
                dst=plate[top:top+37,x:x+width]
                # Horizontal tabs scroll. Feather the trailing partial label
                # at the real rounded viewport rather than squeezing a name.
                if dst.mean()>240:
                    a=np.clip((747.-np.arange(x,x+width))/16.,0.,1.)[None,:,None]
                    dst[:]=np.uint8(dst+(np.minimum(dst,glyph[:,:width]).astype('f')-dst)*a+.5)
                x+=glyph.shape[1]+9
        center=self.status_x
        m=self.models
        if i<603:m.swap(plate,'king','cap',(i-543.)/13.,center,444.,58.,i-476,i-542)
        else:m.swap(plate,'cap','pepe',(i-603.)/13.,center,444.,58.,i-542,i-602)
        return plate

    def page(self,i):
        e=self.e
        sheet=(self.first if i<=711 else next(self.old)).copy()
        # Preserve the translated profile header and Gifts tab. All the
        # panels below it are genuine AVD collection switches.
        sheet[:436]=self.personal[:436]
        sheet[:77]=self.clock
        row=sheet[449:503]
        if i<727:row[:,426:]=self.loaded
        alpha,start,end,xx,yy=e.collection_rail
        rail=cv.remap(row,xx,yy,cv.INTER_LINEAR)
        if start>174:rail_corners(row,rail,xx,yy)
        row[:]=row[0,0]
        row[:,start:end]=rail
        h,w=alpha.shape[:2]
        y=(len(row)-h)//2
        x=(start-w)//2
        dest=row[y:y+h,x:x+w]
        dest[:]=np.uint8(.5+dest+(128.-dest.astype('f'))*alpha)
        return sheet

    def slide(self,ground,top,u):
        edge=780*(1.-lead(u))
        x=np.arange(780,dtype='f')
        shade=1.-.11*ease(u/.11)*np.exp(np.minimum(0.,x-edge)/27.)
        front=translate(top,x=edge)
        a=np.clip(edge-x,0.,1.)[None,:,None]
        return np.uint8(.5+front+(ground*shade[None,:,None]-front)*a)

    def prepare_reel(self):
        # On a busy device native sheet settling and the upgrade response
        # may start a few ticks later than the scripted tap. Find the first
        # actual horizontal motion from the model area alone. Carry that
        # integer offset all the way through the reveal. Reading one
        # contiguous run preserves every intervening frame, including the
        # language-specific changing captions and passing confetti.
        e = self.e
        seq = e.src.frames(e.geo.crop, 231, 23)
        previous = None
        onset = None
        for i, frame in enumerate(seq, 231):
            tile = cv.resize(frame[155:335, 160:620], (80,31), interpolation=cv.INTER_AREA)
            if previous is not None and cv.absdiff(tile, previous).mean() > 13:
                onset = i
                break
            previous = tile
        if onset is None or onset < 237:
            raise ValueError(('upgrade onset', e.code, onset))
        self.shift = max(0, onset-241)
        self.plate = e.still(190+self.shift)
        self.motion = e.src.frames(e.geo.crop, 190+self.shift, 288-self.shift) if self.shift else None
        print('GIFT native reveal', e.code, onset, self.shift, flush=True)

    def draw(self,i,f):
        e=self.e
        travel=[(30,83),(501,541),(925,963),(1020,1085)]
        if 164<=i<493:
            if not hasattr(self, 'shift'):
                self.prepare_reel()
            if 190<=i and self.motion is not None:
                if i+self.shift<478:
                    f=next(self.motion)
                    if i+self.shift==477:
                        self.motion.close()
                else:
                    f=e.still(477).copy()
        if i<205:
            from glide14 import register
            if i<=163:
                self.tiles(i,f)
                self.intro(i,f)
                if i==163:self.pre=f.copy()
                return register(e,i,f,travel)
            if i<190 and hasattr(self,'pre'):
                # Use this locale's complete native white-Papakha page.
                # A shorter caption changes the upper edge of the sheet.
                plate=self.plate
                rows=np.flatnonzero((plate.min(2)>247).sum(1)>674)
                rows=rows[rows>76]
                if len(rows):
                    origin=float(rows[0]-1)
                    p=lead((i-163.)/27.)
                    top=1170.-(1170.-origin)*p
                    ground=cv.convertScaleAbs(self.pre,alpha=1.-.20*p)
                    front=translate(plate,y=top-origin)
                    yy,xx=np.ogrid[:1170,:780]
                    radius=np.maximum(0.,30.-np.minimum(xx,779-xx))
                    mask=np.clip(yy-top-30.+np.sqrt(900.-radius**2)+1.,0.,1.)[...,None]
                    return np.uint8(.5+ground+(front.astype('f')-ground)*mask)
            self.intro(i,f)
            return f
        if 245<=i<=464:
            if i<394:pattern.lock(f,ease((i-246.)/13.)*(1.-ease((i-370.)/24.)))
            self.owner(i,f)
            return f
        if 465<=i<503:
            p=ease((i-464.)/29.)
            travel=1085.*p
            edge=85.+travel
            q=ease((i-464.)/39.)
            # Register the real profile, its portrait, localized status
            # and collection strip on the review's 39-frame settle.
            base=self.appearance(i,e.still(503).copy())
            result=translate(base,y=19.*(1.-q))
            result[:85]=base[:85]
            n=min(1170,round(edge))
            light=1.-(1.-q)*.14-.08*np.exp((np.arange(n,dtype='f')-n)/23.)*(1.-ease((i-490.)/4.))
            result[:n]=np.uint8(.5+result[:n]*light[:,None,None])
            if i<493:
                sheet=e.still(477).copy() if i>=478 else f
                self.owner(i,sheet)
                front=translate(sheet,y=travel)
                yy,xx=np.ogrid[:1170,:780]
                radius=np.maximum(0.,37.-np.minimum(xx,779-xx))
                a=np.clip(yy-edge-37.+np.sqrt(1369.-radius**2)+.5,0.,1.)[...,None]
                result=np.uint8(.5+result+(front.astype('f')-result)*a)
            if i<471:result[:85]=mix(f[:85],result[:85],ease((i-464.)/7.))
            return result
        if 503<=i<=690:
            from glide14 import register
            return register(e,i,self.appearance(i,f if i<=645 else self.face.copy()),travel)
        if 691<=i<892:
            plate=self.page(i)
            if i>=715:return plate
            return self.slide(self.appearance(i,self.face.copy()),plate,(i-690.)/25.)
        if 892<=i<915:
            plate=self.page(i)
            return self.slide(plate,e.still(915),(i-891.)/24.)
        if 915<=i<1086:
            from glide14 import register
            return register(e,i,f,travel)
        if i>=1086:
            if self.initial_grid is not None:
                x=self.grid_y(self.initial)
                y=self.grid_y(self.initial_grid)
                if x is not None and y is not None and x==y:self.initial[x:]=self.initial_grid[y:]
            p=lead((i-1085.)/43.)
            edge=780.*p
            anchor=translate(self.initial,x=-780*(1-p)*.184)
            x=self.intro_x-(1.-p)*780.*.184
            if x-32.<edge:
                self.models.sticker(anchor,'ruby',i-1139,x,409.,54.,light=1.-.165*(1.-p),right=edge)
            front=translate(e.still(1085),x=edge)
            a=np.clip(np.arange(780,dtype='f')-edge+.5,0.,1.)[None,:,None]
            return np.uint8(.5+anchor+(front.astype('f')-anchor)*a)
        return f
