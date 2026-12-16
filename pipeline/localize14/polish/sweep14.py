"""Seven name and seven profile poses, measured at 60 Hz in the manual originals."""
from collections import deque
import cv2 as cv
import numpy as np
from colors.sweep import Palette,blit,soft,tint
from page15 import NATIVE_CARD

# The hand-authored versions share the exact same beats. The original name
# controls are laid out in a different column order on Android.
NAME_TIMES=(64,85,107,129,152,173)
PROFILE_TIMES=(244,268,294,318,343,366)
NAME_IOS=(2,4,8,10,12,14,18)
NAME_ANDROID=(1,2,10,7,11,14,19)
PROFILE=(0,1,2,3,12,13,14)
# At the frame where the new selection overtakes the old ring the large
# surface has already made part of its ten-frame colour transition.
NAME_LEAD=(4,3,3,7,4,3)
PROFILE_LEAD=(4,3,4,3,3,1)

def registered(palette,f):
    swatch=f[-375:]
    binary=(swatch.max(2)-swatch.min(2)>50).astype(np.uint8)
    _,_,stats,centres=cv.connectedComponentsWithStats(binary)
    matches=[(x,y+795) for (x,y),(_,_,w,h,n) in zip(centres,stats) if 40<w<92 and 42<h<96 and n>900]
    if not matches:return False
    distance=np.linalg.norm(np.array(palette.cells)[:,None,:]-np.array(matches)[None,:,:],axis=2)
    return np.count_nonzero(distance.min(1)<8)>=len(palette.cells)-5

def wave_bounds(shots,indices,top,bottom):
    """Locate the live waving-hand glyph next to the localized display name."""
    boxes=[]
    for index in indices:
        r,g,b=cv.split(shots[index][top:bottom].astype('i2'))
        gold=((r>204)&(g>134)&(b<115)&(r-b>114)&(g-b>64)).astype('u1')
        _,_,stats,_=cv.connectedComponentsWithStats(gold)
        matches=[(x,x+w) for x,y,w,h,n in stats[1:] if
                 20<=w<=55 and 20<=h<=55 and 340<=n<=1350]
        if len(matches)==1:boxes.append(matches[0])
    if not boxes:raise ValueError(('Missing wave in peer preview',indices))
    left,right=np.median(boxes,axis=0).round().astype(int)
    return int(left),int(right)

def message_zones(f,ios):
    # The reply and link bars move vertically when the caption wraps, and
    # horizontally with the rendered bubble width. Match the actual two bars
    # in the first orange preview, including the narrowest RTL translations.
    r,g,b=cv.split(f.astype('i2'))
    ink=((r>g+39)&(g>b+19)&(r>136)) if ios else np.ptp(f,axis=2)>69
    saturated=ink[150:766,90:730].astype('u1')
    strokes=cv.morphologyEx(saturated,cv.MORPH_OPEN,np.ones((34,1),'u1'))
    _,_,stats,_=cv.connectedComponentsWithStats(strokes)
    bars=sorted((int(y)+149,int(x)+90,int(h)) for x,y,w,h,n in stats[1:]
                if n>41 and w<12 and h>51)
    pairs=[(u,v) for u in bars for v in bars if u[0]+u[2]+42<v[0]
           and abs(u[1]-v[1])<8 and v[2]>115]
    if not pairs:raise ValueError(('Missing preview bars',bars))
    (y1,x1,h1),(y2,x2,h2)=max(pairs,key=lambda p:p[0][2]+p[1][2])
    # The thumbnail can be on either side of the localized article preview.
    art=cv.morphologyEx((g[y2:y2+144]<179).astype('u1'),cv.MORPH_CLOSE,np.ones((8,6),'u1'))
    _,_,stats,_=cv.connectedComponentsWithStats(art)
    images=[(x,y+y2,w,h) for x,y,w,h,n in stats[1:]
            if 88<=w<=124 and 84<=h<=128 and n>4200]
    if len(images)!=1:raise ValueError(('Missing preview image',bars,images))
    # Restrict the tint to the preview inset so the wallpaper stays fixed.
    left=min(x1,x2)-6
    right=images[0][0]+images[0][2]+16
    if left>390:left,right=images[0][0]-16,max(x1,x2)+10
    return y1,y1+h1,y2,y2+h2,images[0],int(left),int(right)

def fit_ring(patch, radius):
    """Locate the outer, unpressed edge, including on split-colour swatches."""
    h,w=patch.shape[:2]
    yy,xx=np.ogrid[:h,:w]
    theta=np.arange(120)*np.pi/60.
    vx,vy=np.cos(theta),np.sin(theta)
    r=np.arange(radius-5.,radius+4.01,.25)
    px=w/2+vx[:,None]*r-.5
    py=h/2+vy[:,None]*r-.5
    rgb=cv.remap(patch.astype('f'),px.astype('f'),py.astype('f'),cv.INTER_LINEAR,
                 borderMode=cv.BORDER_REPLICATE)
    # Project each radial sample onto the two local endpoint colours.
    # Sampling local endpoints avoids a bias on two-tone chips.
    diff=rgb[:,:1]-rgb[:,-1:]
    power=(diff*diff).sum(2)
    amount=((rgb-rgb[:,-1:])*diff).sum(2)/np.maximum(power,1.)
    crosses=(amount[:,:-1]>=.5)&(amount[:,1:]<.5)
    good=(power[:,0]>340)&crosses.any(1)
    j=crosses.shape[1]-1-crosses[:,::-1].argmax(1)
    i=np.arange(len(j))
    blend=(amount[i,j]-.5)/np.maximum(amount[i,j]-amount[i,j+1],1e-6)
    measured=r[j]+np.clip(blend,0.,1.)*.25
    design=np.column_stack([vx,vy,np.ones(len(i))])
    for _ in range(3):
        if good.sum()<55:raise ValueError("Missing colour swatch edge")
        dx,dy,outer=np.linalg.lstsq(design[good],measured[good],rcond=None)[0]
        good&=abs(design@[dx,dy,outer]-measured)<.8
    if abs(dx)>4 or abs(dy)>4 or abs(outer-radius)>3:
        raise ValueError(("Unregistered colour swatch",dx,dy,outer,radius))
    x,y=w/2+dx,h/2+dy
    distance=np.hypot(xx+.5-x,yy+.5-y)
    scale=(outer-6.)/outer
    transform=np.float32([[scale,0,(1.-scale)*(x-.5)],[0,scale,(1.-scale)*(y-.5)]])
    pressed=cv.warpAffine(patch,transform,(w,h),flags=cv.INTER_CUBIC)
    result=patch.copy()
    blit(result,251.,soft((outer-3.-distance)/1.35))
    blit(result,pressed,soft((outer-6.6-distance)/1.35))
    return result


class Pace(Palette):
    def __init__(self,ios,profile,shots):
        super().__init__(ios,profile,shots)
        self.path=PROFILE if profile else NAME_IOS if ios else NAME_ANDROID
        # The client snaps each chip to the actual display pixel grid.
        # Use that centre for both the white annulus and its inner colour.
        for idx in self.path:
            roi,_=self.rings[idx]
            self.rings[idx]=roi,fit_ring(self.clear[roi],self.radius)
        self.beats=PROFILE_TIMES if profile else NAME_TIMES
        self.lead=PROFILE_LEAD if profile else NAME_LEAD
        if profile:
            y1,y2=(384,460) if ios else (374,438)
            l,r=wave_bounds(shots,(285,325,371),y1,y2)
            self.left_wave=(l+r)<780
            start,end=(l-19,r+10) if self.left_wave else (l-10,r+19)
            self.wave=np.s_[y1:y2,max(0,start):min(780,end)]
            # The original renderer removed Sarah Fox's hand at a fixed x.
            # Restore the untouched name and remove only the detected wave.
            for idx,k in ((0,241),(3,285),(12,325)):
                self.surfaces[idx]=shots[k][self.span].copy()
                patch=self.surfaces[idx][self.wave]
                patch[:]=np.rint(self.ground(patch))
            # The new last stop is pink, instead of teal. Use a single tint
            # on the whole header, including its lower gradient and controls.
            self.rest=shots[371]
            # Use the actual profile colour rather than the secondary
            # triangle of the decorative chip as the hue transform origin.
            self.pink=(np.array([74,159,162]) if ios else np.array([67,154,182]),np.array([181,62,128]))
            original=np.array([184,82,90]) if ios else np.array([175,74,81])
            base=self.surfaces[3]
            y,x=np.ogrid[:len(base),:780]
            mask=soft((np.hypot(x-390,y-264)-(116.5 if ios else 93.)+1.)/2.5)
            if ios:mask[NATIVE_CARD]=0.
            for index,colour in ((1,[65,159,72]),(2,[199,112,44])):
                self.surfaces[index]=tint(base,original,np.array(colour),mask)
            self.surfaces[14]=self.exit_surface(self.rest,0)
            self.surfaces[13]=self.rest[self.span].copy()
            for idx in [13,14]:
                area=self.surfaces[idx][self.wave]
                area[:]=np.rint(self.ground(area))
            if not ios:
                # Keep one fully decoded pose in page coordinates. The
                # hand in the first recorded profile can still be loading.
                hand=self.rest[self.wave]
                if not self.loaded(hand):
                    raise ValueError('Missing complete Android profile hand')
                for idx in self.path:
                    self.wave_on(self.surfaces[idx][self.wave],hand)
                # The native Android back gesture is still approaching at
                # frame 371. Avoid freezing its ring into earlier exposures.
                q=np.s_[32:275,:188]
                corner=shots[285][q].astype('f')
                for idx in (13,14):
                    field=self.surfaces[idx]
                    top=field[80:100,192:210].mean(axis=(0,1))
                    bg=corner[45:66,140:175].mean(axis=(0,1))
                    shape=corner[:,:,1:2]-bg[1]
                    button=top[None,None,:]*(1.+np.clip(shape*.009,-.175,.0))
                    white=soft(shape/154.)
                    y,x=np.ogrid[32:275,:188]
                    opacity=soft((122.-np.hypot(y-155,x-55))/22.)
                    blit(field[q],np.rint(button+(255.-button)*white).clip(0,255),opacity)
        else:
            # Two-tone chips have a different primary triangle on each
            # client. Match the hue to the title as actually painted.
            reply,end,article,base,(x,y,w,h),start,stop=message_zones(shots[56],ios)
            top=reply-(44 if ios else 54)
            self.span=np.s_[top:base+4,start:stop]
            for step,k in ((0,56),(3,91),(5,141),(6,188)):
                self.surfaces[self.path[step]]=shots[k][self.span].copy()
            # Use the original live wave, fox and article photograph. Android
            # preserves the reply sender's own accent when the name changes.
            self.preserve=[np.s_[y-top-3:y+h-top+3,max(0,x-start-3):x+w-start+3]]
            if ios:
                left,right=wave_bounds(shots,(56,91,141,188),top,reply+1)
                self.preserve.extend([np.s_[:reply-top,max(0,left-start-7):right-start+11],
                                      np.s_[end+2-top:article-2-top,:]])
            else:
                self.preserve.append(np.s_[reply-2-top:article-2-top,:])
            mask=np.ones(self.surfaces[self.path[0]].shape[:2],'f')
            for zone in self.preserve:mask[zone]=0.
            for j,origin,src,goal in ((1,0,[201,119,55],[149,76,205]),
                                     (2,3,[210,70,87],[45,155,54]),
                                     (4,5,[54,124,225],[26,166,178])):
                self.surfaces[self.path[j]]=tint(self.surfaces[self.path[origin]],np.array(src),np.array(goal),mask)
    def ground(self,area):
        if not self.ios:
            # The blue and purple profiles have radial gradients. Reconstruct
            # the background between the two clean margins of the hand.
            left=area[:,:4].mean(axis=1,keepdims=True)
            right=area[:,-4:].mean(axis=1,keepdims=True)
            w=np.linspace(0.,1.,area.shape[1],dtype='f')[None,:,None]
            return left+(right-left)*w
        return (area[:,:5] if self.left_wave else area[:,-5:]).mean(1,keepdims=True)
    @staticmethod
    def loaded(patch):
        r,g,b=cv.split(patch.astype('i2'))
        yellow=(r>207)&(g>138)&(b<109)&(r-b>120)&(g-b>70)
        return np.count_nonzero(yellow)>=600
    def wave_on(self,dst,live):
        bg=self.ground(live)
        delta=live.astype('f')-bg
        distance=np.linalg.norm(delta,axis=2)
        alpha=np.clip(distance/138.,0,1)
        alpha=np.maximum(alpha,soft((live[:,:,0].astype('f')-202.)/43.)*soft((live[:,:,1].astype('f')-119.)/42.))
        if not self.ios:
            # Ignore small background residuals without trimming the fine
            # motion strokes. Keep the profile gradient outside the glyph.
            keep=soft((distance-5.)/12.)
            delta*=keep[:,:,None]
            alpha*=keep
            dst[:]=np.clip(np.rint(dst+delta+(bg-dst)*alpha[:,:,None]),0,255)
            return
        dst[:]=np.clip(np.rint(live+(dst-bg)*(1-alpha[:,:,None])),0,255)
    def exit_surface(self,f,offset):
        src=f[self.span][:,offset:]
        y,x=np.ogrid[:len(src),:src.shape[1]]
        radius=116.5 if self.ios else 93.
        mask=soft((np.hypot(x-390,y-264)-radius+1.)/2.5)
        # Keep the live hand, white status glyphs and avatar in their own hues.
        mask*=soft((np.maximum(src[:,:,1],src[:,:,2]).astype('f')-src[:,:,0]-1.)/12.)
        if self.ios:mask[NATIVE_CARD]=0.
        return tint(src,*self.pink,mask)
    def exit(self,f):
        # Track the actual moving page. Only the portion still visible to the
        # right of the leading edge is coloured. No cut back to the old hue.
        r,g,b=cv.split(f[90:140].astype('f'))
        cyan=np.flatnonzero(((g-r>30)&(b-r>30)).mean(0)>.56)
        if not len(cyan) or cyan[-1]<774:return
        offset=int(cyan[0])
        if offset<690:
            # Subtle edge shading can move the detected cyan boundary by a
            # few pixels. Register against the actual swatches to correct it.
            a=max(0,offset-32)
            n=min(430,780-offset-32)
            if n>65:
                reg=cv.matchTemplate(f[953:1138,a:min(780,offset+n+32)],self.rest[953:1138,:n],cv.TM_CCOEFF_NORMED)
                if reg.max()>.88:offset=a+int(reg.argmax())
        f[self.span][:,offset:]=self.exit_surface(f,offset)
        for idx in (13,14):
            (rows,cols),pressed=self.rings[idx]
            left=cols.start+offset
            if left>=780:continue
            material=pressed if idx==14 else self.clear[rows,cols]
            f[rows,left:cols.stop+offset]=material[:,:780-left]
    def phase(self,i):
        n=next((j for j,k in enumerate(self.beats) if i<k+11-self.lead[j]),len(self.beats)-1)
        delta=i-self.beats[n]
        # The reference uses a brisk 4-frame selection and a longer hue blend.
        ring=soft((delta+2.44)/4.)
        linear=np.clip((delta+self.lead[n])/10.,0.,1.)
        hue=.72*linear+.28*soft(linear)
        return self.path[n],self.path[n+1],ring,hue
    def apply(self,f,i):
        if i<self.first or (not self.profile and i>self.last):return
        if self.profile and i>=376:
            self.exit(f)
            return
        a,b,ring,hue=self.phase(i)
        opacity=soft((i-self.first)/3.)
        if not self.profile:opacity*=soft((self.last-i)/3.)
        mixed=cv.addWeighted(self.surfaces[a],1.-hue,self.surfaces[b],hue,0.)
        if self.profile:
            if self.ios:self.wave_on(mixed[self.wave],f[self.wave])
        else:
            for zone in self.preserve:mixed[zone]=f[self.span][zone]
        if self.profile and not self.ios and i>=371 and not getattr(self,'graded_motion',False):
            # Ease in the original approach over the newly selected hue.
            real=self.exit_surface(f,0)
            q=np.s_[32:275,:188]
            blit(mixed[q],real[q],soft((i-371)/5.))
        blit(f[self.span],mixed,opacity)
        offset=0
        if self.profile and not self.ios and i<=252:
            tile=self.clear[972:1104,140:400]
            area=f[972:1104,125:452]
            match=cv.matchTemplate(area,tile,cv.TM_CCOEFF_NORMED)
            if match.max()>.76:offset=int(match.argmax())-15
        for idx,(roi,pressed) in self.rings.items():
            w=1.-ring if idx==a else ring if idx==b else 0.
            material=self.clear[roi] if w==0 else cv.addWeighted(self.clear[roi],1.-w,pressed,w,0.)
            if offset:
                v,h=roi
                h=slice(h.start+offset,h.stop+offset)
                if h.stop>780:continue
                roi=(v,h)
            blit(f[roi],material,opacity)

def android_anchors(t,shots):
    # During the entrance the Android page can still be moving at frame
    # 241. Sample a settled chip grid. A median of three different selections
    # removes every active ring without copying any text between languages.
    static=np.s_[945:1126,:]
    grid=np.median([shots[k][static] for k in (285,325,371)],axis=0).astype('u1')
    primary=shots[241].copy()
    if cv.absdiff(primary[static],grid).mean()>9.:
        # Do not jump straight to f250. A late slide can settle on f243
        # and the first red selection can already be visible by f245.
        # Measure the local native blue state before the selection changes.
        drift=cv.absdiff(primary[static],grid).mean()
        for candidate in t.stream(242,251):
            r,g,b=candidate[87:133,151:218].mean((0,1))
            error=cv.absdiff(candidate[static],grid).mean()
            if b>r+52 and b>g+24 and error<drift:
                primary=candidate.copy()
                drift=error
        if drift>18.:
            raise ValueError(('Delayed native profile entrance, reshoot required',t.input))
    primary[static]=grid
    shots[241]=primary
    second=shots[285].copy()
    r,g,b=second[87:133,151:218].mean((0,1))
    if r<g+20 or r<b+20:
        # The first selection occasionally arrives during the AVD entrance
        # spring. If the controller discards it, recover the red from the
        # recorded purple variant, preserving the actual avatar and controls.
        second=shots[325].copy()
        field=second[:664]
        origin=field[170:390,107:192].mean((0,1))
        goal=np.array([175.,74.,81.])
        y,x=np.ogrid[:len(field),:780]
        mask=soft((np.hypot(x-390,y-264)-92)/2.5)
        light=soft((np.ptp(field,axis=2).astype('f')-6.)/43.)*mask
        recoloured=tint(field,origin,goal,mask)
        field[:]=np.clip(recoloured+(goal.mean()-origin.mean())*light[:,:,None],0.,255.)
    second[static]=grid
    shots[285]=second

class Edit:
    def __init__(self,t):
        shots={n:t.frame(n) for n in (56,91,141,188,241,285,325,371)}
        from peer_lift import Lift
        # On Android the card can still move by up to 3 px after f56.
        # Register all poses to the last settled orange frame before f60.
        if not t.ios:shots[56]=t.frame(59)
        self.lift=Lift(t,shots[56])
        self.material=None
        if not t.ios:
            android_anchors(t,shots)
            # Each selection may introduce a native tile layer even on
            # profiles that opened without a background emoji.
            from profile15 import PaletteMaterial,decorative
            self.material=PaletteMaterial(shots[285])
            for index in ((241,285,325,371) if decorative(t) else (285,325,371)):
                shots[index]=self.material.clean(shots[index])
        self.name,self.profile=[Pace(t.ios,p,shots) for p in (False,True)]
        for palette,frame in ((self.name,56),(self.profile,241)):
            if not registered(palette,shots[frame]):raise ValueError(('palette position',t.input,frame))
        # The native Android close is 12 frames early. Spend those exposures
        # on the final selection after the hand has settled, then replay each
        # moving frame once. Keep sufficient tail for the first-frame seam.
        self.begin=372 if t.ios else 365
        self.delay=0 if t.ios else 12
        if not t.ios:
            tile=shots[371][970:1110,44:368]
            for j,v in enumerate(t.stream(377,394),377):
                pos=cv.matchTemplate(v[970:1110,:530],tile,cv.TM_CCOEFF_NORMED)
                if pos.max()>.75 and pos.argmax()>=46:
                    self.delay=min(12,max(0,391-j))
                    break
        first=t.frame(0)
        for i,frame in enumerate(t.stream(418-self.delay,419),418-self.delay):
            if cv.absdiff(first,frame).mean()<2.5:
                self.delay=418-i
                break
        else:self.delay=0
        self.tail=deque(maxlen=self.delay+1)
        self.slide=None
        self.pages=None
        if t.ios:
            from page15 import Pages
            self.pages=Pages(t,self,shots)
            opening,closing=self.pages.still
            self.pages.still=(self.lift.stable(opening),closing)
        if not t.ios:
            from slide15 import Slide
            from peer_status import restore_status
            restore_status(shots,self.profile)
            self.slide=Slide(t,self,shots)
            from peer_poses import Poses
            self.poses=Poses(self,shots,t)
        self.notes='Manual 7+7 palette timing (420 frames), 6 name changes at 64/85/107/129/152/173, 6 profile changes at 244/268/294/318/343/366. Preserved local text and native motion. Exit hold +%d frames.'%self.delay
        if self.slide:
            self.notes=self.notes.split('Exit hold')[0]+'Profile page registered at all 28 incoming and all 28 outgoing positions from the English take. Restored native online label and held Android emoji poses during both colour previews.'
        if self.pages:
            self.notes=self.notes.split('Exit hold')[0]+'Foreground and parallax aligned at all 31 incoming and 24 outgoing positions. Retained status glyphs, full native handle, QR and native palette fade.'
        self.notes+=' Single lifted message and avatar over the cleared native wallpaper.'
    def __call__(self,i,f):
        if self.pages and (209<=i<=239 or 390<=i<=413):return self.pages.apply(i,f)
        if self.slide:
            held=self.poses.apply(i,f)
            if held is not None:return held
            projected=self.slide(i)
            if projected is not None:
                if 236<=i<251:self.profile.apply(projected,i)
                return projected
        if i>=self.begin:
            self.tail.append(f)
            f=self.tail[0].copy()
        self.name.apply(f,i)
        self.profile.apply(f,i)
        if i<=208:
            out=self.lift.apply(i,f)
            return self.poses.preload(i,out) if self.slide else out
        return f
