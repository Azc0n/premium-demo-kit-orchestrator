"""Finish two Android media scenes. Input is a normalized emulator recording."""
from common import *
import badge
class Download:
    def __call__(self,src,geo,i,f):
        import download8
        return download8.adjust_android(src,geo,i,self.accent(f))
    def accent(self,f):
        # Limit the accent correction to the blue of native file controls.
        # Retain coverage, antialiasing, numeric progress and the playback clock.
        area=f[211:,0:448]
        v=area.astype('i2')
        r,g,b=v.transpose(2,0,1)
        mask=(g-r>4)&(b-r>6)&(b-g>7)&(b>126)&(g>67)
        ys,xs=np.nonzero(mask)
        if not len(xs):return f
        p=area[ys,xs].astype('f')
        r,g,b=p.T
        intensity=soft((b-r-5)/98.)*soft((g-r-5)/42.)*soft((g-75.)/48.)
        # Restrict the key to the widget hue so the wallpaper stays unchanged.
        hue=(g-r)/np.maximum(b-r,1.)
        chroma=intensity*soft((hue-.29)/.13)*soft((.99-hue)/.08)
        p+=chroma[:,None]*np.float32([64,-42,1])
        area[ys,xs]=np.rint(p).clip(0,255).astype('uint8')
        return f
class AndroidFlight(badge.Flight):
    def status(self,src,geo,f):
        # Android starts fading its icons to white when the chat becomes
        # active. The still exposed portion of the list is white for another
        # 20 frames. Use the recorded glyph coverage on each side of the
        # actual moving edge, keeping the wallpaper, clock and battery sharp.
        if not hasattr(self,'typeplate'):
            self.typeplate=src.frame(geo.crop,140)[34:66].copy()
        for lo,hi in [(51,126),(665,732)]:
            plate=self.typeplate[:,lo:hi]
            alpha=np.clip((255.-plate.astype('f').mean(2))/153.,0.,1.)
            patch=f[34:66,lo:hi]
            t=(np.arange(32,dtype='f')[:,None,None]+1.)/33.
            surface=(1.-t)*f[33:34,lo:hi]+t*f[66:67,lo:hi]
            coverage=alpha[:,:,None]
            white=surface+(255.-surface)*coverage
            dark=(surface.min(2)>214.)[:,:,None]
            replacement=np.where(dark,plate,white)
            core=cv.dilate((alpha>.05).astype('u1'),np.ones((3,3),'u1'))>0
            patch[core]=np.rint(replacement[core]).clip(0,255).astype('uint8')
    def __init__(self,dest,donor):
        super().__init__('Android',dest)
        self.donor=engine.VideoSource(str(donor))
    def __call__(self,src,geo,i,f):
        if (86<=i<=115) or (185<=i<=213):
            self.status(src,geo,f)
        f=super().__call__(src,geo,i,f)
        if 250<=i<=289:
            # The camera missed one render tick during the last moving kiss
            # at 274. The other take has continuous motion in this interval.
            if i==250:self.patch=self.donor.frames(geo.crop,250,40)
            image=next(self.patch)
            f[532:940,327:778]=image[532:940,327:778]
        return f
def export(key,archive,out):
    path=archive/'Android'/key
    taps=read(path/'touches.json')
    if key=='profile_badge':
        proc=AndroidFlight(archive/'star',path.parent/'badge-alternate/cut.mov')
        n=300
        taps['taps'][1].update(x=157,y=367)
    elif key=='faster_download':
        proc=Download()
        n=540
    else:raise KeyError(key)
    render(path/'cut.mov',out/(key+'.mp4'),n,taps,proc)
if __name__=='__main__':
    for key in sys.argv[2:]:export(key,RAW,Path(sys.argv[1]))
