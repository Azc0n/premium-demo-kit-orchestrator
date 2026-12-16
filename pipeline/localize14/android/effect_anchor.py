"""Anchor the live AVD effect selector to the expanded draft's actual bounds."""
import cv2 as cv
import numpy as np

from android.effect_glass import _ease, _rounded
from android.effect_motion import Front


def paste(frame, layer, x, y, mask):
    h, w = layer.shape[:2]
    dst = frame[y:y+h, x:x+w]
    dst[:] = np.rint(dst + (layer.astype('f')-dst)*mask[...,None]).clip(0,255).astype('u1')


class Anchor:
    """The compact menu, list and effects share one stationary message."""
    def __init__(self, take, grid, preview, offset, ready):
        from overlay import engine
        self.grid = grid
        self.preview = preview
        self.sent = take.frame(612)
        # An unobstructed native exposure after all the hearts have floated
        # past the text. The send arrow and the draft share the same plate.
        full = take.frame(317)
        self.back = full.copy()
        # Interpolate only within the occluded region of the source glass.
        # Clamp both boundaries to the exposed native dimmer, including
        # the 21 px gap and the two floating dots above the draft.
        y,x=np.ogrid[0:1170,0:780]
        box=_ease((x-92.)/49.)*_ease((767.-x)/29.)*_ease((y-82.)/66.)
        lower=full[657:663].astype('f').mean(0)
        lower[48:133]=lower[135]
        lower[583:671]=lower[577]
        top=full[121:138].astype('f').mean(0)
        field=cv.resize(np.stack((top,lower)),(780,530))
        sides=cv.resize(np.hstack((full[122:652,107:108],full[122:652,765:766])),(780,530))
        t=np.sin(np.pi*np.arange(530,dtype='f')/530.)[:,None,None]
        fill=field+(.72*t)*(sides-field)
        self.back[122:652]=np.rint(full[122:652]+box[122:652,:,None]*(fill-full[122:652])).clip(0,255)
        region = full[687:724,25:575,1]
        match = cv.matchTemplate(preview.menu[:489,25:575,1],region,cv.TM_CCOEFF_NORMED)
        self.dy = 687-int(match.argmax())
        if match.max() < .86 or not 262 <= self.dy <= 358:
            raise ValueError(('Unknown draft position',take.code,self.dy,match.max()))
        self.bottom = 465+self.dy
        # The last particles are sometimes below the draft in the source.
        # Only use the clean native dimmer there, never an old particle.
        # Sample the entire action menu at its own measured width. The
        # background outside its rounded silhouette belongs to the draft.
        bottom=self.bottom+8
        clean=preview.menu.copy()
        # A one-line draft ends above the original menu's bottom. Only
        # use the uncovered backing at and below the first clear row.
        if bottom < 810:
            clean[bottom:810] = clean[810]
        alpha=_ease((y-bottom)/57.)
        alpha=np.maximum(alpha,_ease((np.ptp(full.astype('f'),axis=2)-89.)/24.)*(y>=bottom))
        paste(self.back,clean,0,0,alpha)
        mask=np.uint8((preview.menu[477:820].min(2)>190)&(preview.menu[477:820, :, 1]>221))
        left,top,w,h,_=max(cv.connectedComponentsWithStats(mask)[2][1:],key=lambda v:v[-1])
        if abs(w+left-683)>4 or abs(h-295)>5:
            raise ValueError(('Unregistered menu',take.code,left,top,w,h))
        self.action_left=left
        self.actions=preview.menu[top+477:top+477+h,left:left+w].copy()
        self.action_top=top+477+self.dy
        self.action_mask=_rounded(w,h,23)
        self.compact = ready[190+offset:330+offset,83:735].copy()
        self.panel = grid.open.copy()
        # Grid corners may contain a few pixels of the original dimmer.
        for col in (0,7):
            a=10+70*col
            tile=self.panel[5:75,a:a+70]
            if not col: tile[:11,:13]=251
            else: tile[:11,-13:]=251
        self.gift = Front('../stickers/08',take.frame(526),526,75)
        self.hearts_y = grid.hearts.y
        self.effect_inset = self.gift.y
        # Use the same original touch times and pressure rings as the take.
        points=[engine.Tap(1,'tap',150,151.,601.*402/780),
                engine.Tap(2,'tap',265,351.,601.*402/780),
                engine.Tap(5,'tap',600,373.,(self.bottom-37)*402/780)]
        self.touches = engine.Overlay(points,engine.RING,780/402,0,780,1170,log=lambda *a:None)
        self.heart = self.compact.copy()
        # The selected heart has a grey halo in the native compact menu.
        # Sample its fully visible state, before the balloons reach it.
        tile = take.frame(169)[242+offset:318+offset,255:331]
        self.heart[52:128,172:248] = tile
        # Keep the unselected heart present even if it arrives as late
        # as the thumbs on a cold AVD. Exclude the grey selection halo.
        heart = self.compact[52:128,172:248]
        if np.count_nonzero(heart[:,:,1]<145) < 1050:
            opacity = _ease((tile[:,:,0].astype('f')-tile[:,:,1]-1.)/12.)
            paste(self.compact,tile,172,52,opacity)
        self._register_send(take)

    def _register_send(self, take):
        # Match short text runs, since line breaks and even the end of
        # the first line can change when the timestamp joins the message.
        matches = []
        for x in range(32,516,96):
            sample = self.back[690:722,x:x+168,1]
            if sample.std() < 10:
                continue
            corr = cv.matchTemplate(self.sent[401:772,:,1],sample,cv.TM_CCOEFF_NORMED)
            _,score,_,(u,v) = cv.minMaxLoc(corr)
            matches.append((score,u-x,v-289))
        score,dx,dy = max(matches)
        if score < .68 or not (58 <= dx <= 150 and -60 <= dy <= 35):
            raise ValueError(('Unknown send destination', take.code, score, dx, dy))
        top = 673+dy
        r,g,b = cv.split(self.sent)
        green = (g>240)&(r>190)&(b<214)
        end = 730+int(np.flatnonzero(green[730:790].sum(1)>244)[-1])+1
        left = int(np.flatnonzero(green[top+16:top+52].sum(0)>14)[0])
        self.bubble = self.sent[top:end,left:755].copy()
        self.send_mask = _rounded(755-left,end-top,27)
        self.destination = (left,top)
        self.start = (max(12,left-dx),673)
        # Recover just the two selected-gift badges. A temporal median
        # keeps foreground balloons out of these small, stationary marks.
        self.selected = self.back.copy()
        for x,y in [(651,self.bottom-19),(750,self.bottom-7)]:
            region = np.s_[y-15:y+15,x-15:x+15]
            mark = np.median([take.frame(i)[region] for i in (476,490,500,515,524,530,538)],0)
            self.selected[region] = mark
        # Keep the menu dismissal independent of text motion. During the
        # lift the chat is still out of focus. Resolve it once aligned.
        self.defocus = cv.resize(cv.resize(self.sent,(20,30),interpolation=cv.INTER_AREA),
                                 (780,1170),interpolation=cv.INTER_CUBIC)

    def send(self,i):
        p = float(_ease((i-600.)/12.))
        amount = float(_ease((i-606.)/6.))
        out = cv.addWeighted(self.defocus,1.-amount,self.sent,amount,0.)
        menu = self.preview.depth.copy()
        self.tray(menu,0.,True)
        if amount < 1.:
            n = min(len(self.actions),1170-self.action_top)
            paste(menu,self.actions[:n],self.action_left,self.action_top,self.action_mask[:n])
            v = float(_ease((i-600.)/7.))
            out = cv.addWeighted(menu,1.-v,out,v,0.)
        x,y = (round(a+(b-a)*p) for a,b in zip(self.start,self.destination))
        paste(out,self.bubble,x,y,self.send_mask)
        overlay = out.copy()
        self.particles(overlay,i)
        self.touches.apply(i,overlay)
        return cv.addWeighted(out,amount,overlay,1.-amount,0.)

    def tray(self,out,p,closing,selected=0.):
        """Grow upward from the bottom edge. Keep the two hands on one row."""
        height = round(140+353*p)
        width = round(652-70*p)
        x, y = 735-width,652-height
        mask = _rounded(width,height,round(48-9*p))
        if p <= 0:
            tray = self.compact
            if selected:
                tray = cv.addWeighted(tray,1.-selected,self.heart,selected,0.)
            paste(out,tray,83,512,mask)
            return
        panel = self.grid.final if closing else self.panel
        if p >= 1:
            if not closing:
                panel=panel.copy()
                for col in range(2):
                    cx=56+77*col
                    panel[5:75,10+70*col:80+70*col]=self.compact[54:124,cx-35:cx+35]
            paste(out,panel,153,159,mask)
            return
        paper = np.full((height,width,3),251,'u1')
        if closing:
            # Reveal the original top portion of the sticker tray while it
            # recedes into its compact state. The send control never moves.
            strength=float(_ease((p-.18)/.48))
            paper[:,-582:]=cv.addWeighted(paper[:,-582:],1.-strength,panel[:height],strength,0.)
            alpha=1.-float(_ease((p-.02)/.43))
            if alpha:
                paper[:140]=cv.addWeighted(paper[:140],1.-alpha,self.compact[:,-width:],alpha,0.)
        else:
            # The decoded rows stay attached to the top as the tray grows.
            # Avoid remapping the text and artwork with a vertical stretch.
            center=round(89-49*p)
            other=center+35
            n=height-other
            if n>0:
                paper[other:,-582:]=panel[75:75+n]
            a = float(1.-_ease(p*5.))
            if a:
                paper[:49] = cv.addWeighted(paper[:49],1.-a,self.compact[:49,-width:],a,0.)
            for col in range(8):
                shift=round(56+77*col-(11+7*col)*p)
                if col<2:
                    cx=56+77*col
                    tile=self.compact[54:124,cx-35:cx+35]
                elif col == 7 and p < .46:
                    tile=self.compact[54:124,564:634]
                else:
                    tile=panel[5:75,10+70*col:80+70*col]
                paper[center-35:center+35,shift-35:shift+35]=tile
        paste(out,paper,x,y,mask)

    def particles(self,out,i):
        actor=self.gift if i>=548 else self.grid.hearts
        t=i-actor.start
        if not 0<=t<181:
            return
        layer=actor.render(t)
        actor.cache.clear()
        y=self.effect_inset if i>=548 else self.hearts_y
        dst=out[y:y+600,180:]
        # rlottie returns premultiplied channels in the native colour order.
        alpha=layer[:,:,3:].astype('f')/255.
        dst[:]=np.rint(layer[:,:,:3]+(1.-alpha)*dst).clip(0,255).astype('u1')

    def apply(self,i,f):
        if i<61 or i>=612 or 286<=i<=547:
            return f
        if i>600:
            return self.send(i)
        closing=i>=548
        p=float(_ease((i-265)/15.)) if not closing else 1.-float(_ease((i-548)/20.))
        out=(self.selected if closing else self.back).copy()
        n=min(len(self.actions),1170-self.action_top)
        opacity=(1.-_ease((p-.16)/.55))*_ease((i-63.)/12.)
        if opacity>0:
            paste(out,self.actions[:n],self.action_left,self.action_top,self.action_mask[:n]*opacity)
        halo = float(_ease((i-149)/6.)*_ease((266-i)/6.))
        self.tray(out,p,closing,halo)
        self.particles(out,i)
        self.touches.apply(i,out)
        if i<79:
            ease=float(_ease((i-60.)/15.))
            base=cv.addWeighted(self.preview.under,1.-ease,self.preview.flat,ease,0.)
            return cv.addWeighted(base,1.-ease,out,ease,0.)
        return out
