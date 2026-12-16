"""Continue the two native scrolls behind the floating Android controls."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'pipeline/review9/studio'))
import android8, download8, chrome9
from common import cv,np,RAW,soft,blit

# Positions of the ZIP and the PDF are measured at each recorded refresh.
UP=(0,15,36,57,80,99,116,135,155,171,188,208,224,239,255,270,283,
    296,310,325,335,347,358,369,379,388,395,403,408,413,417,419,420)
OUT=(0,11,39,80,127,182,244,296,356,415,477,530,580,629,676,728,
     775,814,850,884,913,940,962,979,992,1003,1009)

def matte(frame,wall):
    diff=cv.absdiff(frame,wall).max(2)
    a=cv.morphologyEx(np.uint8(diff>31),cv.MORPH_CLOSE,np.ones((5,5),np.uint8))
    # Fill small gaps in message details without masking wallpaper.
    _,ids,stats,_=cv.connectedComponentsWithStats(1-a)
    a |= np.uint8(stats[ids,4]<800)
    _,ids,stats,_=cv.connectedComponentsWithStats(a)
    a *= np.uint8(stats[ids,4]>110)
    return cv.GaussianBlur(a.astype('f'),(3,3),.55)
def car(layer,src,i,d):
    # The wheels and windscreen are the actual 180-tick sticker cycle.
    shift=soft((d-10.)/410.)
    size=384.-40.*shift
    top=545.-d+81.*shift
    if top+size<74:return
    scale=size/384.
    m=np.float32([[scale,0,744-size+(scale-1)*.5],[0,scale,top+(scale-1)*.5]])
    shot=download8._matte(download8._cycle(src)[(i+1)%180])
    a=cv.warpAffine(shot,m,(780,len(layer)),flags=cv.INTER_CUBIC)
    opacity=np.clip(a[:,:,3:],0,1)
    layer[:]=np.uint8(.5+layer*(1-opacity)+np.clip(a[:,:,:3],0.,255.*opacity))

def render(self,src,geo,i,f):
    if not hasattr(self,'plate'):
        self.plate=self.other.frame(geo.crop,140)
        self.paper=download8._paper()
        self.zip=self.accent(src.frame(geo.crop,267))
        self.pdf=self.accent(src.frame(geo.crop,506))
        self.zmask=matte(self.zip,self.paper)
        self.pmask=matte(self.pdf,self.paper)
    chrome9.dark_android(f,self.plate)
    f=self.accent(f)
    wall=self.paper
    f[210:,770:]=wall[210:,770:]
    if i<270 or i>=532:
        # A few pixels of a previous attachment are visible in the raw take.
        y=np.arange(207,220,dtype='f')
        edge=217.-1.5*soft((i-41.)/14.)*soft((131.-i)/12.)
        blit(f[207:220],wall[207:220],(soft((y-207.)/3.)*soft((edge+2.-y)/3.))[:,None])
        return f

    # Keep the visible list untouched. Continue the missing strip under the
    # navigation bar using the same cells just before they move off screen.
    second=i>=507
    d=OUT[i-506] if second else UP[min(i-269,32)]
    page=wall.copy()
    if not second:
        h=max(0,542-d)
        blit(page[:h],self.zip[d:d+h],self.zmask[d:d+h])
    else:
        # The playback surface and the PDF belong to the same scroll. For the
        # playing clip, use the nearest unobstructed frames of that surface.
        top=max(0,541-d)
        bottom=min(216,len(f)-d) if i<=519 else 0
        if bottom>top:
            blit(page[top:bottom],self.pdf[top+d:bottom+d],self.pmask[top+d:bottom+d])
        if i==519:
            self.movie=f[:625].copy()
            self.vmask=matte(self.movie,wall[:625])
        if i>519:
            # Follow the bottom rim all the way past the floating title.
            # The identical ZIP starts the next iteration at its original y.
            donor=self.movie
            z=d-629
            end=1228-d
            offset=round(37*soft((d-859.)/150.))
            h=max(0,end-offset)
            mm=self.vmask
            blit(page[:h],donor[z+offset:z+offset+h],mm[z+offset:z+offset+h])
            if offset:
                f[210:end]=page[210:end]
    if i<=515:
        full=d+420 if second else d
        # Remove only the old position of the car, never the top of the PDF.
        lo=max(210,535-full)
        hi=961-full
        if hi>lo:
            f[lo:hi,352:752]=wall[lo:hi,352:752]
        car(page,src,i,full)
        if hi>lo:
            f[lo:hi,352:752]=page[lo:hi,352:752]

    # The outermost AVD row has subpixel clip coverage. Keep the full
    # native frame beneath it and make the change of source gradual.
    if i<=290 or 507<=i<=531:
        f[211:213]=page[211:213]
        blit(f[213:216],page[213:216],np.float32([.8,.5,.2])[:,None])
    # Static edges of the glass come from the app, including its shadows.
    # Defocus only while a cell is actually passing underneath them.
    region=f[76:211]
    yy,xx=np.ogrid[76:211,:780]
    def capsule(x1,x2):
        dist=np.hypot(np.maximum.reduce([x1-xx,xx-x2,np.zeros_like(xx)]),yy-154.8)
        return soft((48.-dist)/3.)
    mask=np.maximum.reduce([capsule(56,56),capsule(157,622),capsule(723,723)])
    under=page[76:211]
    page[211:239]=f[211:239]
    blur=cv.GaussianBlur(page[48:236],(45,45),10)[28:163]
    depth=soft((206.-yy)/44.)
    alpha=soft((yy-77.)/102.)
    ink=under*(1.-depth[:,:,None])+blur*depth[:,:,None]
    base=region.copy()
    blit(region,ink,alpha*(1-mask))
    tint=(blur.astype('f')-wall[76:211])*.085
    blit(region,np.clip(base+tint,0,255),mask*alpha)
    return f
if __name__=='__main__':
    android8.Download.__call__=render
    android8.export('faster_download',RAW,Path(sys.argv[1]))
