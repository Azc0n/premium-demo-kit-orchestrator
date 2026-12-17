"""Review 13 localized service-message shimmer and native redacted screenshot close."""
from pathlib import Path
import importlib.util
import inspect
import sys
import cv2 as cv
import numpy as np
from overlay import soft,ROOT

def closing(t):
    # Use the actual Review 9/13 compositing routine with the normalized RGB
    # frames already in memory. Keep its icon, type shaping, shutter, easing,
    # breathing, outline and keyboard. No intermediate re-encode or English plate.
    path=ROOT/'pipeline/review5-ios/post/pm-finish.py'
    spec=importlib.util.spec_from_file_location('pm_finish_ios14',path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    src=inspect.getsource(module.cmd_scene)
    header=src[src.index('    # V5 refined'):src.index('    out_path = os.path.abspath')]
    header=header.replace('    label_np = np.asarray(label','''    if lw_>708:
        label=label.resize((708,round(708*lh_/lw_)),Image.LANCZOS)
        lw_,lh_=label.size
    label_np = np.asarray(label''')
    still=src[src.index('    still_im = '):src.index('    for f, live in enumerate')]
    step=src[src.index('        if f < args.start + 38:'):src.index('        enc.stdin.write(np.uint8')]
    # The original 1206-pixel pass uses output-space margins only for these fades.
    step=step.replace('lh_ - 24.) / 45.', 'lh_ - 15.5) / 29.1').replace('142.)/64.', '92.)/41.')
    body=('def frames(args,still,status_alpha):\n'
          '    h,w=1170,780\n'
          '    screen_h,k,band_h=len(still),1.,len(status_alpha)\n'+
          header+still+'    def apply(f,live):\n'+step+
          '        return np.uint8(np.clip(out, 0, 255))\n'
          '    return apply\n')
    # Only trusted local Python from the production compositor is loaded.
    # Localized strings are values passed through argv, never source code.
    exec(compile(body,str(path),'exec'),module.__dict__)
    args=module.build_parser().parse_args(['scene','--in',str(t.input),'--out',str(t.dir/'unused.mkv'),
        '--label',t.strings['Screenshot Blocked'],'--still','645','--status-frame','253',
        '--device-mask',str(Path(__file__).resolve().parents[1]/'bootstrap/bezels/iOS Top.png')])
    keyboard=np.asarray(module.Image.open(path.with_name('pm-keyboard.png')).convert('RGB'))
    keyboard=cv.resize(keyboard,(780,round(len(keyboard)*780/keyboard.shape[1])),interpolation=cv.INTER_AREA)
    # Validate that the native device has actually hidden the chat contents.
    empty=min([t.frame(i) for i in (635,642,645,650)],key=lambda a:a[275:715].std((0,1)).mean())
    if empty[275:715].std((0,1)).mean()>28:raise ValueError('Cannot verify redacted frame')
    s=t.frame(185)[:105].astype('f').mean(axis=2)
    base=np.median(s)+45.
    alpha=np.zeros_like(s)
    for x,y in ((72,216),(510,734)):
        q=np.s_[44:83,x:y]
        alpha[q]=np.clip((s[q]-base)/max(1.,235.-base),0,1)
    if np.count_nonzero(alpha>.7)<560:raise ValueError('Status bar alpha key missing')
    return module.frames(args,np.vstack((empty,keyboard[:291])),alpha[...,None])

def bounds(f,ios):
    # The capsule is centered but can vary in width by over 300 px.
    luma=cv.cvtColor(f[928:1070],cv.COLOR_RGB2GRAY)
    mid=(1030 if ios else 1024)-928
    level=np.percentile(luma[mid-8:mid+8,266:514],28)
    candidates=[]
    for offset in (7,10,13,17,21):
        mask=(luma<=level+offset).astype('u1')
        mask=cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((5,5),'u1'))
        _,_,stats,centres=cv.connectedComponentsWithStats(mask)
        for l,t,w,h,n in stats[1:]:
            x,y=l+w/2,t+h/2
            if abs(x-390)>11 or abs(y-mid)>22 or h<35 or h>93 or w<154 or n<.64*w*h:continue
            penalty=abs(x-(388 if ios else 390))+abs(t+h-mid-22)+abs(h-44)*.14
            candidates.append((penalty,x,928+y,w,h))
    if not candidates:raise ValueError(('No sharing service bubble found',level))
    return min(candidates)[1:]

def lip(f):
    # The left margin stays white through all three translated detail rows.
    white=(f[:1040,126:154].min(2).mean(1)>234).astype('i4')
    lines=np.flatnonzero(np.convolve(white,np.ones(16),'valid')>=14)
    return int(lines[0])+2 if len(lines) else 1170

class SharingSheet:
    def __init__(self,t):
        self.top=lip(t.frame(251))
        self.shift=max(0,114-self.top)
        if not self.shift:return
        # On long translations the real simulator places the hand under
        # Dynamic Island. Rebalance only the three blank gaps in the intro.
        # Keep the text, baseline, font, button and tap at their native size.
        self.frames={}
        # Use the new English capture as a hand-only source when another
        # language pushes its native icon behind the island. Never depend
        # on the neighboring Review export.
        if self.top<74:
            from approved import master
            donor=master('en','ios','pm_noforwards')
            if not donor.exists():
                # A second, already localized short sheet is just as suitable.
                for lang in ('de','it','es','ko','ms','uk','ru'):
                    other=master(lang,'ios','pm_noforwards')
                    if other.exists() and lang!=t.code:
                        donor=other
                        break
            if not donor.exists():
                raise FileNotFoundError('Record the short English pm_noforwards sheet before this locale')
            from reprise15 import candidates
            for frame,a in candidates(donor,range(184,301)):
                sy=lip(a)
                if sy>800:continue
                self.frames[frame]=a[sy+34:sy+266,255:525].copy()
        self.close=t.frame(251)[self.top+22:self.top+133,8:121].copy()
        self.background=t.frame(185)
        self.base=float(self.background[1:14,145:202,0].mean())
        self.tint=float(t.frame(196)[1:14,145:202,0].mean())
    def apply(self,i,f):
        if not self.shift or not 184<=i<=304:return
        y=lip(f)
        d=round(self.shift*soft((586.-y)/388.))
        if d<1 or y+388>=1170:return
        pos=y+d
        h=pos+63
        raw=f.copy()
        # Extend the same dimmed native profile up to the translated lip.
        ref=self.background[:h]
        if y>22:level=float(raw[1:14,145:202,0].mean())
        else:level=self.tint
        shade=np.clip(level/self.base,.5,1.)
        w=soft((ref[:,:,1].astype('f')-149.)/86.)
        field=ref.astype('f')*(shade+(1.-shade)*w[:,:,None])
        yy,xx=np.ogrid[:h,:780]
        xoff=np.maximum(0.,62.-np.minimum(xx,779-xx))
        radius=np.hypot(xoff,np.maximum(0.,pos+62.-yy))
        alpha=soft((63.-radius)/2.)
        # The pill and glyphs stay registered against the stationary profile.
        keep=soft((y-yy)/5.) if y>112 else np.zeros_like(yy)
        bg=field+(raw[:h]-field)*keep[:,:,None]
        f[:h]=np.rint(bg+(250.-bg)*alpha[:,:,None])
        f[h:y+373]=250
        yy,xx=np.ogrid[22:133,8:121]
        disk=soft((52.-np.hypot(yy-74.,xx-62.))/4.)[:,:,None]
        region=f[pos+22:pos+133,8:121]
        region[:]=np.rint(region+(self.close.astype('f')-region)*disk)
        # Preserve the photographed hand as it settles. Reconstruct the
        # obscured fingertips only from the same hand earlier in this take.
        hand=raw[y+34:y+266,255:525].copy()
        if self.top<74:
            hand=self.frames.get(i,hand)
        start=y+34+round(.60*d)
        skip=max(0,pos+3-start)
        area=f[start+skip:start+len(hand),255:525]
        pixels=hand[skip:]
        ink=soft((np.ptp(pixels,axis=2).astype('f')-2.)/12.)
        area[:]=np.rint(area+(pixels.astype('f')-area)*ink[:,:,None])
        title=y+282+round(.225*d)
        f[title:title+80]=raw[y+282:y+362]

def verify_menu(t):
    """A successful open alone can leave all seven native commands visible."""
    log=t.raw/'autopilot.log'
    if log.exists():
        events=[line for line in log.read_text(errors='replace').splitlines()
                if 'removeRestrictedItems:' in line and 'rows to the dust' in line]
        if events and 'removeRestrictedItems: 4 rows to the dust' not in events[-1]:
            raise ValueError('Sharing menu failed to remove all four localized rows: '+events[-1])
    # The native highlight must precede the upward regrouping of the
    # available actions. Use the menu area and the panel's upper edge,
    # not the stationary wallpaper, for these independent measurements.
    def panel(i):
        return t.frame(i)[520:1010,170:657].astype('i2')
    neutral=panel(433)
    glow=panel(477)-neutral
    red=int(np.count_nonzero(glow[...,0]-glow[...,1]>55))
    moved=float(np.abs(panel(552)[:150]-neutral[:150]).mean())
    if red<32000 or moved<35.:
        raise ValueError(f'Sharing menu missing red highlight or collapse: {red}, {moved:.1f}')
    return f' Native menu highlight and collapse checked at frames 433, 477, 552 ({red}, {moved:.1f}).'

class Edit:
    def __init__(self,t):
        self.ios=t.ios
        from profileclock import Opening
        self.opening=Opening(t)
        menu=verify_menu(t) if self.ios else ''
        self.material=None
        if not self.ios:
            from service14 import Sharing
            self.sharing=Sharing(t.frame(350))
            from profile15 import Profile,decorative
            if decorative(t):
                self.material=Profile(t)
                menu+=' Restored undecorated profile from the local recording.'
        self.close=closing(t) if t.ios else None
        if self.ios:
            self.sheet=SharingSheet(t)
            self.flash=self.close(630,t.frame(630))
            self.hold=self.close(668,t.frame(668))
        cx,cy,w,h=bounds(t.frame(350),t.ios)
        y,x=np.ogrid[928:1070,:780]
        radius=min(h*.5,23.)
        dx,dy=np.maximum(0.,abs(x+.5-cx)-w*.5+radius),np.maximum(0.,abs(y+.5-cy)-h*.5+radius)
        d=np.hypot(dx,dy)-radius
        self.mat=(.76+.52*np.exp(-((d+1.5)/2.2)**2))*soft((1.-d)/2.5)
        self.pos=x-cx+(y-cy)*.41
        self.span=w+349.
        self.notes='Review 13: highlight tracked to service bubble %dx%d at %.1f,%.1f and localized blocked screenshot (%s) with shutter ramp and fixed hold.'%(w,h,cx,cy,t.strings['Screenshot Blocked'])+menu
        if self.opening.lag:self.notes+=' Profile opening aligned to English (%+d native slots).'%self.opening.lag
        if not self.ios:self.notes+=' Android shutter at f627–629 uses the Review 13 three-sample ramp.'
    def __call__(self,i,f):
        source,f=self.opening.apply(i,f)
        if self.material:self.material.apply(source,f)
        if not self.ios and 305<=i<=629:self.sharing.apply(f)
        if 319<i<375:
            q=self.pos+(.5-(i-319.)/56.)*self.span
            beam=.19*np.exp(-.5*(q/61.)**2)+.26*np.exp(-.5*(q/21.)**2)
            raw=f[928:1070]
            raw[:]=np.rint(raw+(255.-raw)*(beam*self.mat)[...,None])
        if self.ios:
            self.sheet.apply(i,f)
            # Exact shutter exposure and protected hold from review9/ios17,
            # retained by Review 13. The card stays registered under the label.
            if 625<i<630:
                amount=soft((i-625)/5.)**1.3
                return cv.addWeighted(f,1.-amount,self.flash,amount,0.)
            if i==630:return self.flash
            if 668<=i<749:return self.hold
            if 630<=i<768:return self.close(i,f)
        if not self.ios and 627<=i<630:
            # The amount is keyed by the shutter clock, independent of
            # the callback that hides the chat on the actual AVD.
            amount=(.077,.30,.68)[i-627]
            f=cv.convertScaleAbs(f,alpha=1.-amount,beta=255.*amount)
        if not self.ios and (632<=i<=636 or 756<=i<=760):
            gain=soft((636.-i)/2.) if i<700 else soft((i-756.)/1.5)
            x=np.arange(324,456,dtype='f')[None,:,None]
            a=f[:110,308:324].mean(1,keepdims=True)
            b=f[:110,456:472].mean(1,keepdims=True)
            area=f[:110,324:456]
            area[:]=np.rint(area*(1.-gain)+(a+(b-a)*(x-316.)/148.)*gain)
        return f
