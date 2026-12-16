"""Replace the native demo script's in-place spinner with an extrusion of
the composer icon, timed between the arrival of Send and the next tap."""
from pathlib import Path
import sys,subprocess,math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from overlay import *

class Smile:
    def __init__(self,platform):
        self.ios=platform=='iOS'
        self.cx,self.cy=(636.,532.) if self.ios else (62.,543.)
        self.start=68 if self.ios else 69
        self.end=self.start+54
        self.folder=D/'smile'
        self.r=57 if self.ios else 50
    def plate(self,src,geo):
        x,y=int(self.cx),int(self.cy)
        w=self.r
        self.area=np.s_[y-61:y+61,x-w:x+w]
        base=src.frame(geo.crop,68 if self.ios else 67)[self.area].copy()
        self.startplate=src.frame(geo.crop,67)[self.area]
        self.endplate=src.frame(geo.crop,129 if self.ios else 132)[self.area]
        if self.ios:
            # Frame 68 is clean only inside the old smile. At its far
            # right edge Send is still growing, so keep the settled wing
            # of the paper plane where it meets the expanding mask.
            base[:,w+40:]=self.endplate[:,w+40:]
            self.startplate=self.startplate.copy()
            self.startplate[:,w+40:]=self.endplate[:,w+40:]
        else:
            band=np.linspace(0,1,62,dtype='f')[None,:,None]
            base[30:92,19:81]=np.rint(base[30:92,19:20]*(1.-band)+base[30:92,80:81]*band)
        self.clean=base
        self.aperture=np.hypot(np.arange(-61,61)[:,None],np.arange(-w,w))
    def __call__(self,src,geo,i,f):
        if i<68 or i>self.end+5:return f
        if not hasattr(self,'clean'): self.plate(src,geo)
        f=f.copy()
        # Use the original clear material under the smile only. The moving
        # caret, keystrokes, tap circle and microphone-to-send stay live.
        visible=min(soft((i-self.start)/4.),soft((self.end-i)/5.))
        margin=min(soft((i-67)/10.),soft((self.end-i+5)/9.))
        cover=soft((33.+(28. if self.ios else 24.)*margin-self.aperture)/4.)
        landing=self.startplate if i<89 else self.endplate
        blit(f[self.area],landing,cover)
        if visible<=0:return f
        static=f[self.area].copy() if visible<1 else None
        blit(f[self.area],self.clean,cover)
        t=np.clip((i-self.start)/(self.end-self.start),0.,1.)
        # Integrate the turn over the exposure. The icon lifts off before
        # moving inward and is face-on before the button recovers its ink.
        alpha=1.
        lift=soft((t-.06)/.305)*soft((.916-t)/.355)
        offset=soft((t-.105)/.292)*soft((.858-t)/.336)
        x=self.cx+(-1 if self.ios else 1)*offset*(91.+10.*math.sin(2*math.pi*t))
        y=self.cy-lift*(129.+9*math.sin(math.pi*t*2))
        size=((38. if self.ios else 42.)+133.*lift)*1.256
        l=max(0,int(x-size*.66))
        top=int(y-size*.66)
        tile=f[top:round(y+size*.73),l:round(x+size*.66)]
        h,w=tile.shape[:2]
        out=np.zeros((h,w,4),'f')
        j=round(t*54)
        for k,gain in enumerate((.22,.56,.22)):
            img=cv.imread(str(self.folder/f'{j:03d}-{k}.png'),-1)
            px=cv.cvtColor(img,cv.COLOR_BGRA2RGBA).astype('f')
            px[:,:,3]*=alpha/255.
            px[:,:,:3]*=px[:,:,3:]
            res=round(1.4*size)
            pic=cv.resize(px,(res,res),interpolation=cv.INTER_AREA)
            scale=size/res
            mat=np.float32([[scale,0,x-l-size*.5+.5*(scale-1.)],[0,scale,y-top-size*.5+.5*(scale-1.)]])
            out+=gain*cv.warpAffine(pic,mat,(w,h),flags=cv.INTER_CUBIC)
        a=np.clip(out[:,:,3],0.,1.)
        diffuse=cv.GaussianBlur(a,(0,0),2.+7.*lift)
        shift=round(1+7*lift)
        diffuse=np.roll(diffuse,shift,axis=0)
        diffuse[:shift]=0.
        shadow=(1.-diffuse[:,:,None]*lift*np.float32([.38,.45,.19]))
        tile[:]=np.rint(np.clip(tile*(1.-a[:,:,None])*shadow+out[:,:,:3],0,255))
        # The flat glyph and the metal icon meet face on. Crossfade
        # complete exposures at the identical centre, never two outlines
        # still moving past each other.
        if static is not None:blit(f[self.area],static,1.-visible)
        return f

if __name__=='__main__':
    folder=D/'smile'
    folder.mkdir(parents=True,exist_ok=True)
    source=Path(__file__).with_name('model.swift')
    last=folder/'054-2.png'
    if not last.exists() or source.stat().st_mtime>last.stat().st_mtime:
        subprocess.run(['swiftc','-O','-suppress-warnings',source,'-o',folder/'make'],check=True)
        subprocess.run([folder/'make',folder],check=True)
    publish('animated_emoji',Smile)
