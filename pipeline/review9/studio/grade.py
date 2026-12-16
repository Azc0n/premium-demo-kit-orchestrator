"""Finish the iOS simulator takes using their own recorded geometry and taps."""
from common import *
from sample8 import fit,encode
from functools import lru_cache
import voice3d
import badge
sys.path.insert(0,str(HERE.parents[1]/'review7'))
import bakery
import tags7

class Grade:
    def __init__(self,path,dest,media=RAW):
        self.media=media
        self.path=path
        self.name=path.name
        self.output=dest/(self.name+'.mp4')
        self.region=read(path/'script.json')['region']
        self.taps=read(path/'current-taps.json')
        self.n=read(path/'source/take.json')['frames']
        self.handler=getattr(self,self.name,self.identity)
        if self.name in ('business_hours','business_location'):
            self.bakery=bakery.BluePin(self.name=='business_hours')
        if self.name=='profile_badge':
            self.flight=badge.Flight('iOS',media/'star')
        if self.name=='peer_colors':
            import palette8
            self.palette=palette8.Profile()
        self.sync()
    def sync(self):
        taps=self.taps['taps']
        offsets={'business_hours':[2,2],'business_location':[2,1],
                 'saved_tags':[5,0,1,1,0,0],'faster_download':[3,3,1],
                 'voice_to_text':[2,2,0,2],'profile_badge':[3,6],
                 'animated_emoji':[1,-1,1,1,3],'ai_compose':[1,1,1,2,1,1,2],
                 'greeting_message':[1,2],'away_message':[1,2],
                 'gifts':[0,0,0,0,1,1,0,0]}
        if self.name in offsets:
            assert len(taps)==len(offsets[self.name])
            for t,delta in zip(taps,offsets[self.name]):
                t.update(t=(round(t['t']*60)+delta)/60)
        if self.name=='profile_badge':
            taps[0].update(x=34.,y=86.)
            taps[1].update(x=157.,y=339.)
        if self.name=='infinite_reactions':
            # The pull is a continuous command in the demo runner (not a
            # synthetic tap). Show the travel of the finger on this bar.
            beat=next(e for e in read(self.path/'script.json')['beats'] if e.get('name')=='pullReactionBar')
            if beat['params']['distance']<15:
                taps.insert(4,dict(kind='drag',t=beat['t'],duration=beat['params']['duration'],
                                   x=349.,y=107.,to=[332.,224.],easing='easeInOut'))
        if self.name=='animated_userpics':
            taps[0].update(x=126.,y=342.)
            taps[1].update(x=357.,y=87.5)
        if self.name=='emoji_status':
            taps[3]['hold']=.585
    def identity(self,i,f):return f
    @lru_cache(maxsize=6)
    def still(self,i):return self.src.frame(self.geo.crop,i)
    def __call__(self,src,geo,i,f):
        self.src,self.geo=src,geo
        f=self.handler(i,f)
        if self.name=='gifts' and (i<=56 or i>=1108) or self.name=='ai_compose' and (192<=i<=452 or 651<=i<=908):
            import chrome9
            chrome9.light_ios(self,f,i)
        if self.name in ('saved_tags','profile_badge','animated_userpics','emoji_status'):
            import nav8
            f=nav8.corners(self.still,self.name,i,f)
        return f
    def ai_compose(self,i,f):
        import editor8
        return editor8.edit(self.still,i,f)
    def animated_userpics(self,i,f):
        if not hasattr(self,'chrome'):
            import nav8
            self.chrome=nav8.Avatar(self.path)
        return self.chrome(self.still,self.geo,i,f)
    def profile_badge(self,i,f):
        return self.flight(self.src,self.geo,i,f)
    def business_hours(self,i,f):
        return self.bakery(self.src,self.geo,i,f)
    def business_location(self,i,f):
        if 24<=i<=29:
            f=mix(self.still(23),f,soft((i-23)/7))
        img=self.bakery(self.src,self.geo,i,f)
        # Match the marker during the miniature map's expansion as well.
        if (33<=i<=41) or (157<=i<=163):
            region=img[640:1170,690:1122]
            x=region.astype('f')
            m=np.clip(x @ bakery.RED_ONLY,0,1)*soft((x[:,:,0]-x[:,:,1]-6.)/39.)
            region[:]=np.rint(np.clip(x+(bakery.BLUE-bakery.RED)*m[:,:,None],0,255))
        return img
    def faster_download(self,i,f):
        import counters8
        # Let the native, edge-to-edge list scroll underneath the nav bar.
        return counters8.ios(self.still,i,f)
    def greeting_message(self,i,f):
        import recorder8
        return recorder8.greeting(i,f)
    def away_message(self,i,f):
        import recorder8
        return recorder8.bakery(self.still,i,f)
    def voice_to_text(self,i,f):
        import recorder8
        if i==317:
            from dial9 import clock
            self.dial=clock(self.path/'timer')
        f=recorder8.voice(self.still,i,f,getattr(self,'dial',None))
        if 552<=i<592:
            # Registered reaction chip from after the burst in this capture.
            # Let the final part of the native chip spring settle under it.
            if str(HERE.parent/'droid13') not in sys.path:
                sys.path.insert(0,str(HERE.parent/'droid13'))
            import thumb9
            dy=(8,6,5,4,3,2,1,1,1)[i-552] if i<561 else 0
            if 553<=i<=586:
                bottom=1654 if i<561 else 1809
                clean=self.still(598)[1290-dy:bottom-dy,402:1040]
                f[1290:bottom,402:1040]=clean
            thumb9.overlay(f,i,center=(182.25,522.75+dy/3.))
        if 76<=i<=138:
            # The shape replaces the arrow on the button while airborne.
            box=f[1445:1519,786:861]
            shade=soft((i-76)/7)*soft((138-i)/7)
            if shade>0:
                m=soft((249-box[:,:,1].astype('f'))/17.)*shade
                blit(box,np.full_like(box,250),m)
            voice3d.overlay(f,i,self.media/'voice',(274.,493.7),dx=18.,dy=-56.,width=157.)
        if 196<=i<=210:
            # The native timestamp collides with the last word for two frames.
            # Keep the ink attached to the moving first line and fade the time
            # back into place as the second line settles.
            y0,y1,x0,x1=1575,1608,730,865
            stamp=self.still(195)[y0:y1,x0:x1]
            white=np.broadcast_to(self.still(195)[1588,701],stamp.shape)
            if i<=198 or i>=206:
                t=soft((199-i)/4.) if i<199 else soft((i-205)/6.)
                blit(f[y0:y1,x0:x1],white,1.-t)
            else:
                dy,alpha=[(0,0.),(0,0.),(97,.090),(83,.222),(66,.351),(50,.494),(37,.637)][i-199]
                caption=self.still(216)[y0-dy:y1-dy,x0:x1]
                f[y0:y1,x0:x1]=mix(white,caption,alpha)
        return f
    def saved_tags(self,i,f):
        if 571<=i<=585:
            # Track the leading edge of the exiting conversation in native
            # pixels. The list below it moves a third as far in the same time.
            measured=(40,144,240,332,434,598,668,794,894,972,1032,1056,1076,1112,1136)
            eased=(51,133,231,338,452,568,682,790,887,965,1025,1068,1096,1118,1138)
            j=i-571
            f=badge.slide(f,(eased[j]-measured[j])*780./1206,measured[j]*780./1206,82,.31)
        # The filtered/unfiltered lists share their bottom message. Do not
        # move or cross-fade its lettering when changing the search results.
        if i==349:
            f[363:477]=self.still(350)[363:477]
        if 259<=i<=264:
            f[173:322]=mix(self.still(257)[173:322],f[173:322],soft((i-258)/6.))
        for start,stop,first,last in [(388,412,385,416),(478,506,416,385)]:
            if start<=i<=stop:
                a,b=self.still(first),self.still(last)
                f[477:]=tags7.focus_change(a,b,i-start) if i-start<17 else b[477:]
        return f
    def infinite_reactions(self,i,f):
        import reaction8
        f=reaction8.picker(self.src,i,f)
        # The message grows by 36 pt. The native history scroll accounts
        # for this (historyTravel); remove its last sub-point rounding error
        # in the recorded crop. Leave the fixed navigation bar and composer.
        if 828<=i<=860:
            # The lower message moves separately when the next row arrives.
            if 841<=i<=845:
                dy=(1,-3,1,-1,-1)[i-841]
                rows=np.arange(1020,1450,dtype='f')
                mask=soft((rows-1020)/68)*soft((1450-rows)/130)
                blit(f[1020:1450],f[1020-dy:1450-dy].copy(),mask[:,None])
            drift=(1, 1, 1, 0, 1, 0, 1, 1, 0, 0, 1, 1, 1, 0, 5, 1, 2, 3, 2, 3, 3, 2, 2, 2, 2, 2, 2, 1, 2, 1, 1, 0, 0)
            d=drift[i-828]
            if d:
                lo,hi=270,1150
                y=np.arange(lo,hi,dtype='f')
                alpha=soft((y-lo)/63)*soft((hi-y)/124)
                blit(f[lo:hi],f[lo+d:hi+d],alpha[:,None])
        return f
    def peer_colors(self,i,f):
        # Three palette selections on each surface. Keep tap rings sharp
        # above a continuous change in the title, theme, and sample bubble.
        if 209<=i<418:
            f=self.palette(self.src,self.geo,i,f)
        for change in [244,297,353]:
            if i==change-1:self.prevColor=f[:1130].copy()
            if change<=i<change+13:
                f[:1130]=mix(self.prevColor,f[:1130],soft((i-change+1)/14))
        if i>=412:
            f=mix(f,self.still(0),soft((i-411)/8.))
        return f
    def gifts(self,i,f):
        if 254<=i<=480:
            import gift8
            f=gift8.reels(i,f)
        if 182<=i<=198:
            import gift8
            f=gift8.upgrade(self.still,i,f)
        if 736 <= i <= 851:
            import gift8
            if not hasattr(self,'pages'):
                self.pages=gift8.Pages()
            self.pages.switch(self.still,i,f)
        if 1114<=i<=1138:
            # Bring back the filmed dark profile corners on the way home.
            back=self.still(0)
            yy,xx=np.ogrid[:302,:1206]
            edge=np.minimum(xx,1205-xx)
            corner=(edge+yy<200)|(edge<12)
            gap=f[:302,:,1].astype('i')-back[:302,:,1]
            matte=cv.dilate((corner&(gap>25)).astype('f'),np.ones((3,3),'u1'))
            blit(f[:302],back[:302],cv.GaussianBlur(matte,(7,7),1.)*soft((i-1114)/17))
        return f
    def emoji_status(self,i,f):
        import nav8
        nav8.launch(i,f)
        nav8.timer_close(self.still,i,f)
        nav8.status_lead(self.still,i,f)
        if 902<=i<1116:nav8.call_edges(f,i)
        # The call sheet returns to settings on a 7-frame native dismissal.
        # Use the two live surfaces just before dismissal and at rest to
        # spread that move over 28 frames. Retain a fixed, legible clock.
        if 57<=i<63:
            rect=np.s_[825:1026,0:1206]
            f[rect]=mix(self.still(56)[rect],f[rect],soft((i-56)/7))
        if 883<=i<=893:
            # The native sheet animation started by moving
            # 361 px in one refresh. Carry the live panel on a continuous
            # accelerating arc, rejoining the system spring at its tail.
            y=(1773,1660,1495,1301,1099,887,702,536,396,289,199)[i-883]
            edge=(1090,1090,1090,1090,1090,836,631,471,348,256,184)[i-883]
            background=self.still(884)
            source=self.still(887) if i<887 else f
            panel=source[edge:edge+len(f)-y].copy()
            # The only uncovered strip comes from the chat one instant
            # before the sheet started moving.
            if i>=885:
                original=(1757,1396,1090,836,631,471,348,256,184)[i-885]
                # The cast shadow starts above the hard edge. Carry it
                # away together with the original position of the panel.
                f[original-72:]=background[original-72:]
            h=min(191,len(panel))
            ink=panel[:h].astype('f').mean(2)
            corner=np.minimum(np.arange(1206),1205-np.arange(1206))<203
            mask=np.where(corner[None,:],soft((139.-ink)/119.),1.)
            blit(f[y:y+h],panel[:h],mask)
            f[y+h:]=panel[h:]
        if 881<=i<=906:
            if not hasattr(self,'radio'):
                import nav8
                self.radio=nav8.Avatar(self.path)
                self.radio.prepare(self.still)
            for left,right,mask in self.radio.glyphs:
                patch=f[69:126,left:right]
                value=np.median(patch[mask>.97])
                if i in (895,896):
                    # Use both real glyph styles at the precise intersection
                    # of the incoming curved edge and each individual stroke.
                    cols=np.arange(left,right)
                    u=np.minimum(cols,1205-cols)
                    radius=np.interp(u,[110,125,143,170,184,210,240,292],[18,13,9,4,3,2,1,0])
                    base=97 if i==895 else 70
                    v=np.arange(69,126)[:,None]
                    front=soft(.5+(v-base-radius[None,:])/1.8)
                    light=self.still(884)[69:126,left:right]
                    dark=self.still(927)[69:126,left:right]
                    clean=light.copy()
                    blit(clean,dark,front)
                    alpha=cv.dilate(mask,np.ones((3,3),'u1'))
                    blit(patch,clean,np.clip(4.*alpha,0.,1.))
                else:
                    target=254. if i>896 else 0.
                    patch[:]=np.clip(patch+((target-value)*mask)[:,:,None]+.5,0.,255.)
        if i<1116:return f
        bg=self.still(0).copy()
        if i>=1144:return bg
        top=self.still(1116).copy()
        h,w=bg.shape[:2]
        z=(i-1116)/28.
        p=1.-(1.-z)**3.05*(1.+3.05*z)
        y=round(h*p)
        top[:140]=0
        radius=round(142*soft(z/.26))
        if y<h:
            view=bg[y:]
            cut=min(max(1,radius+2),len(view))
            yy,xx=np.ogrid[:cut,:w]
            dist=np.hypot(np.maximum(radius-np.minimum(xx,w-1-xx),0),np.maximum(radius-yy,0))
            weight=soft((radius+1.-dist)*.55).astype('f')
            blit(view[:cut],top[:cut],weight)
            view[cut:]=top[cut:len(view)]
        if y<144:
            # At the crossing the dark edge can run through a glyph, even
            # halfway down its baseline. Preserve both halves. Use the
            # original white strokes only below the moving edge, and the
            # unmodified Settings header above it.
            hero=self.still(1116)[:144].copy()
            nav8.call_edges(hero,1116)
            for lo,hi in nav8.Avatar.icons:
                strip=bg[y:144,lo:hi]
                cv.max(strip,hero[y:144,lo:hi],dst=strip)
        return bg
    def animated_emoji(self,i,f):
        if 54<=i<=62:
            f[915:]=mix(self.still(53)[915:],self.still(63)[915:],soft((i-53)/10))
        if 132<=i<=144:
            f[900:]=mix(self.still(131)[900:],self.still(141)[900:],soft((i-132)/10))
        if i==0:
            # This is the bottom crop. The list header is only half visible.
            # Collect the unobstructed wallpaper from this same recording.
            self.wall=self.still(0)[:760,510:696].copy()
            for j,a,b in [(170,0,89),(433,330,504),(429,504,760)]:
                self.wall[a:b]=self.still(j)[a:b,510:696]
            # Measured baseline of the outgoing row, then the returning
            # first message. Dampen two v-sync jumps in the native reset.
            ys=[549,556,563,577,590,601,640,632,622,607,587,562,533,
                501,461,421,378,328,247,198,153,104,65,12,-21,-64,
                -87,-107,-132,-150,-157,-161,-162]
            pad=np.pad(np.float32(ys),(6,6),mode='edge')
            avg=cv.GaussianBlur(pad[:,None],(1,13),1.74).reshape(-1)[6:-6]
            self.shift=np.rint(avg-ys).astype(int)
        if i<=152:f[:53,510:696]=self.wall[:53]
        if i>=419:
            chip=[678,677,673,666,651,630,599,564,526,479,402,355,311,
                  263,225,172,140,96,73,53,28,11,4,0,-2]
            y=chip[min(len(chip)-1,i-419)]
            a=[690,676,655,631][i-419] if i<423 else max(0,y-44)
            b=y+47
            f[a:b,510:696]=self.wall[a:b]
        if 411<=i<449:
            # Follow the glass composer and the system keyboard separately.
            # The picker dissolves under the field, without showing another
            # keyboard or an extra row of keys through the moving panel.
            offsets=[-102,-95,-88,-74,-61,-50,-41,-25,-19,-14,-11,
                      -8,-6,-4,-3,-2,-2,-1,-1,-1,0]
            delta=[906,906,776,655,540,442,336,244,172,126,94,69,51,
                   39,28,21,15,11,7,5,4,3,2,1,0]
            n=i-411
            d=offsets[min(n,len(offsets)-1)]
            k=delta[min(n,len(delta)-1)]
            top,base,cut=744+d,890+d,903+k
            if n<len(self.shift):
                dy=self.shift[n]
                if dy<0:
                    f[:top]=f[-dy:top-dy].copy()
                elif dy>0:
                    f[:top]=cv.copyMakeBorder(f[:top-dy],dy,0,0,0,cv.BORDER_REPLICATE)
            clean=self.still(449)
            if i>=412:
                plate=f[top:].copy()
                plate[:base-top]=clean[744:890]
                if i<=418:
                    # Only the two buttons morph. Their centres follow
                    # the field at every point of the transition.
                    plate[:base-top,1018:]=mix(self.still(410)[642:788,1018:],
                        clean[744:890,1018:],soft((i-412)/6.))
                indices=np.rint(np.linspace(890,902,cut-base)).astype(int)
                # Follow the departing emoji panel with the lower edge of
                # the composer. Let the keyboard occlude it as it rises.
                # A 12-row stretch of wallpaper here left a large empty
                # strip before the keys reached the message field.
                band=clean[indices]
                if k>6:
                    old=self.still(410)[788:788+len(band)]
                    reveal=soft((k-6.)/147.)
                    band=mix(band,old,reveal)
                plate[base-top:cut-top]=band
                plate[cut-top:]=clean[903:1809-k]
                y=np.arange(top,1809,dtype='f')
                alpha=soft((449-i)/5.)
                blit(f[top:],plate,(alpha*soft((y-top)/14.))[:,None])
        return f
    def finish(self):
        path=self.path
        edited=path/'sample.mp4'
        if not (path/'slots.json').exists():fit(path)
        seq=read(path/'slots.json')
        plan=path/'portrait.json'
        selection=plan if plan.is_file() else path/'slots.json'
        if not edited.is_file() or selection.stat().st_mtime>edited.stat().st_mtime:
            if plan.is_file():
                import portrait
                passes=read(plan)
                movies={key:path/'passes'/key/'source/take.raw.mp4' for key,_ in passes}
                portrait.encode(passes,movies,edited)
            else:
                encode(path,seq,edited)
        write(path/'final-taps.json',self.taps)
        render(edited,self.output,self.n,self.taps,self,self.region)
        self.still.cache_clear()

if __name__=='__main__':
    for key in sys.argv[2:]:
        q=Grade(Path(key).resolve(),Path(sys.argv[1]).resolve())
        print('Finishing',q.name,flush=True)
        q.finish()
