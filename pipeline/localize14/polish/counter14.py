"""Use the real Review 13 counter curves and wheel renderer, with locale-specific glyphs."""
import json
import cv2 as cv
import numpy as np
from atlas14 import samples,Rolling,Wheel,Plate
from wheel import phase

S=780/1206

def measure(t,shift):
    # Collect unit and punctuation masks from these same two static device rows.
    # This also captures the localized letter case and spacing (Гб/ГБ, Go, etc).
    units={}
    rtl=t.code in ('ar','fa','he')
    still=t.frame(0)
    for name,x,y in [('GB',142,325),('MB',202,1003+shift)]:
        gray=still[y-14:y+16,x-2:x+218,1].astype('f')
        paper=float(np.median(gray))
        contrast=paper-gray
        mask=np.clip((contrast-4.)/(paper-153.),0.,1.)
        runs=np.flatnonzero(np.diff(np.r_[False,(contrast.max(axis=0)>20),False])).reshape((-1,2))
        if len(runs)<4:raise ValueError(('Invalid counter glyphs',t.code,name,runs))
        # Numerals are tabular and occupy 36px (3.9) or 66px (347.1).
        # Find the actual space just beyond them, rather than splitting letters.
        expected=36 if name=='GB' else 66
        marker=(runs[-1,1]-expected-5) if rtl else runs[0,0]+expected+5
        gaps=[((a+b)/2,a,b) for a,b in zip(runs[:-1,1],runs[1:,0]) if b-a>=5]
        if not gaps:raise ValueError(('No unit separator',runs))
        pos,a,b=min(gaps,key=lambda gap:abs(gap[0]-marker))
        lo,hi=(runs[0,0],a) if rtl else (b,runs[-1,1])
        if not 10<=hi-lo<145:raise ValueError(('Unsafe unit width',hi-lo,runs))
        if t.strings[name]!=name:units[name]=mask[:,lo-1:hi+1]
        if name=='GB':
            runs=runs[runs[:,0]>=b] if rtl else runs[runs[:,1]<=a]
            if len(runs)!=3:raise ValueError(('Bad decimal reading',runs))
            l,r=runs[1]
            if mask[24:,l:r].max()>.25:units['.']=mask[:,l-1:r+1]
    return units

class NativeWheel(Wheel):
    def __init__(self,t,video,get,units):
        super().__init__(t.ios,video,get)
        self.rtl=t.ios and t.code in ('fa','ar','he')
        self.long_unit=t.ios and t.code=='fa'
        for name,alpha in units.items():
            factor=self.cap/(28.*S if t.ios else 17.)
            w=round(alpha.shape[1]*factor)
            if name!='.':
                # Preserve relative script width up to the fixed margin before
                # the time and the rounded right end of the video badge.
                w=round(w*(.93 if video else 1.)) if self.long_unit else min(w,round(self.tex[name]*1.07))
                self.tex[name]=w
            m=cv.resize(alpha,(w,round(len(alpha)*factor)),interpolation=cv.INTER_CUBIC)
            self.cells[name]=(np.clip(m,0.,1.),(14.2 if t.ios else 15.)*factor)
    def label(self,amount,unit,total='',ext=''):
        cells,width=super().label(amount,unit,total,ext)
        if not self.rtl:return cells,width
        # Mirror the two size groups, keeping digits within a number in LTR order.
        starts={p:cells[p+'0'][1]-self.slot*.5 for p in 'vs' if p+'0' in cells}
        ends={p:cells[p+'unit'][1]-self.tex[cells[p+'unit'][0]]*.5-self.gap for p in starts}
        result={}
        for key,(g,cx) in cells.items():
            if key[0] in starts and key[1:].isdigit():
                cx=width-ends[key[0]]+(cx-starts[key[0]])
            else:cx=width-cx
            result[key]=(g,cx)
        return result,width

    def paint(self,layer,x,cy,scale,before,after,t,opacity=1.):
        # In RTL the total stays on the left, so hold it stationary through
        # the entry/exit, even on tongues that normally align a cell to the right.
        if not self.rtl or ('slash' in before[0])==('slash' in after[0]):
            return super().paint(layer,x,cy,scale,before,after,t,opacity)
        entering='slash' in after[0]
        q=phase(t if entering else 1.-t,0.,1.)
        dynamic,static=(after,before) if entering else (before,after)
        for key,(g,cx) in static[0].items():
            self.place(layer,g,x+cx*scale,cy,scale,opacity)
        for key,(g,cx) in dynamic[0].items():
            if key.startswith('s') and key!='slash':continue
            self.place(layer,g,x+cx*scale,cy+(1.-q)*scale*self.cap*.45,scale,opacity*q)
        return scale*(dynamic[1]*q+static[1]*(1.-q))

class LocalizedRow(Rolling):
    """Scale the full reading so long localized units keep their letterforms."""
    def __init__(self, font, kind):
        super().__init__(font,kind)
        self.compact=1.
        if font.long_unit:
            # Inner width in the 1206px type atlas, allowing for the tap,
            # clock and post-carry contraction of the video badge.
            available={'zip':349.,'pdf':415.,'vid':309.}[kind]
            width=max(w for _,w in self.labels)
            self.compact=min(1.,available/width)

    def put(self,layer,t,x,y,z,opacity=1.):
        if self.compact<1.:
            amount=phase(t,self.keys[0],self.first)
            if self.kind!='vid':amount*=1.-phase(t,self.stop,self.keys[-1])
            z*=1.-(1.-self.compact)*amount
        return super().put(layer,t,x,y,z,opacity)

class Document(LocalizedRow):
    def __init__(self,t,wheel,kind,shift):
        super().__init__(wheel,kind)
        self.shift=shift if kind=='pdf' else 0
        self.paper=t.frame(0)
        self.rtl=t.ios and t.code in ('ar','fa')
    def layout(self,i):
        x,y,z=super().layout(i)
        # Both the erase pass and Rolling.document call layout. They must
        # use the same localized baseline throughout the native zoom.
        if not self.ios:y+=self.shift
        return x,y,z
    def document(self,frame,i):
        if not self.ios:
            if not self.keys[0]<i<self.keys[-1]+3:return
            x,y,z=self.layout(i)
            w=(max(w for _,w in self.labels)+8.)*z
            h=self.font.cap*z*.87
            a,b=int(y-h)-1,int(y+h)+2
            l,r=int(x)-5,int(x+w)+5
            row=frame[a:b,l:r]
            paper=np.median(frame[a:b,r:r+26],axis=(0,1))
            if self.kind=='zip' and i<61:
                # Retain the blue halo crossing this row until the first
                # tap has released. Sample its opacity from just above it.
                tint=np.clip((row[:,:,2].astype('f')-row[:,:,0]-8.)/32.,0.,1.)[...,None]
                paper=paper+tint*np.array([-45.,-25.,-1.])
            super().document(frame,i)
            row[:]=np.clip(np.rint(row+(paper-255.)*(row[:,:,1:2]/255.)),0,255)
            return
        if not self.keys[0]<i<min(261,self.keys[-1]+3):return
        x,y,size=self.layout(i)
        x,y,scale=x*S,y*S+self.shift,size*S
        half=self.font.cap*scale*.90
        top,bot=round(y-half),round(y+half)
        left=round(x)-6
        # The native title, thumbnail, progress icon, and time stay untouched.
        # Paint the paper out to the right edge on RTL takes, where the native
        # number transition sometimes leaves a glyph outside the bubble.
        reach=round(x+((334 if self.kind=='pdf' else 265)*size))
        probe=frame[top:bot,reach-44:reach+53].min(axis=2)
        # The flat portion between the number and the time stamp is unoccluded.
        white=np.flatnonzero(np.percentile(probe,85,axis=0)>240)
        right=reach-44+int(white[-1])-2 if len(white) else reach-6
        row=frame[top:bot,left:right]
        mask=np.zeros(row.shape[:2],'f')
        self.put(mask,i,x-left,y-top,scale)
        back=np.percentile(row[:,:-16].reshape(-1,3),94,axis=0)
        back=np.clip(back,248,255)
        filled=back+(151.-back)*mask.clip(0.,1.)[...,None]
        if self.rtl:
            # Clean the old right-aligned text when its transition extends
            # outside the bubble. Keep the antialiased edge from below it.
            border=420 if self.kind=='zip' else 548
            start=max(border,right+6)
            frame[top:bot,start:start+89]=self.paper[top:bot,start:start+89]
            frame[top:bot,right:start]=frame[bot:bot+1,right:start]
        if i<60 and self.kind=='zip':
            # Preserve the tint and antialiasing of the native ring above the row.
            tint=np.clip((row[:,:,2].astype('f')-row[:,:,0]-5.)/16.,0,1)[:,:,None]
            filled=filled*(1.-tint)+row*tint
        if i>self.keys[-1]:
            u=phase(i,self.keys[-1],min(261,self.keys[-1]+3))
            filled+=u*(row-filled)
        row[:]=np.rint(filled)

class NativePlate(Plate):
    def clock(self,mask,i,x,y,z,move):
        if i<=481 or self.ios or not self.hold:
            return super().clock(mask,i,x,y,z,move)
        # New Android captures reach the collapse later than the old native
        # timer. Don't count down to 3:11 and snap back to a captured 3:12.
        self.font.place(mask,'prefix',x+16.*z,y,z)
        self.font.place(mask,'t2',x+(41.-2.*move)*z,y,z)
        self.font.place(mask,'mute',x+70.*z,y+.4*z,z,phase(i,478,486))

class Edit:
    def __init__(self,t):
        from track14 import ListMotion
        self.motion=ListMotion(t)
        if t.ios:
            from download_header import Header
            self.header=Header(t)
        self.ios=t.ios
        get=samples(t.ios)
        self.pdf_y=self.video_y=0
        units={}
        if self.ios:
            taps=json.loads((t.raw/'taps.json').read_text())['taps']
            self.pdf_y=round((taps[1]['y']-505.3)*780/402)
            self.video_y=round((taps[2]['y']-392.3)*780/402)
            units=measure(t,self.pdf_y)
        else:
            # The live list now extends through the native toolbar. Never
            # apply the legacy edge repair to a continuous exposure.
            if json.loads((t.raw/'script.json').read_text()).get('listClipTop'):
                raise ValueError(('Retake cropped Android download list', t.code))
            # Wrapping the message above the PDF moves the whole card.
            # Its native tap anchor follows that card in the recorded take.
            data=json.loads((t.raw/'out/touches.json').read_text())
            scale=780./data['screen_width_pt']
            self.pdf_y=round((data['taps'][1]['y']-542.7)*scale)
            # Confirm the measured anchor actually falls on the gray size
            # label. Refuse to cover the blue filename on a stale take.
            from download_stamp import CarClock
            self.car_clock=CarClock(t.frame(0),self.pdf_y,t.code)
            y=1042+self.pdf_y
            r,g,b=t.frame(0)[y-12:y+12,235:346].astype('i2').transpose(2,0,1)
            ink=(g<215)&(g>108)&(abs(r-b)<35)
            if ink.sum()<140 or (b-r>65).sum()>25:
                raise ValueError(('PDF counter baseline',t.code,y))
            # Preserve exactly the same decimal separator that Android
            # printed in this take, including the comma below the baseline.
            dot=t.frame(0)[291:321,161:167,1].astype('f')
            dot[:19]=255.
            if dot[24:].min()<210.:
                units['.']=np.clip((252.-dot)/93.,0,1)
        docs=NativeWheel(t,False,get,units)
        badge=NativeWheel(t,True,get,units)
        self.zip=Document(t,docs,'zip',0)
        self.pdf=Document(t,docs,'pdf',self.pdf_y)
        self.plate=NativePlate(badge,get)
        self.plate.hold=not t.ios and t.frame(498)[735:773,85:88,1].max()>163
        if self.ios:
            self.terminal=get('vid',482)[56:186,18:147,::-1].copy()
        self.plate.counter=LocalizedRow(badge,'vid')
        self.notes=('Review 13 continuous per-digit wheels for ZIP, PDF and video, including video timer and plate collapse. Device units %s / %s. Document, video offsets %d, %d.'%(t.strings['MB'],t.strings['GB'],self.pdf_y,self.video_y))
        if not t.ios:self.notes+=' Native sticker time and checks on a tracked frosted plate.'
        if not t.ios and self.car_clock.malay:
            self.notes+=' Removed literal XML delimiters on the Malay clocks and presence.'
        if badge.long_unit:self.notes+=' Full Persian units fitted with their readings.'
    def __call__(self,i,f):
        self.zip.document(f,i)
        self.pdf.document(f,i)
        if 302<=i<499:
            if not self.ios:self.plate(f,i)
            else:
                # Transform only the affected pixels. This keeps the recorded
                # playback surface and spinner sharp through the zoom.
                top=round(1040*S)+self.video_y
                x=round(25*S)
                target=f[top:top+round(205*S),x:x+round(543*S)]
                native=np.empty((1245,568,3),'u1')
                zone=native[1040:,25:]
                # A localized line can be longer than the English plate.
                # Remove old ink in the overflow area from its own backing.
                if 304<=i<=488:
                    extra=f[top+51:top+115,275:488]
                    m=((extra[:,:,1]>98)&(extra[:,:,0].astype('f')-extra[:,:,2]<28)).astype('u1')
                    if np.any(m):
                        m=cv.dilate(m,np.ones((5,5),'u1'))
                        extra[:]=cv.inpaint(extra,m,3,cv.INPAINT_NS)
                zone[:]=cv.resize(target,(543,205),interpolation=cv.INTER_CUBIC)
                prev=zone.copy()
                # Some newer simulator takes retire the left backing 1–2
                # exposures early. Keep Review 13's actual no-text terminal
                # icon through the last byte, before its animated collapse.
                if 480<=i<=482:
                    a=phase(i,479,481)
                    q=zone[56:186,18:147]
                    q[:]=cv.addWeighted(q,1.-a,self.terminal,a,0.)
                self.plate(native,i)
                size=(target.shape[1],target.shape[0])
                dirty=(cv.absdiff(zone,prev).max(axis=2)>0).astype('u1')
                dirty=cv.dilate(dirty,np.ones((7,7),'u1'))
                weight=cv.resize(dirty.astype('f'),size,interpolation=cv.INTER_AREA)[...,None]
                painted=cv.resize(zone,size,interpolation=cv.INTER_AREA)
                target[:]=np.rint(target*(1.-weight)+painted*weight)
        if not self.ios:
            from android_ink import protect
            self.car_clock.paint(f,i)
            protect(f, light=True)
        self.motion.add(i,f)
        if self.ios:self.header.render(i,f,self.motion)
        return f
    def check(self):
        self.motion.check()
