"""Cut from the new native upgrade into the previous matching carousel."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(root/'pipeline/review10/gifts'))
import importlib.util
spec=importlib.util.spec_from_file_location('profiles10',root/'pipeline/review10/gifts/ios.py')
previous=importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)
from common import engine,soft,mix,cv,np
new=root/'.local/review11/iOS/gifts'
previous.sheet.update({129:1720,130:1628,131:1542,132:1444})
previous.SCROLL=(*previous.SCROLL[:9],207,191,*previous.SCROLL[11:])

class Papakha(previous.Papakha):
    def gifts(self,i,f):
        # The short take contains the red rotating Papakha all the way to
        # the carousel. The first replacement item has the same pose in both.
        if i==72:
            self.passage=engine.VideoSource(str(new/'pass2/gifts/sample.mp4')).frames(self.geo.crop,72,185)
        if 72<=i<=256:
            g=next(self.passage)
            if i<80:f=mix(f,g,soft((i-71)/8.))
            elif i>=253:f=mix(g,f,soft((i-252)/5.))
            else:f=g
        # The taller pass shows the rest of the row below the CTA. It
        # supplies the same plain gift until the received sheet covers it.
        if i==80:previous.media=new
        if i==133:
            previous.media=root/'.local/review10/iOS/gifts'
            self.collection=engine.VideoSource(str(previous.media/'high/gifts/sample.mp4')).frame(self.geo.crop,120)
        if i==483:
            src=engine.VideoSource(str(new/'after/gifts/sample.mp4'))
            self.revealed=src.frames(self.geo.crop,120,22)
        if not (483<=i<505):return super().gifts(i,f)
        # In offline mode the list still holds the original unopened gift.
        # Reveal the same native grid with the collectible in that position,
        # below the confetti and clipped against both moving screens.
        dx=previous.PUSH[i-496] if i>=496 else 0
        left=previous.edge[i-496] if i>=496 else 1206
        bottom={483:1450,484:1606}.get(i,1646)
        rect=np.s_[1342:bottom,414-dx:793-dx]
        raw=f[rect].copy()
        plate=next(self.revealed)[1342:bottom,414:793]
        out=super().gifts(i,f)
        y,x=np.ogrid[1342:bottom,414-dx:793-dx]
        mat=soft((y-1342.)/8.)*soft((bottom-y)/7.)
        mat=mat*soft((x+dx-414.)/7.)*soft((793.-x-dx)/7.)
        mat*=soft((left-x)/3.)
        if i>=496:
            light=1.-.16*(1.-left/1206.)
            light=light*(1.-.085*np.exp(np.minimum(0.,x-left)/42.))
        else:
            light=np.clip(np.median(f[1339:1385,10:26,1])/236.5,.78,1.)
        rgb=plate*(light[:,:,None] if isinstance(light,np.ndarray) else light)
        particles=np.zeros(raw.shape[:2],'f')
        for color in ((94,223,110),(242,127,42),(197,124,203),(41,158,247)):
            diff=np.abs(raw.astype('f')-color).max(2)
            m=np.uint8(diff<18)
            # Keep colour details of the wrapped package out of the mask.
            n,labels,boxes,_=cv.connectedComponentsWithStats(m)
            ids=np.flatnonzero((boxes[:,4]>=9)&(boxes[:,2]<=39)&(boxes[:,3]<=39))
            core=np.isin(labels,ids).astype('u1')
            a=cv.GaussianBlur(cv.dilate(core,np.ones((2,2),'u1')).astype('f'),(5,5),.78)
            a*=soft((55.-diff)/29.)
            particles=np.maximum(a,particles)
        rgb=rgb+(raw-rgb)*particles[:,:,None]
        previous.blit(out[rect],rgb,mat)
        return out

if __name__=='__main__':
    Papakha(previous.media/'pass3/gifts',Path(sys.argv[1]).resolve()).finish()
