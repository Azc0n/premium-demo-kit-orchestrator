"""Last registration pass before the supplied bezels, in native 4:2:0 coordinates."""
import math
import numpy as np
import cv2 as cv
from functools import lru_cache
W,H=780,1170
AREA=W*H

def soft(p):
    q=np.clip(p,0.,1.)
    return q*q*(3.-2.*q)

def split(data):
    return [np.frombuffer(data,'u1',AREA//(k*k),off).reshape(H//k,W//k)
            for k,off in [(1,0),(2,AREA),(2,AREA+AREA//4)]]

def blend(a,b,mask):
    a[:]=np.clip(a+(b.astype('f')-a)*mask+.5,0,255).astype('u1')

def scales(mask):
    m=np.asarray(mask,'f')
    n=cv.resize(m,None,fx=.5,fy=.5,interpolation=cv.INTER_AREA)
    return m,n,n

class Cube:
    """Reproject the original two simulator views. Outside the cards is video black."""
    bounds=((59,91),(179,211),(389,420),(959,989))
    def __init__(self,path,platform,ease):
        self.android=platform=='Android'
        self.faces={}
        self.ease=ease
        self.seps=None
        v=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
        try:
            for i in [0,59,91,179,211,389,420,959]:
                if i!=v.get(1):v.set(1,i)
                ok,f=v.read()
                if not ok:raise ValueError(i)
                self.faces[i]=f
        finally:v.release()
        self.faces[989]=self.faces[0]
        self.black=np.zeros((H,W,3),'u1')
        # Use the two physical separators, even if a translated heading wraps.
        f=self.faces[0]
        a=f[:,155:625].mean((1,2))
        lines=[j for j in range(362,703) if a[j]<241 and a[j-1]>240 and a[j+1]>240]
        pairs=[(abs(l-424)+abs(r-l-101),l,r) for l in lines for r in lines if 93<=r-l<=148]
        self.seps=min(pairs)[1:] if pairs else (424,525)
        self.ref=None

    def selected(self,i,planes):
        # Replace the incorrectly anchored native highlight with the same
        # ink and opacity constrained by the actual separators and corner.
        if i==0:self.ref=planes[0].copy()
        if not(17<=i<=48 or 226<=i<=262):return
        l,r=self.seps
        start,end=(l+1,r) if i<60 else (r+1,r+102)
        base=self.ref if i<60 else self.second
        top=l-82
        btm=r+105
        y=planes[0][top:btm,31:749]
        ref=base[top:btm,31:749]
        diff=ref.astype('f')-y
        heights=np.median(diff[:,25:46],axis=1)
        heights[np.abs(heights)<1.6]=0.
        heights=np.clip(heights,0.,25.)
        depths=heights.copy()
        depths[ref[:,32]<231]=0
        if i<60:depths[r+35-top:]=0.
        else:depths[:l+10-top]=0.
        # Only restore pixels that darkened, protecting the antialiased type,
        # separators and the independent native blue tap.
        ty,tx=np.ogrid[top:btm,31:749]
        t=28 if i<60 else 239
        lift=10.5*soft((i-t+5.)/8.)*soft((t+13.-i)/10.)
        mask=((ty>=start)&(ty<end)).astype('f')
        if i>60:mask=mask*np.clip(51.-np.hypot(np.maximum(np.abs(tx-389.5)-307.5,0.),np.maximum(ty-end+51.,0.)),0.,1.)
        ramp=np.clip((ref.astype('f')-36.)/199.,0.,1.)
        restore=depths[:,None]*ramp
        out=y+restore-lift*mask*ramp
        y[:]=np.clip(out+.5,16,235).astype('u1')

    def pose(self,a,b,p,right):
        c=math.cos(.5*math.pi*p)
        s=math.sin(.5*math.pi*p)*(-1 if right else 1)
        q=math.sin(math.pi*p)
        d=W*3.1
        # Recede far enough for the camera instead of stretching the top row.
        pad=(.43*q**3 if self.android else 0.)
        cy=585.+(34.*q**3 if self.android else 0.)
        out=self.black.copy()
        for img,(x,z,v,u),dim in [(a,(-1,-1,1,-1),abs(s)),(b,(-1,1,-1,-1) if right else (1,-1,1,1),c)]:
            ll=d/((z*c-x*s+1.)*390.+d+(.18*q+pad)*W)
            rr=d/((u*c-v*s+1.)*390.+d+(.18*q+pad)*W)
            xl=390.+390.*(x*c+z*s)*ll
            xr=390.+390.*(v*c+u*s)*rr
            if xr-xl<.15:continue
            lo=max(0,math.floor(xl)-1);hi=min(W,math.ceil(xr)+1)
            if hi<=lo:continue
            quad=np.float32([[xl-lo,cy-585*ll],[xr-lo,cy-585*rr],[xr-lo,cy+585*rr],[xl-lo,cy+585*ll]])
            mat=cv.getPerspectiveTransform(np.float32([[0,0],[W,0],[W,H],[0,H]]),quad)
            warped=cv.warpPerspective(img,mat,(hi-lo,H),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
            mask=np.zeros((H,hi-lo),'u1')
            cv.fillConvexPoly(mask,np.int32(quad*16+.5),255,cv.LINE_AA,shift=4)
            shade=1.-.13*dim
            if q>.005:
                dist=abs(np.arange(lo,hi,dtype='f')-((xr if not right else xl) if img is a else (xl if not right else xr)))
                shade=shade*(1.-.09*q*np.exp(-dist/18.))
                warped=cv.multiply(warped,np.broadcast_to(shade[None,:,None],warped.shape),dtype=cv.CV_8U)
            cv.copyTo(warped,mask,out[:,lo:hi])
            rim=(mask>0)&(mask<255)
            patch=out[:,lo:hi]
            if np.count_nonzero(rim):
                yy,xx=np.where(rim)
                side=(abs(yy-cy)>450)
                yy,xx=yy[side],xx[side]
                patch[yy,xx]=(patch[yy,xx]*(mask[yy,xx,None]/255.)+.5).astype('u1')
        return out
    def apply(self,data,i):
        if not self.android:
            planes=split(data)
            if i==211:self.second=planes[0].copy()
            self.selected(i,planes)
        for j,(l,r) in enumerate(self.bounds):
            if not l<i<r:continue
            p=self.ease(.42,0,.58,1,(i-l)/(r-l))
            delta=.007*math.sin(math.pi*p)**.7
            frame=self.pose(self.faces[l],self.faces[r],p,j%2)
            if delta>.001:
                left=self.pose(self.faces[l],self.faces[r],p-delta,j%2)
                right=self.pose(self.faces[l],self.faces[r],p+delta,j%2)
                frame=cv.addWeighted(frame,.52,cv.addWeighted(left,.5,right,.5,0.),.48,0.)
            # Contour geometry is BGR. The source and output use Rec. 709.
            a=frame.astype('f')
            b,g,r=cv.split(a)
            y=b*.0722+g*.7152+r*.2126
            Y,U,V=split(data)
            Y[:]=np.uint8(16.5+y*(219./255.))
            for plane,delta,den in [(U,b-y,1.8556),(V,r-y,1.5748)]:
                plane[:]=np.uint8(128.5+cv.resize(delta,(390,585),interpolation=cv.INTER_AREA)*(224./(255.*den)))
            break

class Reactions:
    """Keep the picker in one piece, including its moving pack tabs and tap."""
    def __init__(self,path,platform,ease):
        self.panel=None
        self.bg=None
        self.x0=None
        self.top=62
        self.last=0
        cap=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
        try:
            self.tracks=[]
            for frame in (162,679):
                cap.set(1,frame)
                ok,f=cap.read()
                if not ok:raise ValueError(frame)
                y=cv.cvtColor(f,cv.COLOR_BGR2GRAY)
                # Locate the edges at the settled scale, not relative to a
                # particular string or to the direction of its writing system.
                l=np.flatnonzero((y[75:315]>210).mean(0)>.42)
                if not len(l):raise ValueError(('picker hidden',path,frame))
                runs=np.split(l,np.where(np.diff(l)>32)[0]+1)
                run=max(runs,key=len)
                x0,x1=int(run[0]),int(run[-1]+1)
                if not 530<=x1-x0<=630:
                    # The menu can sit over a selected white message.
                    c=np.flatnonzero(y[117]>219)
                    seg=max(np.split(c,np.where(np.diff(c)>3)[0]+1),key=len)
                    x0,x1=int(seg[0]),int(seg[-1]+1)
                if not 500<=x1-x0<=650:raise ValueError(('layer width',x0,x1,frame))
                rows=np.where((y[:220,x0+20:x1-20]>211).mean(1)>.63)[0]
                if not len(rows):raise ValueError('no picker')
                top=int(rows[0])
                if top<20:raise ValueError(('top',top))
                self.tracks.append((x0,x1,top))
        finally:cap.release()
    def apply(self,data,i):
        slot=0 if i<480 else 1
        # Before each selection reaction_lift registers the glass, ring
        # and preview separately. Moving the flattened flight again would
        # project a second copy across the chat header during dismissal.
        if i >= (693 if slot else 309):return
        x0,x1,top=self.tracks[slot]
        if top>=108:return
        t0,end=(116,341) if not slot else (625,791)
        if not t0<=i<=end+12:return
        if self.bg is None or self.last!=slot:
            self.bg=[a.copy() for a in split(data)]
            self.last=slot
        planes=split(data)
        distance=2*round((110.-top)*.5)
        if i<t0+36:
            # Follow the actual rising sheet. This also covers takes whose
            # decode or spring starts a frame either side of the reference.
            y=planes[0]
            hit=np.where((y[30:210,x0+30:x1-30]>196).mean(1)>.63)[0]
            if not len(hit):return
            orig=max(top,int(hit[0])+30)
            if orig>=173:return
            p=float(soft((175.-orig)/(175.-top)))
            # Smoothly hand off before the last few pixels of spring travel.
            dy=distance*p
            if dy<.05:return
        else:
            orig=top
            dy=distance
        endfade=soft((end+6.-i)/2.7)
        if endfade<=0:return
        yy,xx=np.ogrid[0:744,0:780]
        # During dismissal the travelling reaction separates from the glass.
        # Preserve its path and unload the offset over the following 10 frames.
        stay=1.-soft((i-end-1.5)/5.)
        bottom=(644 if not slot else 646)
        ys=yy.astype('f')
        xs=xx.astype('f')
        mask=soft((xs-x0+7.)/8.)*soft((x1+6.-xs)/8.)*soft((ys-orig+13.)/12.)
        # Cover the previous upper rim with the local, already dimmed
        # wallpaper. Leave the clock, battery, and camera fixed.
        # Feather across the unoccupied wallpaper, while the original
        # status icons stay fixed in position through menu and dismissal.
        home=soft((orig+dy+2.-ys)/3.)*soft((ys-orig+52.)/48.)*soft((xs-x0+68.)/61.)*soft((x1+67.-xs)/61.)
        home=np.maximum(home,soft((orig+dy+2.-ys)/3.)*mask)
        home*=endfade*min(1.,dy/15.)
        # The top controls travel as a solid pane. Keep the foreground effect
        # outside the pane registered to its original cell during dismissal.
        field=soft((ys-orig-dy+2.)/3.)*mask
        rim=soft((bottom+dy+4.-ys)/6.)
        field*=rim
        if i< t0+30:
            # Opening bottom edge grows at native velocity.
            field*=soft((bottom+dy-ys)/max(3.,136.*(1.-dy/distance)))
        # Return the background to camera space as the translucent picker
        # dissolves. Never keep a rectangular cutout over the chat header.
        field*=endfade
        for k,(f,back,m,cover) in enumerate(zip(planes,self.bg,scales(field),scales(home))):
            z=1 if not k else 2
            h=744//z
            area=f[:h]
            if not np.any(cover):continue
            if stay>.9999 and abs(dy-round(dy))<.001 and int(dy)%2==0:
                v=int(dy/z)
                shifted=np.empty_like(area)
                shifted[v:]=area[:-v]
                shifted[:v]=area[:v]
            else:
                shifted=cv.warpAffine(area,np.float32([[1,0,0],[0,1,dy*stay/z]]),(W//z,h),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
            # Match the changing luminance of the dimmer with no seam.
            plate=back[:h].astype('f')
            v0,w0=18//z,40//z
            gain=float(np.median(area[v0:w0,230//z:550//z].astype('f')-plate[v0:w0,230//z:550//z]))
            plate[:min(h,205//z)]+=gain
            blend(area,plate,cover)
            blend(area,shifted,m)
