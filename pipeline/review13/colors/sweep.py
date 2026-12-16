"""Two continuous palette previews driven by the swatches of the device takes."""
from pathlib import Path
import sys,hashlib,json,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from overlay import D,ROOT,cv,np,soft,blit,render,read
from common import write

def tint(src,orig,goal,amount):
    # Rotate the chroma plane. The neutral axis (black text, the status
    # glyphs and the lower fade into the table) stays exactly in place.
    n=np.ones(3)/math.sqrt(3.)
    a=orig-np.mean(orig)
    b=goal-np.mean(goal)
    if np.linalg.norm(a)<5.:return src
    u=a/np.linalg.norm(a)
    v=np.cross(n,u)
    w=b/max(.001,np.linalg.norm(b))
    ratio=np.clip(np.linalg.norm(b)/np.linalg.norm(a),.19,1.28)
    transform=np.outer(n,n)+ratio*(np.outer(w,u)+np.outer(np.cross(n,w),v))
    tinted=cv.transform(src,transform.astype('f'))
    result=src.copy()
    blit(result,tinted,amount)
    return result

class Palette:
    def __init__(self,ios,profile,takes):
        self.ios=ios
        self.profile=profile
        if profile:
            self.x=[119,197,273,351,429,507,585,662] if ios else [89,175,260,345,431,516,601,687]
            self.y=[1009,1091] if ios else [991,1081]
            self.radius=31. if ios else 35.
            self.sequence=[0,1,2,3,4,5,6,7,15,14,12,11,10,9,8,13]
            self.first,self.last=241,372
            self.span=np.s_[:941,:] if ios else np.s_[:664,:]
            anchors=[241,285,325,371]
            original=[0,3,12,13]
        else:
            self.x=[123+89*k for k in range(7)] if ios else [93+99*k for k in range(7)]
            self.y=[880,969,1058] if ios else [883,979,1077]
            self.radius=34.5 if ios else 39.
            # The palettes have the same accents but different column orders.
            # Visit the complete grid, and stop on the purple heart preview.
            self.sequence=[2,1,0,3,4,5,6,13,12,11,10,9,8,7,14,15,16,17,20,19,18] if ios else [1,0,2,3,4,5,6,13,12,11,10,9,8,7,14,15,16,17,18,20,19]
            self.first,self.last=54,197
            self.span=np.s_[240:685,128:732] if ios else np.s_[228:649,186:703]
            anchors=[56,91,141,188]
            original=[2,10,14,18] if ios else [1,7,14,19]
        self.cells=[(x,y) for y in self.y for x in self.x]
        self.clear=takes[anchors[0]].copy()
        # Remove only the first selection ring, from the next clean exposure.
        x,y=self.cells[original[0]]
        side=int(self.radius)+4
        box=np.s_[y-side:y+side,x-side:x+side]
        self.clear[box]=takes[anchors[1]][box]
        self.surfaces={}
        for idx in self.sequence:
            j=original.index(idx) if idx in original else (0 if profile and idx<8 else 2 if profile else min(idx//7+1,3))
            old=takes[anchors[j]][self.span].copy()
            y,x=np.ogrid[:old.shape[0],:old.shape[1]]
            mask=np.ones(old.shape[:2],'f')
            def skip(x0,y0,x1,y1):
                mask[y0:y1,x0:x1]=0.
            if profile:
                cx,cy,r=(390,264,116.5) if ios else (390,264,93.)
                mask*=soft((np.hypot(x-cx,y-cy)-r+1.)/2.5)
                # In grayscale and orange areas restore the moving wave
                # from the actual exposure below, after the tint.
            elif ios:
                skip(0,139,604,244)
                skip(462,255,589,379)
                skip(149,0,201,50)
            else:
                skip(0,48,517,240)
                skip(383,247,506,379)
            if profile:
                # Bake an empty patch into the tone map before hue rotation.
                # The live hand is composited only once, in its original colours.
                q=np.s_[378:463,489:555] if ios else np.s_[374:446,450:524]
                area=old[q]
                row=area[:,-5:].mean(1,keepdims=True)
                area[:]=np.rint(row)
                if ios:
                    skip(70,772,715,941)
            if idx not in original:
                def chip(k):
                    x0,y0=self.cells[k]
                    a=self.clear[y0-18:y0-8,x0-18:x0-8]
                    return np.median(a,axis=(0,1))
                old=tint(old,chip(original[j]),chip(idx),mask)
            self.surfaces[idx]=old
        self.rings={}
        for idx,(cx,cy) in enumerate(self.cells):
            r=self.radius
            l,t=cx-side,cy-side
            clip=np.s_[t:cy+side,l:cx+side]
            patch=self.clear[clip]
            s=(r-5.4)/r
            pressed=cv.warpAffine(patch,np.float32([[s,0,side*(1.-s)],[0,s,side*(1.-s)]]),(2*side,2*side),flags=cv.INTER_CUBIC)
            y,x=np.ogrid[t:cy+side,l:cx+side]
            d=np.hypot(x+.5-cx,y+.5-cy)
            ink=patch.copy()
            blit(ink,251.,soft((r-3.2-d)/1.3))
            blit(ink,pressed,soft((r-6.8-d)/1.3))
            self.rings[idx]=clip,ink
    def apply(self,f,i):
        if not self.first<=i<=self.last:return
        pos=np.clip((i-self.first-2.)/(self.last-self.first-5.),0.,1.)*(len(self.sequence)-1)
        n=min(len(self.sequence)-2,int(pos))
        a,b=self.sequence[n:n+2]
        k=soft(pos-n)
        ease=soft((i-self.first)/3.)*soft((self.last-i)/3.)
        mixed=cv.addWeighted(self.surfaces[a],1.-k,self.surfaces[b],k,0.)
        if self.profile:
            # The wave, emoji and avatar keep the recorded clock. Only
            # change the surface underneath the yellow moving hand.
            q=np.s_[378:463,489:555] if self.ios else np.s_[374:446,450:524]
            live=f[q].copy()
            # Recover antialiasing over the local colour, including
            # the grey movement marks outside the TGS silhouette.
            bg=live[:,-5:].mean(1,keepdims=True)
            dst=mixed[q].astype('f')
            delta=live.astype('f')-bg
            alpha=np.clip(np.linalg.norm(delta,axis=2)/138.,0,1)
            alpha=np.maximum(alpha,soft((live[:,:,0].astype('f')-202.)/43.)*soft((live[:,:,1].astype('f')-119.)/42.))
            mixed[q]=np.clip(np.rint(live+(dst-bg)*(1-alpha[:,:,None])),0,255)
        elif self.ios:
            mixed[0:50,149:201]=f[self.span][0:50,149:201]
            mixed[139:244]=f[self.span][139:244]
        else:mixed[48:240]=f[self.span][48:240]
        blit(f[self.span],mixed,ease)
        # Paint the white annulus on the actual cell, not a fingertip
        # superimposed on the palette. Ease its transfer across neighbours.
        for idx in self.sequence:
            roi,pressed=self.rings[idx]
            w=1.-k if idx==a else k if idx==b else 0.
            material=self.clear[roi] if w==0 else cv.addWeighted(self.clear[roi],1.-w,pressed,w,0.)
            blit(f[roi],material,ease)

def master(platform):
    source=D/'colors'/(platform+'.mp4')
    dest=D/'edits'/platform/'peer_colors.mp4'
    def update(src,geo,i,f):
        if i==0:
            takes={n:src.frame(geo.crop,n) for n in (56,91,141,188,241,285,325,371)}
            update.palettes=[Palette(platform=='iOS',flag,takes) for flag in (False,True)]
        for palette in update.palettes:palette.apply(f,i)
        return f
    render(source,dest,420,dict(taps=[]),update)
    return dict(sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
        taps=[t for t in read(ROOT/'pipeline/review12/review/touches.json')[platform+'/peer_colors.mp4']['taps']
              if t['frame'] in (30,205,378)])

if __name__=='__main__':
    write(D/'colors/taps.json',{p+'/peer_colors.mp4':master(p) for p in ('Android','iOS')})
