"""Restore the scrolling channel behind its floating subscriber controls."""
from pathlib import Path
import numpy as np
import cv2 as cv
import sys
R=Path(__file__).resolve().parents[3]
D=R/'.local/create13/ads'

def android():
    sys.path.insert(0,str(R/'pipeline/review10/android'))
    import render
    previous=render.install_passes
    def install():
        import channel_take as c, r8glide
        from layers import smooth,over,wallpaper,diffuse
        from bars import toolbar
        from r9bottom import show_handle
        def channel(edit,i):
            raw=c.take(edit)
            f=raw[i].copy()
            paper=wallpaper('no_ads','Gaming',c.ORIGIN)
            c.scroll(raw,i,f,paper)
            c.film(raw,i,f)
            # The full display extends for 160 px past the output crop.
            # Continue the SAME scroll displacement to the lower safe area.
            track=r8glide.plan('no_ads').get(i)
            if track:
                amount=track[0]
                tail=raw[i][1020+amount:1135+amount]
                mask=cv.dilate(abs(tail-paper[1020+amount:1135+amount]).max(2),np.ones((3,3),'u1'))
                f[1020:1135]=paper[1020:1135]
                over(f[1020:1135],tail,smooth((mask-8.)/17.))
            f[1000:,772:]=paper[1000:,772:]
            y,x=np.ogrid[968:1170,:780]
            y=y.astype('f')+.5
            x=x.astype('f')+.5
            # The next poll is outside of the resting list's bounds. Bring
            # it back as the list starts its second scroll, under the glass.
            if 92<=i<244:
                over(f[1008:],paper[1008:],1.-smooth((i-236.)/8.))
            behind=f[968:]
            base=paper[968:]
            fall=smooth((y-990.)/129.)
            under=behind+(base-behind)*fall[...,None]
            native=toolbar(edit)
            dx=np.minimum(abs(x-56.8),np.maximum(0.,abs(x-442.3)-280.8))
            d=np.hypot(dx,y-1062.5)-42.7
            shade=1.-.060*np.exp(-np.maximum(d,0.)/5.5)
            light=diffuse(under-base,15.)*.154
            trans=smooth((native.min(2)-112.)/120.)*smooth((2.-d)/3.)
            combined=native+(under-base)*shade[...,None]*np.clip(d+.42,0.,1.)[...,None]+light*trans[...,None]
            behind[:]=np.clip(np.rint(combined),0,255)
            show_handle(edit,f)
            return f
        c.channel=channel
        previous()
    render.CLIPS=('no_ads',)
    render.SCRATCH=D/'avd'
    render.OUT=D/'Android'
    render.install_passes=install
    sys.argv=sys.argv[:1]
    render.main()

def ios():
    sys.path.insert(0,str(R/'pipeline/review11/ios'))
    import bottom as b
    base=b.base
    base.__file__=__file__
    base.WORK=D/'iphone'
    base.DEST=D/'iOS'
    original=b.rolling
    def scroll(e,i,raw,out):
        original(e,i,raw,out)
        # Invert the older, very early opacity falloff while coverage
        # is nonzero. Carry text past the top edge of the glass, retaining
        # the original blur of the native control and the moving video.
        start,end=1515,1832
        y=np.arange(start,end,dtype='f')[:,None]
        old=b.ease((end-y)/293.)
        new=b.ease((end-y)/196.)
        k=b.smooth((i-36.)/12.)*b.smooth((92.-i)/7.) if i<=106 else b.smooth((i-230.)/8.)*b.smooth((267.-i)/7.)
        wall=e.canvas[112+start:112+end]
        ready=out[start-b.FOOT:end-b.FOOT]
        amt=(new-old)*k/np.maximum(old,.062)
        ready[:]=np.clip(np.rint(ready+(ready.astype('f')-wall)*amt[:,:,None]),0,255)
        if 78<=i<=82:
            # The small forward circle begins behind the lens. Clear the
            # partly visible upper arc too, before compositing Mute.
            cy={78:1784,79:1715,80:1652,81:1592,82:1535}[i]
            yy,xx=np.ogrid[start:end,626:767]
            area=ready[:,626:767]
            area[:]=b.mix(wall[:,626:767],area,b.ease((67.-np.hypot(yy-cy,xx-696.))/8.))
    b.rolling=scroll
    plate=b.plate
    def channel(e,i,frame):
        out=b.channel(e,i,frame)
        if 78<=i<=274:
            # Track only the duck's forward circle. The channel videos'
            # own controls are further to the right and remain native.
            if i==78:
                reference=e.still(218)[1592:1638,673:719]
                e.arrow=cv.cvtColor(reference,cv.COLOR_RGB2GRAY)
            area=cv.cvtColor(out[:1592,641:750],cv.COLOR_RGB2GRAY)
            _,score,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(area,e.arrow,cv.TM_CCOEFF_NORMED))
            if score>.67 and abs(x+664-696)<8:
                cy=y+23
                a=max(0,cy-58)
                z=min(1590,cy+58)
                yy,xx=np.ogrid[a:z,634:758]
                w=b.ease((56.-np.hypot(yy-cy,xx-696.))/8.)
                crop=out[a:z,634:758]
                crop[:]=b.mix(e.canvas[172+a:172+z,634:758],crop,w)
        if 264<=i<=274:
            # At the very top the arrow exits before its circular backing.
            y,x=np.ogrid[:125,620:770]
            area=out[:125,620:770]
            w=b.ease((72.-np.abs(x-696.))/13.)*b.ease((118.-y)/12.)
            area[:]=b.mix(e.canvas[172:297,620:770],area,w)
        return out
    base.control_plate=b.blank_controls
    base.channel=channel
    if '--render' not in sys.argv:sys.argv=sys.argv[:1]+['no_ads']
    base.main()

if __name__=='__main__':
    if 'Android' in sys.argv:android()
    else:ios()
