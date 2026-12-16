"""Title chrome, palette padding and navigation for the current iOS take."""
from common import *
from colors7 import Profile as Palette
from badge import slide

class Profile(Palette):
    # Native x of the first white card, recorded below the navigation bar.
    incoming=(1166,1105,1028,947,788,622,484,425,374,278,214,164,144,129,114,94,
              79,69,65,62,58,56,54,53,51,50,49,49,48,48)
    outgoing=(51,141,248,355,451,623,764,872,952,1015,1081,1132,1162,1185,1202)
    def prepare(self,src,geo):
        super().prepare(src,geo)
        # At 209 the operating system has switched only Wi-Fi to white.
        # Derive all four mattes from the *same* fully dark set of glyphs.
        self.swatches=src.frame(geo.crop,230)[1494:1781].copy()
        self.ink.clear()
        for left,right in self.bars:
            patch=self.chat[69:126,left:right].astype('f')
            base=np.maximum(patch[:6].mean(0),patch[-6:].mean(0))
            alpha=np.clip((.978-(patch/base).mean(2))/.978,0.,1.)
            assert np.count_nonzero(alpha>.97)>16
            y,x=np.mgrid[69:126,left:right].astype('f')
            self.ink.append((left,right,alpha,x+.52*(y-68.)))
        # Preserve the spring endpoints and its travel, damping the irregular
        # 120 Hz sample intervals in the high-speed part only.
        self.trace=np.full(420,1254.,dtype='f')
        self.trace[211:241]=self.incoming
        self.trace[241:389]=48
        self.trace[389:404]=self.outgoing
        shift=cv.GaussianBlur(self.trace[:,None],(1,9),1.24).ravel()-self.trace
        self.shift=shift*(780./1206)
    def spacing(self,i,image):
        if not 211<=i<=403:return
        x=self.incoming[i-211] if i<241 else self.outgoing[i-389] if i>=389 else 48
        # Continue the actual grouped-table background to the crop edge.
        # Otherwise the first row of photos peeks out below the swatches.
        if 215<=i<=227:
            # The native Media tab is visible through the incoming palette
            # for a few refreshes. Use the same gallery backdrop as at rest,
            # carrying the recorded palette at its measured position and size.
            center=x+555
            left=max(0,center-177)
            right=min(1206,center+177)
            if left<right:
                plate=image[1510:1781,left:right]
                neutral=np.broadcast_to(image[1777:1780,x:x+7].mean((0,1)),plate.shape)
                restored=neutral
                if i>=220:
                    span,cy,amount=[(225,1645,.061),(260,1630,.317),(303,1611,.538),
                        (343,1594,.73),(374,1580,.843),(399,1569,.933),(415,1563,.973),(424,1559,.995)][i-220]
                    scale=span/429.
                    transform=np.float32([[scale,0,center-left-.5-625*scale],
                        [0,scale,cy-1510.-(1556.5-1494)*scale]])
                    swatches=cv.warpAffine(self.swatches,transform,(right-left,271),
                        flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
                    # Outside the pill, retain the gray grouped-table surface.
                    low=cy-1510.-(1556.5-1494)*scale
                    yy=np.arange(271)[:,None]
                    a=soft((yy-low)/6.)*soft((low+287*scale-yy)/6.)
                    restored=neutral+(swatches-neutral)*(amount*a[:,:,None])
                yy,xx=np.ogrid[1510:1781,left:right]
                weight=soft((167.-abs(xx-center))/23.)*soft((yy-1510.)/20.)*soft((1781.-yy)/23.)
                blit(plate,restored,weight)
        cut=max(0,x-48)
        gray=image[1776:1780,x:x+2].mean((0,1))
        if gray.min()>215 and gray.max()-gray.min()<18:
            image[1783:,cut:]=np.rint(gray).astype('u1')
        band=image[:,x+24:x+1080]
        if band.size==0:return
        band[1158:1293]=band[1164:1299].copy()
        band[1293:1339]=band[1306:1352].copy()
        body=band[:,:630]
        body[1339:1453]=body[1359:1473].copy()
        body[1453:1473]=body[1472:1473].copy()
    def __call__(self,src,geo,i,f):
        if not self.ready:self.prepare(src,geo)
        if i==209:
            f[66:126,907:990]=src.frame(geo.crop,208)[66:126,907:990]
        f=super().__call__(src,geo,i,f)
        if 211<=i<231 or 389<=i<=403:
            d=float(self.shift[i])
            x=self.trace[i]*(780./1206)-31.
            if abs(d)>.26:
                f=slide(f,d,x,84,.30)
        return f
