"""Localize the Review 13 layer anchors. The underlying two screens are native frames."""
import os,sys,json,runpy
from pathlib import Path
import cv2 as cv,numpy as np
ROOT=Path(__file__).resolve().parents[3]
P=ROOT/'pipeline'
ASSETS=ROOT/'.local/review9/studio'
HERE=Path(__file__).resolve().parent
sys.path[:0]=list(map(str,[P/'review11/badge',P/'review9/studio',P/'review11/voice']))
from common import soft,blit
import voice3d,badge,flight8
from render import Join,artwork
from press import Press,TGS
from rlottie_python import LottieAnimation
Smile=runpy.run_path(str(P/'review12/smile/render.py'))['Smile']
def taps(platform,code,name):
    root=ROOT/'.local/locale14'/platform.lower()
    path=root/'raw'/code/name/'taps.json' if platform=='iOS' else root/'takes'/code/name/'out/touches.json'
    return json.loads(path.read_text())['taps']

def locate(frame,platform,header):
    """Find the title badge attached to the translated peer, excluding avatars."""
    r,g,b=frame.astype('f').transpose(2,0,1)
    ios=platform=='iOS'
    expected=(153 if ios else 137) if header else (642 if ios else 706)
    nominal=27 if ios else 24
    y,x=np.ogrid[:1170,:780]
    mask=(b-np.minimum(g,r)>69)&(b>156)&(abs(y-expected)<75)&(x>123)&(x<670)
    stats=cv.connectedComponentsWithStats(mask.astype('u1'))[2][1:]
    candidates=[]
    for l,t,w,h,a in stats:
        if not(17<=w<=36 and 17<=h<=36 and .24<a/(h*w)<.71):continue
        xx,yy=l+w/2,t+h/2
        score=abs(expected-yy)*.52+abs(h-nominal)+abs(w-nominal)+18*abs(a/(h*w)-.46)
        candidates.append((score,float(xx),float(yy),float(h)))
    if not candidates:raise RuntimeError(('no localized star',platform,header,expected))
    return min(candidates)[1:]
def interpolate_image(img,dx):
    return cv.warpAffine(img,np.float32([[1,0,dx],[0,1,0]]),(780,1170),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
def remove_star(img,point):
    x,y,h=point
    badge.remove(img,x,y,round(h/2)+3)
class Star:
    def __init__(self,platform,code,src):
        self.ios=platform=='iOS'
        self.start=(27,149) if self.ios else (86,186)
        root=Path(src.path).parents[2]
        self.chat=src.frame(None,0)
        if self.ios:
            self.list=src.frame(None,110)
        else:
            # Only the isolated pre-touch surface may be re-used as a
            # stationary plate. A finished frame can carry a faint early ring.
            from run import Source
            cut=root/'takes'/code/'profile_badge/out/profile_badge.android.en.cut.mov'
            bare=Source(cut)
            try:
                self.departure=bare.frame(None,86)
                self.list=bare.frame(None,166)
            finally:bare.close()
            if self.list.shape!=(1170,780,3):raise ValueError('unexpected Android cut dimensions')
        self.header=locate(self.chat,platform,True)
        self.row=locate(self.list,platform,False)
        self.oldrow=self.row
        if not self.ios and code in ('ar','fa','he'):
            # Telegram can resolve the RTL status icon against the time
            # instead of the user name. Keep the native double checks.
            text=self.list[686:727,201:627].max(axis=2)<128
            starts=np.flatnonzero(text.sum(0)>=2)
            if len(starts) and self.row[0]<200:
                self.row=(float(201+starts.min()-17),self.row[1],self.row[2])
        self.anchor=self.row
        self.paint=Join.__new__(Join)
        self.paint.art=[artwork(self.chat,self.header),artwork(self.list,self.oldrow)]
        self.data=dict(header=self.header,row=self.row,start=self.start)
        if not self.ios:self.data['touchLayer']='raw-cut-single-v1'
        print(self.data,flush=True)
        if any(np.any(~np.isfinite(item[-1])) for item in self.paint.art):raise ValueError(self.data)
        self.clean_chat=self.chat.copy()
        self.clean_list=self.list.copy()
        remove_star(self.clean_chat,self.header)
        self.strip_row(self.clean_list)
        self.status=104 if self.ios else 90
        if not self.ios:
            # Title and list receive one native blue, independent of the
            # purple gradient used in the chat itself.
            self.color(self.clean_list)
            self.color(self.list)
            from deliver import engine
            ringfile=root/'takes'/code/'profile_badge/out/touches.json'
            self.ring=engine.Overlay(engine.load_taps(str(ringfile),402),engine.RING,780/402,0,780,1170)
            sprite,x,y,_=self.paint.art[1]
            blue=np.float32((36.,151.,224.))
            sprite[:,:,:3]=sprite[:,:,3:]*blue
            self.paint.art[1]=(sprite,x,y,blue)
        self.fixed=self.clean_chat[:self.status].copy()
        a=1.-self.clean_list[:self.status].mean(2)/255.
        self.ink=np.clip(a*soft((a-.02)/.12),0,1)[...,None]
        self.static_chat=src.frame(None,self.start[0]) if self.ios else self.departure
        remove_star(self.static_chat,self.header)
        self.close=src.frame(None,200 if self.ios else 263)
        remove_star(self.close,self.header)
        self.name_tiles=None
        if code=='ru':self.fit_russian(root)
        for plate in (self.clean_chat,self.clean_list,self.static_chat,self.close):
            top=plate[:self.status]
            matte=cv.dilate(np.uint8(self.ink[:,:,0]>.02),np.ones((7,7),'u1'))
            for i in np.where(matte.any(1))[0]:
                x=np.where(matte[i])[0];good=np.where(~matte[i].astype(bool))[0]
                if good.size<2:continue
                for c in range(3):top[i,x,c]=np.rint(np.interp(x,good,top[i,good,c]))
        if not self.ios:
            # Bake the *very same last pose* into the hold. Previous native
            # captures may still have their independent 3D badge on screen.
            self.settled=self.composite_status(self.clean_list)
            self.paint(self.settled,ASSETS/'star',0,flight8.N[0],self.header,self.row)
            self.home=self.composite_status(self.close,255.)
            self.paint(self.home,ASSETS/'star',1,flight8.N[1],self.header,self.row)

    def fit_russian(self, root):
        """Fit this take's full name once, before either screen starts moving.

        Both list rows contain «Премиальный пользоват» at full opacity.
        The suffix «ель» is available in «Пр[е]миа[ль]ный» on that same
        baseline. Reuse its coverage and bearings rather than mixing fonts.
        """
        from deliver import engine
        row_box = (166, 625, 580, 663) if self.ios else (146, 692, 564, 731)
        head_box = (200, 134, 565, 177) if self.ios else (211, 120, 603, 161)
        l, t, r, b = row_box
        native = self.list[t:b, l:r].astype('f')
        ink = np.median(native[native.mean(2) < 38], axis=0)
        paper = np.median(native[:2], axis=(0, 1))
        coverage = np.clip(((paper-native)/(paper-ink)).mean(2), 0., 1.)
        columns = np.flatnonzero(coverage.max(0) > .38)
        runs = np.split(columns, np.where(np.diff(columns) > 1)[0]+1)
        # The two uprights of ы are separate components. Check the space
        # and the end of т so a changed take cannot silently corrupt a name.
        if (len(runs) < 22 or not 9 <= runs[12][0]-runs[11][-1] <= 16
                or not 12 <= len(runs[20]) <= 17
                or abs(runs[20][-1]+l-(549 if self.ios else 518)) > 2):
            raise ValueError('Unexpected Russian peer title in the badge take')
        def glyphs(a, b):
            return coverage[:, runs[a][0]-1:runs[b][-1]+2]
        alpha = np.hstack([glyphs(0, 20), glyphs(2, 2), glyphs(6, 7)])
        alpha = np.clip((alpha-.021)*1.04, 0., 1.)
        occupied = np.flatnonzero(alpha.max(1) > .1)
        alpha = alpha[occupied[0]-1:occupied[-1]+2]
        self.data['nativeTitle'] = 'Премиальный пользователь'
        self.name_tiles = {}
        def plate(frame, box, header, width, height):
            left, top, right, bottom = box
            glass = frame[top:bottom, left:right].astype('f')
            fg = np.median(glass[glass.mean(2) < 38], axis=0)
            v = np.linspace(0, 1, len(glass), dtype='f')[:, None, None]
            bg = glass[:3].mean(0)*(1.-v) + glass[-3:].mean(0)*v
            tile = cv.GaussianBlur(bg, (9, 1), 2.)
            matte = cv.resize(alpha, (width, height), interpolation=cv.INTER_LANCZOS4)
            # Keep the stems at the contrast of neighboring native text.
            smooth = cv.GaussianBlur(matte, (5, 5), .86)
            matte = np.clip(matte+.24*(matte-smooth), 0., 1.)
            x = (right-left-width)//2
            y = (bottom-top-height)//2
            target = tile[y:y+height, x:x+width]
            target += (fg-target)*matte[..., None]
            self.name_tiles[header] = (box, np.uint8(tile+.5))
        plate(self.list, row_box, False, 408, 31)
        # Use a chat exposure without the tap halo on the left of the title.
        plate(self.close, head_box, True, 358 if self.ios else 386, 28 if self.ios else 30)
        if self.ios:
            taps = root/'raw/ru/profile_badge/taps.json'
            self.title_ring = engine.Overlay(engine.load_taps(str(taps), 402),
                                             engine.RING, 780/402, 0, 780, 1170)
        else:
            self.title_ring = self.ring
        for surface in (self.clean_chat, self.static_chat, self.close):
            self.place_name(surface, True)
        self.place_name(self.clean_list, False)

    def place_name(self, frame, header, i=None):
        from deliver import engine
        (left, top, right, bottom), tile = self.name_tiles[header]
        target = frame[top:bottom, left:right]
        target[:] = tile
        # Reapply just the part of the native tap which intersects the name.
        for x, y, inner, outer, amount in self.title_ring.states.get(i, ()):
            engine.composite_ring(target, x-left, y-top, inner, outer, amount,
                                  self.title_ring.style.colour)

    def strip_row(self,img):
        if self.oldrow==self.row:
            remove_star(img,self.row)
            return
        cx,cy,k=self.oldrow
        x,y=int(cx),int(cy)
        tile=img[y-16:y+16,x-16:x+16]
        r,g,b=tile.astype('f').transpose(2,0,1)
        paper=np.full_like(tile,254)
        # Preserve green read receipts directly adjacent to the badge.
        blit(tile,paper,soft((b-g+1.)/5.)*soft((b-r+3.)/9.))
    def composite_status(self,frame,brightness=0.):
        out=frame.copy()
        top=out[:self.status]
        top[:]=np.uint8(.5+top*(1.-self.ink)+brightness*self.ink)
        return out
    def color(self,f):
        x,y,k=self.row
        for l,t,r,b in [(216,123,279,187),(501,123,564,187),(int(x)-16,int(y)-16,int(x)+17,int(y)+17)]:
            area=f[t:b,l:r]
            rr,g,bb=area.astype('f').transpose(2,0,1)
            m=soft((bb-g-50.)/68.)*soft((rr-g-10.)/45.)
            a=np.clip((bb-g)/120.,0.,1.)
            tint=255.-(255.-np.float32([36,151,224]))*a[...,None]
            blit(area,tint,m)
    def moving(self,i,f,way):
        if self.ios:
            start,end=((150,197) if way else (27,71))
        else:start,end=((187,219) if way else (88,123))
        t=max(0.,min(1.,(i-start)/(end-start)))
        # Integrated deceleration of the navigation controller.
        p=1.-(1.-t)**6*(1.+6.*t)
        shift=(1.-p if way else p)*780.
        if shift>.02 and shift<779.98:
            table=interpolate_image(self.clean_list,-.3*(780.-shift))
            card=interpolate_image(self.close if way else self.static_chat,shift)
            left=max(0,round(shift)-4)
            x=np.arange(left,780,dtype='f')[None,:]-shift
            y=np.arange(1170,dtype='f')[:,None]
            radius=(104 if self.ios else 54)*soft(shift/155.)
            d=np.where((x<radius)&(y<radius),radius-np.hypot(radius-x,radius-y),x)
            if left:table[:,:left]=np.uint8(.5+table[:,:left]*(1.-.032*(1.-shift/780.)))
            shadow=1.-(.032+.082*np.exp(np.minimum(d,0)/15.))*(1.-shift/780.)**.74*soft(shift/20.)
            table[:,left:]=np.uint8(.5+table[:,left:]*shadow[...,None])
            blit(table[:,left:],card[:,left:],soft((d+.6)/1.2))
            top=table[:self.status]
            white=0. if self.ios else 255.*(1.-soft((shift/780.-.12)/.61))
            top[:]=np.uint8(.5+top*(1.-self.ink)+white*self.ink)
            return table
        if shift>=779.98:
            if not self.ios or (not way and i<self.start[0]+44):return self.composite_status(self.clean_list)
            return self.composite_status(self.clean_list) if way else self.list_frame(f)
        if way and (i<end or not self.ios):return self.composite_status(self.close,0. if self.ios else 255.)
        if not way and not self.ios:return self.composite_status(self.static_chat,255.)
        out=f.copy()
        remove_star(out,self.header)
        return out
    def list_frame(self,f):
        out=f.copy()
        if not self.ios:self.color(out)
        self.strip_row(out)
        return out
    def __call__(self,i,f):
        if self.name_tiles:
            if i<=self.start[0] or i>=(197 if self.ios else 263):
                self.place_name(f,True,i)
            elif self.ios and 71<=i<149:
                self.place_name(f,False,i)
        for way,offset in enumerate(self.start):
            n=i-offset
            if not 0<=n<=flight8.N[way]:continue
            out=self.moving(i,f,way)
            phase=np.clip((n-3)/37. if way else n/12.,0.,1.)
            bend=(106. if way else 42.)*np.sin(phase*np.pi)**2
            height=100.*np.sin(np.clip((n-1)/34.,0.,1.)*np.pi)**2 if way else 0.
            header=(min(644.,self.header[0]+bend),self.header[1]+height,self.header[2])
            self.paint(out,ASSETS/'star',way,n,header,self.row)
            if not self.ios:self.ring.apply(i,out)
            elif self.name_tiles and 149<=i<=160:self.title_ring.apply(i,out)
            return out
        if not self.ios and 238<=i<263:
            out=self.home.copy()
            if i>=250:out[340:]=f[340:]
            return out
        if not self.ios and 144<i<186:
            out=self.settled.copy()
            self.ring.apply(i,out)
            return out
        return f
class Face:
    def __init__(self,platform,code,src):
        self.obj=Smile(platform)
        self.ios=platform=='iOS'
        self.obj.plate(src,src)
        self.obj.endplate=src.frame(None,130 if self.ios else 140)[self.obj.area].copy()
        # Interpolate the live glass only underneath the glyph.
        w=self.obj.r
        self.obj.clean=self.obj.startplate.copy()
        a=self.obj.clean
        t=np.linspace(0.,1.,62,dtype='f')[None,:,None]
        q=29 if self.ios else 31
        a[31:91,w-31:w+31]=np.uint8(.5+a[31:91,w-32:w-31]*(1-t)+a[31:91,w+31:w+32]*t)
        if not self.ios:
            neutral=src.frame(None,0)[self.obj.area]
            y,x=np.ogrid[-61:61,-w:w]
            blit(self.obj.endplate,neutral,soft((31.-np.hypot(x,y))/6.))
        self.src=src
        self.data=dict(origin=[self.obj.cx,self.obj.cy],ticks=[self.obj.start,self.obj.end])
        if self.ios:
            from ios_keyboard import Keyboard
            self.keyboard=Keyboard(src)
            self.data['keyboard']=self.keyboard.revision
        else:
            from emoji_reveal import Picker
            self.picker=Picker(ROOT/'.local/locale14/android/takes'/code/'animated_emoji/out')
            self.data['picker']='loaded-ime-2'
            self.data['stickers']=self.picker.flights.stickers
            self.data['flights']=self.picker.flights.paths
    def __call__(self,i,f):
        g=self.obj(self.src,self.src,i,f)
        if self.ios:
            self.keyboard.paint(i,g)
        else:
            self.picker.paint(i,g)
            self.picker.flights.paint(i,g)
        if not self.ios and 123<=i<=140:
            y,x=self.obj.area
            yy,xx=np.ogrid[509:576,31:94]
            island=soft((29.-np.hypot(yy-543.,xx-62.))/5.)*soft((141.-i)/5.)
            blit(g[509:576,31:94],self.obj.endplate[509-y.start:576-y.start,31-x.start:94-x.start],island)
        return g
def thumb_mask(tile,margin):
    # Bound the replacement to the yellow glyph and its antialiased outline.
    # The neighbouring avatar and the message itself are still moving.
    r,g,b=tile.astype('i2').transpose(2,0,1)
    ink=np.uint8((r>136)&(g>87)&(r-b>60)&(g-b>10))
    d=2*margin+1
    cover=cv.dilate(ink,cv.getStructuringElement(cv.MORPH_ELLIPSE,(d,d)))
    return cv.GaussianBlur(cover.astype('f'),(5,5),.8)

class Voice:
    def __init__(self,platform,code,src):
        self.ios=platform=='iOS'
        from synchronise import AndroidVoice,track_thumb
        self.follow=track_thumb
        self.retime=None if self.ios else AndroidVoice(src)
        self.cue=taps(platform,code,'voice_to_text')[0]
        self.pos=(self.cue['x'],self.cue['y'])
        self.anchor=round(self.cue['t']*60)-64
        self.data=dict(position=self.pos,start=self.anchor,clock="mic-and-bubble-4")
        print(self.data,flush=True)
        self.stable=src.frame(None,598)
        f=self.stable
        y,x=np.ogrid[:1170,:780]
        r,g,b=f.astype('f').transpose(2,0,1)
        mask=(r>207)&(g>114)&(r-b>93)&(r-g<121)&(y>951)&(y<1052)&(x>88)&(x<619)
        cand=cv.connectedComponentsWithStats(np.uint8(mask))[2][1:]
        matches=[(abs(t+h/2-1009)+abs(w-23)*.5,round(l+w/2),round(t+h/2)) for l,t,w,h,a in cand if 11<w<57 and 11<h<56 and a>100]
        self.finger=min(matches)[1:] if matches else None
        if self.finger:
            self.data['finger']=self.finger
            self.data['reaction']='thumb-mask-v1'
            x,y=self.finger
            # On Android the resting thumb fills almost the entire chip height.
            # Only its left gutter is clear of both the icon and the avatar.
            self.backing=np.median(f[y-6:y+6,x-30:x-25],axis=(0,1))
            self.radius=15 if self.ios else 26
            z=self.radius
            self.stamp=thumb_mask(f[y-z:y+z+1,x-z:x+z+1],2)
            self.lottie=LottieAnimation.from_tgs(str(TGS))
        print(self.data,flush=True)
    def __call__(self,i,f):
        if self.retime is not None:f=self.retime(i,f)
        if self.anchor<=i<=self.anchor+62:
            j=i-self.anchor
            x,y=np.rint(np.array(self.pos)*780/402).astype(int)
            if 30<x<750 and 25<y<1145:
                rect=f[y-19:y+20,x-24:x+25]
                m=soft((rect[:,:,2].astype('f')-rect[:,:,1]-8.)/18.)
                fill=np.full_like(rect,np.median(rect[1:4].reshape(-1,3),axis=0))
                blit(rect,fill,m*soft(j/6.)*soft((62.-j)/6.))
            voice3d.overlay(f,i,ASSETS/'voice',self.pos,dx=18. if self.ios else 23.,dy=-56.,
                            width=157. if self.ios else 147.,start=self.anchor)
        if self.finger and 552<=i<=612:
            x,y=self.finger
            if i>=600:
                y=self.follow(f,self.stable,x,y)
                if y is None or y<248:return f
            if self.ios and i<593:
                # The native bounce extends past the capsule. Clean its
                # silhouette only. The live text and bubble keep settling.
                right=24 if i<556 else 51
                roi=np.s_[y-51:y+52,x-51:x+right]
                blit(f[roi],self.stable[roi],thumb_mask(f[roi],4))
            if not self.ios and i<554:return f
            z=self.radius
            crop=f[y-z:y+z+1,x-z:x+z+1]
            blit(crop,self.backing,self.stamp)
            # Hand off at the native glyph size. There must only be one
            # opaque thumb during both the expansion and the return.
            first=552 if self.ios else 554
            age=min(i-544,2*(i-first))
            arrive=soft((i-first)/(559.-first))
            settle=soft((i-599.)/13.)
            lift=soft((i-550.)/12.)*soft((574.-i)/10.)
            scale=86. if self.ios else 94.
            rest=44. if self.ios else 99.
            size=round(rest+(scale*(1.+.23*lift)-rest)*arrive*(1.-settle))
            if self.ios and i<559:
                # The capsule slides up from the bottom of the bubble.
                x+=round(3.*(1.-arrive))
                y+=round(6.*(1.-arrive))
            left=round(x-size*.5-2*lift);top=round(y-size*.5-1.3*lift)
            tile=np.asarray(self.lottie.render_pillow_frame(min(60,age),width=256,height=256))
            sprite=cv.resize(tile,(size,size),interpolation=cv.INTER_AREA)
            dst=f[top:top+size,left:left+size]
            blit(dst,sprite[:,:,:3],sprite[:,:,3].astype('f')/255.)
        return f
def build(platform,code,name,src):
    return {'voice_to_text':Voice,'animated_emoji':Face,'profile_badge':Star}[name](platform,code,src)
